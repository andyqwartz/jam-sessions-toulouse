# Sources de données — Jam Sessions Toulouse

Recherche menée le 4 décembre 2026. Pages publiques uniquement, aucune connexion à un compte. Toutes les URL ont été consultées le 2026-12-04.

Décisions : **intégrée** (dans la v1, section 4 de la spec), **plus tard** (candidate utile, hors périmètre v1), **écartée** (avec raison).

---

## A. Open data et API

### A1. Open data Haute-Garonne — `evenements-publics`
- URL : https://data.haute-garonne.fr/api/explore/v2.1/catalog/datasets/evenements-publics
- Type : API Opendatasoft v2.1 (JSON), reprise de l'agenda OpenAgenda « Cultures en Haute-Garonne ».
- Conditions : Licence Ouverte v2.0 (Etalab), éditeur Conseil départemental de la Haute-Garonne.
- Mise à jour : quotidienne (dernière modification 2026-12-04 08:03 UTC).
- Champs observés : `uid`, `title_fr`, `description_fr`, `longdescription_fr`, `keywords_fr`, `firstdate_begin`, `firstdate_end`, `lastdate_begin`, `lastdate_end`, `timings`, `location_name`, `location_address`, `location_city`, `canonicalurl`… (schéma complet à figer à l'étape 2).
- Constat : 136 événements à venir au total. La recherche plein texte `search("jam")` renvoie 4 résultats, **aucun n'est une jam** (faux positifs de la recherche floue). Le filtre de la section 6 devra s'appliquer localement.
- Décision : **intégrée** (source 4.1). Faible rendement attendu, mais gratuite et sans clé.

### A2. OpenAgenda
- URL : https://api.openagenda.com/v2/agendas
- Type : API REST JSON.
- Conditions : clé de lecture obligatoire (réponse sans clé : `could not find user or agenda matching key`). `robots.txt` d'openagenda.com : tout autorisé.
- Mise à jour : en continu.
- Décision : **intégrée** (source 4.2), **bloquée tant qu'Andy n'a pas créé le compte** et fourni la clé (je ne crée pas de compte à sa place).

### A3. Open data Toulouse Métropole — `agenda-des-manifestations-culturelles-so-toulouse`
- URL : https://data.toulouse-metropole.fr/api/explore/v2.1/catalog/datasets/agenda-des-manifestations-culturelles-so-toulouse
- Type : API Opendatasoft (agenda « So Toulouse » / office de tourisme).
- Conditions : Licence Ouverte v2.0 (Etalab).
- Mise à jour : **dernière modification 2025-12-31**, les dates les plus récentes trouvées datent de début 2026. Jeu de données figé.
- Décision : **écartée**, données périmées. À revérifier dans quelques mois.

### A4. Région Occitanie — `agendas-participatif-des-sorties-en-occitanie`
- URL : https://data.laregion.fr/api/explore/v2.1/catalog/datasets/agendas-participatif-des-sorties-en-occitanie
- Type : API Opendatasoft. Champs : `titre`, `description`, `date_debut`, `date_fin`, `adresse`, `commune`, `url`, `thematique`, `geo_point_2d`.
- Conditions : Licence Ouverte v2.0 (Etalab).
- Mise à jour : quotidienne (2026-12-04 09:46 UTC). 79 événements à Toulouse.
- Décision : **plus tard**. Bonne candidate pour une 5e source, très simple à brancher sur le même code que A1.

### A5. DATAtourisme
- URL : https://www.datatourisme.fr
- Type : flux configurables (JSON-LD, RDF), compte producteur/diffuseur nécessaire.
- Décision : **plus tard**. Demande un compte et un flux à paramétrer, et le contenu toulousain vient surtout de l'office de tourisme, déjà couvert ailleurs.

### A6. data.gouv.fr
- URL : https://www.data.gouv.fr/api/1/datasets/?q=agenda%20toulouse
- Constat : aucun jeu pertinent au-delà des moissonnages Opendatasoft ci-dessus.
- Décision : **écartée**, doublon.

### A7. COMDT — flux iCal (The Events Calendar)
- URL : https://www.comdt.org/evenements/?ical=1
- Type : flux iCalendar, `robots.txt` permissif.
- Constat : contient la **Sesilha du 4 décembre 2026 à 18h30** et celle du **8 janvier 2027** (et non du 1er janvier, férié), plus une **Cantada le 17 décembre 20h30**.
- Décision : **intégrée** le 4 décembre 2026 (`scraper/sources/comdt.py`). Quand elle répond, la récurrence Sesilha de `recurring.yaml` (marquée `remplacee_par: comdt`) n'est plus générée.

---

## B. Sites de lieux et agendas éditoriaux (HTML)

### B1. Le Taquin — page « Concerts à venir »
- URL : https://www.le-taquin.fr/concerts-a-venir/
- Type : HTML (WordPress). `robots.txt` : seul `/site/wp-admin/` interdit.
- Constat : liste d'environ deux semaines, un bloc par date avec titre, heure, lien « + d'infos » (`/programmation/...?wcs_timestamp=...`). Jams actuelles : **Music'Halle x Synchro Jam** (1er jeudi du mois, 21h, entrée libre) et **Collectif FÔM – Jam #4** (mercredi 9 décembre 21h, gratuit). Les « Groove Jam » et « Jam Latina » citées dans la spec n'apparaissent pas dans la programmation actuelle. Le club ferme pendant les vacances de fin d'année.
- Décision : **intégrée** (source 4.3).

### B2. Agenda de Toulouse Métropole
- URL : https://metropole.toulouse.fr/agenda
- Type : HTML (Drupal). `robots.txt` interdit `/search/` et `/recherche?`, mais pas `/agenda?...`. La page `https://metropole.toulouse.fr/agenda?search_api_fulltext=jam` répond 200.
- Décision : **intégrée** (source 4.4), en passant par le filtre de `/agenda` et jamais par `/recherche`.

### B3. Agenda Culturel 31
- URL : https://31.agendaculturel.fr/le-taquin
- Type : HTML, `robots.txt` permissif.
- Constat : agrégateur riche, pages par lieu, liste la jam FÔM. Pas de recherche publique par URL (`/recherche?q=` renvoie 404).
- Décision : **plus tard**.

### B4. Agendjazz
- URL : https://agendjazz.fr/event-venue/music-halle/
- Type : HTML (WordPress + The Events Calendar). `robots.txt` interdit `/wp-json/`, la recherche et `/export-agenda`.
- Constat : agenda jazz toulousain spécialisé, très pertinent (liste la jam Music'Halle).
- Décision : **plus tard**, en HTML uniquement (l'API est interdite par `robots.txt`).

### B5. Toulouse Tourisme
- URL : https://www.toulouse-tourisme.com
- Type : HTML. `robots.txt` : `Crawl-delay: 20`.
- Décision : **plus tard**. Contenu proche de A3 et peu de jams.

### B6. Clutch
- URL : https://www.clutchmag.fr
- Type : HTML. Pas de `robots.txt` valide (le serveur renvoie une page HTML).
- Décision : **plus tard**. Agenda général peu filtrable.

### B7. Unidivers
- URL : https://www.unidivers.fr
- Type : HTML, `robots.txt` permissif. Agenda national, couverture toulousaine faible.
- Décision : **écartée**.

### B8. Jazz sur son 31
- Festival d'octobre, hors de la fenêtre de 60 jours de décembre–janvier.
- Décision : **plus tard**, à réactiver en septembre.

### B9. Toulouse Blues Society
- URL : https://toulousebluessociety.com/
- Type : HTML statique simple.
- Constat : Blues Jam de TBS le 1er jeudi du mois, 20h, au Biergarten de Saint-Orens (3 décembre 2026, 7 janvier 2027).
- Décision : **plus tard** comme source, utilisée dès maintenant pour `recurring.yaml`.

### B10. Cave Poésie, Boudu Pont, Folles Saisons (sites de lieux)
- URL : https://www.cave-poesie.com/nuit-de-la-pleine-lune/, https://www.boudupont.fr/programmation-decembre-2026-toulouse/, https://www.follessaisons.com/
- Décision : **plus tard**. Sources de vérification manuelle pour `recurring.yaml`.

---

## C. Agrégateurs commerciaux et réseaux sociaux

### C1. AllEvents, Oazis, Fever, Happeningnext
- Type : HTML, agrégateurs commerciaux.
- Constat : utiles pour vérifier (la jam du Chorus du 16 décembre est listée sur AllEvents), mais leurs conditions d'utilisation limitent la réutilisation et le contenu est recopié d'ailleurs.
- Décision : **écartée** comme source automatique, gardée pour la vérification manuelle.

### C2. Facebook et Instagram
- Groupes publics repérés : « Jam, open mic et scènes ouvertes de Toulouse (et alentours) », « [Toulouse] Sessions Irlandaises », « JAM SESSION BLUES TBS ». Pages : Deux Ours, Pirouette, Le Chorus, Les ânes volants.
- Décision : **écartée**. La lecture demande souvent une connexion, les conditions interdisent la collecte automatisée, et le scraping n'est pas supporté. Ce sont pourtant les sources les plus à jour : à consulter à la main pour maintenir `recurring.yaml`.

### C3. thesession.org
- Type : HTML, `robots.txt` avec `Crawl-delay: 10` et blocage explicite de nombreux robots d'IA.
- Décision : **écartée** par respect du `robots.txt`.

---

## Points à trancher par Andy

1. **OpenAgenda** : créer le compte et la clé de lecture, puis l'ajouter au secret GitHub `OPENAGENDA_KEY`.
2. **Ô Boudu Pont** : la programmation officielle de décembre 2026 annonce « quiz & dancefloor » le jeudi, sans jazz. Un post public évoque plutôt une session le **mercredi 20h30** (jazz swing et irlandais en alternance). L'entrée est conservée comme demandé, en `a_confirmer`. Faut-il la désactiver ?
3. **Cave Poésie** : la page officielle donne **21h**, pas 20h30. J'ai corrigé l'heure dans `recurring.yaml`.
4. **Sesilha de janvier** : le COMDT l'a placée le 8 janvier 2027. La règle `1FR` générera le 1er janvier. Brancher le flux iCal A7 ou ajouter un mécanisme d'exceptions ?
5. **Région Occitanie (A4)** et **COMDT iCal (A7)** : faut-il les ajouter en v1 ? Chacune représente peu de code.

---

## Annexe — Sondage OpenAgenda (2026-12-04)

339 agendas trouvés par recherche (« Toulouse », « Haute-Garonne », « Toulouse musique », « Toulouse jazz », « Occitanie musique »), dont 134 mentionnant Toulouse, la Haute-Garonne ou l'Occitanie. Chacun a été interrogé sur « jam », « scène ouverte » et « open mic » entre le 2026-12-04 et le 2027-02-02, puis passé au filtre de la section 6.

| uid | Agenda | Jams retenues | Proposition |
|---|---|---|---|
| 50522407 | Toulouse Métropole | 4 | retenir |
| 42448083 | Toulouse (ville) | 4 (mêmes que Métropole) | retenir par sécurité |
| 75198947 | Haute-Garonne | 3 (Castanet-Tolosan) | retenir |
| 2417371 | Centres culturels de Toulouse | 2 (inclus dans Toulouse) | inutile |
| 36779486 | Bibliothèques de Toulouse | 2 (inclus dans Toulouse) | inutile |
| 59738311 | Plan Libre, la gazette | 4, **toutes à Lille** | écarter |

Les 128 autres agendas n'ont rien donné. Conséquence pour le code : garder seulement les lieux de Haute-Garonne (code postal 31…), car un agenda peut contenir des événements d'une autre région.

Nouveau lieu repéré : **Le Grenier / Le Labo (MJC), Castanet-Tolosan** — Jam Jazz (17/12 19h), Jam' Irlande (plusieurs dates jusqu'au 18/12), Scène ouverte jazz (10/12 19h).
