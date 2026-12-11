# Audit du 23/11/2026

Relecture du serveur, de la page, des données, des docs et du déploiement.
Corrigé le jour même : marqué « fait ». Le reste attend une décision. Décidé par l'auteur ensuite : la triche par
lecture du réseau est acceptée pour l'instant ; le déploiement attendra.

## Sécurité et triche

| Point | Gravité | État |
|---|---|---|
| La page reçoit les vraies réponses de toutes les questions (`/api/etat`, champ `vraie`) et déclare elle-même si le joueur s'est trompé (`erreur`). Un joueur qui lit le réseau gagne tous ses duels. | haute | fait sur le site (27/11/2026) : voir « Le duel côté serveur » ; reste ouvert sur l'artifact claude.ai, sans serveur |
| Deux cookies suffisaient à retirer n'importe quel faux (2 contestations, sans contrôle). | haute | fait : contestation seulement d'un faux de ce lot, eu en duel, pas le sien |
| Chaque cookie neuf reçoit 20 écus : effacer ses cookies donnait des écus sans limite. | moyenne | fait : 20 identités neuves par heure et par IP (`LIMITES`) |
| Aucune limite de débit sur les écritures. | moyenne | fait : 60 écritures par minute et par IP |
| Pseudo : n'importe qui pouvait signer « Truffe » ou le pseudo d'un autre. | moyenne | fait : « Truffe » et quelques noms réservés, pseudos uniques (aux accents et à la casse près) |
| Pseudos et faux sans filtre de grossièretés. | moyenne | fait : `app/pseudos.py`, copie de Vocabulium (pseudo offensant → « Joueur », faux offensant refusé) |
| Signalements : question et raison non contrôlées. | faible | fait |
| L'arbitre du sens ne tourne que dans la page : un faux identique à l'original passait par l'API. | moyenne | fait pour la copie exacte (aux accents près) ; l'arbitre complet reste dans la page |
| Pas de modération des faux (retrait à la main). | moyenne | ouvert : `/api/moderation` sur le modèle de Snouff |

## Fiabilité

- Connexion SQLite partagée entre les fils sans verrou pour les lectures et
  certaines écritures : fait, tout accès passe par `_verrou`.
- `/api/etat` renvoyait tous les duels de tous les joueurs toutes les 20 s,
  et `_solde` relisait tous les duels perdus. Fait : table `stats` (vu, pris,
  démasqué par faux) tenue à chaque duel, l'état ne contient plus que les
  duels du joueur et ceux où l'un de ses faux a trompé. Reste sur claude.ai :
  la page y lit au plus 1 000 duels (`limit(1000)`).
- Pas de sauvegarde du volume Railway. Ouvert.

## Performance

- `proches.json` (2,7 Mo) et `communes.txt` (0,4 Mo) partaient sans
  compression : fait, `GZipMiddleware` (0,6 Mo et 0,14 Mo).
- Révélation : rastérisation 33 ms par révélation au processeur ralenti ×4,
  autant que sans animation (`docs/direction-artistique.md`).

## Code

- Code mort retiré de la page : `pct`, `prochainGain`, `SERIE_MAX`,
  `minusculeDebut`, `enonce`, `enonceBrut`. Restent volontairement : la lampe
  à ultraviolets (`LAMPE_UV = false`), la ration (`RATION_ACTIVE = false`),
  l'ancien format de choix (QCM) lu par `index()`.
- La page fait 150 ko en un seul fichier (CSS et script inclus). À découper
  le jour où elle devient le vrai jeu (fichiers versionnés, comme les trois
  autres jeux).
- Les tests de la page (Playwright) vivent hors du dépôt. Ouvert : les y
  ramener et les lancer en CI.

## Contenu

- 142 questions : 64 définitions, 16 anecdotes, 14 métiers, 12 communes,
  11 mots étrangers, 10 photos, 9 expressions étrangères, 6 expressions.
- 15 définitions n'avaient aucun faux de départ : fait, 45 faux écrits.
- 53 questions sur 142 sans `source`.
- Familles minces : 6 expressions, 9 expressions étrangères. Un joueur assidu
  les épuise vite.

## Déploiement

- Le service Railway suit la branche de la PR #1 ; `main` ne contient qu'un
  README. Fusionner la PR puis rebrancher le service sur `main`.
- Domaine bonimenteur.fr à réserver et à rattacher.
- Le prototype claude.ai et la version Railway sont publiés à la main, chacun
  de son côté : un oubli les désynchronise.

