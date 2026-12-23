# CLAUDE.md

Bonimenteur (bonimenteur.fr) : jeu de bluff asynchrone. Le joueur démasque les
faux des autres (une vraie réponse contre un faux) et fabrique les siens pour
les duper. Quatrième jeu de la famille Discoverium, Vocabulium, Snouff.

État : prototype en une page (`prototype/index.html`), écrit pour la base des
artifacts claude.ai (`window.claude`). Sur Railway, `app/main.py` (FastAPI,
SQLite) sert la page et `prototype/serveur.js` lui fournit la même interface,
branchée sur l'API. Sur claude.ai, `serveur.js` ne fait rien.

## Carte

| Fichier | Contenu |
|---|---|
| `app/pseudos.py` | Filtre des pseudos, copie exacte de Vocabulium (`tests/test_copies.py`) : ne pas l'éditer ici. Appliqué aussi aux textes des faux. |
| `app/main.py` | Serveur : page, API (`/api/moi`, `/api/etat` (avec les classements de la semaine, experts `_experts` et faussaires `_piegeurs`, et la jauge des joueurs, `_communaute`), `/api/pieges`, `/api/donne` (duel distribué, ordre gardé dans `donnes` ; la question distribuée et pas jouée revient d'abord, `_donne_ouverte`), `/api/choix` (jugé ici), `/api/contestations`, `/api/signalements`, `/api/pseudo`, `/api/actes` (gestes du faussaire sur son étal, `_situation`, `_places`), `/api/defis` (défi par lien ; `/api/etat?defi=CODE` ne renvoie que ce défi), `/api/sauvegarde` et `/reprendre` (lien de reprise de la partie), `/api/evenement` (clics du lien Ko-fi « Soutenir le créateur » du bilan, table `evenements`, sans identifiant)), SQLite. Identité par cookie HttpOnly posé par le serveur, renouvelé à chaque visite ; l'API ne montre que l'identifiant public (`_public`, HMAC de la clé `sel` du volume) ; auteur d'un faux, gain d'un duel, prix et solde décidés ici. |
| `app/sauvegarde.py` | Copies datées de la base sur le volume (5), au démarrage puis chaque nuit ; `/admin/…` (jeton `ADMIN_JETON`) pour les rapatrier (`tools/rapatrier.py`) ou en renvoyer une ; restauration par `RESTAURER` (`docs/sauvegarde.md`). Aucun service extérieur. |
| `prototype/serveur.js` | Interface `window.claude` (collection, doc, user) branchée sur l'API, relue toutes les 20 s et après chaque écriture ; passe à la page les compteurs par faux du serveur (`window.__statsServeur`). |
| `prototype/index.html` | Le jeu : accueil (canevas des trois autres jeux, les deux podiums de la semaine côte à côte, experts et faussaires, trois places chacun, `majAccueil`, `PODIUM`), classements complets en deux onglets (`ecranClassement`), duels sur le plateau (`afficherDuel`, `carteJeu`, `questionClaire`, installation animée une fois, `cartonInstalle` ; question tirée par `choisir`, faux par `opposer` : ceux des joueurs d'abord, `PART_JOUEURS`), « Mes faux » (écran `atelier` dans le code : Vitrine, places en petites cartes ; De côté, questions gardées `deCote`, `COTE_MAX` ; Réserve, faux rangés ; ranger, remettre, retoucher, baron, supprimer `confirmerSuppression`, score de chaque faux, `acte`), création à la volée au verdict (`boutonsCreer`), bourse (solde touchable, `bourse`, fiche des gains et dépenses `ficheBourse`), mise du duel en trois paliers, jetons posés sur la réponse, réglette `reglette`, `pointer`, `MISES` ; « Mettre en avant » (`baron` dans le code) ; tout bouton d'achat hors de portée est grisé, `.bouton:disabled`), arbitre, bilan (« À demain ! », `aDemain`). Réglages en tête du script (`TOTAL`, `PRIX_PIEGE`, `COTE_MAX`, `ECUS_DEPART`, `PVQN_VUS`, `CONTEST_MIN`, `MISES`, `ETAL`, `ETAL_MAX`, `prixPlace`, `PRIX_RETOUCHE`, `PRIX_REMISE`, `PRIX_BARON`, `BARON_DUELS`, `BARONS_MAX`, `FAMILLES` et leurs seuils). |
| `prototype/proches/` | Données de l'arbitre du sens, générées par `tools/proches.py` : `index.json` (mots vides) et 32 paquets `p<k>.json`, chargés par la page à la demande (`listeProches`). Ne pas éditer. |
| `prototype/communes.txt` | Communes de France (geo.api.gouv.fr, 34 969). |
| `prototype/photos/` | Images des questions photo (Wikimedia Commons, crédits dans les questions). |
| `data/questions.json` | Les questions (`docs/questions.md`). Dix-huit thèmes, dont `habitants` (nom des habitants d'une ville), `livre` (titre d'un livre improbable), `invention` (invention brevetée) et `proverbe` (proverbe d'un pays), ajoutés le 23/12/2026, `loi` (loi ou arrêté insolite), `superstition` (croyance d'un pays) et `film` (titre d'un film au Québec), ajoutés le 22/12/2026, `devise` (devise d'une ville, jamais en latin) et `plat` (recette d'un plat ancien), ajoutés le 26/11/2026. |
| `data/faux-de-depart.json` | Trois faux de Mr Halifax (faussaire maison, identifiant `truffe`) par question, impérissables, en complément tant qu'une question a moins de 3 faux de joueurs en vente (`MELANGE`). |
| `tools/lot.py` | Import de questions par lots (`tools/lots/*.json`) : contrôle (commune réelle, faux inexistants, forme, source, longueur de la vraie face aux faux), fusion, `--arbitre` (faux de Mr Halifax trop proches). `docs/questions.md`. |
| `tools/artifact.py` | Construit le dossier de l'artifact claude.ai : page sans `serveur.js`, `donnees.json` (questions et faux de Mr Halifax, lus par la page à la place de la base, `PRET_DONNEES`), paquets de l'arbitre. Photos, icônes et communes publiées à part, quand elles changent. |
| `tools/proches.py` | Calcule `prototype/proches/` depuis les vecteurs de Vocabulium. |
| `tools/icones.py` | Favicon et icônes d'application (sceau de cire et plume dorée), sur fond transparent : `prototype/favicon.svg`, `favicon.ico` (frames BMP dont le masque AND porte la même transparence que l'alpha, sans quoi un carré noir entourait le sceau), `img/`. |
| `tools/economie.py` | Modèle chiffré de la mise à trois paliers et de la vitrine (`docs/economie.md`). |
| `tools/gameplay.py` | Mesures de l'audit de gameplay : indices de forme, activité d'une vitrine, thèmes épuisés (`docs/audit-gameplay.md`). |
| `tools/categories.py` | Relève dans le Wiktionnaire la catégorie grammaticale des définitions (`categorie`), à relire. |
| `docs/` | `artefacts.md` (thèmes de questions et leur présentation sur les cartes : à lire avant d'en ajouter un), `audit.md` (audit du 23/11/2026, points ouverts), `audit-gameplay.md` (audit du 22/12/2026, propositions), `sauvegarde.md` (copies, rapatriement, restauration), `conception.md` (règles, économie, chemin), `economie.md` (mise et vitrine), `questions.md` (charte, familles), `arbitre.md`, `direction-artistique.md`. |

## Commandes

```
pip install -r requirements-dev.txt
python -m pytest -q                                    # 38 tests, ~7 s
uvicorn app.main:app --reload                          # http://127.0.0.1:8000
VOCABULIUM_DIR=../Vocabulium python tools/proches.py   # après un ajout de question
```

CI : `.github/workflows/tests.yml` lance `pytest -q` sur chaque PR.

## Variables d'environnement

`BONIMENTEUR_DATA_DIR` (base SQLite ; à défaut le volume Railway,
`RAILWAY_VOLUME_MOUNT_PATH`, puis `var/` en local). `ADMIN_JETON` (adresses `/admin/…` des
sauvegardes) ; `RESTAURER=<nom>` (restauration au démarrage). `docs/sauvegarde.md`.

## Invariants

- La vraie réponse ne se distingue jamais d'un faux par la page : région et
  registre dans la question, jamais dans la réponse. Le faux s'affiche tel que
  le faussaire l'a écrit (`formater` ne retire que les espaces en trop) ; les
  vraies sont écrites dans leur forme d'affichage (`docs/questions.md`).
- Le poseur voit la vraie réponse ; l'arbitre refuse un faux trop proche, sans
  dire en quoi. Une question tentée ne lui est plus posée.
- Un faux par joueur et par question ; une question où le joueur a un faux ne
  lui est pas posée.
- Sur le site, le serveur distribue et juge le duel (`/api/donne`, `/api/choix` avec `k` et `mise`) ;
  la page ne reçoit ni la vraie ni le texte des faux d'autrui d'une question non jouée
  (`_questions_vues_par`, `_faux_vus_par`). Sur l'artifact claude.ai, sans serveur, la page
  juge encore elle-même (`docs/audit.md`, « Le duel côté serveur »).
- Vitrine (`docs/economie.md`) : un faux neuf ou une remise en vente exigent une place libre ;
  le serveur refuse sinon (423), comme un quatrième baron. Actes en ajout seul.
- Mise (`MISES`) : gain, perte et part du faussaire décidés par le serveur ; une mise dont
  le joueur ne pourrait pas payer la perte est refusée (402).
- On ne contrefait que les pièces authentifiées (lot où le joueur a trouvé la vraie), à la volée
  (dernier duel joué) ou depuis une question mise de côté ; le serveur refuse les autres (403).
- Supprimer un faux est définitif (acte `suppression`) : hors vente, plus distribué.
- Le cookie d'un joueur est sa clé : jamais renvoyé par l'API, sauf à lui par `/api/sauvegarde`.
  Tout identifiant de joueur qui sort du serveur passe par `_public`.
- Serveur : tout accès à SQLite sous `_verrou` ; limites de débit par IP (`X-Real-IP` de Railway,
  jamais `X-Forwarded-For`) (`LIMITES`) ; classements en cache 30 s (`CLASSEMENT_S`) ; contestation seulement d'un faux eu en duel ; pseudos uniques,
  « Mr Halifax » et « Truffe » réservés.
- Toute nouvelle question suit la charte (`docs/questions.md`), dont les règles 7 (amusante à
  contrefaire, la réponse a un ton à imiter) et 8 (la question se comprend seule, 125 signes au
  plus).

## Vocabulaire

- **Thème** de question (définition, métier, photo…) : champ `type`, `famille` dans le code.
- **Vraie** et **faux** dans les textes du jeu : ni dame, ni valet, ni carton, ni donne (décision
  de l'auteur, 10/12/2026). Le plateau de carton n'est qu'une image (`docs/direction-artistique.md`).
- **Baron** dans le code et l'API ; « Mettre en avant » dans le jeu.
- Les types d'artefacts (`OUVRAGES`) sont retirés depuis le 09/12/2026 : tous les thèmes se jouent
  sur les mêmes cartes (`docs/artefacts.md`).

## Interface

- Explicatif par l'image, pas par le texte : pastilles et icônes plutôt que
  des phrases d'explication.
- Aucun emoji, ni dans la page ni dans le texte partagé (décision de l'auteur,
  11/12/2026, comme dans les trois autres jeux : `CLAUDE.md` de Discoverium,
  « Interface : aucun emoji »). Icônes dessinées (`IC`), pastilles, couleurs ;
  signes à une couleur permis (✓, ✗, ★, ×). La série du partage s'écrit en
  ✓ et ✗, plus en carrés vert et rouge.
- Plateau de carton (`docs/direction-artistique.md`) : réponses sur fond blanc, coche et croix
  au verdict, jetons posés sur la réponse, signature du faux (et sa part s'il a dupé) au verdict.
- Contraste et lisibilité (demande de l'auteur, 10/12/2026) : texte à 4,5:1 au moins sur son fond
  réel (kraft compris), 3:1 pour un contour ou une icône utile (WCAG AA). Pas de texte à lire au
  feutre à même le kraft : sur une étiquette ou une carte papier. Un bouton clair posé sur du papier
  a un bord. Un élément hors de portée garde son texte lisible (pas d'opacité sur le texte). Une
  action a un nom court (« Éditer »), pas une icône seule. Mesurer avant/après
  (`docs/direction-artistique.md`, « Contrastes »).
- Mise en page et règles d'animation communes aux trois autres jeux
  (`CLAUDE.md` de Discoverium : « Animations », « Mise en page mobile :
  vérifier le pire cas »). Mesurer à 390 × 664, 375 × 553, 360 × 640.

## Conventions

- Tout en français : code, commentaires, docs, messages de commit.
- Un chiffre de réglage cite sa mesure et le doc qui la détaille.
- Docs sobres : phrases courtes, chiffres sourcés, pas de récapitulatif.
- Travailler dans une PR ; en ouvrir une nouvelle si la précédente est mergée.
