"""Économie de la mise et de la vitrine : modèle chiffré (docs/economie.md).

Branché dans le jeu le 08/12/2026 (app/main.py : MISES, prix_place). Hypothèses en
tête, à remplacer par les mesures réelles (taux de dupes par faux, joueurs actifs) :
la base garde la mise de chaque duel (choix.mise) et le rendu de chaque faux (stats.rendu).

    python tools/economie.py
"""
import math
import random

# Mise à trois paliers : (gain si juste, perte si dupé). Seuils où l'on change de
# palier : 2/3 (Je crois -> J'en suis sûr) et 4/5 (-> Main au feu).
PALIERS = {"je crois": (1, 0), "sûr": (2, 2), "main au feu": (3, 6)}
SEUILS = (2 / 3, 4 / 5)

# Modèle de signal : l'expert lit un indice s ~ N(mu, 1) ; s > 0, il choisit la vraie.
# Il règle sa confiance sur le faux moyen (MU_MOYEN), faute de savoir à quel faux il a
# affaire : un bon faux (mu bas) le rend sûr de lui et dans l'erreur.
MU_MOYEN = 0.8
FAUX = {"faible": 1.4, "moyen": 0.8, "bon": 0.3}

Q, L = 650, 15          # questions, lots par jour (TOTAL)
MELANGE = 3             # Mr Halifax complète jusqu'à 3 faux par question


def palier(c):
    return "main au feu" if c > SEUILS[1] else "sûr" if c > SEUILS[0] else "je crois"


def duels(mu, n=200_000, graine=3):
    """Gain moyen de l'expert et du faussaire par duel, contre un faux de force mu."""
    r = random.Random(graine)
    expert = faussaire = dupes = 0
    for _ in range(n):
        s = r.gauss(mu, 1)
        c = 1 / (1 + math.exp(-2 * MU_MOYEN * abs(s)))
        gain, perte = PALIERS[palier(c)]
        if s > 0:
            expert += gain
        else:
            expert -= perte
            faussaire += perte or 1          # « Je crois » dupé : la banque paie 1
            dupes += 1
    return expert / n, faussaire / n, dupes / n


def duels_par_faux(joueurs, vitrine):
    """Duels par jour d'un faux de joueur : parties de sa question partagées entre ses faux."""
    parties = joueurs * L / Q
    faux = joueurs * vitrine / Q
    return parties / max(MELANGE, faux)


def prix_place(n, base=5, premier=20, raison=1.5):
    """Prix de la n-ième place de vitrine (la première payante est base + 1)."""
    return round(premier * raison ** (n - base - 1) / 5) * 5


if __name__ == "__main__":
    print("Par duel, selon la force du faux (experts réglés sur le faux moyen) :")
    rev = {}
    for nom, mu in FAUX.items():
        e, f, d = duels(mu)
        rev[nom] = f
        print(f"  {nom:7} dupe {d:4.0%}   expert {e:+.2f}   faussaire {f:.2f}")
    expert_jour = duels(FAUX["moyen"])[0] * L
    print(f"\nRevenu d'expert : {expert_jour:.0f} jetons par jour (15 lots, faux moyen)")

    print("\nDuels par faux et par jour :")
    for j in (50, 200, 1000):
        print(f"  {j:5} joueurs : vitrines de 5 -> {duels_par_faux(j, 5):.2f}, de 10 -> {duels_par_faux(j, 10):.2f}")

    print("\nPlaces : prix, en jours d'expertise, et retour (jours) d'un faux moyen / bon,")
    print("à 1 000 joueurs, vitrine moyenne de 5 :")
    dj = duels_par_faux(1000, 5)
    for n in range(6, 16):
        p = prix_place(n)
        print(f"  place {n:2} : {p:4} jetons = {p / expert_jour:4.1f} j   retour {p / (dj * rev['moyen']):5.0f} j / {p / (dj * rev['bon']):4.0f} j")

    print("\nBaron (8 jetons, 10 duels prioritaires) : 0,8 par duel contre", end=" ")
    print(", ".join(f"{k} {v:.2f}" for k, v in rev.items()))
