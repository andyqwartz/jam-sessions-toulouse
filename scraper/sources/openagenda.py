"""Source 4.2 : API OpenAgenda v2 (clé publique de lecture dans OPENAGENDA_KEY)."""

from __future__ import annotations

import os
from datetime import date, datetime, time

from scraper import reseau
from scraper.filters import MOTS_RECHERCHE
from scraper.model import TZ, Event
from scraper.sources.base import Candidat

NOM = "openagenda"


class ADAPTER:
    # Agendas validés par Andy le 2026-12-04 (research/sources.md, annexe)
    AGENDA_UIDS = {
        50522407: "Toulouse Métropole",
        42448083: "Toulouse",
        75198947: "Haute-Garonne",
    }
    URL = "https://api.openagenda.com/v2/agendas/{uid}/events"
    PAGE = 100
    # Champs observés le 2026-12-04
    UID = "uid"
    TITRE = "title"                  # {"fr": ...}
    DESCRIPTION = "description"      # {"fr": ...}
    DESCRIPTION_LONGUE = "longDescription"
    MOTS_CLES = "keywords"           # {"fr": [...]}
    HORAIRES = "timings"             # [{"begin", "end"}]
    LIEU = "location"                # {"name", "address", "city", "postalCode"}
    LIEU_NOM = "name"
    LIEU_ADRESSE = "address"
    LIEU_CP = "postalCode"
    URL_EVENEMENT = "canonicalUrl"
    CONDITIONS = "conditions"        # {"fr": ...}
    STATUT = "status"
    STATUTS_ANNULES = {6}            # 6 = annulé
    PREFIXE_CP = "31"                # un agenda peut contenir d'autres régions


CHAMPS = [ADAPTER.UID, ADAPTER.TITRE, ADAPTER.DESCRIPTION, ADAPTER.DESCRIPTION_LONGUE,
          ADAPTER.MOTS_CLES, ADAPTER.HORAIRES, ADAPTER.LIEU, ADAPTER.URL_EVENEMENT,
          ADAPTER.CONDITIONS, ADAPTER.STATUT]


def _fr(valeur) -> str:
    if isinstance(valeur, dict):
        valeur = valeur.get("fr") or next(iter(valeur.values()), "")
    if isinstance(valeur, list):
        return " ".join(valeur)
    return valeur or ""


def collecter(debut: date, fin: date) -> list[Candidat]:
    cle = os.environ.get("OPENAGENDA_KEY", "").strip()
    if not cle:
        raise RuntimeError("variable OPENAGENDA_KEY absente")
    gte = datetime.combine(debut, time.min, TZ).isoformat()
    lte = datetime.combine(fin, time.max.replace(microsecond=0), TZ).isoformat()
    vus: dict[int, dict] = {}
    for uid in ADAPTER.AGENDA_UIDS:
        for mot in MOTS_RECHERCHE:
            apres = None
            while True:
                params = [("search", mot), ("timings[gte]", gte), ("timings[lte]", lte),
                          ("size", ADAPTER.PAGE), ("detailed", 1)]
                params += [("includeFields[]", c) for c in CHAMPS]
                if apres:
                    params += [("after[]", a) for a in apres]
                d = reseau.get(ADAPTER.URL.format(uid=uid), params=params, headers={"key": cle}).json()
                for ev in d.get("events", []):
                    vus.setdefault(ev[ADAPTER.UID], ev)
                apres = d.get("after")
                if not apres or len(d.get("events", [])) < ADAPTER.PAGE:
                    break

    bmin, bmax = datetime.fromisoformat(gte), datetime.fromisoformat(lte)
    candidats = []
    for ev in vus.values():
        if ev.get(ADAPTER.STATUT) in ADAPTER.STATUTS_ANNULES:
            continue
        lieu = ev.get(ADAPTER.LIEU) or {}
        if not str(lieu.get(ADAPTER.LIEU_CP) or "").startswith(ADAPTER.PREFIXE_CP):
            continue
        description = " ".join([_fr(ev.get(ADAPTER.DESCRIPTION)), _fr(ev.get(ADAPTER.DESCRIPTION_LONGUE)),
                                _fr(ev.get(ADAPTER.MOTS_CLES))])
        for h in ev.get(ADAPTER.HORAIRES) or []:
            h_debut = datetime.fromisoformat(h["begin"])
            if not bmin <= h_debut <= bmax:
                continue
            candidats.append(Candidat(Event(
                titre=_fr(ev.get(ADAPTER.TITRE)),
                debut=h_debut,
                fin=datetime.fromisoformat(h["end"]) if h.get("end") else None,
                lieu=lieu.get(ADAPTER.LIEU_NOM) or "",
                adresse=lieu.get(ADAPTER.LIEU_ADRESSE),
                prix=_fr(ev.get(ADAPTER.CONDITIONS)) or None,
                url=ev.get(ADAPTER.URL_EVENEMENT),
                source=NOM,
            ), description))
    return candidats
