# Conception

Règles du prototype (`prototype/index.html`) et chemin qui y a mené. Le code
fait foi ; les réglages sont en tête de son script.

## Le jeu en une phrase

Le joueur démasque les faux des autres (une vraie réponse contre un faux, à
chaque duel) et fabrique les siens pour les duper. Fabriquer est le plaisir ;
démasquer rapporte de quoi fabriquer.

## Lexique : le plateau de carton

Décision de l'auteur, 09/12/2026, termes simplifiés le 10/12/2026
(`docs/direction-artistique.md`, « Termes »). Avant : l'expertise
(24/11 → 09/12/2026 : expert qui authentifie la pièce d'époque, faussaire qui la
contrefait ; précédent : Bredius et les *Pèlerins d'Emmaüs* de Van Meegeren, 1937),
et l'antiquaire (23/11/2026). Seuls le vocabulaire et l'image changent : aucune
règle, aucun prix.

| Jeu | Dans l'interface |
|---|---|
| duel | deux réponses sur le plateau, « ? » au coin ; la question au feutre ; « Suivante » |
| vraie réponse, faux | coche et « Vraie » ; croix, texte barré, « signé *nom* » |
| mise | jetons posés sur la réponse ; réglette des trois paliers : « Je crois », « J'en suis sûr », « Main au feu » ; « Vérifier » |
| solde | la bourse (pastille noire) ; la toucher : gains et dépenses |
| bonne réponse | « Bien vu ! », « C'est la vraie ! » |
| mauvaise réponse | « Dupé ! », « C'était le faux. » ; les jetons filent vers la signature du faux |
| auteur du faux | au verdict, « signé *nom* » sous le faux, et sa part s'il a dupé |
| tournée de 15 duels | ration ; à la fin, « À demain ! » et le compte à rebours |
| onglets | Jouer, Mes faux (l'ancien Atelier, 10/12/2026) ; dans Mes faux : Vitrine, De côté, Réserve |
| poser un faux | « Créer un faux », « Mettre en vente » ; le faux posé sur le plateau, « En vente » |
| garder une question pour plus tard | signet « Mettre de côté » au verdict ; bloc « De côté » dans Mes faux |
| gestes sur un faux | « ↓ Réserve », « ↑ Vitrine » ; plume « Retoucher » ; « Mettre en avant · 10 duels » (baron dans le code) ; corbeille « Supprimer » ; contesté : Retiré |
| plus vrai que nature | Pièce de maître |
| victimes depuis la dernière visite | « Tes faux ont trouvé preneur » |
| arbitre | « Trop proche de l'original. » |

## La ration du jour

Active (`RATION_ACTIVE = true` dans la page et dans `app/main.py`). Coupée
pour les essais le 23/11/2026, rallumée pour le lancement le 27/11/2026
(décision de l'auteur) : sans elle, un joueur assidu épuise en quelques
soirées les 650 questions, jouées une fois pour toutes, et les écus perdent
leur poids face aux prix de l'atelier.

- 15 duels par jour, heure de Paris (`TOTAL`, `RATION` côté serveur ; décision
  de l'auteur, 23/11/2026). Il n'y a plus de partie avec un score à battre : on
  joue pour remplir son encrier, la ration donne le rythme, et c'est elle qui
  se vendra (une ration de plus).
- La ration se compte sur les duels enregistrés : recharger la page ou changer
  d'appareil ne la remet pas à zéro. Le serveur refuse le 16e duel du jour.
- Chaque duel montre une question, sa vraie réponse et un faux écrit par un
  autre joueur, dans un ordre tiré au hasard.
- Le joueur touche la pièce qu'il croit vraie, puis mise : « Je crois » (+1 /
  0), « J'en suis sûr » (+2 / −2), « Main au feu » (+3 / −6). Dupé, il est la
  victime du faux, dont l'auteur gagne 1, 2 ou 6 écus (`docs/economie.md`,
  « La mise » ; décidé le 08/12/2026, avant : +1 et 1).
- La vraie réponse et l'auteur du faux sont montrés après chaque choix.
- Un duel affiché mais pas joué survit au passage par l'atelier.
- Les familles de questions tournent dans un ordre tiré au hasard pour chaque
  tour, jamais deux fois la même de suite (`ORDRE`).
- Fin de ration : compte à rebours jusqu'à minuit, cases vertes et rouges,
  écus gagnés, joueurs dupés par ses faux dans la journée, le joueur qui a le
  plus dupé, l'atelier.

## Le faux montré

Dans le thème du tour, d'abord une question qui a un faux de joueur en vente (`choisir`), et ce faux
2 fois sur 3, un de Mr Halifax sinon (`opposer`, `PART_JOUEURS` ; décision de l'auteur, 22/12/2026,
`docs/audit-gameplay.md`, « Priorité 1 »). Avant, question et faux étaient tirés au hasard :
aucun faux de joueur n'était sorti en 202 duels.

À partir de 3 faux de joueurs sur la question : le plus efficace de la question, sauf 4 fois sur 10 un faux encore peu vu
(moins de 3 duels), pour lui laisser sa chance (`adversaire`). Efficacité :
`(victimes + 1) / (victimes + démasquages + 3)` (`taux`).

## Les écus

La monnaie de l'expert (décision de l'auteur, 23/11/2026 ; avant : le
blop, une tache d'encre). Plus bas, l'historique parle d'écus pour la clarté.

- 20 au départ (`ECUS_DEPART`, 23/11/2026 ; 10 avant) : de quoi poser un faux dès la première partie. Gains et pertes selon la mise (`MISES`).
- Un faux : 10 (`PRIX_PIEGE`), un seul prix depuis le 10/12/2026 (avant : 10 dans la liste de
  l'atelier, 15 en direct, `PRIX_DIRECT`). Le prix est gardé avec le faux (`prix`).
- La pastille de l'écu est une pièce frappée d'un fleuron.

## Fabriquer un faux

- À la volée (décision de l'auteur, 10/12/2026) : le faux se crée juste après la vraie trouvée,
  sur cette question, et nulle part ailleurs. Plus de liste des questions authentifiées : la
  question à falsifier arrive au hasard du duel (« effet gacha »), et l'écran reste lisible.
- Sans les écus ou sans place libre, le signet du verdict met la question de côté (gratuit,
  `COTE_MAX` = 3 à la fois). Elle attend dans Mes faux, bloc « De côté » : « −10 » pour la
  falsifier, croix pour l'oublier. Le serveur refuse un faux qui n'est ni du dernier duel ni
  d'une question de côté (403).
- Supprimer un faux (corbeille, confirmé) : définitif, gratuit, la place se libère ; ses écus
  restent acquis et la question ne se refalsifie pas (un faux par joueur et par question).

- On ne contrefait que les pièces authentifiées, c'est-à-dire les lots où l'on a
  trouvé la vraie (24/11/2026) : on les a eues entre les mains. Le
  joueur floué ne peut pas contrefaire ce lot : pas de bouton au verdict ; le
  serveur refuse aussi (403). Le 23/11/2026, l'atelier
  ne proposait déjà que des lots expertisés : avant, on pouvait faire défiler
  une famille rare (les métiers) et apprendre toutes ses réponses. Un lot neuf
  se contrefait en direct, juste après l'avoir authentifié. Familles vides
  masquées.
- Aperçu : le faux s'écrit dans l'emplacement de la réponse, sur le même
  artefact que l'original (surligné), au fil de la saisie ; l'original tient
  en une ligne au-dessus. Tant que rien n'est tapé, le texte d'origine est
  en filigrane dans le champ et grisé dans l'aperçu, à l'endroit qu'il va
  remplacer.


- Le poseur voit la vraie réponse (depuis le 23/11/2026 ; avant, il écrivait
  à l'aveugle et devinait deux fois). Il imite son ton, sa longueur, sa
  bizarrerie.
- L'arbitre refuse un faux trop proche de la vérité (`docs/arbitre.md`). Le
  refus ne dit pas pourquoi au-delà de « Trop proche de la vérité » ; le joueur
  réécrit.
- Un faux par joueur et par question. Une question où le joueur a un faux ne
  lui est plus posée ; une question neuve vue en fabriquant non plus.
- Questions proposées : les pièces authentifiées seulement.
- Définition : le faussaire choisit la catégorie de son faux (n. m., n. f.,
  adj., v.…), celle de la vraie cochée d'office ; il peut la fausser aussi
  (« sapajou, *adj.*, d'un rouge sombre »).
- Plus de mise en forme imposée (24/11/2026) : le faux s'affiche tel qu'écrit,
  majuscules et ponctuation comprises ; imiter la forme de la vraie fait partie
  du travail du faussaire (`docs/questions.md`, « Forme des réponses »).

## Classements de la semaine

Deux classements (25/11/2026, demande de l'auteur ; avant, le 24/11, les
faussaires seuls), remis à zéro le lundi 0 h, heure de Paris, comme les trois
autres jeux :

- **Experts** : pièces authentifiées dans la semaine (expertises justes).
- **Faussaires** : joueurs dupés par les faux de chacun, même règle que les écus
  rendus (un faux montré, pas démasqué, à un joueur qui s'est trompé). Les faux
  de Mr Halifax ne comptent pas.

Sur Railway, le serveur les calcule (`_experts`, `_piegeurs`, dans
`/api/etat`), la page ne recevant que les duels du joueur ; sur claude.ai, la
page les calcule (`classementLocal`). À l'accueil, « À l'honneur cette
semaine » : le premier expert et le premier faussaire, une carte chacun ; ta
place dans chacun (« Toi : 3e expert · 5e faussaire ») ; les deux premiers de la
semaine passée sur une ligne. « Voir tout » : deux onglets, Experts et
Faussaires, 20 premiers et ta place. Classé sans pseudo : « Signe ton nom ».

## Défi par lien

Décidé le 25/11/2026. Dès 3 faux en vente (`DEFI_MIN`), « Mes faux »
propose « Défier un ami » ; avant, le bouton est grisé avec la jauge (« 2/3 »).
Le lien (`?defi=CODE`, code tiré au hasard, 8 caractères) ouvre une invitation
(« Mlle Rubicon te met au défi », nombre de pièces), puis une tournée sur les lots
du faussaire que l'ami n'a pas joués, face à ses faux en vente. Duels ordinaires :
écus pour l'ami, écus et classement pour le faussaire. Bilan : faux démasqués sur
le total, « Défier à mon tour ». Le lien ne relance pas le défi une fois joué.
Serveur : table `defis` (code, auteur), `POST /api/defis` (auteur du cookie,
3 faux au moins), `/api/etat?defi=CODE` (ce défi seulement). Sur le site
seulement : sur claude.ai, l'adresse de la page n'est pas partageable.

## La vie d'un faux

- Vitrine : `docs/economie.md`.
- Faux de Mr Halifax (faussaire maison, 26/11/2026 ; « Truffe » avant, identifiant
  `truffe` gardé dans les données) : impérissables, ni édition ni saisie. Ils
  complètent les faux de joueurs d'une question jusqu'à 3 (`MELANGE`, `adverses`),
  sortis 1 fois sur 3 (« Le faux montré ») ; à 3 faux de joueurs en vente, ils ne sortent
  plus. Ils gardent le jeu jouable en l'absence de joueurs, et un faux de joueur
  seul n'est pas servi à tout le monde.
- « Plus vrai que nature » : au moins 5 duels (`PVQN_VUS`) et plus de victimes
  que de démasquages. Galerie dans l'atelier.
- Contestation « Un faux dit vrai » : 2 joueurs (`CONTEST_MIN`) et il est retiré.
- Réglages petits pour voir les effets avec quelques testeurs.

## Édition et étal (remplacé)

Décidé le 25/11/2026, remplacé le 08/12/2026 par la vitrine (`docs/economie.md`) :
les exemplaires et les rééditions disparaissent, la place devient la ressource
rare. À la bascule, un faux épuisé sous l'ancienne règle (10 duels depuis sa
dernière réédition) est rangé, et chaque joueur reçoit sans frais les places
qu'il faut pour garder en vente ce qui l'était (`_migrer_vitrine`).

Données : collection `actes` en ajout seul (`place`, `retrait`, `remise`,
`baron` avec le vu du faux à ce moment, `retouche` avec le texte). La page en
tire l'état de chaque faux (`index()`). Serveur : `POST /api/actes` (auteur,
état du faux, place libre, barons et prix vérifiés), vitrine vérifiée aussi à
la pose (423 si pleine), actes payants déduits du solde.

## Autour

- « Pendant ton absence » : à l'ouverture, les victimes de ses faux depuis la
  dernière visite (dernière visite dans le navigateur ; dans le vrai jeu, sur
  le serveur).
- Pseudo : un seul par joueur (décision de l'auteur, 23/11/2026). Chaque faux se
  signe au moment de la pose, signature préremplie avec le pseudo ; la changer
  change le pseudo partout. Modifiable aussi dans « Mes faux », ligne « Signé »
  (2 à 16 caractères : la signature, en 22 px, tient sur une ligne de pièce à 360 px). Une signature libre par faux casserait le lien entre le
  joueur et ses faux, et permettrait de signer du nom d'un autre.
- Signalement discret sous chaque duel : un faux dit vrai, la vraie réponse
  est fausse, contenu choquant.

## Modèle économique (décision de l'auteur, 22/11/2026)

- Faux à 10 écus : 1 à 1,5 faux par partie.
- Une ration gratuite par jour (15 duels), les suivantes payantes. Piste : 3 rations le
  premier jour, pour que le joueur pose son premier faux avant le mur.
- Sans compte : identifiant posé par le serveur dans un cookie (Safari efface
  au bout de 7 jours ce qu'écrit un script, WebKit 2020), code de sauvegarde
  pour changer d'appareil, adresse électronique demandée au seul paiement
  (Stripe Checkout) avec un lien de retour par courriel.
- Offres à comparer : carnet de parties, passe mensuel. Prix non étudiés.
- À traiter avant la vente : conditions générales de vente, droit de
  rétractation.
- Risque : le contenu. Une partie par jour produit moins de faux.

## Le chemin

- QCM à 4 choix (une vraie, trois faux) : deviner amusait moins que piéger.
- Course à 3 vies, puis parties de 12, puis de 10 questions.
- Cartes de faux toutes les 4 questions, puis faux payés en écus au bilan.
- « Chasse aux menteurs » (éliminer les faux un par un, gains 1, 2, 3) :
  abandonnée, le joueur qui connaissait la réponse cliquait les faux à la
  chaîne pour passer.
- Duels à deux choix : plus nerveux, et plus de clic au hasard rentable.
- Écartés : vote du plus drôle, une question par jour, parties infinies.
- Direction artistique : film noir de Discoverium (version 39 du prototype),
  puis l'Atelier du faussaire (`docs/direction-artistique.md`).
- Nom : « Le Dico menteur », puis Bonimenteur (23/11/2026).

## Pistes non faites

- Faussaire en titre : le meilleur faux d'une question grave le nom de son
  auteur sur la fiche ; les autres cherchent à le détrôner.
- Riposte : la victime peut écrire un faux montré en priorité à son faussaire.
- Sceau personnel qui évolue avec le nombre de victimes.
- Première victime mieux payée (3 écus, puis 1).
- Vente d'une ration de plus (paiement, cf. modèle économique).
