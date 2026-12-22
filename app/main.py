"""Serveur de Bonimenteur : la page du prototype et la base partagée qui la fait vivre.

La page (prototype/index.html) a été écrite pour la base des artifacts claude.ai
(window.claude). Hors de claude.ai, prototype/serveur.js lui fournit la même
interface, branchée sur l'API ci-dessous. Le serveur garde la main sur ce qui
compte : l'identité du joueur (cookie posé par lui), l'auteur d'un faux, le gain
d'un duel, le prix d'un faux et le solde d'écus.

Données : SQLite dans BONIMENTEUR_DATA_DIR, à défaut le volume Railway
(RAILWAY_VOLUME_MOUNT_PATH), puis var/ en local. Questions et faux de départ :
data/ du dépôt, lus au démarrage.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from datetime import datetime, time as heure, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import unicodedata
from collections import defaultdict, deque

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import sauvegarde as garde
from app.pseudos import NAME_FALLBACK, is_offensive_name

RACINE = Path(__file__).resolve().parent.parent
PAGE = RACINE / "prototype"
DONNEES = Path(os.environ.get("BONIMENTEUR_DATA_DIR")
               or os.environ.get("RAILWAY_VOLUME_MOUNT_PATH")
               or RACINE / "var")

# Règles reprises de la page (prototype/index.html, en tête du script ; docs/conception.md).
ECUS_DEPART = 20          # de quoi poser un faux en direct (15) dès la première partie
# Ration du jour : 15 duels par jour, heure de Paris (TOTAL dans la page ; docs/conception.md).
RATION = 15
# Coupée pour les essais (23/11/2026), rallumée pour le lancement (décision de l'auteur, 27/11/2026) :
# sans elle, un joueur épuise en quelques soirées les 650 questions, jouées une fois pour toutes.
# Même réglage dans la page (RATION_ACTIVE).
RATION_ACTIVE = True
PARIS = ZoneInfo("Europe/Paris")
PRIX = {10, 15}            # PRIX_PIEGE ; 15 : l'ancien prix « en direct », avant le 10/12/2026
# La mise (décidée le 08/12/2026, docs/economie.md, « La mise ») : palier -> (juste, dupé, au faussaire).
# « Sûr » paie mieux que « je crois » au-delà de 2 chances sur 3, « main au feu » au-delà de 4 sur 5.
MISES = {1: (1, 0, 1), 2: (2, -2, 2), 3: (3, -6, 6)}
# La vitrine (docs/economie.md, « La vitrine ») : 5 places au départ, 15 au plus ; la n-ième coûte
# 20 × 1,5^(n−6), arrondi à 5 (20, 30, 45, 70, 100…). Plus d'exemplaires ni de rééditions.
ETAL, ETAL_MAX = 5, 15
PRIX_ACTES = {"place": None, "retouche": 5, "retrait": 0, "remise": 5, "baron": 8, "suppression": 0, "cote": 0, "oubli": 0}
# Le faux se crée à la volée, juste après la vraie trouvée (10/12/2026) ; à court d'écus ou de places,
# on met la question de côté (« cote », gratuit) pour la falsifier plus tard, COTE_MAX à la fois.
COTE_MAX = 3
ACTES_DE_QUESTION = {"cote", "oubli"}
# Le baron (docs/economie.md) : 8 jetons, le faux passe avant Mr Halifax et les faux sans baron de
# sa question pour ses 10 prochains duels ; un par faux, trois à la fois au plus.
BARON_DUELS, BARONS_MAX = 10, 3


def prix_place(n: int) -> int:
    """Prix de la n-ième place de la vitrine (tools/economie.py, prix_place)."""
    return int(20 * 1.5 ** (n - 6) / 5 + 0.5) * 5
CONTEST_MIN = 2            # contestations qui retirent un faux du marché (CONTEST_MIN de la page)
PSEUDO_MIN, PSEUDO_MAX = 2, 16   # PSEUDO_MAX de la page : la signature tient sur une ligne de pièce
TEXTE_MAX = 200            # au-dessus des maximums par famille de la page (40 à 120)
COOKIE = "bm_joueur"
COOKIE_AGE = 400 * 24 * 3600   # plafond des navigateurs (Chrome : 400 jours)
IDENTIFIANT = re.compile(r"^j_[A-Za-z0-9_-]{22}$")

QUESTIONS = json.loads((RACINE / "data" / "questions.json").read_text())
FAUX_DE_DEPART = [{**f, "auteur": "truffe", "cree": 0} for f in json.loads((RACINE / "data" / "faux-de-depart.json").read_text())]

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
# Compression : un paquet de l'arbitre (prototype/proches/) passe d'environ 0,3 Mo à 0,08 Mo ; l'ancien
# proches.json d'un bloc, de 2,7 Mo à 0,6 Mo (audit du 23/11/2026, docs/audit.md).
app.add_middleware(GZipMiddleware, minimum_size=1000)
# Un seul accès à la fois à la connexion SQLite, partagée entre les fils de FastAPI : sans ce
# verrou, lectures et écritures de fils différents pouvaient se croiser (audit du 23/11/2026).
_verrou = threading.RLock()

# Limites de débit par adresse IP, en mémoire (comme les trois autres jeux) : identités neuves
# (chaque cookie neuf reçoit 20 écus de départ) et écritures.
LIMITES = {"identite": (20, 3600), "ecriture": (60, 60)}   # (nombre, fenêtre en secondes)
_compteurs: dict = defaultdict(deque)


def _ip(request: Request) -> str:
    """Adresse du joueur : X-Real-IP, posé par le bord de Railway (docs.railway.com, « Public
    Networking > Specs & Limits »). Le premier élément de X-Forwarded-For, lu avant le 10/12/2026,
    vient du client : en le changeant à chaque requête, on passait toutes les limites (LIMITES)."""
    return request.headers.get("x-real-ip", "").strip() or (request.client.host if request.client else "?")


def _limiter(request: Request, sorte: str):
    n, fenetre = LIMITES[sorte]
    q, now = _compteurs[(sorte, _ip(request))], time.monotonic()
    while q and now - q[0] > fenetre:
        q.popleft()
    if len(q) >= n:
        raise HTTPException(429, "trop de requêtes")
    q.append(now)


def _base():
    DONNEES.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DONNEES / "bonimenteur.db", check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS faux (id TEXT PRIMARY KEY, mot TEXT NOT NULL, texte TEXT NOT NULL,
            auteur TEXT NOT NULL, cree INTEGER NOT NULL, prix INTEGER NOT NULL, UNIQUE (mot, auteur));
        CREATE TABLE IF NOT EXISTS choix (id TEXT PRIMARY KEY, mot TEXT NOT NULL, montres TEXT NOT NULL,
            ordre TEXT NOT NULL, erreur INTEGER NOT NULL, gain INTEGER NOT NULL, joueur TEXT NOT NULL, t INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS choix_joueur ON choix (joueur);
        CREATE TABLE IF NOT EXISTS contestations (piege TEXT NOT NULL, joueur TEXT NOT NULL, mot TEXT NOT NULL,
            t INTEGER NOT NULL, PRIMARY KEY (piege, joueur));
        CREATE TABLE IF NOT EXISTS signalements (id INTEGER PRIMARY KEY AUTOINCREMENT, mot TEXT, raison TEXT,
            pieges TEXT, joueur TEXT, t INTEGER);
        CREATE TABLE IF NOT EXISTS joueurs (id TEXT PRIMARY KEY, pseudo TEXT NOT NULL, t INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS defis (code TEXT PRIMARY KEY, auteur TEXT NOT NULL, t INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS faux_auteur ON faux (auteur);
        CREATE TABLE IF NOT EXISTS actes (id INTEGER PRIMARY KEY AUTOINCREMENT, joueur TEXT NOT NULL,
            sorte TEXT NOT NULL, faux TEXT, prix INTEGER NOT NULL, texte TEXT, categorie TEXT,
            base_pris INTEGER, base_dem INTEGER, t INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS actes_joueur ON actes (joueur);
        CREATE TABLE IF NOT EXISTS donnes (joueur TEXT NOT NULL, mot TEXT NOT NULL, piege TEXT NOT NULL,
            vrai INTEGER NOT NULL, t INTEGER NOT NULL, PRIMARY KEY (joueur, mot));
        CREATE TABLE IF NOT EXISTS stats (faux TEXT PRIMARY KEY, vu INTEGER NOT NULL DEFAULT 0,
            pris INTEGER NOT NULL DEFAULT 0, demasque INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS migrations (nom TEXT PRIMARY KEY, t INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS evenements (type TEXT NOT NULL, ou TEXT, t INTEGER NOT NULL);
    """)
    # La mise (08/12/2026) : palier du duel, et ce que chaque faux a rapporté à son auteur (1, 2 ou 6
    # par dupe selon la mise) ; avant, toujours 1. Le vu du faux au moment d'engager un baron.
    for table, col, defaut in (("choix", "mise", "1"), ("stats", "rendu", "0"), ("actes", "base_vu", "NULL"), ("actes", "mot", "NULL")):
        if col not in {r[1] for r in c.execute(f"PRAGMA table_info({table})")}:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {'TEXT' if col == 'mot' else 'INTEGER'}" + (f" NOT NULL DEFAULT {defaut}" if defaut != "NULL" else ""))
            if (table, col) == ("stats", "rendu"):
                c.execute("UPDATE stats SET rendu = pris")
    # Catégorie grammaticale du faux (définitions), ajoutée le 23/11/2026.
    if "categorie" not in {r[1] for r in c.execute("PRAGMA table_info(faux)")}:
        c.execute("ALTER TABLE faux ADD COLUMN categorie TEXT")
    # Compteurs par faux (ajoutés le 23/11/2026) : reconstruits une fois depuis les duels existants.
    if not c.execute("SELECT 1 FROM stats LIMIT 1").fetchone():
        for r in c.execute("SELECT montres, ordre, erreur, mise FROM choix").fetchall():
            _compter(c, json.loads(r["montres"]), json.loads(r["ordre"]), bool(r["erreur"]), r["mise"])
        c.commit()
    _migrer_vitrine(c)
    return c


