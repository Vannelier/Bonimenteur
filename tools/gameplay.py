"""Mesures de l'audit de gameplay (docs/audit-gameplay.md) : indices de forme qui trahissent la
vraie, activité d'une vitrine, choix du faux montré, épuisement des thèmes, première journée.
Modèles : les hypothèses sont écrites à chaque fonction. Seul REEL vient des vrais joueurs.

    python tools/gameplay.py
"""
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
QUESTIONS = json.loads((RACINE / "data" / "questions.json").read_text())
FAUX = defaultdict(list)
for _f in json.loads((RACINE / "data" / "faux-de-depart.json").read_text()):
    FAUX[_f["mot"]].append(_f["texte"])
THEMES = defaultdict(list)
for _k, _q in QUESTIONS.items():
    THEMES[_q.get("type", "definition")].append(_k)
DUELS = 15                 # TOTAL
REEL = 0.42               # dupes sur duels, 85 sur 202 (/api/etat du site, 22/12/2026, 6 joueurs)
DUPE = 0.21                # faux moyen (tools/economie.py)


def indices():
    """Part des duels gagnés, face à Mr Halifax, en choisissant toujours la réponse la plus longue
    ou celle qui a le plus de virgules (égalité : une chance sur deux). Hasard : 50 %."""
    def reussite(mots, note):
        pts = [1 if a > b else 0.5 if a == b else 0 for m in mots for f in FAUX[m]
               for a, b in [(note(QUESTIONS[m]["vraie"]), note(f))]]
        return sum(pts) / len(pts)
    print("Indices de forme (questions, « la plus longue », « le plus de virgules ») :")
    for t, mots in sorted(THEMES.items(), key=lambda x: -reussite(x[1], len)):
        print(f"  {t:14}{len(mots):4}  {reussite(mots, len):4.0%}  {reussite(mots, lambda s: s.count(',')):4.0%}")
    print(f"  {'ensemble':14}{len(QUESTIONS):4}  {reussite(QUESTIONS, len):4.0%}")


def vitrine(joueurs, regle, jours=10, r=None):
    """Duels par jour d'une vitrine de 5 faux moyens. Chacun joue 15 questions par jour, thèmes en
    rotation. « tirage » : règle d'avant le 22/12/2026 (question au hasard, faux au hasard parmi 3, Mr Halifax en
    complément). « priorite » : dans le thème, d'abord une question qui a un faux de joueur, et ce faux
    2 fois sur 3 (Mr Halifax sinon : un faux seul n'est pas servi à tout le monde). Personne ne part."""
    r = r or random.Random(4)
    ids, faux = list(QUESTIONS), defaultdict(list)
    for j in range(joueurs):
        for m in r.sample(ids, 5):
            faux[m].append(j)
    joues, duels = [set() for _ in range(joueurs)], 0
    for _ in range(jours):
        for j in range(joueurs):
            tour = []
            for _ in range(DUELS):
                if not tour:
                    tour = r.sample(list(THEMES), len(THEMES))
                dispo = []
                while not dispo:
                    if not tour:
                        tour = r.sample(list(THEMES), len(THEMES))
                    dispo = [m for m in THEMES[tour.pop()] if m not in joues[j] and j not in faux[m]]
                avec = [m for m in dispo if faux[m]]
                m = r.choice(avec if regle == "priorite" and avec else dispo)
                joues[j].add(m)
                n = len(faux[m])
                duels += bool(n) and r.random() < (max(2, n) / 3 if regle == "priorite" else n / 3)
    return duels / joueurs / jours


def faux_montre(regle, duels=100, n=5, essais=2000):
    """5 faux de joueurs sur une question (règle qui ne joue qu'à partir de 3, MELANGE) : part des
    duels du plus montré, part des 3 moins montrés."""
    r, tete, queue = random.Random(1), 0, 0
    for _ in range(essais):
        p = [min(max(r.gauss(0.30, 0.12), 0.05), 0.7) for _ in range(n)]
        pris, dem = [0] * n, [0] * n
        for _ in range(duels):
            taux = [(pris[i] + 1) / (pris[i] + dem[i] + 3) for i in range(n)]
            neufs = [i for i in range(n) if pris[i] + dem[i] < 3]
            if regle == "poids":
                i = r.choices(range(n), taux)[0]
            elif neufs and r.random() < 0.4:
                i = r.choice(neufs)
            else:
                i = taux.index(max(taux))
            if r.random() < p[i]:
                pris[i] += 1
            else:
                dem[i] += 1
        vus = sorted((a + b for a, b in zip(pris, dem)), reverse=True)
        tete, queue = tete + vus[0] / duels, queue + sum(vus[2:]) / duels
    return tete / essais, queue / essais


def themes_epuises():
    """Jour où un joueur assidu a vu la dernière question de chaque thème (rotation à parts égales)."""
    r, reste, tour, fin, d = random.Random(1), Counter({t: len(m) for t, m in THEMES.items()}), [], {}, 0
    while sum(reste.values()):
        if not tour:
            tour = r.sample(list(THEMES), len(THEMES))
        t = tour.pop()
        if reste[t]:
            reste[t], d = reste[t] - 1, d + 1
            if not reste[t]:
                fin[t] = math.ceil(d / DUELS)
    return fin


def debut(jours, mu, essais=3000):
    """Joueur qui voit juste 79 % du temps (mu 0,8, tools/economie.py) ou 58 % (mu 0,2, REEL), mise selon sa confiance et crée un faux dès qu'il peut,
    sans rien toucher de ses faux : faux créés, part des bonnes réponses où « Créer un faux » est grisé."""
    r, crees, grises, bonnes = random.Random(2), 0, 0, 0
    for _ in range(essais):
        s, n = 20, 0
        for _ in range(jours * DUELS):
            x = r.gauss(mu, 1)
            c = 1 / (1 + math.exp(-2 * mu * abs(x)))
            g, p = (3, 6) if c > 0.8 and s >= 6 else (2, 2) if c > 2 / 3 and s >= 2 else (1, 0)
            if x <= 0:
                s -= p
                continue
            s, bonnes = s + g, bonnes + 1
            if n < 5 and s >= 10:
                s, n = s - 10, n + 1
            else:
                grises += 1
        crees += n
    return crees / essais, grises / bonnes


if __name__ == "__main__":
    indices()
    print("\nVitrine de 5 faux moyens : duels par jour, dupes par jour, jours sans aucune dupe (faux moyen ; taux réel)")
    for n in (10, 25, 50, 200):
        for regle in ("tirage", "priorite"):
            d = vitrine(n, regle, jours=5 if n == 200 else 10)
            print(f"  {n:4} joueurs  {regle:9} {d:5.1f}  {d * DUPE:4.1f}  {math.exp(-d * DUPE):4.0%} ; {d * REEL:4.1f}  {math.exp(-d * REEL):4.0%}")
    print("\nCinq faux de joueurs sur une question, 100 duels : part du plus montré, des 3 moins montrés")
    for regle in ("actuelle", "poids"):
        print("  {:9} {:.0%}  {:.0%}".format(regle, *faux_montre(regle)))
    print("\nThèmes épuisés (jour) :", ", ".join(f"{t} {j}" for t, j in themes_epuises().items()))
    print("\nDébut : faux créés, bonnes réponses où « Créer un faux » est grisé")
    for nom, mu in (("79 % juste", 0.8), ("58 % juste", 0.2)):
        for j in (1, 3, 7):
            print("  {}, {} j : {:.1f}  {:.0%}".format(nom, j, *debut(j, mu)))
