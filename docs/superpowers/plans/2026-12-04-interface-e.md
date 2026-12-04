# Interface E — plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** remplacer l'interface de `site/` par la direction E (bande de jours, soirée du jour en grand, « Ensuite », lieux), en violet sobre, avec recherche, et la nouvelle icône note sur portée violet clair.

**Architecture:** site statique sans build. La logique pure (normalisation, filtres, jours, points) vit dans `site/logique.mjs`, testée par `node --test`. `site/app.js` devient un module ES qui importe `logique.mjs` et ne fait que le DOM. Le CSS est réécrit autour de variables. Les icônes sont régénérées par `outils/generer_icones.sh`.

**Tech Stack:** HTML, CSS, JS modules natifs, Node 22 (`node --test`) pour les tests JS, Python 3.12 pour le contrôle des contrastes, `rsvg-convert`.

**Spec:** `docs/superpowers/specs/2026-12-04-interface-e-design.md`. Maquette de référence : `.superpowers/brainstorm/9491-1796397192/content/e-desktop-mobile-v3.html`.

## Global Constraints

- Tous les textes visibles sont en français. Les dates et les heures sont en Europe/Paris, via `Intl` avec `timeZone: "Europe/Paris"`.
- Palette en clair :
  - bandeau `#2A1656` ;
  - accent `#C8B4FF` ;
  - fond `#F7F4FD`.
- Palette en sombre :
  - bandeau `#0E0A1C` ;
  - fond `#16112A`.
- Les couleurs de style ne servent qu'aux points de 6 à 8 px et à la puce active.
- Tout texte respecte le contraste WCAG AA : 4,5:1, ou 3:1 au-delà de 24 px (ou 19 px en gras).
- Zones tactiles d'au moins 44 px. `prefers-reduced-motion` est respecté. Le point qui pulsait est supprimé.
- Le reste ne bouge pas :
  - PWA : manifest, service worker, `viewport-fit=cover`, safe areas, métas iOS ;
  - abonnement `webcal://` ;
  - pied de page lu dans `status.json` ;
  - filtres mémorisés dans `localStorage` (la recherche non).
- Le service worker passe en `VERSION = "jams-v2"` et précharge `logique.mjs`.
- Rien ne change dans `scraper/` ni dans `data/`.
- Le projet n'est pas encore un dépôt git (le dépôt naît à l'étape 5), donc pas de commit dans ce plan.

## Review Focus

- **Rien ce soir.** Aujourd'hui est sélectionné et vide : on affiche « Pas de jam ce soir » et un bouton « Prochaine jam : <jour> ». Test : `prochainJourAvec`.
- **Aucun résultat avec les filtres ou la recherche.** On affiche « Aucune jam ne correspond » et un bouton « Effacer les filtres ». Test : `filtrer` renvoie `[]`.
- **Recherche avec accents ou majuscules.** « ô bohem » et « O BOHEM » trouvent « Ô Bohem » ; « scene » trouve « Scène ouverte ». Test dans `normaliser` et `filtrer`.
- **Soirée passée de plus de 3 h, ou après minuit.** Elle reste masquée. Une jam à 23 h compte pour le jour où elle commence. Test : `cleJour` à 23 h 30 en heure d'hiver.
- **Jour avec plus de 3 jams.** On affiche au plus 3 points, plus un signe « + ». Test : `points`.

---

### Task 1 : icône violet clair

**Files:**
- Modify: `site/icons/favicon.svg`, `outils/maskable.svg`, `outils/apple.svg` (tuile `#C8B4FF`, portée et note `#2A1656`, sans media query sombre)
- Run: `outils/generer_icones.sh`
- Modify: `site/manifest.webmanifest` (`theme_color` `#2A1656`, `background_color` `#2A1656`)

- [ ] **Step 1 :** reprendre le dessin de l'icône choisie dans la maquette : tuile arrondie `rx=22`, 5 lignes, note en ellipse inclinée et hampe. Garder les échelles existantes : maskable 0,74, apple 0,86.
- [ ] **Step 2 :** lancer `bash outils/generer_icones.sh`. Résultat attendu : icon-32, icon-180, icon-192, icon-512 et icon-512-maskable régénérés. Vérifier visuellement avec `magick montage`.

### Task 2 : logique pure testée

