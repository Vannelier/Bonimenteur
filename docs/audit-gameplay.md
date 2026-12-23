# Audit de gameplay du 22/12/2026

Sources : une journée de 15 duels jouée à 390 × 664, le code, les mesures de `python tools/gameplay.py`
et les compteurs publics du site (`/api/etat`, 22/12/2026). Un modèle est signalé comme tel.

**Le duel fonctionne. La boucle qui fait l'originalité du jeu, duper d'autres joueurs, n'a pas encore
tourné une seule fois.**

| Sur le site, 22/12/2026 | |
|---|---|
| Joueurs depuis le début | 6 |
| Duels joués | 202, tous contre Mr Halifax |
| Joueur dupé | 85 fois, 42 % (`docs/economie.md` suppose 21 % pour un faux moyen) |
| Faux de joueurs | 7, par 2 auteurs ; vus en duel : 0 |
| Duels cette semaine (depuis lundi) | 0 bonne réponse au classement |

202 duels et des testeurs : l'ordre de grandeur est utile, pas le détail.

## Ce qui tient

- **Le duel** : une question, deux cartes, un geste, moins de dix mots de consigne. Compris sans aide.
- **La mise** : les seuils sont justes (2 chances sur 3, puis 4 sur 5) ; dire sa vraie confiance est la
  meilleure stratégie. Un vrai choix à chaque duel.
- **Créer juste après avoir trouvé** : l'idée arrive au bon moment, la vraie sous les yeux.
- **Le contenu** : 650 questions, assez drôles pour qu'on ait envie de les contrefaire.

## Priorité 1 : personne n'est dupé par un joueur

Jusqu'à cet audit, la question était tirée au hasard parmi 650, puis le faux au hasard parmi trois, dont
deux de Mr Halifax. Le faux d'un joueur ne sortait presque jamais, et le poseur ne recevait rien.

Modèle, vitrine de 5 faux, 15 duels par joueur et par jour, sur 10 jours (5 jours pour 200 joueurs). Dupes
par jour au taux supposé de 21 %, puis au taux du site, 42 % :

| Joueurs par jour | Avant : duels | dupes | Avec priorité : duels | dupes |
|---|---|---|---|---|
| 10 | 0,3 | 0,1 | 2,9 | 0,6 à 1,2 |
| 25 | 1,0 | 0,2 à 0,4 | 6,3 | 1,3 à 2,6 |
| 50 | 2,0 | 0,4 à 0,9 | 8,9 | 1,9 à 3,7 |
| 200 | 8,0 | 1,7 à 3,4 | 11,6 | 2,4 à 4,9 |

À 50 joueurs, un faussaire passait 43 à 65 % de ses journées sans une seule dupe ; 2 à 15 % avec
la priorité.

**Accepté par l'auteur et fait le 22/12/2026** (`choisir`, `opposer`) : dans le thème du tour, tirer d'abord une question qui a un faux de joueur, et montrer
ce faux 2 fois sur 3. Mr Halifax garde le tiers restant : un faux seul n'est pas servi à tout le monde
(décision du 26/11/2026). Limite du modèle : personne n'arrive ni ne part, l'avantage baisse quand les
faux ont été vus par tous.

## Priorité 2 : la vraie se devine à sa forme

Toujours choisir la réponse la plus longue, face à Mr Halifax :

