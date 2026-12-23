# Thèmes et présentation des réponses

Depuis le 09/12/2026 (bonneteau, `docs/direction-artistique.md`), tous les
thèmes se jouent sur les mêmes cartes : la question au feutre sur le carton,
la réponse sur la carte (`carteJeu`), la photo en tirage scotché au-dessus
(`lot`). Les types d'artefacts (`OUVRAGES`, `data-style`, une fonction de
rendu par objet) sont retirés.

- **Thème** : ce que la question demande (une définition, l'origine d'une
  expression, un métier…). Champ `type` de la question (absent pour une
  définition) ; `famille` et `FAMILLES` dans le code ; liste et charte dans
  `docs/questions.md`. Un thème nouveau a son entrée dans `QUESTIONS` (la
  question en clair, qui doit se comprendre seule : charte, règle 8) et son
  icône (`IC`).
- **Définition** : seule à garder une entrée sur la carte, en italique au-dessus
  de la réponse (catégorie, région, registre : `entreeCarte`), identique sur
  la dame et le valet ; le faussaire choisit la catégorie de son valet.
- **Champ `ouvrage`** des questions : `carte` (métier en réclame) change la
  question (« Comment le « oublieur » vantait-il son métier ? ») ; `brevet` ne
  change plus rien.

Ajouter un thème : mesurer à 390 × 664, 375 × 553 et 360 × 640, avec la vraie
et le faux les plus longs : cartes et « Retourne ! » dans l'écran.

## Thèmes

Nombre de questions au 22/12/2026 (1 154 en tout).

| Thème (`type`) | Questions |
|---|---|
| définition | 189 |
| commune | 103 |
| anecdote | 87 |
| métier | 82 |
| coutume | 61 |
| expression étrangère (`etrangere`) | 67 |
| mot étranger (`intraduisible`) | 60 |
| photo | 39 |
| expression | 44 |
| devise | 23 |
| plat | 49 |
| superstition | 47 |
| film au Québec (`film`) | 64 |
| loi insolite (`loi`) | 54 |
| proverbe | 52 |
| invention brevetée (`invention`) | 47 |
| noms d'habitants (`habitants`) | 47 |
| titre de livre (`livre`) | 39 |

## Pistes de l'Atelier du faussaire (abandonnées le 09/12/2026)

Maquettes du 26/11/2026, après une planche des douze artefacts rendus côte à
côte (une capture de duel par type, 360 px, pire texte du thème).

Retouches, par ordre de rendement :

1. **Photo en grand, une seule fois** (le plus gros gain). L'image fait 60 px
   dans la pièce et s'affiche deux fois, identique : elle passe une fois
   au-dessus du duel, sous verre, et les deux pièces deviennent des
   **cartels de musée** qui ne portent que l'identification. Nouveau type
   `cartel` pour le thème photo, la planche gravée garde l'autre moitié.
2. **Page de dictionnaire** (74 questions, l'artefact le plus plat) : entrées
   voisines en gris au-dessus et en dessous, tirées de l'empreinte du lot donc
   identiques sur les deux pièces ; filet de gouttière à gauche ; réclame en
   bas à droite (le premier mot de la page suivante). La pièce se lit comme une
   page, pas comme un cadre autour d'un mot. Règle le fait que `classique` et
   `filet` se ressemblent trop.
3. **Coupure de journal** : elle ne paraît pas coupée. Bord déchiré en bas
   (masque CSS), manchette du journal en tête, amorce de la colonne voisine en
   pavé illisible, papier plus gris que la crème du livre.
4. **Carte de visite** : presque vide et de ton moderne. Cadre gravé à double
   filet, fleurons, nom à l'anglaise, « Maison fondée en 18.. » en bas.
5. **Livret d'ouvrier** : le cachet de mairie passe sur le nom du métier ; le
   descendre dans le coin.
6. **Guide de conversation** : « Leçon XII » en tête et un folio ; une ligne de
   prononciation sous le mot étranger demanderait un champ en plus dans les
   questions.

Nouveaux objets et thèmes :

- **Télégramme** — objet retenu par l'auteur, sans thème jusqu'ici (les mots
  étrangers ne lui semblaient pas le bon). Thème proposé : **les dépêches**, ce
  que disait le télégramme qui annonçait un événement. Majuscules, mots
  comptés, STOP : le faussaire doit écrire télégraphique.
- **Cartel de musée** — voir la retouche 1 : deuxième artefact du thème photo,
  sans nouvelle question à écrire.

Faits le 26/11/2026 : la **planche de devises** (thème `devise`) et la **carte
de restaurant** (thème `plat`), lot 15.

### Deux exemples par thème (26/11/2026)

Maquettés en duel (vraie contre faux de Mr Halifax), pièce à 330 px.

| Thème | Lot | Réponse (résumée) | Source |
|---|---|---|---|
| Dépêche | Kitty Hawk, 17 déc. 1903 | quatre vols, vent de 21 milles, le plus long 57 secondes, prévenez la presse, rentrons pour Noël | Library of Congress, `mcc.061` ; le « 57 » est l'erreur du télégraphiste (59 s réels), NPS |
| Dépêche | Louxor, nov. 1922 | découverte merveilleuse dans la vallée, tombe magnifique, sceaux intacts, recouverte en attendant votre arrivée | National Geographic ; clause finale dans HistoryNet ; date à confirmer |
| Devise | Montpellier | Virgo Mater, natum ora, ut nos juvet omni hora | Geneawiki, blason de Montpellier |
| Devise | Paris | Fluctuat nec mergitur | paris.fr — **enfreint la règle 1** (tout le monde la connaît), gardé pour montrer l'objet |
| Cartel | `o-bourdalou` | urinoir de voyage pour les dames | question existante |
| Cartel | `o-kangri` | pot de braises porté sous le manteau | question existante |
| Plat | à la financière | crêtes et rognons de coq, quenelles, ris d'agneau, champignons, olives, truffe | Escoffier, *Guide culinaire* (ckbk) ; CooksInfo |
| Plat | lièvre à la royale | sept heures de cuisson jusqu'à l'effiloché, ail et échalote, sauce liée au sang | Couteaux, *Le Temps*, 29 nov. 1898 (Guide Michelin, Wikipédia) ; quantités à fixer sur Gallica |

Deux réserves relevées à l'écriture : les devises des grandes villes tombent
sous la règle 1 (le vivier jouable, ce sont les communes inconnues, 17 586
fiches sur armorialdefrance.fr), et une devise latine demande au faussaire
d'écrire en latin. Tranché par l'auteur le 22/12/2026 : plus de devise en latin.

Le carnet de voyage a trouvé son thème : « Coutumes du monde », ajouté le
25/11/2026.

Écarté : remèdes d'apothicaire (composition, vertus des remèdes de charlatan),
jugé drôle mais pas jouable par l'auteur (25/11/2026). Leçon : la partie cachée
doit laisser inventer, pas choisir dans une liste fermée (une maladie contre
une autre).
