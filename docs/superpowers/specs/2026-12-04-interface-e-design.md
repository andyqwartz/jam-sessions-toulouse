# Interface E « La semaine en un coup d'œil » : design

Date : 4 décembre 2026. Remplace l'interface de l'étape 4 (jugée « trop fade » par Andy).

## Intention

Ouvrir le site le soir, dans la rue, et voir tout de suite **quels soirs il se passe quelque chose** et **ce qui se joue ce soir**. L'identité passe au violet, avec du caractère, mais sans couleurs qui détonnent.

## Buts / non-buts / anti-buts

- Buts : bande de jours en tête, soirée du jour en grand, suite en liste courte, version ordinateur soignée, icône note sur portée violet clair.
- On garde tout l'existant : filtres par style, « Confirmées seulement », « S'abonner au calendrier » (webcal), liste des lieux, pied avec dernière mise à jour, PWA hors ligne, mode clair/sombre automatique.
- Non-buts : rien ne change côté collecte Python ni dans `events.json`.
- Anti-buts : une palette bariolée ; un écran vide sans piste quand il n'y a rien ce soir ; un contraste sous AA.

## Approches envisagées

Neuf pistes montrées en maquettes (A néon de club, B affiche, C ticket, D partition, E semaine, F fanzine, G enseignes néon, H un soir par écran, I tableau des départs). **Andy a choisi E**, en demandant peu de couleurs vives, une vraie version ordinateur et le maintien des filtres. Maquette validée : `.superpowers/brainstorm/9491-1796397192/content/e-desktop-mobile-v3.html`.

## Décisions d'Andy

- Direction E.
- Icône : note sur portée, violet clair.
- Couleurs retenues : violet partout, styles en petits points doux.
- Garder filtres et recherche.

## Mes choix (à corriger si besoin)

- **Palette** : bandeau violet nuit `#2A1656` (sombre `#0E0A1C`), accent lilas `#C8B4FF`, fond `#F7F4FD` / `#16112A`. Styles en teintes désaturées, utilisées uniquement pour des points de 6 à 8 px et la puce active. Tous les textes vérifiés AA par script.
- **Icône** : tuile lilas `#C8B4FF`, portée et note `#2A1656`, identique en clair et en sombre. On régénère les PNG 32/180/192/512 et la maskable. `theme-color` = couleur du bandeau.
- **Bande de jours** : elle couvre les 60 jours.
  - Sur téléphone, 7 jours visibles, on fait glisser.
  - Sur ordinateur, 14 jours visibles, avec des flèches.
  - Chaque jour porte jusqu'à 3 points ; un jour sans jam est atténué.
  - Le jour choisi par défaut est aujourd'hui.
  - S'il n'y a rien ce soir : « Pas de jam ce soir », avec un bouton vers la prochaine date.
- **Recherche (nouvelle)** :
  - Elle porte sur le titre, le lieu et le style, sans tenir compte des accents ni des majuscules.
  - Sur téléphone, elle s'ouvre derrière une loupe ; sur ordinateur, le champ est dans le bandeau.
  - Elle s'applique, comme les filtres, aux points de la bande et aux listes.
  - Les filtres sont mémorisés, la recherche non.
- **Jour choisi** : chaque soirée est une grande carte avec l'heure en grand, le titre, le lieu et l'adresse, et le style. Elle propose les liens « Ouvrir dans les plans » et « Voir la source », et la mention « horaire à confirmer » si besoin.
- **« Ensuite »** : les 10 prochaines soirées après le jour choisi, puis un bouton « Voir plus ». Toucher une ligne sélectionne son jour.
- **Ordinateur (≥ 900 px)** :
  - Colonne principale : le jour choisi, puis « Ensuite ».
  - Colonne droite : les lieux. Cliquer un lieu sélectionne sa prochaine date.
  - Le panneau de détail séparé disparaît : le détail est dans la grande carte.
- Le point qui pulsait à côté de « Ce soir » est supprimé.
- Le cache du service worker passe à `jams-v2`.
- **Accessibilité** :
  - Les jours sont des boutons `aria-pressed`, annoncés par exemple « vendredi 4 décembre, 1 jam ».
  - Zones tactiles d'au moins 44 px.
  - Mouvement réduit respecté.

## Laissé au constructeur

Espacements fins, transitions de sélection, ordre des points quand un jour a plus de 3 jams.

## Vérification

Mêmes contrôles que la section 8.8 : captures 375 px et 1440 px en clair et en sombre, installabilité (aucune erreur), pas d'erreur console, contrastes AA par script.
