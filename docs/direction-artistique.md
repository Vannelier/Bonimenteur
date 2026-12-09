# Direction artistique : le bonneteau des mots

Un bonneteau monté sur un carton, à même le trottoir : deux cartes posées
dessus, la dame dit vrai, le valet est un faux écrit par un autre joueur. On
pose ses jetons sur la carte qu'on croit vraie, puis on retourne. Validée par
l'auteur le 09/12/2026, sur maquettes (trois planches : styles, interface qui
est le jeu, fiction). Remplace l'Atelier du faussaire (22/11 → 09/12/2026, voir
« Historique »). Le code fait foi : `prototype/index.html`, en tête du
`<style>` et bloc « Bonneteau ».

## Principes

- Ce que le jeu demande, le bonneteau le fait déjà : choisir une carte parmi
  plusieurs et miser dessus. Le carton sert de table : une étude des jeux
  d'argent de rue à Yaoundé décrit le bonneteau joué sur « un banc ou un grand
  carton » (memoireonline.com, « Jeux d'argent et changement social à
  Yaoundé »). Le faussaire d'en face est le bonimenteur ; ses compères, les
  barons, gagnent les premières donnes pour attirer le joueur (Cass. crim.,
  24 juillet 1968, n° 67-93.179, publié au bulletin).
- La dame de cœur (`DAME`) est la vraie, le valet de pique (`VALET`) le faux.
  Avant le retournement, les deux coins portent « ? ».
- Le faussaire est en face, chapeau baissé (`enFace`) : « En face ? ? ? »
  jusqu'au retournement, puis « Démasqué », son nom et sa part s'il a dupé.
- Rue du jour : la plaque émaillée bleue d'une rue de Paris (`RUES`, 20 rues et
  places, `rueDu(jour)`) ; le carton change de rue chaque jour.
- La mise se pose sur la carte (`pointer`) : une touche, un jeton, jusqu'à
  trois (`MISES`, `docs/economie.md`) ; le palier s'affiche sur la carte
  (« J'en suis sûr +2 −2 »). « Retourne ! » lance le verdict.
- Fin de la ration : le guetteur siffle, « Remballe ! » (`guetteur`), la plaque
  de la rue de demain et le compte à rebours.
- Matières : asphalte moucheté (fond), carton kraft cannelé (`--kraft`, la table
  de jeu et de tous les écrans), cartes blanches, jetons rouges, bandeaux noirs
  (en face, verdict, guetteur). La photo d'une question est un tirage scotché
  sur le carton, le même pour les deux cartes.
- Polices : Permanent Marker (titres, question, répliques, boutons d'action :
  le feutre du bonimenteur), Archivo (texte, chiffres), DM Serif Display (coins
  des cartes), Caveat (signatures). Toutes SIL OFL, Google Fonts.
- Couleurs porteuses de sens : rouge des jetons et des dames, noir des valets ;
  sur les bandeaux, vert (gain) et rouge (perte).
- Explicatif par l'image, pas par le texte.

## Installation du carton

Une fois par visite, à la première donne (demande de l'auteur, 09/12/2026) : le
carton se déplie (0,32 s, `deplie`, rotation en X depuis le bord haut), puis les
deux cartes tombent dessus (0,2 s, à 0,22 et 0,28 s). Aux donnes suivantes, les
cartes seules (0,2 s, la seconde 0,06 s après). `cartonInstalle`, classe
`installe` retirée à la fin de l'animation.

## Révélation

Les deux cartes pivotent sur leur axe (0,32 s, `scaleX`, la seconde 0,05 s
après) et montrent leur coin : dame de cœur, valet de pique. Le valet est barré
et signé « valet de *nom* » ; la dame porte « La dame ». En face, le chapeau
s'éclaire et le nom du faussaire apparaît. Dupé, les jetons de la carte filent
vers lui (0,42 s). Le verdict (réplique au feutre, gain en vert ou en rouge) et
les boutons s'affichent d'un coup.

## Mise en page

Celle de Discoverium : en-tête, onglets (Carton, Atelier), le carton, le bouton
principal dans le premier écran. L'atelier a deux sous-onglets : Contrefaire,
Sur le marché.

Écran de donne : progression (une petite carte par donne, rouge si la dame a
été trouvée, noire si dupé) et solde ; en face ; la question ; les deux cartes ;
« Retourne ! ». Sous 700 px de haut, le tirage passe à droite de la question ;
sous 600 px, tout se resserre. Rien ne grandit au retournement (`#suite`
réservé, 152 px).

Mesuré le 09/12/2026 (Playwright, 14 donnes par taille, bas de « Retourne ! »
après une mise) : 586 px au plus à 390 × 664, 475 à 375 × 553, 630 à 360 × 640.
Écran de pose, bas de « Mettre en vente » : 470 px à 390 × 664, 439 à 375 × 553.

## Accueil

Même canevas que Discoverium, Snouff et Vocabulium (`CLAUDE.md` de Discoverium,
« Accueil ») : décor, titre, « Ici, pas de passe-passe. On triche avec les
mots. », explication sur deux lignes, « Jouer » et « Atelier » côte à côte,
« Podium de la semaine » (experts et faussaires, trois places chacun), jauge des
joueurs, « Nos autres jeux » en bas du premier écran, « Comment jouer » sous le
bord. Décor : le carton, la dame et le valet du lot « sapajou », deux jetons sur
la dame, rien d'animé.

Mesuré le 09/12/2026, accueil vide : « Nos autres jeux » finit à 638 px sur 664
(390 × 664), 527 sur 553 (375 × 553), 614 sur 640 (360 × 640) ; pas de
défilement horizontal.

## Atelier : lots tamponnés

Contrefaire : une tuile par famille (nombre de pièces authentifiées), puis la liste
des lots authentifiés de la famille, tamponnés « Authentifié » (vert). Les lots
floués n'y figurent plus (26/11/2026 : leur ligne grisée n'apprenait rien, on ne les
contrefait pas) ; une famille sans pièce authentifiée disparaît. Les lots déjà
contrefaits sont sur le marché, pas dans la liste.

Hors de portée : un bouton d'achat que les écus ne couvrent pas (Retoucher −5,
Rééditer −25, +1 place −20, Contrefaire −10 ou −15) se fane — fond crème, texte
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

Après « Mettre en vente », le valet est posé sur le carton, signé, l'étiquette
de prix au coin, et le tampon « En vente » s'abat sur lui (0,28 s).

## Animer

Règles communes aux trois jeux (`CLAUDE.md` de Discoverium, « Animations ») :
seulement `transform` et `opacity`, rien d'animé dans un SVG, rien sous
`prefers-reduced-motion`. Chaque carte a son calque dès la donne
(`will-change: transform`).

Peu d'animations (05/12/2026, demande de l'auteur), et courtes : installation du
carton (une fois), cartes données, jeton posé (0,18 s), retournement, jetons qui
filent, « En vente », sifflet du guetteur, place neuve de l'étal, jauge des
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
