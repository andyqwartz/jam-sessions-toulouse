"""Source : flux iCal public du COMDT (Centre occitan des musiques et danses traditionnelles).

Observé le 2026-12-04 : https://www.comdt.org/evenements/?ical=1 liste plusieurs mois d'événements
(Sesilha, Cantada, concerts, stages), avec DTSTART en TZID=Europe/Paris. robots.txt ne l'interdit pas.
Les journées entières (VALUE=DATE) sont des stages : ignorées. Le filtre commun garde ensuite
les Sesilha et Cantada et écarte les concerts.
"""

from __future__ import annotations

from datetime import date, datetime

from icalendar import Calendar

from scraper import reseau
from scraper.model import TZ, Event
from scraper.sources.base import Candidat

NOM = "comdt"


class ADAPTER:
    URL = "https://www.comdt.org/evenements/?ical=1"
    LIEU = "COMDT"
    ADRESSE = "5 rue du Pont de Tounis, 31000 Toulouse"


def _heure(v) -> datetime | None:
    v = v.dt if v is not None else None
    if not isinstance(v, datetime):
        return None                       # journée entière ou absente
    return v.astimezone(TZ) if v.tzinfo else v.replace(tzinfo=TZ)


def analyser(contenu: bytes, debut: date, fin: date) -> list[Candidat]:
    cal = Calendar.from_ical(contenu)
    candidats = []
    for v in cal.walk("VEVENT"):
        h_debut = _heure(v.get("DTSTART"))
        if h_debut is None or not debut <= h_debut.date() <= fin:
            continue
        candidats.append(Candidat(Event(
            titre=str(v.get("SUMMARY", "")).strip(),
            debut=h_debut,
            fin=_heure(v.get("DTEND")),
            lieu=ADAPTER.LIEU,
            adresse=ADAPTER.ADRESSE,
            url=str(v.get("URL")) if v.get("URL") else None,
            source=NOM,
        ), str(v.get("DESCRIPTION", ""))))
    if not cal.walk("VEVENT"):
        raise ValueError("flux iCal du COMDT vide : le format a changé")
    return candidats


def collecter(debut: date, fin: date) -> list[Candidat]:
    return analyser(reseau.get(ADAPTER.URL).content, debut, fin)