def _migrer_vitrine(c):
    """Passage des éditions à la vitrine (08/12/2026), une fois : un faux épuisé sous l'ancienne
    règle (10 exemplaires vendus ou saisis depuis sa dernière réédition) est rangé ; puis chaque
    joueur reçoit, sans frais, les places qu'il faut pour garder en vente ce qui l'était."""
    if c.execute("SELECT 1 FROM migrations WHERE nom = 'vitrine'").fetchone():
        return
    t = int(time.time() * 1000)
    ranges = {}
    for f in c.execute("SELECT f.id, f.auteur, COALESCE(s.pris, 0) AS pris, COALESCE(s.demasque, 0) AS dem "
                       "FROM faux f LEFT JOIN stats s ON s.faux = f.id").fetchall():
        base, range_ = (0, 0), False
        for a in c.execute("SELECT sorte, base_pris, base_dem FROM actes WHERE faux = ? ORDER BY id", (f["id"],)):
            if a["sorte"] == "reedition":
                base, range_ = (a["base_pris"] or 0, a["base_dem"] or 0), False
            elif a["sorte"] in ("retrait", "remise"):
                range_ = a["sorte"] == "retrait"
        if not range_ and (f["pris"] - base[0]) + (f["dem"] - base[1]) >= 10:
            c.execute("INSERT INTO actes (joueur, sorte, faux, prix, t) VALUES (?, 'retrait', ?, 0, ?)", (f["auteur"], f["id"], t))
            range_ = True
        ranges.setdefault(f["auteur"], []).append(range_)
    for auteur, rs in ranges.items():
        achetees = c.execute("SELECT COUNT(*) FROM actes WHERE joueur = ? AND sorte = 'place'", (auteur,)).fetchone()[0]
        manque = min(rs.count(False), ETAL_MAX) - ETAL - achetees
        for _ in range(max(manque, 0)):
            c.execute("INSERT INTO actes (joueur, sorte, prix, t) VALUES (?, 'place', 0, ?)", (auteur, t))
    c.execute("INSERT INTO migrations VALUES ('vitrine', ?)", (t,))
    c.commit()


