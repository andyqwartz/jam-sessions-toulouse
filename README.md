# Jam Sessions Toulouse

Toutes les jam sessions et scènes ouvertes de Toulouse et de la métropole, pour les 60 prochains jours.
Le site est statique (GitHub Pages), installable sur téléphone, et propose un calendrier à importer (`jam-sessions.ics`).

## Comment ça marche

Chaque matin à 4 h 17 (UTC), GitHub Actions lance `scraper/run.py`, qui :

1. interroge quatre sources publiques :
   - le jeu de données agenda de la Haute-Garonne (Opendatasoft) ;
   - OpenAgenda (agendas Toulouse Métropole, Toulouse et Haute-Garonne) ;
   - l'agenda du Taquin ;
   - l'agenda de la Métropole ;
2. garde les jams, bœufs, scènes ouvertes et sessions trad, dans les 37 communes de Toulouse Métropole ;
3. ajoute les rendez-vous réguliers de `data/recurring.yaml`, marqués « horaire à confirmer » ;
4. dédoublonne, puis écrit `data/events.json`, `data/status.json` et `site/jam-sessions.ics`.

Une source en panne n'arrête jamais le build : ses dates de la veille sont conservées et l'erreur apparaît dans `status.json`.
La collecte respecte les `robots.txt`, fait une requête à la fois par site avec une pause, et ne lit que des pages publiques.

## En local

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
echo 'OPENAGENDA_KEY=…' > .env        # clé OpenAgenda, jamais commitée
.venv/bin/python scraper/run.py
python3 -m http.server -d site 8765
```

Tests : `.venv/bin/python -m pytest` (collecte) et `node --test tests/js/*.test.mjs` (interface).
Contrastes : `.venv/bin/python outils/contrastes.py`. Icônes : `sh outils/generer_icones.sh`.

## Ajouter un lieu

Les rendez-vous réguliers sont dans `data/recurring.yaml` (règle `rrule`, heure, lieu, adresse, styles).
Les recherches qui ont conduit aux sources et aux lieux sont dans `research/`.
