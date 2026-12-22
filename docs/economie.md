# Économie : la mise et la vitrine

Validée par l'auteur le 08/12/2026, branchée le même jour (serveur :
`MISES`, `prix_place`, `PRIX_ACTES`, `BARON_DUELS` ; page : mêmes noms,
`PRIX_REMISE`, `PRIX_BARON`). Chiffres : `python tools/economie.py` (modèle et
hypothèses en tête du fichier). Les taux de dupes et le nombre de joueurs sont
supposés : à remplacer par les mesures (`choix.mise`, `stats.rendu`).

Demandes de l'auteur : un jeu calme et réfléchi (pas de chrono, pas de vies),
une mise qui apporte au jeu, une vitrine de faux qui devient le cœur de
l'économie, une place de plus qui coûte un vrai sacrifice et rapporte bien, et
une limite contre l'achat de crédits.

## La mise

| Palier | Juste | Dupé | Au faussaire |
|---|---|---|---|
| Je crois | +1 | 0 | +1 (la banque) |
| J'en suis sûr | +2 | −2 | +2 |
| Main au feu | +3 | −6 | +6 |

Seuils : « sûr » rapporte plus que « je crois » au-delà de 2 chances sur 3 de
voir juste, « main au feu » au-delà de 4 sur 5. Dire sa vraie confiance est la
meilleure stratégie. Sous 6 jetons, « main au feu » est grisé ; sous 2, « sûr ».

L'expert règle sa confiance sur le faux moyen, faute de savoir à quel faux il a
affaire. Un bon faux le rend sûr de lui et dans l'erreur : c'est ce qui le paie.

| Faux | Dupe | Expert, par duel | Faussaire, par duel |
|---|---|---|---|
| faible | 8 % | +2,34 | 0,16 |
| moyen | 21 % | +1,49 | 0,52 |
| bon | 38 % | +0,39 | 1,11 |

Revenu d'expert : 22 jetons par jour (15 lots, faux moyen).

## La vitrine

Un faux rapporte à chaque duel où il paraît. Ses duels sont limités par les
parties de sa question (chaque joueur la joue une fois), partagées entre ses
faux, Mr Halifax complétant jusqu'à 3 (`MELANGE`).

| Joueurs | Duels par faux et par jour, vitrines de 5 | de 10 |
|---|---|---|
| 50 | 0,38 | 0,38 |
| 200 | 1,54 | 1,50 |
| 1 000 | 3,00 | 1,50 |

Conséquences :

- Une vitrine plus grande que la moyenne prend des duels aux autres : quand
  tout le monde grandit, chaque faux paraît moins.
- À 50 joueurs, Mr Halifax prenait 2 duels sur 3 : la vitrine ne rapportait
  presque rien. Depuis le 22/12/2026, les faux de joueurs passent d'abord (`docs/conception.md`,
  « Le faux montré ») : 1,8 duel par faux et par jour au lieu de 0,4 (`tools/gameplay.py`).
  Le tableau ci-dessus et le retour des places datent d'avant : à recalculer avec de vraies mesures.
  Un baron (ci-dessous) écarte tout à fait Mr Halifax.
- La limite naturelle : on ne contrefait que ses lots authentifiés, un faux
  par question. L'argent n'achète pas de lots authentifiés.

### Places

5 places au départ ; la n-ième coûte 20 × 1,5^(n−6), arrondi à 5 ; 15 au plus.

| Place | Prix | En jours d'expertise | Retour, faux moyen | Retour, bon faux |
|---|---|---|---|---|
| 6 | 20 | 0,9 | 13 j | 6 j |
| 7 | 30 | 1,3 | 19 j | 9 j |
| 8 | 45 | 2,0 | 29 j | 13 j |
| 9 | 70 | 3,1 | 45 j | 21 j |
| 10 | 100 | 4,5 | 64 j | 30 j |
| 12 | 230 | 10,3 | 148 j | 69 j |
| 15 | 770 | 34,5 | 496 j | 231 j |

À 1 000 joueurs, vitrine moyenne de 5. Les premières places se remboursent en
une à deux semaines avec un bon faux ; au-delà de 10, le prix devient la limite.
Un faux moyen se rembourse deux fois moins vite : retoucher ou remplacer un
faux faible rapporte.

### Gestes

| Geste | Prix | Pourquoi |
|---|---|---|
| Nouveau faux | 10 | inchangé |
| Retoucher | 5 | inchangé |
| Ranger | 0 | payant, on garderait des faux morts pour ne pas payer |
| Remettre | 5 | une place reprise |
| Baron | 8, pour 10 duels | voir ci-dessous |

Les exemplaires et les rééditions disparaissent : la place devient la
ressource rare. Une jauge de dupes sur chaque faux (dupes sur duels) dit s'il
est grillé. Bascule des anciennes données : `docs/conception.md`, « Édition et
étal (remplacé) ».

### Le baron

Dans le jeu : « Mettre en avant · 10 duels » (10/12/2026 ; « Baron ×10 » n'était
pas clair). Le nom vient des compères du bonneteau, qui attirent les joueurs
([artefake.fr](https://artefake.fr/bonneteau)). Engager un baron (8 jetons) :
le faux passe avant Mr Halifax et les faux sans baron de sa question, pour ses
10 prochains duels. Un baron par faux, trois à la fois au plus.

Coût : 0,8 par duel. Un bon faux en rapporte 1,11 (gain), un moyen 0,52, un
faible 0,16 (perte). Le baron ne paie que sur un faux qui dupe déjà : le choix
se fait sur la jauge de dupes.

## Contre l'achat de crédits

- Prix des places en 1,5^n et plafond à 15.
- Vitrine bornée par les lots authentifiés, un faux par question.
- Trois barons à la fois au plus.
- Ne jamais vendre de jetons : vendre des lots en plus (`docs/conception.md`,
  « Modèle économique »).

## Écarté

Trois cartes par lot (une vraie, deux faux), comme au bonneteau : chaque faux
paraît deux fois plus, mais l'expert, moins sûr, mise moins, et chaque faux
rapporte deux fois moins par duel (0,27 au lieu de 0,51 pour un faux moyen).
Rien de gagné pour la vitrine ; l'expert perd un tiers de son revenu.