def _compter(c, montres, ordre, erreur, mise=1):
    """Un duel joué : chaque faux montré est vu ; démasqué s'il est dans « ordre », sinon pris
    si le joueur s'est trompé (même règle que index() dans la page), et il rapporte à son
    auteur selon la mise du joueur (MISES)."""
    for f in montres:
        dem, pris = int(f in ordre), int(erreur and f not in ordre)
        c.execute("INSERT INTO stats (faux, vu, pris, demasque, rendu) VALUES (?, 1, ?, ?, ?) ON CONFLICT (faux) DO UPDATE "
                  "SET vu = vu + 1, pris = pris + excluded.pris, demasque = demasque + excluded.demasque, "
                  "rendu = rendu + excluded.rendu", (f, pris, dem, pris * MISES.get(mise, MISES[1])[2]))


garde.restaurer_au_demarrage(DONNEES, os.environ.get("RESTAURER", "").strip())   # docs/sauvegarde.md
db = _base()


def _sel() -> bytes:
    """Clé secrète du serveur, tirée une fois et gardée avec la base : elle sert à dériver
    l'identifiant public d'un joueur (_public) de son identifiant secret (le cookie)."""
    f = DONNEES / "sel"
    if not f.exists():
        f.write_text(secrets.token_hex(32))
    return bytes.fromhex(f.read_text().strip())


SEL = _sel()


def _public(j: str) -> str:
    """Identifiant public d'un joueur, seul montré aux autres (auteur d'un faux, classements,
    pseudos). Avant le 10/12/2026, l'API montrait la valeur même du cookie : la copier dans son
    navigateur suffisait à jouer, dépenser et supprimer à la place d'un autre."""
    if not IDENTIFIANT.match(j or ""):
        return j
    return "p_" + base64.urlsafe_b64encode(hmac.new(SEL, j.encode(), hashlib.sha256).digest())[:22].decode()


def _ms():
    return int(time.time() * 1000)


def _joueur(request: Request, response: Response | None = None) -> str:
    """Identifiant du joueur, posé par le serveur dans un cookie HttpOnly (Safari efface au
    bout de 7 jours ce qu'un script écrit, pas un cookie posé par le serveur)."""
    j = request.cookies.get(COOKIE, "")
    if IDENTIFIANT.match(j):
        return j
    if response is None:
        raise HTTPException(401, "joueur inconnu")
    _limiter(request, "identite")
    j = "j_" + secrets.token_urlsafe(16)[:22]
    _poser_cookie(request, response, j)
    return j