**Files:**
- Create: `site/logique.mjs`
- Test: `tests/js/logique.test.mjs`

**Interfaces (Produces) :**
- `FAMILLES` : objet `famille → [styles]`, repris tel quel de l'actuel `app.js`.
- `famille(style: string) -> string`
- `normaliser(s: string) -> string` : minuscules, sans accents, œ→oe, æ→ae.
- `cleJour(iso: string|Date) -> "AAAA-MM-JJ"`, en heure de Paris.
- `filtrer(evs, {styles: Set<string>, confirmees: bool, recherche: string}, maintenant: Date) -> evs`
  - `styles` contient des familles ; un ensemble vide veut dire tout.
  - La recherche porte sur le titre, le lieu et les styles, après normalisation, avec tous les mots requis.
  - Les soirées commencées depuis plus de 3 h sont exclues.
- `parJour(evs) -> Map<cle, evs[]>`, triée par heure.
- `jours(debut: Date, n: number) -> [{cle, date}]`
- `points(evsDuJour) -> {familles: string[≤3], plus: bool}`
- `prochainJourAvec(cle, parJourMap) -> cle|null` : premier jour strictement après `cle` qui a des soirées.
- `ensuite(evs, cle, n=10) -> evs` : les soirées des jours strictement après `cle`.

- [ ] **Step 1 :** écrire `tests/js/logique.test.mjs` (`node:test`, `node:assert/strict`) avec les cas suivants :
  - `normaliser("Ô Bohem Scène") === "o bohem scene"`
  - `cleJour("2026-12-04T23:30:00+01:00") === "2026-12-04"` et `cleJour("2026-12-05T00:30:00+01:00") === "2026-12-05"`
  - `filtrer` :
    - recherche `"o bohem"` : garde l'événement au lieu « Ô Bohem » ;
    - `confirmees: true` : retire les `confirme:false` ;
    - `styles: new Set(["jazz"])` : garde `styles:["manouche"]` ;
    - masque une soirée qui a commencé 4 h avant `maintenant` ;
    - filtres impossibles : `[]`.
  - `points` sur 5 événements de familles différentes : 3 familles et `plus === true`.
  - `prochainJourAvec("2026-12-05", m)` vaut `"2026-12-06"` quand le 5 est vide ; `null` en fin de liste.
  - `ensuite(evs, "2026-12-04", 2)` : deux soirées, toutes après le 4.
- [ ] **Step 2 :** lancer `node --test tests/js/`. Résultat attendu : FAIL (le module est introuvable).
- [ ] **Step 3 :** implémenter `site/logique.mjs` avec les signatures ci-dessus.
- [ ] **Step 4 :** lancer `node --test tests/js/`. Résultat attendu : tout PASS.

### Task 3 : structure HTML et styles

**Files:**
- Modify: `site/index.html`
- Rewrite: `site/style.css`
- Create: `outils/contrastes.py`

**Interfaces (Produces), identifiants utilisés par la tâche 4 :**
- `#recherche` (input search, `aria-label` « Chercher un lieu, un style, une soirée ») et `#ouvrir-recherche` (loupe, téléphone).
- `#abonner`, avec deux exemplaires : `.abonner--bandeau` sur ordinateur, `.abonner--bas` sur téléphone.
- `#semaine` (liste de boutons `.jour[aria-pressed]`), `#prec` et `#suiv` (flèches, ordinateur).
- `#filtres-styles`, `#confirmees`.
- `#jour-titre`, `#jour-soirees`, `#ensuite`, `#voir-plus`.
- `#lieux` dans `aside.lieux`.
- `#maj`.
- Templates :
  - `#tpl-carte` (`.carte__heure`, `.carte__titre`, `.carte__lieu a`, `.carte__adresse`, `.carte__styles`, `.carte__prix`, `.carte__aconfirmer`, `.carte__plans`, `.carte__source`) ;
  - `#tpl-rang` (`button.rang` contenant `.rang__date`, `.rang__heure`, `.rang__titre`, `.rang__lieu`, `.rang__style`, `.rang__aconfirmer`).
- `<script type="module" src="app.js">`.

