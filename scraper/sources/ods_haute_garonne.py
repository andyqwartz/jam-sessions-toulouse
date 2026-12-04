"""Source 4.1 : open data Haute-Garonne (Opendatasoft), jeu `evenements-publics`."""

from __future__ import annotations

import json
from datetime import date, datetime, time

from scraper import reseau
from scraper.model import TZ, Event
from scraper.sources.base import Candidat

NOM = "ods_haute_garonne"


class ADAPTER:
    # Champs observés le 2026-12-04 dans research/schemas/schema_hg.json
    URL = "https://data.haute-garonne.fr/api/explore/v2.1/catalog/datasets/evenements-publics/records"
    PAGE = 100
    TITRE = "title_fr"
    DESCRIPTION = "description_fr"
    DESCRIPTION_LONGUE = "longdescription_fr"
    MOTS_CLES = "keywords_fr"
    PREMIER_DEBUT = "firstdate_begin"
    DERNIERE_FIN = "lastdate_end"
    HORAIRES = "timings"           # texte JSON : [{"begin": ..., "end": ...}, ...]
    LIEU = "location_name"
    ADRESSE = "location_address"
    COMMUNE = "location_city"
    URL_EVENEMENT = "canonicalurl"
    CONDITIONS = "conditions_fr"
    STATUT = "status"
    STATUTS_ANNULES = {"6"}        # code OpenAgenda 6 = annulé
    # Jamais demandés : contributor_* (données personnelles)


CHAMPS = [ADAPTER.TITRE, ADAPTER.DESCRIPTION, ADAPTER.DESCRIPTION_LONGUE, ADAPTER.MOTS_CLES,
          ADAPTER.PREMIER_DEBUT, ADAPTER.DERNIERE_FIN, ADAPTER.HORAIRES, ADAPTER.LIEU,
          ADAPTER.ADRESSE, ADAPTER.COMMUNE, ADAPTER.URL_EVENEMENT, ADAPTER.CONDITIONS, ADAPTER.STATUT]


def _horaires(rec: dict) -> list[tuple[datetime, datetime | None]]:
    brut = rec.get(ADAPTER.HORAIRES)
    try:
        liste = json.loads(brut) if isinstance(brut, str) else (brut or [])
    except json.JSONDecodeError:
        liste = []
    if not liste and rec.get(ADAPTER.PREMIER_DEBUT):
        liste = [{"begin": rec[ADAPTER.PREMIER_DEBUT], "end": None}]
    return [(datetime.fromisoformat(h["begin"]),
             datetime.fromisoformat(h["end"]) if h.get("end") else None) for h in liste]


def collecter(debut: date, fin: date) -> list[Candidat]:
    where = (f"{ADAPTER.DERNIERE_FIN} >= '{debut.isoformat()}' "
             f"and {ADAPTER.PREMIER_DEBUT} <= '{fin.isoformat()}T23:59:59'")
    borne_min = datetime.combine(debut, time.min, TZ)
    borne_max = datetime.combine(fin, time.max, TZ)
    candidats, offset = [], 0
    while True:
        r = reseau.get(ADAPTER.URL, params={"where": where, "select": ",".join(CHAMPS),
                                          "limit": ADAPTER.PAGE, "offset": offset})
        resultats = r.json().get("results", [])
        for rec in resultats:
            if str(rec.get(ADAPTER.STATUT) or "") in ADAPTER.STATUTS_ANNULES:
                continue
            description = " ".join(filter(None, [rec.get(ADAPTER.DESCRIPTION),
                                                 rec.get(ADAPTER.DESCRIPTION_LONGUE),
                                                 " ".join(rec.get(ADAPTER.MOTS_CLES) or [])
                                                 if isinstance(rec.get(ADAPTER.MOTS_CLES), list)
                                                 else rec.get(ADAPTER.MOTS_CLES)]))
            for h_debut, h_fin in _horaires(rec):
                if not borne_min <= h_debut.astimezone(TZ) <= borne_max:
                    continue
                candidats.append(Candidat(Event(
                    titre=rec.get(ADAPTER.TITRE) or "",
                    debut=h_debut, fin=h_fin,
                    lieu=rec.get(ADAPTER.LIEU) or rec.get(ADAPTER.COMMUNE) or "",
                    adresse=rec.get(ADAPTER.ADRESSE),
                    prix=rec.get(ADAPTER.CONDITIONS),
                    url=rec.get(ADAPTER.URL_EVENEMENT),
                    source=NOM,
                ), description))
        offset += ADAPTER.PAGE
        if len(resultats) < ADAPTER.PAGE:
            return candidats
