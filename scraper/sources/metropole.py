"""Source 4.4 : agenda de Toulouse Métropole (metropole.toulouse.fr/agenda).

robots.txt (2026-12-04) interdit /recherche? et /search/ mais pas /agenda?key=…,
on passe donc par le filtre « mot-clé » de la page agenda. La recherche est floue
(« jam » renvoie « James Bond »), le filtre de la section 6 fait le tri ensuite.
Chaque fiche contient un bloc JSON-LD schema.org/Event ; ses dates portent « +0000 »
mais sont à l'heure de Paris (fiche affichée « 18h30 » = "startDate": "…T18:30:00+0000").
Pour un événement à plusieurs dates, le JSON-LD ne donne que la première : la liste
complète est dans le calendrier latéral de la fiche (table.calendar-sidebar), lu en priorité.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from scraper import reseau
from scraper.filters import normaliser
from scraper.model import TZ, Event
from scraper.sources.base import Candidat

NOM = "metropole"


class ADAPTER:
    BASE = "https://metropole.toulouse.fr"
    LISTE = "https://metropole.toulouse.fr/agenda"
    MOTS = ["jam", "jam session", "scène ouverte", "open mic", "boeuf"]
    PAR_PAGE = 48
    PAGES_MAX = 3
    # Liste des résultats
    CARTE = "#agenda-list article.list__card"
    CARTE_LIEN = "h3.list__card__title a.list__url"
    CARTE_DEBUT = "time.start"            # attribut datetime
    # Fiche
    JSON_LD = 'script[type="application/ld+json"]'
    CALENDRIER = "div.calendar-sidebar table"
    CAL_MOIS = "td.calendar-sidebar__head .active-date"   # « Décembre 2026 », un par colonne
    CAL_COLONNES = "tr:last-child > td"                   # une cellule par mois, même ordre
    CAL_JOUR = "span.date"                                # « Vendredi 4 »
    CAL_HEURE = "span.time"                               # « 18:30 - 20:00 »


MOIS = {m: i for i, m in enumerate(["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet",
                                    "aout", "septembre", "octobre", "novembre", "decembre"], 1)}


def _locale(valeur: str) -> datetime:
    return datetime.fromisoformat(valeur[:19]).replace(tzinfo=TZ)


def lire_liste(page: str) -> list[tuple[str, str, date | None]]:
    s = BeautifulSoup(page, "html.parser")
    cartes = []
    for carte in s.select(ADAPTER.CARTE):
        lien = carte.select_one(ADAPTER.CARTE_LIEN)
        if not lien:
            continue
        t = carte.select_one(ADAPTER.CARTE_DEBUT)
        jour = datetime.fromisoformat(t["datetime"]).date() if t and t.get("datetime") else None
        cartes.append((urljoin(ADAPTER.BASE, lien["href"]), lien.get_text(" ", strip=True), jour))
    return cartes


def lire_calendrier(s: BeautifulSoup) -> list[tuple[datetime, datetime | None]]:
    table = s.select_one(ADAPTER.CALENDRIER)
    if not table:
        return []
    mois = [m.get_text(" ", strip=True) for m in table.select(ADAPTER.CAL_MOIS)]
    colonnes = table.select(ADAPTER.CAL_COLONNES)
    horaires = []
    for libelle, col in zip(mois, colonnes):
        nom, annee = normaliser(libelle).rsplit(" ", 1)
        for li in col.select("li"):
            jour = int(re.search(r"\d+", li.select_one(ADAPTER.CAL_JOUR).get_text()).group())
            heures = re.findall(r"(\d{1,2})[:h](\d{2})", li.select_one(ADAPTER.CAL_HEURE).get_text()
                                if li.select_one(ADAPTER.CAL_HEURE) else "")
            if not heures:
                continue
            d = datetime(int(annee), MOIS[nom], jour, int(heures[0][0]), int(heures[0][1]), tzinfo=TZ)
            f = (d.replace(hour=int(heures[1][0]), minute=int(heures[1][1]))
                 if len(heures) > 1 else None)
            horaires.append((d, f if f and f > d else None))
    return horaires


def lire_fiche(page: str, url: str) -> list[Candidat]:
    s = BeautifulSoup(page, "html.parser")
    calendrier = lire_calendrier(s)
    candidats = []
    for bloc in s.select(ADAPTER.JSON_LD):
        try:
            donnees = json.loads(bloc.string or "")
        except json.JSONDecodeError:
            continue
        for obj in donnees.get("@graph", [donnees]):
            if obj.get("@type") != "Event" or not obj.get("startDate"):
                continue
            if "Cancelled" in str(obj.get("eventStatus", "")):
                continue
            lieu = obj.get("location") or {}
            adr = lieu.get("address") or {}
            adresse = ", ".join(filter(None, [adr.get("streetAddress"),
                                              " ".join(filter(None, [adr.get("postalCode"),
                                                                     adr.get("addressLocality")]))]))
            horaires = calendrier or [(_locale(obj["startDate"]),
                                       _locale(obj["endDate"]) if obj.get("endDate") else None)]
            for h_debut, h_fin in horaires:
                candidats.append(Candidat(Event(
                    titre=obj.get("name") or "",
                    debut=h_debut,
                    fin=h_fin,
                    lieu=lieu.get("name") or adr.get("addressLocality") or "",
                    adresse=adresse or None,
                    url=url,
                    source=NOM,
                ), obj.get("description") or ""))
    return candidats


def collecter(debut: date, fin: date) -> list[Candidat]:
    fiches: dict[str, str] = {}
    for mot in ADAPTER.MOTS:
        for n in range(ADAPTER.PAGES_MAX):
            r = reseau.get(ADAPTER.LISTE, html=True, params={
                "key": mot, "items_per_page": ADAPTER.PAR_PAGE, "page": n,
                "date_debut": debut.strftime("%d/%m/%Y"), "date_fin": fin.strftime("%d/%m/%Y")})
            cartes = lire_liste(r.text)
            for url, titre, jour in cartes:
                if jour and jour > fin:
                    continue
                fiches.setdefault(url, titre)
            if len(cartes) < ADAPTER.PAR_PAGE:
                break
    candidats = []
    for url in fiches:
        for c in lire_fiche(reseau.get(url, html=True).text, url):
            if debut <= c.event.debut.date() <= fin:
                candidats.append(c)
    return candidats