| Thème | Questions | Gagné |
|---|---|---|
| Expression | 26 | 87 % |
| Mot étranger | 43 | 83 % |
| Photo | 39 | 77 % |
| Métier | 74 | 73 % |
| Plat | 9 | 72 % |
| Coutume | 52 | 68 % |
| Commune (l'inverse : la plus courte) | 103 | 73 % |
| Ensemble (la plus longue) | 650 | 59 % |

Définitions : la réponse qui a le plus de virgules gagne 74 % du temps. Le hasard fait 50 %, les
joueurs du site 58 %. `test_la_vraie_ne_se_trahit_pas_par_sa_longueur` contrôle chaque question
(0,7 à 1,35) mais pas le biais d'ensemble : la vraie peut être un peu plus longue à chaque fois.

**Accepté par l'auteur et fait le 22/12/2026** : 360 faux et 43 vraies retouchés sur 299 questions
(`tools/lots/longueurs-2.json`), et les nouvelles questions du lot 18 écrites sous la même contrainte.

| Toujours choisir la plus longue | Avant | Après |
|---|---|---|
| Expression | 87 % | 50 % |
| Mot étranger | 83 % | 41 % |
| Photo | 77 % | 42 % |
| Métier | 73 % | 47 % |
| Plat | 72 % | 49 % |
| Coutume | 68 % | 45 % |
| Commune | 27 % | 43 % |
| Ensemble | 59 % | 46 % |

Le plus de virgules gagne 57 % du temps dans les définitions (74 % avant).
`test_la_plus_longue_ne_gagne_pas_dans_un_theme` tient chaque thème entre 38 et 62 %.

## Priorité 3 : « Créer un faux » est presque toujours grisé

Modèle (joueur qui mise selon sa confiance et crée dès qu'il peut), part des bonnes réponses où le
bouton est grisé :

| | Jour 1 | Jours 1 à 3 | Jours 1 à 7 |
|---|---|---|---|
| 58 % de bonnes réponses (site) | 72 % | 84 % | 92 % |
| 79 % (hypothèse de `docs/economie.md`) | 70 % | 86 % | 94 % |

Les 20 écus partent vite, puis les 5 places sont prises : le bouton rouge du verdict reste une
promesse grise. Sur l'écran, rien ne distingue « pas assez d'écus » de « vitrine pleine ».

**Proposition** : vitrine pleine, le bouton devient « Remplacer » (choisir le faux à ranger, puis écrire).
Pas assez d'écus : la jauge « 6/10 » sur le bouton. Prix inchangés.

## Priorité 4 : des thèmes disparaissent en une semaine

Les onze thèmes tournent à parts égales, mais n'ont pas la même réserve. Joueur assidu, jour où le
thème est épuisé : plat 6, devise 7, expression 17, photo 24, mot étranger 26, expression étrangère 27,
coutume 29, métier 35, anecdote 35, commune 39, définition 44. La dernière semaine : communes et définitions.

**Proposition** : tirer le thème en proportion de ce qu'il en reste. Au-delà de 44 jours, il n'y a plus rien à
jouer (`plusDeMots`) : il faut environ 100 questions par semaine pour un joueur quotidien.

**Commencé le 22/12/2026** : 114 questions de plus (lot 18), dont 15 plats et 5 devises en français ; les 9 devises en
latin sont retirées à la demande de l'auteur. Jour où le thème est épuisé, après : devise 5, plat 17,
expression 25, mot étranger 35, expression étrangère 38, définition 51.

**Suite, même jour** : 140 questions de plus (lot 19), dont trois thèmes neufs (loi, superstition, film au
Québec). Jour où le thème est épuisé, après : devise 5, plat 27, loi 32, photo 34, film 36, expression 37,
superstition 38, mot étranger 45, définition 60.

**Suite, 23/12/2026** : 112 questions de plus (lot 20), dont deux thèmes neufs (invention, proverbe) et 13 devises en
français. Jour où le thème est épuisé, après : devise 21, plat 32, loi 38, photo 40, film 42, expression 44,
superstition 45, invention 46, proverbe 49, définition 68.

**Troisième lot, même jour** : 147 questions de plus (lot 21), 1 154 en tout, dont deux thèmes neufs (noms
d'habitants, titres de livres improbables), 22 films, 18 plats, 17 lois, 4 devises. Jour où le thème est
épuisé, après : devise 27, photo 46, livre 46, expression 50, invention 54, habitants 54, définition 77.

## Ensuite

- **Le classement des experts mesure la présence.** Il compte les bonnes réponses, 105 au plus par
  semaine, sans la mise ; les ex æquo sont départagés par leur identifiant (`_experts`).
  Proposition : classer aux écus gagnés en duel.
- **Le verdict n'apprend rien.** La source arrive déjà à la page (`/api/choix`, champ `source`,
  absente de 53 questions sur 650) et n'est pas montrée. Une petite loupe sur la vraie suffit.
- **Le faux le mieux noté écrase les autres**, dès que 3 joueurs en ont posé un sur la même question
  (`adversaire`). Modèle à 5 faux, 100 duels : 77 % des duels au premier, 11 % aux trois derniers. En tirant au
  sort selon le taux de dupes : 31 % et 45 %. Sans effet tant que les joueurs sont peu nombreux.
- **Le bilan ne dit rien des faux du joueur quand personne n'a été dupé.** Montrer « vus » en plus de
  « dupés » donne un retour dès le premier duel.
- **« Main au feu » paie peu** : à 85 % de confiance, 1,65 écu en moyenne contre 1,40 pour « J'en suis
  sûr », avec 6 écus en jeu. À regarder dans `choix.mise` quand il y aura des joueurs.
- **Un complice choisit le faux qu'il affronte** : `/api/donne` accepte le faux désigné par la page. Vérifié.
  Déjà connu pour le transfert d'écus (`docs/audit.md`) ; à fermer avec la priorité 1 si le tirage passe au serveur.

## Hors du jeu, mais avant tout le reste

`bonimenteur.fr` ne répondait pas le 22/12/2026. Railway attend deux enregistrements DNS chez le
registraire : un CNAME vers `60eqlygl.up.railway.app` et le TXT `_railway-verify`. Le jeu n'est joignable que par
`bonimenteur-production.up.railway.app`.

## Corrigé dans la foulée

| Constat, reproduit | Correction |
|---|---|
| Une coupure ou une limite de débit pendant la distribution passait la question, puis la suivante : les 650 appels partaient en 4 s et l'écran disait « Plus aucun lot à expertiser ». | « Connexion perdue », bouton « Réessayer », rien n'est sauté |
| « Vérifier » sans réponse du serveur : le bouton ne faisait rien, sans un mot. | message court, la mise reste posée |
| Défi ouvert après les 15 duels du jour : « Relever le défi » menait à un duel injouable. | compte à rebours « À demain ! » ; le défi ne propose pas plus de duels qu'il n'en reste |
| Un défi pouvait être créé par l'API avec des faux supprimés ou rangés. | le serveur compte les faux en vente (`test_defi_compte_les_faux_en_vente`) |
| Mots abandonnés le 10/12/2026 encore à l'écran : « pièce d'époque », « lot », « vacation ». | « vraie réponse », « question », « partie » |