def _plat(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def _tous_les_faux():
    """Les faux des questions en jeu : ceux d'une question retirée des données sortent du jeu avec elle."""
    return FAUX_DE_DEPART + [dict(r) for r in db.execute("SELECT * FROM faux") if r["mot"] in QUESTIONS]


def _minuit_ms() -> int:
    """Début du jour à Paris, en millisecondes."""
    debut = datetime.combine(datetime.now(PARIS).date(), heure(0), tzinfo=PARIS)
    return int(debut.timestamp() * 1000)


def _joues_aujourdhui(joueur: str) -> int:
    return db.execute("SELECT COUNT(*) FROM choix WHERE joueur = ? AND t >= ?", (joueur, _minuit_ms())).fetchone()[0]


def _lundi_ms(semaines_avant: int = 0) -> int:
    """Lundi 0 h (Paris) de la semaine en cours, ou d'une semaine passée : le classement des
    faussaires repart de zéro chaque lundi, comme ceux des trois autres jeux."""
    jour = datetime.now(PARIS).date()
    lundi = jour - timedelta(days=jour.weekday(), weeks=semaines_avant)
    return int(datetime.combine(lundi, heure(0), tzinfo=PARIS).timestamp() * 1000)


def _piegeurs(debut: int, fin: int | None = None) -> list[dict]:
    """Classement des faussaires : joueurs dupés par leurs faux entre debut et fin (même règle
    que _compter : un faux montré, pas démasqué, à un joueur qui s'est trompé). Les faux de
    Mr Halifax ne comptent pas."""
    auteurs = {f["id"]: f["auteur"] for f in db.execute("SELECT id, auteur FROM faux")}
    n: dict = defaultdict(int)
    for c in db.execute("SELECT montres, ordre, joueur FROM choix WHERE erreur = 1 AND t >= ? AND t < ?",
                        (debut, fin or 2**62)):
        ordre = json.loads(c["ordre"])
        for f in json.loads(c["montres"]):
            a = auteurs.get(f)
            if a and a != c["joueur"] and f not in ordre:
                n[a] += 1
    return [{"id": a, "n": v} for a, v in sorted(n.items(), key=lambda x: (-x[1], x[0]))]


def _experts(debut: int, fin: int | None = None) -> list[dict]:
    """Classement des experts : pièces authentifiées (expertises justes) entre debut et fin."""
    lignes = db.execute("SELECT joueur, COUNT(*) AS n FROM choix WHERE erreur = 0 AND t >= ? AND t < ? "
                        "GROUP BY joueur ORDER BY n DESC, joueur", (debut, fin or 2**62))
    return [{"id": l["joueur"], "n": l["n"]} for l in lignes]


PALIERS = (10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000)   # jauge des joueurs, comme les trois autres jeux


def _communaute() -> dict:
    n = db.execute("SELECT COUNT(DISTINCT joueur) FROM choix").fetchone()[0]
    return {"joueurs": n, "objectif": next((p for p in PALIERS if p > n), n + 1)}


# Classements recalculés au plus toutes les 30 s : chaque page relit l'état toutes les 20 s, et le
# calcul (tous les duels de la semaine) prenait 100 ms sur 2 000 joueurs et 60 000 duels, sous le
# verrou de la base (mesure du 10/12/2026). Assez pour saturer le serveur à 200 joueurs en ligne.
CLASSEMENT_S = 30
_cache_classement: dict = {}


def _classement(j: str) -> dict:
    """Deux classements de la semaine (demande de l'auteur, 25/11/2026) : les experts (pièces
    authentifiées) et les faussaires (joueurs dupés). Pour chacun : les 20 premiers, le premier
    de la semaine passée et la place du joueur. Identifiants publics (_public)."""
    lundi, maintenant = _lundi_ms(), time.monotonic()
    if _cache_classement.get("cle") != lundi or maintenant - _cache_classement.get("t", -1e9) > CLASSEMENT_S:
        _cache_classement.update(cle=lundi, t=maintenant, listes={
            nom: (compter(lundi), compter(_lundi_ms(1), lundi)) for nom, compter in (("experts", _experts), ("faussaires", _piegeurs))})

    def un(semaine, passee):
        moi = next(({"rang": i + 1, "n": r["n"]} for i, r in enumerate(semaine) if r["id"] == j), None)
        return {"semaine": [{"id": _public(r["id"]), "n": r["n"]} for r in semaine[:20]],
                "passee": {"id": _public(passee[0]["id"]), "n": passee[0]["n"]} if passee else None, "moi": moi}
    return {nom: un(*l) for nom, l in _cache_classement["listes"].items()}


def _solde(joueur: str) -> int:
    gagnes = db.execute("SELECT COALESCE(SUM(gain), 0) FROM choix WHERE joueur = ?", (joueur,)).fetchone()[0]
    # Question retirée des données (22/12/2026, devises latines) : son faux ne compte plus, ni prix ni
    # gains, comme dans la page, qui ne le reçoit plus : son auteur retrouve ses écus et sa place.
    siens = [r for r in db.execute("SELECT f.mot, f.prix, COALESCE(s.rendu, 0) AS rendu FROM faux f "
                                   "LEFT JOIN stats s ON s.faux = f.id WHERE f.auteur = ?", (joueur,)) if r["mot"] in QUESTIONS]
    prix, victimes = sum(r["prix"] for r in siens), sum(r["rendu"] for r in siens)
    actes = db.execute("SELECT COALESCE(SUM(prix), 0) FROM actes WHERE joueur = ?", (joueur,)).fetchone()[0]
    return ECUS_DEPART + gagnes + victimes - prix - actes


def _situation(fid: str) -> dict:
    """Où en est un faux de joueur (même règle que index() dans la page) : rangé par son auteur,
    retiré par contestation, baron en cours (duels qui lui restent)."""
    s = db.execute("SELECT vu FROM stats WHERE faux = ?", (fid,)).fetchone()
    vu, range_, baron, supprime = (s["vu"] if s else 0), False, 0, False
    for a in db.execute("SELECT sorte, base_vu FROM actes WHERE faux = ? AND sorte IN ('retrait', 'remise', 'baron', 'suppression') ORDER BY id", (fid,)):
        if a["sorte"] == "suppression":
            supprime = True
        elif a["sorte"] == "baron":
            baron = max(BARON_DUELS - (vu - (a["base_vu"] or 0)), 0)
        else:
            range_ = a["sorte"] == "retrait"
    conteste = db.execute("SELECT COUNT(*) FROM contestations WHERE piege = ?", (fid,)).fetchone()[0] >= CONTEST_MIN
    return {"vu": vu, "range": range_, "conteste": conteste, "baron": baron, "supprime": supprime,
            "en_vente": not (range_ or conteste or supprime)}


def _de_cote(joueur: str) -> list:
    """Questions que le joueur a mises de côté et pas encore falsifiées (ni oubliées)."""
    etat = {}
    for a in db.execute("SELECT sorte, mot FROM actes WHERE joueur = ? AND sorte IN ('cote', 'oubli') ORDER BY id", (joueur,)):
        etat[a["mot"]] = a["sorte"] == "cote"
    faits = {r[0] for r in db.execute("SELECT mot FROM faux WHERE auteur = ?", (joueur,))}
    return [m for m, c in etat.items() if c and m not in faits and m in QUESTIONS]


def _places(joueur: str) -> tuple[int, int]:
    """(faux en vente, places de la vitrine) du joueur."""
    ids = [r["id"] for r in db.execute("SELECT id, mot FROM faux WHERE auteur = ?", (joueur,)) if r["mot"] in QUESTIONS]
    places = ETAL + db.execute("SELECT COUNT(*) FROM actes WHERE joueur = ? AND sorte = 'place'", (joueur,)).fetchone()[0]
    return sum(_situation(f)["en_vente"] for f in ids), places


def _poser_cookie(request: Request, response: Response, j: str):
    response.set_cookie(COOKIE, j, max_age=COOKIE_AGE, httponly=True, samesite="lax",
                        secure=request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https")


@app.get("/api/moi")
def moi(request: Request, response: Response):
    j = _joueur(request, response)
    # Cookie renouvelé à chaque visite : sans ça, il expirait 400 jours après la première, partie perdue.
    _poser_cookie(request, response, j)
    with _verrou:
        return {"id": _public(j), "solde": _solde(j), "ration": RATION - _joues_aujourdhui(j)}


@app.get("/api/sauvegarde")
def sauvegarde(request: Request):
    """Lien de reprise : ouvert sur un autre appareil (ou après avoir effacé ses cookies), il y
    remet la partie. C'est la clé du joueur : la page ne le montre qu'à sa demande."""
    j = _joueur(request)
    return {"lien": str(request.base_url).rstrip("/") + "/reprendre?cle=" + j}


@app.get("/reprendre")
def reprendre(request: Request, cle: str = ""):
    _limiter(request, "identite")
    r = RedirectResponse("/", status_code=303)
    if IDENTIFIANT.match(cle):
        _poser_cookie(request, r, cle)
    return r


@app.get("/api/etat")
def etat(request: Request, defi: str = ""):
    """Ce que la page lit : questions, faux, compteurs par faux, contestations, pseudos, et
    seulement les duels qui concernent le joueur (les siens, et ceux où l'un de ses faux a
    trompé quelqu'un : « Tes faux ont trouvé preneur »). Avant le 23/11/2026, tous les duels de
    tous les joueurs repartaient toutes les 20 s (audit, docs/audit.md)."""
    j = request.cookies.get(COOKIE, "")
    with _verrou:
        return _etat(j if IDENTIFIANT.match(j) else "", defi)


def _questions_vues_par(j: str, joues: set) -> dict:
    """Les questions, sans la vraie réponse de celles que le joueur n'a pas jouées : le duel
    se distribue et se juge ici (/api/donne, /api/choix). Avant le 27/11/2026, la page recevait
    toutes les vraies réponses et déclarait elle-même le verdict (docs/audit.md)."""
    return {k: (q if k in joues else {c: v for c, v in q.items() if c not in ("vraie", "source")})
            for k, q in QUESTIONS.items()}


def _faux_vus_par(j: str, joues: set) -> list:
    """Les faux, sans le texte de ceux d'autrui sur les questions que le joueur n'a pas jouées :
    sinon la vraie se devinait en retirant les textes connus des deux pièces du duel."""
    return [{**(f if (f["mot"] in joues or f["auteur"] == j) else {c: v for c, v in f.items() if c not in ("texte", "categorie")}),
             "auteur": _public(f["auteur"])} for f in _tous_les_faux()]


def _etat(j: str, defi: str = ""):
    lignes = db.execute("SELECT * FROM choix WHERE joueur = ? OR erreur = 1 AND EXISTS (SELECT 1 FROM faux f "
                        "WHERE f.auteur = ? AND instr(choix.montres, '\"' || f.id || '\"') > 0)", (j, j)).fetchall()
    choix = [{**dict(r), "montres": json.loads(r["montres"]), "ordre": json.loads(r["ordre"]),
              "erreur": bool(r["erreur"]), "joueur": _public(r["joueur"])} for r in lignes]
    stats = {r["faux"]: [r["vu"], r["pris"], r["demasque"], r["rendu"]] for r in db.execute("SELECT * FROM stats")}
    joues = {r[0] for r in db.execute("SELECT mot FROM choix WHERE joueur = ?", (j,))}
    return {
        "stats": stats,
        "mots": _questions_vues_par(j, joues),
        "pieges": _faux_vus_par(j, joues),
        "choix": choix,
        "contestations": [{**dict(r), "joueur": _public(r["joueur"])} for r in db.execute("SELECT piege, joueur, mot, t FROM contestations")],
        # Actes des faussaires (rangements, places, barons) : la page en tire l'état de chaque faux.
        # Les textes des retouches sont déjà dans les faux.
        "actes": [{"joueur": _public(r["joueur"]), "sorte": r["sorte"], "faux": r["faux"], "prix": r["prix"], "t": r["t"],
                   **({"vu0": r["base_vu"] or 0} if r["sorte"] == "baron" else {}),
                   **({"mot": r["mot"]} if r["sorte"] in ACTES_DE_QUESTION else {})}
                  for r in db.execute("SELECT * FROM actes WHERE sorte != 'retouche' AND sorte NOT IN ('cote', 'oubli') "
                                      "OR joueur = ? ORDER BY id", (j,))],
        "joueurs": {_public(r["id"]): r["pseudo"] for r in db.execute("SELECT id, pseudo FROM joueurs")},
        # Accueil : podium des faussaires de la semaine et jauge des joueurs (le classement ne
        # peut pas se calculer dans la page, qui ne reçoit que les duels du joueur).
        "classement": _classement(j),
        # Le défi ouvert par le lien (?defi=CODE) : seulement celui-là, jamais la liste.
        "defis": _defi(defi),
        "communaute": _communaute(),
    }


# Défi par lien (docs/conception.md, « Défi ») : un faussaire qui a au moins DEFI_MIN faux en vente
# envoie un lien ; l'ami expertise ses lots, face à ses faux.
DEFI_MIN = 3
CODE_DEFI = re.compile(r"^[a-z0-9]{6,12}$")


def _defi(code: str) -> dict:
    if not CODE_DEFI.match(code or ""):
        return {}
    r = db.execute("SELECT code, auteur, t FROM defis WHERE code = ?", (code,)).fetchone()
    return {r["code"]: {"auteur": _public(r["auteur"]), "t": r["t"]}} if r else {}


class Defi(BaseModel):
    code: str


@app.post("/api/defis")
def defier(d: Defi, request: Request):
    """Crée le défi du joueur : l'auteur vient du cookie ; il faut DEFI_MIN faux en vente."""
    j = _joueur(request)
    _limiter(request, "ecriture")
    if not CODE_DEFI.match(d.code):
        raise HTTPException(422, "code invalide")
    with _verrou:
        # En vente seulement, comme le bouton de la page : un faux rangé ou supprimé ne se joue pas.
        if _places(j)[0] < DEFI_MIN:
            raise HTTPException(403, "pas assez de faux")
        try:
            db.execute("INSERT INTO defis VALUES (?, ?, ?)", (d.code, j, _ms()))
            db.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(409, "code déjà pris")
    return {"code": d.code}


CATEGORIES = {"n. m.", "n. f.", "n.", "adj.", "v.", "adv."}   # celles que la page propose


class Faux(BaseModel):
    mot: str
    texte: str = Field(min_length=3, max_length=TEXTE_MAX)
    prix: int = 10
    categorie: str | None = None


@app.post("/api/pieges")
def poser(f: Faux, request: Request):
    j = _joueur(request)
    _limiter(request, "ecriture")
    if f.mot not in QUESTIONS:
        raise HTTPException(404, "question inconnue")
    # Garde-fou minimal : l'arbitre du sens tourne dans la page ; ici, au moins, pas de copie
    # de la vraie réponse (aux accents, à la casse et à la ponctuation près).
    if _plat(f.texte) == _plat(QUESTIONS[f.mot]["vraie"]):
        raise HTTPException(422, "trop proche de l'original")
    # Même filtre que les pseudos, sur le texte du faux : il est montré à tous les joueurs.
    if is_offensive_name(f.texte):
        raise HTTPException(422, "contenu refusé")
    if f.prix not in PRIX:
        raise HTTPException(422, "prix inconnu")
    if f.categorie is not None and f.categorie not in CATEGORIES:
        raise HTTPException(422, "catégorie inconnue")
    with _verrou:
        # On ne contrefait que la pièce qu'on a authentifiée, eue entre les mains (décision de
        # l'auteur, 24/11/2026) : pas de faux sur un lot jamais joué ni sur un lot où l'on a été floué.
        if not db.execute("SELECT 1 FROM choix WHERE joueur = ? AND mot = ? AND erreur = 0", (j, f.mot)).fetchone():
            raise HTTPException(403, "pièce non authentifiée")
        # À la volée (le dernier duel joué) ou depuis une question mise de côté (10/12/2026).
        dernier = db.execute("SELECT mot FROM choix WHERE joueur = ? ORDER BY t DESC, rowid DESC LIMIT 1", (j,)).fetchone()
        if not (dernier and dernier["mot"] == f.mot) and f.mot not in _de_cote(j):
            raise HTTPException(403, "ni à la volée ni de côté")
        if _solde(j) < f.prix:
            raise HTTPException(402, "pas assez d'écus")
        en_vente, places = _places(j)
        if en_vente >= places:
            raise HTTPException(423, "étal plein")
        fid = secrets.token_urlsafe(12)
        try:
            db.execute("INSERT INTO faux (id, mot, texte, auteur, cree, prix, categorie) VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (fid, f.mot, f.texte.strip(), j, _ms(), f.prix, f.categorie))
            db.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(409, "un seul faux par question")
    return {"id": fid}


class Acte(BaseModel):
    sorte: str
    faux: str | None = None
    mot: str | None = None
    texte: str | None = Field(default=None, min_length=3, max_length=TEXTE_MAX)
    categorie: str | None = None


@app.post("/api/actes")
def agir(a: Acte, request: Request):
    """Gestes du faussaire sur sa vitrine : une place de plus, ranger un faux, le remettre en
    vente, le retoucher, engager un baron, le supprimer ; mettre une question de côté ou
    l'oublier. Prix fixés ici (PRIX_ACTES, prix_place), auteur
    vérifié, place libre exigée pour ce qui remet un faux en vente."""
    j = _joueur(request)
    _limiter(request, "ecriture")
    if a.sorte not in PRIX_ACTES:
        raise HTTPException(422, "acte inconnu")
    with _verrou:
        en_vente, places = _places(j)
        prix = PRIX_ACTES[a.sorte] if a.sorte != "place" else prix_place(places + 1)
        if a.sorte == "place":
            if places >= ETAL_MAX:
                raise HTTPException(423, "étal au plus grand")
            sit = None
        elif a.sorte in ACTES_DE_QUESTION:
            sit, cote = None, _de_cote(j)
            if a.mot not in QUESTIONS:
                raise HTTPException(404, "question inconnue")
            if a.sorte == "oubli":
                if a.mot not in cote:
                    raise HTTPException(422, "pas de côté")
            else:
                if not db.execute("SELECT 1 FROM choix WHERE joueur = ? AND mot = ? AND erreur = 0", (j, a.mot)).fetchone():
                    raise HTTPException(403, "pièce non authentifiée")
                if a.mot in cote or db.execute("SELECT 1 FROM faux WHERE auteur = ? AND mot = ?", (j, a.mot)).fetchone():
                    raise HTTPException(409, "déjà de côté")
                if len(cote) >= COTE_MAX:
                    raise HTTPException(423, "trois questions de côté déjà")
        else:
            f = db.execute("SELECT * FROM faux WHERE id = ?", (a.faux or "",)).fetchone()
            if not f:
                raise HTTPException(404, "faux inconnu")
            if f["auteur"] != j:
                raise HTTPException(403, "pas ton faux")
            sit = _situation(f["id"])
            if sit["supprime"]:
                raise HTTPException(404, "faux supprimé")
            if sit["conteste"] and a.sorte != "suppression":
                raise HTTPException(423, "retiré du marché")
            ok = {"retrait": sit["en_vente"], "remise": sit["range"], "retouche": True,
                  "baron": sit["en_vente"] and not sit["baron"], "suppression": True}[a.sorte]
            if not ok:
                raise HTTPException(422, "état du faux")
            if a.sorte == "remise" and en_vente >= places:
                raise HTTPException(423, "étal plein")
            if a.sorte == "baron":
                mes = [r[0] for r in db.execute("SELECT id FROM faux WHERE auteur = ?", (j,))]
                if sum(_situation(x)["baron"] > 0 for x in mes) >= BARONS_MAX:
                    raise HTTPException(423, "trois barons déjà")
            if a.sorte == "retouche":
                texte = (a.texte or "").strip()
                if len(texte) < 3 or _plat(texte) == _plat(QUESTIONS[f["mot"]]["vraie"]):
                    raise HTTPException(422, "trop proche de l'original")
                if is_offensive_name(texte):
                    raise HTTPException(422, "contenu refusé")
                if a.categorie is not None and a.categorie not in CATEGORIES:
                    raise HTTPException(422, "catégorie inconnue")
        if prix and _solde(j) < prix:
            raise HTTPException(402, "pas assez d'écus")
        if a.sorte == "retouche":
            db.execute("UPDATE faux SET texte = ?, categorie = COALESCE(?, categorie) WHERE id = ?", (texte, a.categorie, a.faux))
        db.execute("INSERT INTO actes (joueur, sorte, faux, mot, prix, texte, categorie, base_vu, t) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (j, a.sorte, a.faux if sit else None, a.mot if a.sorte in ACTES_DE_QUESTION else None, prix,
                    texte if a.sorte == "retouche" else None, a.categorie if a.sorte == "retouche" else None,
                    sit["vu"] if a.sorte == "baron" else None, _ms()))
        db.commit()
    return {"prix": prix}


class Donne(BaseModel):
    mot: str
    piege: str
    defi: str = ""   # code du défi joué, s'il y en a un : ses lots ne passent pas par la donne ouverte


def _donne_ouverte(j: str, faux: dict) -> str | None:
    """La question distribuée au joueur et pas encore jouée (la plus récente) : elle revient tant
    qu'il n'y a pas répondu. Sans ça, recharger la page tirait une autre question (10/12/2026)."""
    for r in db.execute("SELECT mot, piege FROM donnes d WHERE joueur = ? AND NOT EXISTS (SELECT 1 FROM choix c "
                        "WHERE c.joueur = d.joueur AND c.mot = d.mot) ORDER BY t DESC", (j,)):
        if r["mot"] in QUESTIONS and r["piege"] in faux:
            return r["mot"]
    return None


def _lot_du_defi(code: str, piege: dict | None) -> bool:
    """Le faux demandé est-il de l'auteur du défi joué ? Un défi sert ses propres lots."""
    return bool(piege) and _public(piege["auteur"]) == _defi(code).get(code, {}).get("auteur")


@app.post("/api/donne")
def donner(d: Donne, request: Request):
    """Distribue un duel : la vraie et un faux, mélangés, sans dire lequel est vrai. Le faux est
    choisi par la page (mêmes règles qu'avant : adverses, opposer) ; la donne est gardée, et la
    même revient si on la redemande, pour qu'on ne puisse pas croiser deux donnes et trouver
    la vraie, le texte commun aux deux. Une question distribuée et pas jouée revient d'abord
    (`_donne_ouverte`), quelle que soit celle demandée : la réponse dit laquelle (`mot`)."""
    j = _joueur(request)
    _limiter(request, "ecriture")
    if d.mot not in QUESTIONS:
        raise HTTPException(404, "question inconnue")
    with _verrou:
        tous = {f["id"]: f for f in _tous_les_faux()}
        if not _lot_du_defi(d.defi, tous.get(d.piege)):
            ouverte = _donne_ouverte(j, tous)
            if ouverte and ouverte != d.mot:
                d = Donne(mot=ouverte, piege="")
        if db.execute("SELECT 1 FROM choix WHERE joueur = ? AND mot = ?", (j, d.mot)).fetchone():
            raise HTTPException(409, "question déjà jouée")
        r = db.execute("SELECT piege, vrai FROM donnes WHERE joueur = ? AND mot = ?", (j, d.mot)).fetchone()
        faux = {i: f for i, f in tous.items() if f["mot"] == d.mot}
        if r and r["piege"] in faux:
            piege, vrai = r["piege"], r["vrai"]
        else:
            if d.piege not in faux or faux[d.piege]["auteur"] == j or (faux[d.piege]["auteur"] != "truffe" and _situation(d.piege)["supprime"]):
                raise HTTPException(422, "faux inconnu")
            piege, vrai = d.piege, secrets.randbelow(2)
            db.execute("INSERT OR REPLACE INTO donnes VALUES (?, ?, ?, ?, ?)", (j, d.mot, piege, vrai, _ms()))
            db.commit()
    q, f = QUESTIONS[d.mot], faux[piege]
    pieces = [{"texte": f["texte"], "categorie": f.get("categorie") or q.get("categorie")}]
    pieces.insert(vrai, {"texte": q["vraie"], "categorie": q.get("categorie")})
    return {"mot": d.mot, "piege": piege, "auteur": _public(f["auteur"]), "pieces": pieces}


class Choix(BaseModel):
    mot: str
    k: int = Field(ge=0, le=1)       # la pièce certifiée, dans l'ordre de la donne
    mise: int = Field(1, ge=1, le=3)  # palier de la mise (MISES)


@app.post("/api/choix")
def choisir(c: Choix, request: Request):
    """Un duel joué, jugé ici d'après la donne : la pièce certifiée est-elle la vraie ? Gain ou
    perte selon la mise (MISES) ; une mise dont on ne pourrait pas payer la perte est refusée.
    Renvoie le verdict et la vraie réponse, que la page n'avait pas."""
    j = _joueur(request)
    _limiter(request, "ecriture")
    if c.mot not in QUESTIONS:
        raise HTTPException(404, "question inconnue")
    with _verrou:
        if db.execute("SELECT 1 FROM choix WHERE joueur = ? AND mot = ?", (j, c.mot)).fetchone():
            raise HTTPException(409, "question déjà jouée")
        donne = db.execute("SELECT piege, vrai FROM donnes WHERE joueur = ? AND mot = ?", (j, c.mot)).fetchone()
        if not donne:
            raise HTTPException(422, "pas de donne")
        if RATION_ACTIVE and _joues_aujourdhui(j) >= RATION:
            raise HTTPException(429, "ration du jour épuisée")
        juste, perte, _ = MISES[c.mise]
        if _solde(j) < -perte:
            raise HTTPException(402, "pas assez d'écus pour cette mise")
        erreur = c.k != donne["vrai"]
        montres, ordre, gain = [donne["piege"]], ([] if erreur else [donne["piege"]]), perte if erreur else juste
        db.execute("INSERT INTO choix (id, mot, montres, ordre, erreur, gain, joueur, t, mise) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (secrets.token_urlsafe(12), c.mot, json.dumps(montres), json.dumps(ordre),
                    int(erreur), gain, j, _ms(), c.mise))
        _compter(db, montres, ordre, erreur, c.mise)
        db.commit()
    return {"gain": gain, "mise": c.mise, "erreur": erreur, "vrai": donne["vrai"], "vraie": QUESTIONS[c.mot]["vraie"],
            "source": QUESTIONS[c.mot].get("source")}


class Contestation(BaseModel):
    piege: str
    mot: str


@app.post("/api/contestations")
def contester(c: Contestation, request: Request):
    """Contester un faux qui dit vrai : seulement un faux de ce lot, qu'on a eu en duel et qui
    n'est pas le sien (2 contestations le retirent : sans ces contrôles, deux cookies suffisaient
    à retirer n'importe quel faux, audit du 23/11/2026)."""
    j = _joueur(request)
    _limiter(request, "ecriture")
    with _verrou:
        faux = next((f for f in _tous_les_faux() if f["id"] == c.piege), None)
        if not faux or faux["mot"] != c.mot:
            raise HTTPException(404, "faux inconnu")
        if faux["auteur"] == j:
            raise HTTPException(403, "c'est ton faux")
        vus = (json.loads(r["montres"]) for r in db.execute("SELECT montres FROM choix WHERE joueur = ? AND mot = ?", (j, c.mot)))
        if not any(c.piege in m for m in vus):
            raise HTTPException(403, "faux jamais expertisé")
        db.execute("INSERT OR IGNORE INTO contestations VALUES (?, ?, ?, ?)", (c.piege, j, c.mot, _ms()))
        db.commit()
    return {}


RAISONS = {"piege-vrai", "verite-fausse", "choquant"}   # celles que la page propose


class Signalement(BaseModel):
    mot: str
    raison: str = Field(max_length=40)
    pieges: list[str] = Field(default=[], max_length=4)


@app.post("/api/signalements")
def signaler(s: Signalement, request: Request):
    j = _joueur(request)
    _limiter(request, "ecriture")
    if s.mot not in QUESTIONS or s.raison not in RAISONS:
        raise HTTPException(422, "signalement inconnu")
    with _verrou:
        db.execute("INSERT INTO signalements (mot, raison, pieges, joueur, t) VALUES (?, ?, ?, ?, ?)",
                   (s.mot, s.raison, json.dumps(s.pieges), j, _ms()))
        db.commit()
    return {}


# Événements que le serveur ne voit pas passer (même forme que `/api/evenement` des trois
# autres jeux) : type → valeurs permises de `ou`. Sans identifiant de joueur.
EVENEMENTS = {
    # Clic sur le lien Ko-fi du bilan (« À demain ! »).
    "soutien_clic": {"bilan"},
}


class Evenement(BaseModel):
    type: str = Field(max_length=24)
    donnees: dict = {}


@app.post("/api/evenement", status_code=204)
def evenement(e: Evenement, request: Request):
    _limiter(request, "ecriture")
    permis = EVENEMENTS.get(e.type)
    ou = e.donnees.get("ou")
    if permis is None or ou not in permis:
        return Response(status_code=204)
    with _verrou:
        db.execute("INSERT INTO evenements (type, ou, t) VALUES (?, ?, ?)", (e.type, ou, _ms()))
        db.commit()
    return Response(status_code=204)


RESERVES = {"truffe", "mr halifax", "m halifax", "monsieur halifax", "halifax", "un joueur", "toi", "bonimenteur", "admin"}


class Pseudo(BaseModel):
    pseudo: str


@app.put("/api/pseudo")
def nommer(p: Pseudo, request: Request):
    """Chacun ne change que le sien : l'identifiant vient du cookie, pas de la requête."""
    j = _joueur(request)
    _limiter(request, "ecriture")
    v = re.sub(r"\s+", " ", p.pseudo).strip()[:PSEUDO_MAX]
    if len(v) < PSEUDO_MIN:
        raise HTTPException(422, "pseudo trop court")
    # « Mr Halifax » signe les faux de départ ; un pseudo n'appartient qu'à un joueur.
    if _plat(v) in RESERVES:
        raise HTTPException(409, "pseudo réservé")
    # Filtre commun aux jeux (app/pseudos.py, copie de Vocabulium) : un pseudo offensant devient
    # « Joueur », sans erreur qui aiderait à contourner le filtre.
    if is_offensive_name(v):
        v = NAME_FALLBACK
    with _verrou:
        if v != NAME_FALLBACK and any(_plat(r["pseudo"]) == _plat(v) for r in db.execute("SELECT pseudo FROM joueurs WHERE id != ?", (j,))):
            raise HTTPException(409, "pseudo déjà pris")
        db.execute("INSERT INTO joueurs VALUES (?, ?, ?) ON CONFLICT (id) DO UPDATE SET pseudo = excluded.pseudo, t = excluded.t",
                   (j, v, _ms()))
        db.commit()
    return {"pseudo": v}


@app.get("/sante")
def sante():
    # Dernière sauvegarde envoyée (app/sauvegarde.py), et la dernière erreur s'il y en a eu une.
    return {"ok": True, "sauvegarde": garde.ETAT}


@app.get("/")
def accueil():
    return FileResponse(PAGE / "index.html", headers={"Cache-Control": "no-cache"})


# Copies de la base (docs/sauvegarde.md) : chaque nuit sur le volume ; l'auteur les rapatrie sur
# sa machine (tools/rapatrier.py) et peut en renvoyer une pour la restaurer. Sans ADMIN_JETON,
# ces adresses n'existent pas.
ADMIN_MAX = 200 * 1024 * 1024   # taille d'une copie téléversée ; la base compressée fait quelques Mo


def _admin(request: Request):
    _limiter(request, "ecriture")
    jeton = os.environ.get("ADMIN_JETON", "")
    donne = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    if len(jeton) < 24 or not hmac.compare_digest(donne.encode(), jeton.encode()):
        raise HTTPException(404, "Not Found")


@app.get("/admin/sauvegardes")
def lister_copies(request: Request):
    _admin(request)
    return [{"nom": f.name.removesuffix(".db.gz"), "octets": f.stat().st_size, "t": int(f.stat().st_mtime * 1000)}
            for f in garde.copies(DONNEES)]


@app.get("/admin/sauvegarde")
def telecharger_copie(request: Request, nom: str = ""):
    """Une copie du volume (nom), ou une copie faite à l'instant (sans nom)."""
    _admin(request)
    if nom:
        if not garde.NOM.match(nom) or not (garde.dossier(DONNEES) / f"{nom}.db.gz").exists():
            raise HTTPException(404, "copie inconnue")
        contenu = (garde.dossier(DONNEES) / f"{nom}.db.gz").read_bytes()
    else:
        nom, contenu = "bonimenteur-" + datetime.now(PARIS).strftime("%Y-%m-%d-%H%M"), garde.copie(db, _verrou)
    return Response(contenu, media_type="application/gzip",
                    headers={"Content-Disposition": f'attachment; filename="{nom}.db.gz"'})


@app.post("/admin/restauration")
async def televerser_copie(request: Request, nom: str):
    """Dépose une copie (venue de la machine de l'auteur) dans le volume ; RESTAURER=<nom> la
    met en place au redémarrage suivant."""
    _admin(request)
    if not garde.NOM.match(nom) or re.match(r"^\d{4}-\d{2}-\d{2}$", nom):
        raise HTTPException(422, "nom invalide (pas de date : réservé aux copies du serveur)")
    contenu = await request.body()
    if len(contenu) > ADMIN_MAX:
        raise HTTPException(413, "trop gros")
    try:
        garde.verifier(contenu)
    except Exception as e:
        raise HTTPException(422, f"copie refusée : {e}")
    (garde.dossier(DONNEES) / f"{nom}.db.gz").write_bytes(contenu)
    return {"nom": nom, "puis": f"RESTAURER={nom} sur Railway, puis redémarrer"}


garde.demarrer(db, _verrou, DONNEES)
app.mount("/", StaticFiles(directory=PAGE), name="page")
