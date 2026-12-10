# Direction artistique : le plateau de carton

Deux réponses posées sur un plateau de carton kraft, à même le trottoir :
l'une est vraie, l'autre est un faux écrit par un autre joueur. On pose ses
jetons sur celle qu'on croit vraie, puis on vérifie. Image validée par
l'auteur le 09/12/2026, sur maquettes, d'après le bonneteau ; termes simplifiés
le 10/12/2026 (voir « Termes »). Remplace l'Atelier du faussaire (22/11 →
09/12/2026, voir « Historique »). Le code fait foi : `prototype/index.html`, en
tête du `<style>` et bloc « Bonneteau ».

## Principes

- L'image vient du bonneteau : choisir une carte parmi plusieurs et miser
  dessus, sur un carton posé dans la rue (une étude des jeux d'argent de rue à
  Yaoundé décrit le bonneteau joué sur « un banc ou un grand carton » :
  memoireonline.com, « Jeux d'argent et changement social à Yaoundé »).
  L'image seulement : les mots du jeu restent simples.
- Avant le verdict, les deux réponses portent « ? » au coin ; après, une coche
  (`VRAIE`, vert) sur la vraie, « Vraie » ; une croix (`FAUX`) sur le faux,
  barré et signé « signé *nom* ».
- L'auteur du faux n'apparaît qu'au verdict, par sa signature sous le faux,
  suivie de sa part s'il a dupé (« signé *nom* +2 »). Plus de bulle au-dessus
  du plateau (demande de l'auteur, 09/12/2026).
- La mise se pose sur la réponse (`pointer`) : une touche, un jeton, jusqu'à
  trois (`MISES`, `docs/economie.md`). Sous les cartes, la réglette des trois
  paliers (`reglette`) : jetons, nom, gain et perte ; le palier choisi en
  relief, touchable lui aussi (10/12/2026, à la place du palier écrit sur la
  carte). « Vérifier » lance le verdict.
- Le solde est la bourse (`bourse`) : pastille noire, chiffre or, la même sur
  tous les écrans ; la toucher ouvre sa fiche (`ficheBourse`) : la mise, ce
  qui rapporte, ce qui coûte, en icônes et en chiffres. Les prix ne sont que
  sur les boutons d'achat.
- Fin de la ration : « À demain ! » et le compte à rebours (`aDemain`).
- Matières : asphalte moucheté (fond), carton kraft cannelé (`--kraft`, le
  plateau de tous les écrans), réponses sur fond blanc, jetons rouges, bandeaux
  noirs (verdict, fin de ration). La question est écrite sur une étiquette de
  papier crème (`--papier-2`) collée sur le carton : au feutre noir à même le
  kraft, elle se lisait mal (10/12/2026). La photo d'une question est un
  tirage scotché au-dessus des réponses.
- Contrastes (10/12/2026, mesurés à 390 × 664) : texte 4,5:1 au moins (WCAG AA),
  contour 3:1. Les boutons papier ont un bord (`#8a8270`), sans quoi ils
  disparaissaient sur une carte papier ; prix et pertes en `--rouge-encre`
  (5,4:1 sur le papier, contre 3,9:1 pour `--rouge`) ; texte gris sur le kraft en
  `--doux-kraft` (6:1 contre 3,4:1). Un bouton hors de portée garde son texte
  lisible : seul son prix passe au gris.
- Polices : Permanent Marker (titres, question, répliques, boutons d'action),
  Archivo (texte, chiffres), DM Serif Display (« ? » des réponses), Caveat
  (signatures). Toutes SIL OFL, Google Fonts.
- Couleurs porteuses de sens : vert pour la vraie et les gains, rouge pour les
  jetons et les pertes, noir pour le faux.
- Explicatif par l'image, pas par le texte.

## Termes (10/12/2026)

Retirés à la demande de l'auteur, jugés peu clairs : dame et valet (« pas
besoin de parler de cartes »), « carton » dans les textes (l'onglet s'appelle
« Jouer »), la plaque de la rue du jour et de la rue de demain, « En face
? ? ? », « Baron ×10 » (devenu « Mettre en avant · 10 duels », icône
haut-parleur ; « baron » reste le nom dans le code et l'API), les répliques à
double sens (« Le valet. Il t'a eu. » : maintenant « Bien vu ! », « C'est la
vraie ! », « Dupé ! », « C'était le faux. »), « Retourne ! » et « Donne
suivante » (« Vérifier », « Suivante »). Accueil : « Trouve la vraie réponse.
Invente les fausses. » et une explication en deux phrases simples.

## Installation du plateau

Une fois par visite, au premier duel : le patron du carton se plie (demande de
l'auteur, 10/12/2026, sur un patron de cube sans le fond : le carton est
retourné, ouvert côté sol). Le dessus à plat, réduit à 72 % pour que le patron
déplié tienne dans 360 px de large, ses quatre côtés autour (56 px, 44 px sous
700 px de haut) et deux languettes arrondies au bout des côtés haut et bas.

| Temps | Geste |
|---|---|
| 0,05 → 0,2 s | les languettes se rabattent (`scaleX`) |
| 0,15 → 0,45 s | côtés gauche et droit pliés vers le sol (`rotateY`, perspective 900 px) |
| 0,28 → 0,58 s | côtés haut et bas (`rotateX`) ; chaque côté s'assombrit en pliant |
| 0,3 → 0,65 s | le plateau grandit jusqu'à sa taille |
| 0,62 et 0,68 s | les deux réponses tombent (0,2 s) |

Le patron (`.patron`, quatre `.pli`) est ajouté par `afficherDuel` et retiré à
la fin du dernier pli ; rien sous `prefers-reduced-motion`. Remplace le
dépliage en un geste du 09/12/2026 (0,32 s). Aux duels suivants, les réponses
seules (0,2 s, la seconde 0,06 s après).

## Révélation

Les deux réponses pivotent sur leur axe (0,32 s, `scaleX`, la seconde 0,05 s
après) et montrent leur marque : coche ou croix, et la signature du faux. Puis les
jetons (`ramasse`, demande de l'auteur, 09/12/2026) :

| Temps | Juste | Dupé |
|---|---|---|
| 0,36 s | la pile saute | la pile tremble |
| 0,72 s | | les jetons filent un à un vers la signature du faux |
| 0,8 s | | le solde tremble et baisse |
| 0,95 s | | la part du faussaire apparaît (« +2 ») |
| 1 s | les jetons posés partent au solde (aucun jeton ajouté) | |
| 1,3 s | le solde bondit et monte | |

« Je crois » dupé ne coûte rien : le jeton tremble puis s'efface sur place (0,72 s),
le solde ne bouge pas (10/12/2026). Le solde garde
l'ancien chiffre jusqu'à l'arrivée des jetons. « Suivante » reste libre. Le verdict (réplique au feutre, gain
en vert ou en rouge) et les boutons s'affichent d'un coup.

## Mise en page

Celle de Discoverium : en-tête, onglets (Jouer, Mes faux), le plateau, le bouton
principal dans le premier écran. Mes faux (l'ancien Atelier, 10/12/2026) : trois blocs titrés
d'une icône et d'un compte, Vitrine (places, faux en vente), De côté (questions gardées, n/3),
Réserve (faux rangés).

Écran de duel : progression (une case par question, verte si la vraie a été
trouvée, noire si dupé) et bourse ; la question ; les deux
réponses ; la réglette ; « Vérifier ». Sous 700 px de haut, le tirage passe à droite de la question ;
sous 600 px, tout se resserre. Rien ne grandit au retournement (`#suite`
réservé, 152 px).

Mesuré le 10/12/2026 (Playwright), bas de « Vérifier » après une mise, pire cas
de chaque thème (question, vraie et faux de départ les plus longs), réglette
comprise : 589 px au plus à 390 × 664, 529 à 375 × 553, 599 à 360 × 640 (photo
dans les trois cas).
Sous 380 px de large, une question à côté d'un tirage passe en 16 px : à
360 × 640, « Vérifier » finissait à 673 px. Écran d'écriture, bas de « Mettre
en vente », pire cas par thème : 558 px à 390 × 664, 524 à 375 × 553, 596 à
360 × 640 (définition dans les trois cas). Fiche de la bourse : 551 px de haut à
390 × 664, 477 à 375 × 553.

## Accueil

Même canevas que Discoverium, Snouff et Vocabulium (`CLAUDE.md` de Discoverium,
« Accueil ») : décor, titre, « Trouve la vraie réponse. Invente les
fausses. », le jeu en trois étapes dessinées (« Mise sur la vraie », « Crée
tes faux », « Chaque dupé te paie », 10/12/2026, à la place d'un paragraphe),
« Jouer » et « Mes faux » côte à côte,
« Podium de la semaine » (experts et faussaires, trois places chacun), jauge des
joueurs, « Nos autres jeux » en bas du premier écran, « Comment jouer » replié
sous le bord. Décor : la vraie (coche) et la fausse (croix) réponse de « sapajou » sur le
carton, deux jetons sur la vraie, rien d'animé.

Mesuré le 10/12/2026, accueil vide : « Nos autres jeux » finit à 638 px sur 664
(390 × 664), 537 sur 553 (375 × 553), 614 sur 640 (360 × 640) ; pas de
défilement horizontal.

## Mes faux : la vitrine, la réserve

Demande de l'auteur, 10/12/2026 : « on est un peu perdu sur le fait de gagner ou
perdre des pièces, le fait de pouvoir créer un faux, l'atelier à faux, la
vitrine ». Montré, pas écrit :

| Écran | Ce qu'on voit |
|---|---|
| verdict juste | signet (mettre de côté), « Créer un faux −10 », « Suivante » ; sans écus ni place, « Créer » grisé et le signet doré ; dupé, pas de bouton |
| écrire un faux | la question, la vraie en petit (coche), puis la carte du faux (croix) où l'on écrit et signe ; catégories sur une ligne ; prix dans « Mettre en vente » |
| faux en vente | la carte tamponnée « En vente » |
| Vitrine | une petite carte par place (croix si un faux y est en vente, pointillé sinon), « + » et le prix d'une place au bout ; chaque faux : dupés (rouge), barre, démasqués, écus gagnés, ou « pas encore joué » ; « Mettre en avant », « ↓ Réserve », plume −5, corbeille |
| De côté | une ligne par question : icône du thème, question, plume −10 ; croix pour l'oublier ; sans assez d'écus, la jauge et les lignes grisées |
| Réserve | les faux rangés ou retirés : « ↑ Vitrine −5 », plume −5, corbeille |
| bilan | une ligne par chose : vraies trouvées et écus, dupés par tes faux et écus, qui t'a dupé ; la bourse ; « Mes faux » et le nombre de questions de côté |

Plus de cycle en icônes séparées par « › » ni de liste « Créer » (10/12/2026) : le joueur
découvre la création au verdict, la vitrine en y posant son premier faux.

Les questions où l'on a été dupé n'y figurent pas (on ne contrefait que les
pièces authentifiées, 26/11/2026) ; avant le 10/12/2026, une grille des thèmes
précédait la liste, chaque ligne tamponnée « Authentifié ».

Hors de portée : un bouton d'achat que les écus ne couvrent pas (Retoucher −5,
+1 place −20, Créer un faux −10 ou −15) se fane — fond crème, texte
et prix gris, relief à plat (26/11/2026 ; avant, seul l'attribut `disabled` le
disait, et le bouton gardait ses couleurs). Les gestes gratuits (Ranger,
Remettre) gardent les leurs.

## Icône

Sceau de cire rouge traversé de la plume dorée du faussaire (25/11/2026), sur fond
transparent, cire éclaircie et contour de la plume en brun doré pour les fonds
clairs comme sombres (demande de l'auteur) ; l'icône iOS garde le cuir vert du
sous-main (iOS remplit de noir le transparent). Une seule source, `tools/icones.py`, comme Discoverium :
`prototype/favicon.svg`, `favicon.ico` (16, 32, 48 px, frames BMP),
`img/icon-192.png`, `img/icon-512.png`, `img/apple-touch-icon.png` (plein cadre),
déclarés dans la page et dans `manifest.webmanifest`.

Le masque AND des frames BMP porte la même transparence que l'alpha (26/11/2026).
Un masque tout à zéro dit « tout opaque » : les décodeurs qui le suivent plutôt que
l'alpha montraient le pourtour du sceau en noir, soit un carré noir derrière
l'icône. Discoverium ne le voyait pas : son icône est un carré plein.

## Mise en vente

Après « Mettre en vente », le faux est posé sur le plateau, signé, l'étiquette
de prix au coin, et le tampon « En vente » s'abat sur lui (0,28 s).

## Animer

Règles communes aux trois jeux (`CLAUDE.md` de Discoverium, « Animations ») :
seulement `transform` et `opacity`, rien d'animé dans un SVG, rien sous
`prefers-reduced-motion`. Chaque carte a son calque dès la donne
(`will-change: transform`).

Peu d'animations (05/12/2026, demande de l'auteur), et courtes : pliage du
carton (une fois, 0,88 s), cartes données, jeton posé (0,18 s), retournement, jetons au
verdict (1,5 s au plus), « En vente », place neuve de la vitrine, jauge des
joueurs de l'accueil. Pas de fondu à l'ouverture d'un écran, pas de défilement
animé.

## Historique : l'Atelier du faussaire (22/11 → 09/12/2026)

Le joueur était un expert : deux feuillets d'ouvrages anciens par lot, un type
d'artefact par thème (page de dictionnaire, panonceau de gare, livret d'ouvrier,
carte de visite, brevet, carnet de voyage, planche de devises, carte de
restaurant…), papier vieilli, tampons « Contrefaçon » et « D'époque », sceau de
cire. Remplacé parce que rien ne disait, dans l'image, pourquoi on choisit et
mise sur une réponse (remarque de l'auteur, 09/12/2026) ; le bonneteau le dit.
Le détail reste dans l'historique git de ce fichier.
