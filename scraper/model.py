"""Modèle d'événement commun à toutes les sources (spec, section 3)."""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Paris")
TYPES = ("jam", "scene_ouverte", "session_trad")


def make_id(source: str, titre: str, debut: datetime) -> str:
    cle = f"{source}|{titre}|{debut.isoformat()}"
    return hashlib.sha1(cle.encode("utf-8")).hexdigest()


def to_paris(dt: datetime) -> datetime:
    """Ramène toute date au fuseau Europe/Paris (une date naïve est supposée déjà à Paris)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=TZ)
    return dt.astimezone(TZ)


@dataclass
class Event:
    titre: str
    debut: datetime
    lieu: str
    source: str
    fin: datetime | None = None
    adresse: str | None = None
    styles: list[str] = field(default_factory=lambda: ["tous"])
    type: str = "jam"
    prix: str | None = None
    url: str | None = None
    confirme: bool = True
    id: str = ""

    def __post_init__(self) -> None:
        self.debut = to_paris(self.debut)
        if self.fin is not None:
            self.fin = to_paris(self.fin)
        if self.type not in TYPES:
            raise ValueError(f"type inconnu : {self.type}")
        if not self.id:
            self.id = make_id(self.source, self.titre, self.debut)

    def champs_remplis(self) -> int:
        return sum(1 for v in asdict(self).values() if v not in (None, "", [], ["tous"]))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "titre": self.titre,
            "debut": self.debut.isoformat(),
            "fin": self.fin.isoformat() if self.fin else None,
            "lieu": self.lieu,
            "adresse": self.adresse,
            "styles": self.styles,
            "type": self.type,
            "prix": self.prix,
            "url": self.url,
            "source": self.source,
            "confirme": self.confirme,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Event":
        return cls(
            id=d["id"],
            titre=d["titre"],
            debut=datetime.fromisoformat(d["debut"]),
            fin=datetime.fromisoformat(d["fin"]) if d.get("fin") else None,
            lieu=d["lieu"],
            adresse=d.get("adresse"),
            styles=d.get("styles") or ["tous"],
            type=d.get("type", "jam"),
            prix=d.get("prix"),
            url=d.get("url"),
            source=d["source"],
            confirme=d.get("confirme", True),
        )
