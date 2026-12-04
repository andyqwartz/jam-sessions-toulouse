"""Découverte des agendas OpenAgenda liés à Toulouse (spec 4.2, à lancer une seule fois).

La clé est lue dans la variable OPENAGENDA_KEY ou dans le fichier .env (ignoré par git).
Écrit research/schemas/agendas_toulouse.json et affiche un résumé.
"""

import json
import os
import sys
import time
from pathlib import Path

import requests

RACINE = Path(__file__).resolve().parent.parent
UA = "jam-sessions-toulouse/1.0 (+https://github.com/andyqwartz/jam-sessions-toulouse)"
RECHERCHES = ["Toulouse", "Haute-Garonne", "Toulouse musique", "Toulouse jazz", "Occitanie musique"]


def cle() -> str:
    if os.environ.get("OPENAGENDA_KEY"):
        return os.environ["OPENAGENDA_KEY"].strip()
    env = RACINE / ".env"
    if env.exists():
        for ligne in env.read_text().splitlines():
            if ligne.startswith("OPENAGENDA_KEY="):
                return ligne.split("=", 1)[1].strip().strip('"')
    sys.exit("Clé introuvable : définir OPENAGENDA_KEY ou l'écrire dans .env")


def main() -> None:
    entetes = {"key": cle(), "User-Agent": UA}
    agendas = {}
    for terme in RECHERCHES:
        r = requests.get("https://api.openagenda.com/v2/agendas",
                         params={"search": terme, "size": 100}, headers=entetes, timeout=30)
        r.raise_for_status()
        for a in r.json().get("agendas", []):
            agendas[a["uid"]] = a
        time.sleep(1)
    sortie = RACINE / "research" / "schemas" / "agendas_toulouse.json"
    sortie.write_text(json.dumps(list(agendas.values()), ensure_ascii=False, indent=2))
    print(f"{len(agendas)} agendas trouvés -> {sortie.relative_to(RACINE)}")
    for a in sorted(agendas.values(), key=lambda a: a.get("title", "")):
        desc = (a.get("description") or "").replace("\n", " ")[:90]
        print(f"{a['uid']:>10}  {a.get('slug', ''):40.40}  {a.get('title', '')[:50]:50}  {desc}")


if __name__ == "__main__":
    main()
