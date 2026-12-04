"""Collecte quotidienne (spec, section 7).

Exécute les sources, filtre, ajoute les récurrences, dédoublonne, trie, puis écrit
data/events.json, data/status.json et site/jam-sessions.ics (et copie les JSON dans site/).
Une source qui échoue n'arrête jamais le build : ses événements de la veille sont conservés.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import traceback
from datetime import datetime, timedelta
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from icalendar import Calendar, Event as VEvent  # noqa: E402

from scraper import recurring  # noqa: E402
from scraper.filters import (dans_la_metropole, dedoublonner, detecter_styles, detecter_type,  # noqa: E402
                             garder, nettoyer_lieu)
from scraper.model import TZ, Event  # noqa: E402
from scraper.sources import comdt, metropole, ods_haute_garonne, openagenda, taquin  # noqa: E402

SOURCES = [ods_haute_garonne, openagenda, taquin, metropole, comdt]
JOURS = 60
DATA = RACINE / "data"
SITE = RACINE / "site"
DUREE_PAR_DEFAUT = timedelta(hours=3)


def charger_env() -> None:
    """En local seulement : lit .env (ignoré par git) sans écraser l'environnement."""
    env = RACINE / ".env"
    if env.exists():
        for ligne in env.read_text().splitlines():
            if "=" in ligne and not ligne.lstrip().startswith("#"):
                k, v = ligne.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def precedents() -> list[Event]:
    try:
        return [Event.from_dict(d) for d in json.loads((DATA / "events.json").read_text())]
    except (FileNotFoundError, json.JSONDecodeError, KeyError):
        return []


def ecrire_ics(evenements: list[Event], chemin: Path) -> None:
    cal = Calendar()
    cal.add("prodid", "-//jam-sessions-toulouse//FR")
    cal.add("version", "2.0")
    cal.add("calscale", "GREGORIAN")
    cal.add("x-wr-calname", "Jam Sessions Toulouse")
    cal.add("x-wr-timezone", "Europe/Paris")
    maintenant = datetime.now(TZ)
    for e in evenements:
        v = VEvent()
        v.add("uid", e.id)
        v.add("dtstamp", maintenant)
        v.add("dtstart", e.debut)
        v.add("dtend", e.fin if e.fin and e.fin > e.debut else e.debut + DUREE_PAR_DEFAUT)
        v.add("summary", e.titre if e.confirme else f"{e.titre} (horaire à confirmer)")
        v.add("location", ", ".join(filter(None, [e.lieu, e.adresse])))
        details = [f"Styles : {', '.join(e.styles)}"]
        if e.prix:
            details.append(f"Prix : {e.prix}")
        if not e.confirme:
            details.append("Horaire à confirmer auprès du lieu.")
        v.add("description", "\n".join(details))
        if e.url:
            v.add("url", e.url)
        cal.add_component(v)
    cal.add_missing_timezones()
    chemin.write_bytes(cal.to_ical())


def main() -> int:
    charger_env()
    maintenant = datetime.now(TZ)
    debut, fin = maintenant.date(), maintenant.date() + timedelta(days=JOURS)
    anciens = precedents()
    reels: list[Event] = []
    statut: dict = {"mis_a_jour": maintenant.isoformat(timespec="seconds"), "sources": {}}

    for src in SOURCES:
        passage = datetime.now(TZ).isoformat(timespec="seconds")
        try:
            gardes = []
            for c in src.collecter(debut, fin):
                ev = c.event
                if not garder(ev.titre, c.description) or not dans_la_metropole(ev.adresse):
                    continue
                ev.lieu = nettoyer_lieu(ev.lieu, ev.adresse)
                ev.styles = detecter_styles(ev.titre, c.description)
                ev.type = detecter_type(ev.titre, c.description)
                gardes.append(ev)
            reels += gardes
            statut["sources"][src.NOM] = {"passage": passage, "nb": len(gardes), "erreur": None}
        except Exception as exc:  # une source en panne n'arrête pas le build
            conserves = [e for e in anciens if e.source == src.NOM and e.debut.date() >= debut
                         and dans_la_metropole(e.adresse)]
            reels += conserves
            statut["sources"][src.NOM] = {"passage": passage, "nb": len(conserves),
                                          "erreur": f"{type(exc).__name__}: {exc}"}
            traceback.print_exc()

    recurring.canoniser_lieux(reels)
    reels = dedoublonner(reels)
    ok = {nom for nom, st in statut["sources"].items() if not st["erreur"]}
    recurrents = recurring.generer(debut, JOURS, sources_ok=ok)
    tous = recurring.fusionner(reels, recurrents)
    tous = sorted(dedoublonner(tous), key=lambda e: (e.debut, e.lieu))
    statut["sources"][recurring.SOURCE] = {
        "passage": datetime.now(TZ).isoformat(timespec="seconds"),
        "nb": sum(1 for e in tous if e.source == recurring.SOURCE), "erreur": None}

    DATA.mkdir(exist_ok=True)
    SITE.mkdir(exist_ok=True)
    (DATA / "events.json").write_text(json.dumps([e.to_dict() for e in tous], ensure_ascii=False, indent=1))
    (DATA / "status.json").write_text(json.dumps(statut, ensure_ascii=False, indent=1))
    ecrire_ics(tous, SITE / "jam-sessions.ics")
    for nom in ("events.json", "status.json"):
        shutil.copy(DATA / nom, SITE / nom)

    for nom, s in statut["sources"].items():
        print(f"{nom:20} {s['nb']:4}  {'ERREUR ' + s['erreur'] if s['erreur'] else 'ok'}")
    print(f"{'total':20} {len(tous):4}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
