"""Source 4.3 : Le Taquin, page « Concerts à venir ».

Observé le 2026-12-04 : la page n'écrit pas les concerts en HTML, le plugin WCS les embarque
en JSON dans un <script> (`window['wcs_tdata_N'] = [...]`) puis les affiche en JavaScript.
On lit donc ce JSON. Les dates portent « +00:00 » mais sont en réalité à l'heure de Paris
(le concert affiché « 21:00 » a "start": "…T21:00:00+00:00"), d'où le décalage ignoré.
"""

from __future__ import annotations

import html
import json
import re
from datetime import date, datetime

from bs4 import BeautifulSoup

from scraper import reseau
from scraper.model import TZ, Event
from scraper.sources.base import Candidat

NOM = "taquin"


class ADAPTER:
    URL = "https://www.le-taquin.fr/concerts-a-venir/"
    LIEU = "Le Taquin"
    ADRESSE = "23 rue des Amidonniers, 31000 Toulouse"
    # Équivalent des sélecteurs CSS : le bloc de données dans le script
    MOTIF_DONNEES = re.compile(r"window\['wcs_tdata_\d+'\]\s*=\s*(\[.*?\]);", re.S)
    TITRE = "title"
    DESCRIPTION = "excerpt"          # HTML
    DEBUT = "start"                  # heure de Paris malgré le suffixe +00:00
    FIN = "end"
    LIEN = "permalink"
    BOUTONS = "buttons"              # buttons.main.custom_url = billetterie


def _locale(valeur: str) -> datetime:
    return datetime.fromisoformat(valeur).replace(tzinfo=None).replace(tzinfo=TZ)


def analyser(page: str, debut: date, fin: date) -> list[Candidat]:
    candidats = []
    for bloc in ADAPTER.MOTIF_DONNEES.findall(page):
        for c in json.loads(bloc):
            h_debut = _locale(c[ADAPTER.DEBUT])
            if not debut <= h_debut.date() <= fin:
                continue
            titre = html.unescape(c.get(ADAPTER.TITRE) or "").strip()
            texte = BeautifulSoup(c.get(ADAPTER.DESCRIPTION) or "", "html.parser").get_text(" ", strip=True)
            candidats.append(Candidat(Event(
                titre=titre,
                debut=h_debut,
                fin=_locale(c[ADAPTER.FIN]) if c.get(ADAPTER.FIN) else None,
                lieu=ADAPTER.LIEU,
                adresse=ADAPTER.ADRESSE,
                url=c.get(ADAPTER.LIEN),
                source=NOM,
            ), texte))
    if not candidats and "wcs_tdata" not in page:
        raise ValueError("bloc de données WCS introuvable : la page a changé")
    return candidats


def collecter(debut: date, fin: date) -> list[Candidat]:
    return analyser(reseau.get(ADAPTER.URL, html=True).text, debut, fin)
