"""Génère les dates des jams récurrentes de data/recurring.yaml (spec, section 5).

Usage seul : python -m scraper.recurring [AAAA-MM-JJ] [jours]
"""

from __future__ import annotations

import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import ephem
import yaml
from dateutil.rrule import rrulestr

from scraper.filters import meme_lieu
from scraper.model import TZ, Event

RACINE = Path(__file__).resolve().parent.parent
FICHIER = RACINE / "data" / "recurring.yaml"
SOURCE = "recurrence"
MOIS_PLEINE_LUNE = {10, 11, 12, 1, 2, 3, 4, 5, 6}


def charger(chemin: Path = FICHIER) -> list[dict]:
    with open(chemin, encoding="utf-8") as f:
        return yaml.safe_load(f) or []


def _heure(entree: dict) -> time:
    h, m = entree["heure"].split(":")
    return time(int(h), int(m))


def pleines_lunes(debut: date, fin: date) -> list[date]:
    """Dates (heure de Paris) des pleines lunes entre debut et fin inclus, d'octobre à juin."""
    dates = []
    curseur = ephem.Date(datetime.combine(debut - timedelta(days=1), time()))
    while True:
        pl = ephem.next_full_moon(curseur)
        jour = pl.datetime().replace(tzinfo=timezone.utc).astimezone(TZ).date()
        if jour > fin:
            return dates
        if jour >= debut and jour.month in MOIS_PLEINE_LUNE:
            dates.append(jour)
        curseur = ephem.Date(pl + 1)


def _jours(entree: dict, debut: date, fin: date) -> list[date]:
    regle = entree.get("regle_speciale")
    if regle == "pleine_lune_octobre_juin":
        return pleines_lunes(debut, fin)
    if regle:
        raise ValueError(f"règle spéciale inconnue : {regle}")
    dtstart = datetime.combine(debut, _heure(entree))
    regles = rrulestr(entree["rrule"], dtstart=dtstart)
    return [d.date() for d in regles.between(dtstart, datetime.combine(fin, time.max), inc=True)]


def generer(debut: date, jours: int = 60, entrees: list[dict] | None = None,
            sources_ok: set[str] | None = None) -> list[Event]:
    """sources_ok : sources qui ont répondu. Une entrée `remplacee_par: <source>` n'est pas générée
    quand cette source a répondu, car elle publie déjà les vraies dates (ex. Sesilha du COMDT)."""
    fin = debut + timedelta(days=jours)
    evenements = []
    for e in entrees if entrees is not None else charger():
        if e.get("remplacee_par") in (sources_ok or set()):
            continue
        for jour in _jours(e, debut, fin):
            evenements.append(Event(
                titre=e["titre"],
                debut=datetime.combine(jour, _heure(e), tzinfo=TZ),
                lieu=e["lieu"],
                adresse=e.get("adresse"),
                styles=list(e.get("styles") or ["tous"]),
                type=e.get("type", "jam"),
                prix=e.get("prix"),
                url=e.get("url"),
                source=SOURCE,
                confirme=False,
            ))
    return sorted(evenements, key=lambda ev: ev.debut)


def canoniser_lieux(evenements: list[Event], entrees: list[dict] | None = None) -> None:
    """Donne aux lieux connus le nom de recurring.yaml, quelle que soit la source
    (« Centre occitan … (COMDT) » devient « COMDT »), et complète l'adresse manquante."""
    connus = {e["lieu"]: e.get("adresse") for e in (entrees if entrees is not None else charger())}
    for ev in evenements:
        for nom, adresse in connus.items():
            if meme_lieu(ev.lieu, nom):
                ev.lieu = nom
                ev.adresse = ev.adresse or adresse
                break


def fusionner(reels: list[Event], recurrents: list[Event]) -> list[Event]:
    """Supprime une occurrence récurrente quand une source datée a le même lieu le même jour."""
    def confirmee(r: Event) -> bool:
        return any(
            ev.debut.date() == r.debut.date()
            and meme_lieu(ev.lieu, r.lieu)
            for ev in reels
        )
    return reels + [r for r in recurrents if not confirmee(r)]


if __name__ == "__main__":
    depart = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.now(TZ).date()
    nb = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    for ev in generer(depart, nb):
        print(f"{ev.debut:%a %d/%m %H:%M}  {ev.lieu:28} {ev.titre}")