## Le duel côté serveur

Fait le 27/11/2026, sur le site. `/api/etat` ne donne plus la vraie réponse
ni le texte des faux d'autrui pour une question que le joueur n'a pas jouée
(`_questions_vues_par`, `_faux_vus_par`). La page choisit toujours le faux à
opposer (`adverses`, `opposer`) ; `/api/donne` renvoie les deux pièces dans un
ordre tiré au sort et gardé (table `donnes`) : la redemander rend la même
donne, on ne peut pas croiser deux paires pour isoler la vraie. `/api/choix`
reçoit la pièce certifiée (`k`), juge et renvoie le verdict et la vraie ;
l'ancien format, où la page déclarait `erreur`, est refusé
(`test_duel_juge_par_le_serveur`). L'arbitre du sens reste dans la page : il
ne sert qu'à l'écran de pose, sur des questions déjà jouées. Sur l'artifact
claude.ai, sans serveur, la page juge encore elle-même.

Plan de départ :

La correction de fond du premier point : le serveur tire le lot, mélange les
deux réponses et ne les envoie qu'en texte, sans dire laquelle est vraie ; il
juge le choix et renvoie le verdict. La page ne reçoit plus `vraie` pour les
questions non jouées ; l'arbitre du sens passe côté serveur (il ne lit que
`proches.json`, transportable tel quel en Python). Gros chantier : la page
s'appuie partout sur `S.mots` et la vraie réponse.

## Prêt à publier (10/12/2026)

Corrigé :

| Point | Gravité | Correction |
|---|---|---|
| L'API montrait la valeur du cookie de chaque joueur (auteur des faux, pseudos, classements). La copier dans son navigateur donnait sa partie : écus, faux, suppression. | haute | identifiant public `_public` (HMAC), seul montré ; `test_identite_secrete` |
| Limites par IP lues dans le premier élément de `X-Forwarded-For`, choisi par le client : identités neuves (20 écus chacune) et écritures sans limite. | haute | `X-Real-IP`, posé par Railway (docs.railway.com, Public Networking, Specs & Limits) ; `test_limites_par_ip_reelle` |
| Partie liée à un cookie, sans reprise possible ; le cookie expirait 400 jours après la première visite. | haute | lien « Garder ma partie » (`/api/sauvegarde`, `/reprendre`) ; cookie renouvelé à chaque visite |
| Classements recalculés à chaque `/api/etat` : 100 ms sous le verrou à 2 000 joueurs et 60 000 duels (`/api/etat` : 167 ms, 851 Ko). | moyenne | cache de 30 s (`CLASSEMENT_S`) |
| Sur le site, la page demandait `donnees.json` (404 dans la console, une requête avant le démarrage). | faible | demandé seulement sur claude.ai |
| Mention « Prototype » sous le jeu ; elle faisait défiler le duel de 14 px à 375 × 553. | faible | retirée |

Mesures : Lighthouse 12 (mobile, réseau simulé), page locale : performance 99, accessibilité 100,
bonnes pratiques 96, SEO 100 ; FCP et LCP 1,7 s, TBT 0 ms, CLS 0, 374 Ko. Seul point bloquant au rendu :
la feuille Google Fonts (0,8 s). Mobile : aucun débordement horizontal à 360 × 640, 375 × 553,
390 × 664 ; au pire cas (question de trois lignes, réponses de quatre), le duel défile de 9 à 34 px,
bouton d'action visible.

Ouvert, après le lancement :

- Volume Railway sans sauvegarde planifiée (constaté le 10/12/2026). Les sauvegardes Railway
  demandent le plan Pro : fait le 11/12/2026, copies datées sur le volume et
  rapatriées sur la machine de l'auteur, sans service extérieur (`docs/sauvegarde.md`).
- Deux comptes (deux appareils) voient deux faux différents pour la même question : le texte commun
  est la vraie. Inévitable tant que chaque joueur reçoit son faux ; à surveiller.
- Transfert d'écus entre comptes : un compte jetable perd exprès (mise 3) contre les faux d'un autre,
  qui touche 6 par duel. Limité par 20 identités par heure et par IP.
- `/api/etat` renvoie tous les faux, compteurs, actes et pseudos à chaque relecture (851 Ko brut à
  2 000 joueurs) : à paginer quand la base grossira.
- Google Fonts : à héberger avec la page.