- [ ] **Step 1 :** réécrire `index.html` selon la maquette. On garde toutes les métas actuelles, et `theme-color` passe à `#2A1656` en clair et `#0E0A1C` en sombre.
- [ ] **Step 2 :** réécrire `style.css` d'après la maquette v3.
  - Variables : `--nuit`, `--lilas`, `--fond`, `--surf`, `--encre`, `--gris`, `--trait`, `--accent-texte`, et `--jazz` … `--tous`, toutes redéfinies sous `prefers-color-scheme: dark`.
  - Mise en page :
    - en dessous de 900 px : une colonne, 7 jours visibles avec défilement horizontal (`scroll-snap`), et la recherche repliée derrière la loupe ;
    - à partir de 900 px : bandeau avec le champ de recherche, 14 jours et les flèches ; corps en grille `1fr 22rem`.
  - Police : Atkinson Hyperlegible Next, déjà auto-hébergée.
- [ ] **Step 3 :** écrire `outils/contrastes.py`. Il lit les variables des deux blocs de `style.css` et vérifie les paires texte/fond suivantes :
  - `encre/fond` ;
  - `encre/surf` ;
  - `gris/fond` ;
  - `gris/surf` ;
  - `accent-texte/surf` ;
  - blanc et `#CFC3F5` sur `nuit` ;
  - `nuit` sur `lilas`.
  
  Il quitte avec le code 1 si une paire est sous 4,5:1.
- [ ] **Step 4 :** lancer `.venv/bin/python outils/contrastes.py`. Résultat attendu : toutes les paires OK, code de sortie 0.

### Task 4 : comportement (app.js)

**Files:**
- Rewrite: `site/app.js` (module ES)
- Modify: `site/sw.js` (`VERSION = "jams-v2"`, ajout de `logique.mjs` à la liste préchargée)

**Interfaces (Consumes) :** toutes celles de la tâche 2, et les identifiants de la tâche 3.

- [ ] **Step 1 :** reprendre de l'`app.js` actuel, sans les réécrire :
  - le chargement de `events.json` et `status.json` ;
  - le lien vers les Plans d'Apple ou vers Google Maps ;
  - le lien `webcal://` ;
  - le pied de page avec la mise à jour et le mode hors ligne ;
  - l'enregistrement du service worker ;
  - la persistance des filtres.
- [ ] **Step 2 :** construire l'état `{selection: cle, decalage: 0, ensuiteN: 10}` et une fonction `rendre()` qui :
  - redessine la bande sur les 60 jours ;
  - redessine la carte du jour, ou l'état vide (« Pas de jam ce soir » pour aujourd'hui, « Pas de jam ce jour-là » sinon), avec le bouton vers `prochainJourAvec` ;
  - redessine « Ensuite » et les lieux.
- [ ] **Step 3 :** brancher les interactions :
  - toucher un jour le sélectionne ;
  - toucher un `.rang` sélectionne son jour et fait défiler jusqu'à la carte ;
  - toucher un lieu sélectionne la prochaine date de ce lieu ;
  - la loupe déplie la recherche et lui donne le focus ;
  - `input` sur la recherche relance `rendre()` ;
  - les flèches font glisser la bande de 7 jours ;
  - « Effacer les filtres » remet tout à zéro.
- [ ] **Step 4 :** annonces d'accessibilité.
  - Libellé de chaque jour : « vendredi 4 décembre, 1 jam », ou « aucune jam ».
  - `aria-live="polite"` sur `#jour-soirees`.
- [ ] **Step 5 :** relancer `node --test tests/js/` et `.venv/bin/pytest -q`. Résultat attendu : tout PASS.

### Task 5 : vérification 8.8

- [ ] **Step 1 :** désenregistrer le service worker, vider les caches, puis ouvrir `http://localhost:8765/`. Résultat attendu : aucune erreur console.
- [ ] **Step 2 :** captures :
  - 375×812 en clair et en sombre, dans le panneau navigateur ;
  - 1440×900 en clair et en sombre, avec Chrome headless.
  
  Les ranger dans `research/captures/` sous le nom `e-<largeur>-<mode>.png`.
- [ ] **Step 3 :** lancer le script CDP d'installabilité. Résultat attendu : `[]` erreurs, manifeste sans erreur, service worker `activated`.
- [ ] **Step 4 :** vérifier les cas de la Review Focus à la main dans le navigateur :
  - recherche « o bohem » ;
  - filtres impossibles ;
  - jour vide.
