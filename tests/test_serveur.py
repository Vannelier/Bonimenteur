"""API du serveur : identité par cookie, gain décidé par le serveur, solde, un faux par question."""
import importlib
import json

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("BONIMENTEUR_DATA_DIR", str(tmp_path))
    import app.main as m
    importlib.reload(m)
    with TestClient(m.app) as c:
        yield c


def _faux_de(client, mot):
    return [p["id"] for p in client.get("/api/etat").json()["pieges"] if p["mot"] == mot]


def _jouer(client, mot, piege, erreur, mise=1):
    """Un duel comme la page le joue : la donne du serveur, puis la pièce certifiée (la vraie si
    erreur est faux). Renvoie la réponse de /api/choix, ou celle de /api/donne si elle échoue."""
    import app.main as m
    d = client.post("/api/donne", json={"mot": mot, "piege": piege})
    if d.status_code != 200:
        return d
    vraie = [i for i, p in enumerate(d.json()["pieces"]) if p["texte"] == m.QUESTIONS[mot]["vraie"]][0]
    return client.post("/api/choix", json={"mot": mot, "k": 1 - vraie if erreur else vraie, "mise": mise})


def _authentifier(client, mot):
    """Expertise juste du lot : la pièce est authentifiée, le joueur peut la contrefaire (+1 écu)."""
    f = _faux_de(client, mot)[0]
    assert _jouer(client, mot, f, False).status_code == 200
    return f


def _cote(client, mot):
    """Met la question de côté, pour la falsifier plus tard qu'à la volée."""
    assert client.post("/api/actes", json={"sorte": "cote", "mot": mot}).status_code == 200


def test_page_et_donnees_servies(client):
    assert "Bonimenteur" in client.get("/").text
    assert client.get("/serveur.js").status_code == 200
    index = client.get("/proches/index.json").json()
    assert index["vides"] and client.get("/proches/p0.json").json()
    assert client.get("/photos/bassinoire.jpg").status_code == 200
    # Icônes (tools/icones.py) : servies et déclarées dans la page.
    for chemin in ("/favicon.ico", "/favicon.svg", "/img/apple-touch-icon.png", "/img/icon-192.png", "/manifest.webmanifest"):
        assert client.get(chemin).status_code == 200, chemin
    assert 'href="favicon.ico"' in client.get("/").text


def test_le_cookie_fait_le_joueur(client):
    a = client.get("/api/moi").json()
    assert a["id"].startswith("p_") and a["solde"] == 20
    assert client.get("/api/moi").json()["id"] == a["id"]


def test_ecrire_sans_cookie_refuse(tmp_path, monkeypatch):
    monkeypatch.setenv("BONIMENTEUR_DATA_DIR", str(tmp_path))
    import app.main as m
    importlib.reload(m)
    with TestClient(m.app) as c:
        assert c.post("/api/pieges", json={"mot": "sapajou", "texte": "Un faux."}).status_code == 401


def test_gain_decide_par_le_serveur(client):
    client.get("/api/moi")
    f = _faux_de(client, "sapajou")[0]
    assert _jouer(client, "sapajou", f, False).json()["gain"] == 1
    assert client.get("/api/moi").json()["solde"] == 21
    # Une question ne se rejoue pas.
    assert _jouer(client, "sapajou", f, True).status_code == 409


def test_faux_inconnu_refuse(client):
    client.get("/api/moi")
    assert _jouer(client, "sapajou", "invente", True).status_code == 422


def test_poser_un_faux_paye_et_rapporte(client, tmp_path):
    client.get("/api/moi")
    _authentifier(client, "cacochyme"); _cote(client, "cacochyme"); _authentifier(client, "sapajou")
    # 20 au départ + 2 expertises justes : un faux à 15 passe, le suivant à 10 n'a plus de quoi payer.
    r = client.post("/api/pieges", json={"mot": "sapajou", "texte": "Ragoût de fèves.", "prix": 15})
    assert r.status_code == 200
    assert client.get("/api/moi").json()["solde"] == 7
    assert client.post("/api/pieges", json={"mot": "cacochyme", "texte": "Plat mijoté."}).status_code == 402
    assert client.post("/api/pieges", json={"mot": "sapajou", "texte": "Autre."}).status_code in (402, 409)
    # Un autre joueur tombe dans le faux : l'auteur gagne 1 écu.
    import app.main as m
    with TestClient(m.app) as autre:
        autre.get("/api/moi")
        assert _jouer(autre, "sapajou", r.json()["id"], True).json()["gain"] == 0
    assert client.get("/api/moi").json()["solde"] == 8


def test_seulement_les_pieces_authentifiees(client):
    """On ne contrefait que la pièce authentifiée : ni un lot jamais joué, ni un lot où l'on a été floué."""
    client.get("/api/moi")
    texte = {"texte": "Ragoût de fèves.", "prix": 15}
    assert client.post("/api/pieges", json={"mot": "sapajou", **texte}).status_code == 403
    f = _faux_de(client, "cacochyme")[0]
    _jouer(client, "cacochyme", f, True)
    assert client.post("/api/pieges", json={"mot": "cacochyme", **texte}).status_code == 403
    _authentifier(client, "sapajou")
    assert client.post("/api/pieges", json={"mot": "sapajou", **texte}).status_code == 200


def test_pseudo(client):
    j = client.get("/api/moi").json()["id"]
    assert client.put("/api/pseudo", json={"pseudo": "  Le   Faussaire "}).json()["pseudo"] == "Le Faussaire"
    assert client.get("/api/etat").json()["joueurs"][j] == "Le Faussaire"
    assert client.put("/api/pseudo", json={"pseudo": "x"}).status_code == 422


def test_donnees_coherentes():
    racine = __import__("pathlib").Path(__file__).resolve().parent.parent
    questions = json.loads((racine / "data" / "questions.json").read_text())
    faux = json.loads((racine / "data" / "faux-de-depart.json").read_text())
    assert {f["mot"] for f in faux} <= set(questions)
    assert len({f["id"] for f in faux}) == len(faux)
    for q in questions.values():
        if q.get("type") == "photo":
            assert (racine / "prototype" / q["image"]).exists()
    # Forme d'affichage (docs/questions.md) : la page n'y touche plus. Anecdote : un bout de phrase,
    # sans majuscule ni point ; photo : la suite de « Usage : », sans majuscule.
    type_de = {k: q.get("type") for k, q in questions.items()}
    textes = [(q.get("type"), q["vraie"]) for q in questions.values()] + [(type_de[x["mot"]], x["texte"]) for x in faux]
    for typ, t in textes:
        if typ in ("anecdote", "coutume", "photo", "plat", "loi", "superstition", "invention", "proverbe"):
            assert not t[:1].isupper() or t[1:2].isupper(), t
        if typ in ("anecdote", "coutume", "plat", "loi", "superstition", "invention", "proverbe"):
            assert not t.endswith("."), t
        # Devise, titre de film ou de livre, nom d'habitants : majuscule, pas de point.
        if typ in ("devise", "film", "livre", "habitants"):
            assert (t[:1].isupper() or t[:1].isdigit()) and not t.endswith("."), t
    # Charte, règle 8 : la question se comprend seule. Phrase à trou entière (un seul « ___ »),
    # coutume « Ici, … » avec son lieu « Ville, Pays », 125 signes au plus (mesuré à 360 × 640).
    for k, q in questions.items():
        if q.get("type") in ("anecdote", "coutume", "loi", "superstition", "invention", "proverbe"):
            assert q["question"].count("___") == 1, k
        if q.get("type") == "coutume":
            assert q["question"].startswith("Ici") and ", " in q.get("lieu", ""), k
        assert len(q.get("question", "")) <= 125, k


def test_ration_du_jour(client, monkeypatch):
    """Ration active : 15 duels par jour, pas un de plus ; le 16e est refusé jusqu'à minuit (Paris).
    Coupée (RATION_ACTIVE = False, réglage actuel), le 16e passe."""
    import app.main as m
    monkeypatch.setattr(m, "RATION_ACTIVE", True)
    assert client.get("/api/moi").json()["ration"] == 15
    etat = client.get("/api/etat").json()
    faux = {}
    for p in etat["pieges"]:
        faux.setdefault(p["mot"], p["id"])
    mots = list(faux)[:16]
    for mot in mots[:15]:
        r = _jouer(client, mot, faux[mot], False)
        assert r.status_code == 200
    assert client.get("/api/moi").json()["ration"] == 0
    r = _jouer(client, mots[15], faux[mots[15]], True)
    assert r.status_code == 429
    monkeypatch.setattr(m, "RATION_ACTIVE", False)
    r = _jouer(client, mots[15], faux[mots[15]], True)
    assert r.status_code == 200


def test_categorie_du_faux(client):
    """Le faussaire peut fausser la catégorie d'une définition ; une catégorie inventée est refusée."""
    client.get("/api/moi")
    _authentifier(client, "sapajou")
    assert client.post("/api/pieges", json={"mot": "sapajou", "texte": "D'un rouge sombre.", "categorie": "nom propre"}).status_code == 422
    r = client.post("/api/pieges", json={"mot": "sapajou", "texte": "D'un rouge sombre.", "categorie": "adj."})
    assert r.status_code == 200
    faux = [p for p in client.get("/api/etat").json()["pieges"] if p["id"] == r.json()["id"]][0]
    assert faux["categorie"] == "adj."


def test_contestation_controlee(client):
    """On ne conteste qu'un faux de ce lot, déjà eu en duel, et pas le sien."""
    client.get("/api/moi")
    f = _faux_de(client, "sapajou")[0]
    assert client.post("/api/contestations", json={"piege": "invente", "mot": "sapajou"}).status_code == 404
    assert client.post("/api/contestations", json={"piege": f, "mot": "sapajou"}).status_code == 403
    _jouer(client, "sapajou", f, False)
    assert client.post("/api/contestations", json={"piege": f, "mot": "sapajou"}).status_code == 200


def test_pseudo_reserve_et_unique(client, tmp_path):
    client.get("/api/moi")
    assert client.put("/api/pseudo", json={"pseudo": "Truffe"}).status_code == 409
    assert client.put("/api/pseudo", json={"pseudo": "Mr Halifax"}).status_code == 409
    assert client.put("/api/pseudo", json={"pseudo": "Le Faussaire"}).status_code == 200
    import app.main as m
    with TestClient(m.app) as autre:
        autre.get("/api/moi")
        assert autre.put("/api/pseudo", json={"pseudo": "le  faussaire"}).status_code == 409


def test_faux_identique_a_l_original_refuse(client):
    client.get("/api/moi")
    import app.main as m
    vraie = m.QUESTIONS["sapajou"]["vraie"]
    assert client.post("/api/pieges", json={"mot": "sapajou", "texte": vraie.upper()}).status_code == 422


def test_signalement_controle(client):
    client.get("/api/moi")
    assert client.post("/api/signalements", json={"mot": "sapajou", "raison": "spam"}).status_code == 422
    assert client.post("/api/signalements", json={"mot": "sapajou", "raison": "choquant"}).status_code == 200


def test_compression(client):
    r = client.get("/proches/p0.json", headers={"Accept-Encoding": "gzip"})
    assert r.headers.get("content-encoding") == "gzip"


def test_filtre_commun(client):
    """Pseudo offensant neutralisé en « Joueur » ; faux offensant refusé."""
    j = client.get("/api/moi").json()["id"]
    assert client.put("/api/pseudo", json={"pseudo": "Gros connard"}).json()["pseudo"] == "Joueur"
    assert client.post("/api/pieges", json={"mot": "sapajou", "texte": "Un vrai salopard."}).status_code == 422


def test_etat_allege(client):
    """L'état ne renvoie que les duels du joueur et ceux où son faux a trompé ; les compteurs par faux
    viennent du serveur."""
    client.get("/api/moi")
    _authentifier(client, "sapajou")
    r = client.post("/api/pieges", json={"mot": "sapajou", "texte": "Ragoût de fèves.", "prix": 15}).json()["id"]
    import app.main as m
    autres = []
    for _ in range(2):
        a = TestClient(m.app); a.__enter__(); a.get("/api/moi"); autres.append(a)
    t = _faux_de(client, "cacochyme")[0]
    _jouer(autres[0], "sapajou", r, True)
    _jouer(autres[1], "cacochyme", t, False)
    e = client.get("/api/etat").json()
    # Sa propre expertise et le duel où son faux a trompé ; pas le duel de cacochyme.
    assert sorted((c["mot"], c["erreur"]) for c in e["choix"]) == [("sapajou", False), ("sapajou", True)]
    assert e["stats"][r] == [1, 1, 0, 1] and e["stats"][t] == [1, 0, 1, 0]
    assert len(autres[1].get("/api/etat").json()["choix"]) == 1   # ses propres duels seulement
    for a in autres: a.__exit__(None, None, None)


def test_classement_des_faussaires(client):
    """Faussaires : un joueur dupé par le faux de A compte pour A cette semaine ; les faux de Truffe ne comptent pas.
    La jauge compte les joueurs qui ont joué."""
    import app.main as m
    m.CLASSEMENT_S = 0   # pas de cache : le test relit le classement juste après chaque duel
    a = client.get("/api/moi").json()["id"]
    _authentifier(client, "sapajou")
    faux_a = client.post("/api/pieges", json={"mot": "sapajou", "texte": "Ragoût de fèves.", "prix": 15}).json()["id"]
    import app.main as m
    with TestClient(m.app) as b:
        b.get("/api/moi")
        _jouer(b, "sapajou", faux_a, True)
        t = _faux_de(b, "cacochyme")[0]
        _jouer(b, "cacochyme", t, True)   # dupé par Truffe
    c = client.get("/api/etat").json()
    assert c["classement"]["faussaires"]["semaine"] == [{"id": a, "n": 1}]
    assert c["classement"]["faussaires"]["moi"] == {"rang": 1, "n": 1}
    assert c["classement"]["faussaires"]["passee"] is None
    # Experts : pièces authentifiées de la semaine (A en a une, B aucune : il s'est trompé deux fois).
    assert c["classement"]["experts"]["semaine"] == [{"id": a, "n": 1}]
    assert c["classement"]["experts"]["moi"] == {"rang": 1, "n": 1}
    assert c["communaute"] == {"joueurs": 2, "objectif": 10}


def test_defi_par_lien(client):
    """Un défi demande DEFI_MIN faux en vente ; le lien ne renvoie que son défi, avec son auteur."""
    a = client.get("/api/moi").json()["id"]
    assert client.post("/api/defis", json={"code": "abc12345"}).status_code == 403   # aucun faux
    mots = ["sapajou", "cacochyme", "cuistre"]
    for m in mots:
        _authentifier(client, m)
    import app.main as m
    for mot in mots:
        _cote(client, mot)
    for mot in mots[:2]:   # 20 écus de départ + 3 expertises justes : deux faux à 10
        assert client.post("/api/pieges", json={"mot": mot, "texte": "Ragoût de fèves au lard.", "prix": 10}).status_code == 200
    assert client.post("/api/defis", json={"code": "abc12345"}).status_code == 403   # deux faux seulement
    # Le troisième faux, payé par quelques expertises justes de plus.
    for mot in ["degun", "drache", "falbala", "faribole", "goguenard", "hurluberlu", "margoulin"]:
        _authentifier(client, mot)
    assert client.post("/api/pieges", json={"mot": "cuistre", "texte": "Ragoût de fèves au lard.", "prix": 10}).status_code == 200
    assert client.post("/api/defis", json={"code": "Pas bon!"}).status_code == 422
    assert client.post("/api/defis", json={"code": "abc12345"}).status_code == 200
    assert client.post("/api/defis", json={"code": "abc12345"}).status_code == 409
    with TestClient(m.app) as ami:
        ami.get("/api/moi")
        assert ami.get("/api/etat?defi=abc12345").json()["defis"]["abc12345"]["auteur"] == a
        assert ami.get("/api/etat").json()["defis"] == {}
        assert ami.get("/api/etat?defi=inconnu1").json()["defis"] == {}


def test_defi_compte_les_faux_en_vente(client):
    """Trois faux dont un supprimé : il n'en reste que deux à jouer, pas de défi."""
    import app.main as m
    client.get("/api/moi")
    j = client.cookies[m.COOKIE]
    for i, mot in enumerate(list(m.QUESTIONS)[:3]):
        m.db.execute("INSERT INTO faux (id, mot, texte, auteur, cree, prix) VALUES (?, ?, 'un faux', ?, 0, 0)", (f"f{i}", mot, j))
    m.db.commit()
    assert client.post("/api/actes", json={"sorte": "suppression", "faux": "f0"}).status_code == 200
    assert client.post("/api/defis", json={"code": "abc12345"}).status_code == 403


def test_question_retiree(client):
    """Une question sortie des données : son faux rend ses écus et sa place, sa mise de côté aussi."""
    import app.main as m
    client.get("/api/moi")
    j = client.cookies[m.COOKIE]
    m.db.execute("INSERT INTO faux (id, mot, texte, auteur, cree, prix) VALUES ('vieux', 'd-bordeaux', 'Un faux', ?, 0, 10)", (j,))
    m.db.execute("INSERT INTO actes (joueur, sorte, mot, prix, t) VALUES (?, 'cote', 'd-nancy', 0, 0)", (j,))
    m.db.commit()
    assert client.get("/api/moi").json()["solde"] == m.ECUS_DEPART
    assert m._places(j)[0] == 0 and m._de_cote(j) == []
    assert "vieux" not in {f["id"] for f in client.get("/api/etat").json()["pieges"]}


def test_mise_a_trois_paliers(client):
    """La mise (docs/economie.md, « La mise ») : juste +1/+2/+3, dupé 0/−2/−6, au faussaire 1/2/6 ;
    une mise dont on ne pourrait pas payer la perte est refusée."""
    import app.main as m
    client.get("/api/moi")
    _authentifier(client, "sapajou")                       # +1, « je crois » par défaut
    fid = client.post("/api/pieges", json={"mot": "sapajou", "texte": "Ragoût de fèves."}).json()["id"]
    depart = client.get("/api/moi").json()["solde"]
    attendu = 0
    for mise, erreur, gain, rendu in ((1, True, 0, 1), (2, True, -2, 2), (3, True, -6, 6), (3, False, 3, 0)):
        with TestClient(m.app) as autre:
            autre.get("/api/moi")
            r = _jouer(autre, "sapajou", fid, erreur, mise).json()
            assert (r["gain"], r["mise"]) == (gain, mise)
            assert autre.get("/api/moi").json()["solde"] == m.ECUS_DEPART + gain
        attendu += rendu
    assert client.get("/api/moi").json()["solde"] == depart + attendu
    assert m.db.execute("SELECT rendu FROM stats WHERE faux = ?", (fid,)).fetchone()[0] == 9
    # 5 écus : « main au feu » (−6) refusé, « sûr » (−2) accepté.
    m.ECUS_DEPART = 5
    with TestClient(m.app) as pauvre:
        pauvre.get("/api/moi")
        assert _jouer(pauvre, "cacochyme", _faux_de(pauvre, "cacochyme")[0], True, 3).status_code == 402
        assert _jouer(pauvre, "cacochyme", _faux_de(pauvre, "cacochyme")[0], True, 2).json()["gain"] == -2
    assert client.post("/api/choix", json={"mot": "sapajou", "k": 0, "mise": 4}).status_code == 422


def test_vitrine(client):
    """Vitrine (docs/economie.md, « La vitrine ») : places au prix croissant, ranger, remettre (5),
    retoucher (5), baron (8 pour 10 duels, trois au plus) ; plus de réédition."""
    import app.main as m
    assert [m.prix_place(n) for n in range(6, 16)] == [20, 30, 45, 70, 100, 150, 230, 340, 515, 770]
    m.ECUS_DEPART, m.ETAL = 500, 1
    client.get("/api/moi")
    for mot in ("sapajou", "cacochyme", "tergiverser", "ostrogoth"):
        _authentifier(client, mot)
    m.COTE_MAX = 4
    for mot in ("sapajou", "cacochyme", "tergiverser", "ostrogoth"):
        _cote(client, mot)
    fid = client.post("/api/pieges", json={"mot": "sapajou", "texte": "Ragoût de fèves."}).json()["id"]
    # Vitrine d'une place, pleine : pas de faux neuf ; la 2e place (prix_place(2)), et il passe.
    assert client.post("/api/pieges", json={"mot": "cacochyme", "texte": "Plat mijoté."}).status_code == 423
    solde = client.get("/api/moi").json()["solde"]
    assert client.post("/api/actes", json={"sorte": "place"}).json()["prix"] == m.prix_place(2)
    assert client.get("/api/moi").json()["solde"] == solde - m.prix_place(2)
    assert client.post("/api/pieges", json={"mot": "cacochyme", "texte": "Plat mijoté."}).status_code == 200
    # Ranger libère une place (gratuit) ; remettre en vente en demande une et coûte 5.
    assert client.post("/api/actes", json={"sorte": "retrait", "faux": fid}).status_code == 200
    assert client.post("/api/actes", json={"sorte": "retrait", "faux": fid}).status_code == 422
    assert m._places(m.db.execute("SELECT auteur FROM faux WHERE id = ?", (fid,)).fetchone()[0]) == (1, 2)
    solde = client.get("/api/moi").json()["solde"]
    assert client.post("/api/actes", json={"sorte": "remise", "faux": fid}).status_code == 200
    assert client.get("/api/moi").json()["solde"] == solde - 5
    # Retouche : payée, appliquée au faux, refusée si c'est la vraie réponse.
    assert client.post("/api/actes", json={"sorte": "retouche", "faux": fid, "texte": "Ragoût de lentilles."}).status_code == 200
    assert any(p.get("texte") == "Ragoût de lentilles." for p in client.get("/api/etat").json()["pieges"])
    vraie = m.QUESTIONS["sapajou"]["vraie"]
    assert client.post("/api/actes", json={"sorte": "retouche", "faux": fid, "texte": vraie}).status_code == 422
    assert client.post("/api/actes", json={"sorte": "reedition", "faux": fid}).status_code == 422
    # Baron : un par faux, compté sur les duels du faux, rendu au bout de 10.
    with TestClient(m.app) as autre:
        autre.get("/api/moi")
        _jouer(autre, "sapajou", fid, True)
    solde = client.get("/api/moi").json()["solde"]
    assert client.post("/api/actes", json={"sorte": "baron", "faux": fid}).status_code == 200
    assert client.get("/api/moi").json()["solde"] == solde - 8
    assert client.post("/api/actes", json={"sorte": "baron", "faux": fid}).status_code == 422
    assert next(a for a in client.get("/api/etat").json()["actes"] if a["sorte"] == "baron")["vu0"] == 1
    for _ in range(10):
        with TestClient(m.app) as autre:
            autre.get("/api/moi")
            assert _jouer(autre, "sapajou", fid, False).status_code == 200
    assert m._situation(fid)["baron"] == 0
    assert client.post("/api/actes", json={"sorte": "baron", "faux": fid}).status_code == 200
    # Trois barons à la fois au plus.
    autres = [fid, m.db.execute("SELECT id FROM faux WHERE mot = 'cacochyme'").fetchone()[0]]
    for _ in range(2):
        client.post("/api/actes", json={"sorte": "place"})
    for mot in ("tergiverser", "ostrogoth"):
        autres.append(client.post("/api/pieges", json={"mot": mot, "texte": "Plat mijoté."}).json()["id"])
    assert client.post("/api/actes", json={"sorte": "baron", "faux": autres[1]}).status_code == 200
    assert client.post("/api/actes", json={"sorte": "baron", "faux": autres[2]}).status_code == 200
    assert client.post("/api/actes", json={"sorte": "baron", "faux": autres[3]}).status_code == 423
    # Le faux d'un autre ne se touche pas.
    with TestClient(m.app) as autre:
        autre.get("/api/moi")
        assert autre.post("/api/actes", json={"sorte": "retrait", "faux": fid}).status_code == 403


def test_migration_vers_la_vitrine(tmp_path, monkeypatch):
    """Base d'avant le 08/12/2026 : un faux épuisé (10 duels) est rangé, les places manquantes sont
    données pour garder en vente ce qui l'était ; le rendu des faux reprend les dupes (1 chacune)."""
    import sqlite3
    from pathlib import Path
    monkeypatch.setenv("BONIMENTEUR_DATA_DIR", str(tmp_path))
    c = sqlite3.connect(tmp_path / "bonimenteur.db")
    c.executescript("""
        CREATE TABLE faux (id TEXT PRIMARY KEY, mot TEXT NOT NULL, texte TEXT NOT NULL, auteur TEXT NOT NULL,
            cree INTEGER NOT NULL, prix INTEGER NOT NULL, categorie TEXT, UNIQUE (mot, auteur));
        CREATE TABLE choix (id TEXT PRIMARY KEY, mot TEXT NOT NULL, montres TEXT NOT NULL, ordre TEXT NOT NULL,
            erreur INTEGER NOT NULL, gain INTEGER NOT NULL, joueur TEXT NOT NULL, t INTEGER NOT NULL);
        CREATE TABLE actes (id INTEGER PRIMARY KEY AUTOINCREMENT, joueur TEXT NOT NULL, sorte TEXT NOT NULL,
            faux TEXT, prix INTEGER NOT NULL, texte TEXT, categorie TEXT, base_pris INTEGER, base_dem INTEGER, t INTEGER NOT NULL);
        CREATE TABLE stats (faux TEXT PRIMARY KEY, vu INTEGER NOT NULL DEFAULT 0, pris INTEGER NOT NULL DEFAULT 0,
            demasque INTEGER NOT NULL DEFAULT 0);
    """)
    racine = Path(__file__).resolve().parent.parent
    for i, mot in enumerate(list(json.loads((racine / "data" / "questions.json").read_text()))[:8]):
        c.execute("INSERT INTO faux VALUES (?, ?, 'x', 'a', 0, 10, NULL)", (f"f{i}", mot))
    c.execute("INSERT INTO stats VALUES ('f0', 10, 4, 6)")
    c.execute("INSERT INTO stats VALUES ('f1', 3, 2, 1)")
    c.commit(); c.close()
    import app.main as m
    importlib.reload(m)
    assert m._situation("f0")["range"] and m._situation("f1")["en_vente"]
    assert m._places("a") == (7, 7)
    assert m.db.execute("SELECT rendu FROM stats WHERE faux = 'f1'").fetchone()[0] == 2
    assert m._solde("a") == m.ECUS_DEPART + 6 - 80
    importlib.reload(m)                                   # une seule fois
    assert m._places("a") == (7, 7)


def test_la_vraie_ne_se_trahit_pas_par_sa_longueur():
    """Vraie entre 0,7 et 1,35 fois la longueur moyenne des faux de Mr Halifax (docs/questions.md,
    « Ajouter des questions par lots ») : 99 questions sur 236 se trahissaient (26/11/2026)."""
    from pathlib import Path
    racine = Path(__file__).resolve().parent.parent
    q = json.loads((racine / "data" / "questions.json").read_text())
    faux: dict = {}
    for f in json.loads((racine / "data" / "faux-de-depart.json").read_text()):
        faux.setdefault(f["mot"], []).append(len(f["texte"]))
    hors = [k for k, v in q.items() if v.get("type") != "commune"
            and not 0.7 <= len(v["vraie"]) / (sum(faux[k]) / len(faux[k])) <= 1.35]
    assert not hors, hors


def test_la_plus_longue_ne_gagne_pas_dans_un_theme():
    """Choisir toujours la réponse la plus longue gagne une fois sur deux environ, dans chaque thème
    d'au moins 20 questions : 87 % pour les expressions avant le 22/12/2026 (docs/audit-gameplay.md)."""
    from pathlib import Path
    racine = Path(__file__).resolve().parent.parent
    q = json.loads((racine / "data" / "questions.json").read_text())
    points: dict = {}
    for f in json.loads((racine / "data" / "faux-de-depart.json").read_text()):
        vraie, faux = len(q[f["mot"]]["vraie"]), len(f["texte"])
        points.setdefault(q[f["mot"]].get("type", "definition"), []).append(
            1 if vraie > faux else 0.5 if vraie == faux else 0)
    hors = {t: round(sum(p) / len(p), 2) for t, p in points.items()
            if len(p) >= 60 and not 0.38 <= sum(p) / len(p) <= 0.62}
    assert not hors, hors


def test_duel_juge_par_le_serveur(client):
    """Triche par lecture du réseau (docs/audit.md) : la page ne reçoit ni la vraie réponse ni le
    texte des faux d'autrui d'une question non jouée ; le serveur distribue le duel, garde la donne
    (la redemander ne change rien) et juge le choix."""
    import app.main as m
    client.get("/api/moi")
    etat = client.get("/api/etat").json()
    assert "vraie" not in etat["mots"]["sapajou"]
    assert all("texte" not in f for f in etat["pieges"] if f["mot"] == "sapajou")
    faux = [f["id"] for f in etat["pieges"] if f["mot"] == "sapajou"]
    d1 = client.post("/api/donne", json={"mot": "sapajou", "piege": faux[0]}).json()
    d2 = client.post("/api/donne", json={"mot": "sapajou", "piege": faux[1]}).json()
    assert d1 == d2   # même donne : impossible de croiser deux paires pour isoler la vraie
    # L'ancien format, où la page déclarait elle-même le verdict, est refusé.
    assert client.post("/api/choix", json={"mot": "sapajou", "montres": [faux[0]], "ordre": [faux[0]], "erreur": False}).status_code == 422
    vraie = [p["texte"] for p in d1["pieces"]].index(m.QUESTIONS["sapajou"]["vraie"])
    r = client.post("/api/choix", json={"mot": "sapajou", "k": 1 - vraie}).json()
    assert r["erreur"] and r["gain"] == 0 and r["vrai"] == vraie and r["vraie"] == m.QUESTIONS["sapajou"]["vraie"]
    # Jouée, la question revient avec sa vraie réponse.
    assert client.get("/api/etat").json()["mots"]["sapajou"]["vraie"]
    # Une question sans donne ne se joue pas.
    assert client.post("/api/choix", json={"mot": "cacochyme", "k": 0}).status_code == 422


def test_question_ouverte_revient(client):
    """Recharger la page ne change pas la question : tant que le duel distribué n'est pas joué,
    /api/donne le resert, quelle que soit la question demandée (10/12/2026)."""
    client.get("/api/moi")
    f1 = _faux_de(client, "sapajou")[0]
    d1 = client.post("/api/donne", json={"mot": "sapajou", "piege": f1}).json()
    assert d1["mot"] == "sapajou"
    d2 = client.post("/api/donne", json={"mot": "cacochyme", "piege": _faux_de(client, "cacochyme")[0]}).json()
    assert d2 == d1
    # Jouée, elle laisse la place à la suivante.
    assert _jouer(client, "sapajou", f1, False).status_code == 200
    assert client.post("/api/donne", json={"mot": "cacochyme", "piege": _faux_de(client, "cacochyme")[0]}).json()["mot"] == "cacochyme"


def test_a_la_volee_de_cote_et_suppression(client):
    """Un faux se crée sur le dernier duel joué, ou sur une question mise de côté (trois au plus) ;
    un faux supprimé sort de la vitrine et du jeu."""
    import app.main as m
    m.ECUS_DEPART = 500
    client.get("/api/moi")
    mots = ["sapajou", "cacochyme", "cuistre", "degun", "drache"]
    for mot in mots:
        _authentifier(client, mot)
    # Seul le dernier duel se falsifie à la volée.
    assert client.post("/api/pieges", json={"mot": "sapajou", "texte": "Ragoût de fèves."}).status_code == 403
    for mot in mots[:3]:
        _cote(client, mot)
    assert client.post("/api/actes", json={"sorte": "cote", "mot": "degun"}).status_code == 423   # trois déjà
    assert client.post("/api/actes", json={"sorte": "cote", "mot": "sapajou"}).status_code == 409
    assert client.post("/api/actes", json={"sorte": "oubli", "mot": "cuistre"}).status_code == 200
    assert client.post("/api/actes", json={"sorte": "oubli", "mot": "cuistre"}).status_code == 422
    assert client.post("/api/pieges", json={"mot": "cuistre", "texte": "Ragoût de fèves."}).status_code == 403
    fid = client.post("/api/pieges", json={"mot": "sapajou", "texte": "Ragoût de fèves."}).json()["id"]
    assert m._de_cote(m.db.execute("SELECT auteur FROM faux WHERE id = ?", (fid,)).fetchone()[0]) == ["cacochyme"]
    assert client.post("/api/pieges", json={"mot": "drache", "texte": "Pluie de fèves."}).status_code == 200
    cotes = [a for a in client.get("/api/etat").json()["actes"] if a["sorte"] in ("cote", "oubli")]
    assert {a["mot"] for a in cotes} == {"sapajou", "cacochyme", "cuistre"}
    # Les questions mises de côté ne se voient pas chez les autres joueurs.
    with TestClient(m.app) as autre:
        autre.get("/api/moi")
        assert not [a for a in autre.get("/api/etat").json()["actes"] if a["sorte"] in ("cote", "oubli")]
    # Supprimer : gratuit, définitif, la place se libère, le faux ne se distribue plus.
    assert client.post("/api/actes", json={"sorte": "suppression", "faux": fid}).status_code == 200
    assert client.post("/api/actes", json={"sorte": "retrait", "faux": fid}).status_code == 404
    assert m._situation(fid)["en_vente"] is False
    with TestClient(m.app) as autre:
        autre.get("/api/moi")
        assert autre.post("/api/donne", json={"mot": "sapajou", "piege": fid}).status_code == 422


def test_identite_secrete(client):
    """L'API ne montre jamais le cookie d'un joueur : seulement son identifiant public. Copier
    l'identifiant d'un autre dans son cookie ne donne pas sa partie (10/12/2026)."""
    import app.main as m
    a = client.get("/api/moi").json()["id"]
    cle = client.cookies.get(m.COOKIE)
    _authentifier(client, "sapajou")
    client.post("/api/pieges", json={"mot": "sapajou", "texte": "Ragoût de fèves.", "prix": 10})
    client.put("/api/pseudo", json={"pseudo": "Arsène"})
    with TestClient(m.app) as b:
        b.get("/api/moi")
        _jouer(b, "sapajou", [p["id"] for p in b.get("/api/etat").json()["pieges"] if p["auteur"] == a][0], True)
        texte = b.get("/api/etat").text
        assert a in texte and cle not in texte
        # Le pirate pose l'identifiant public comme cookie : refusé, rien n'est dépensé chez A.
        b.cookies.set(m.COOKIE, a)
        assert b.post("/api/actes", json={"sorte": "place"}).status_code == 401
    # Lien de reprise : un autre navigateur retrouve la partie de A.
    lien = client.get("/api/sauvegarde").json()["lien"]
    assert lien.endswith("/reprendre?cle=" + cle)
    with TestClient(m.app) as c:
        r = c.get("/reprendre?cle=" + cle, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/"
        assert c.get("/api/moi").json()["id"] == a


def test_limites_par_ip_reelle(client):
    """Les limites lisent X-Real-IP (posé par Railway), pas X-Forwarded-For que le client choisit."""
    import app.main as m
    n = m.LIMITES["identite"][0]
    for i in range(n + 1):
        with TestClient(m.app) as c:
            r = c.get("/api/moi", headers={"X-Real-IP": "1.2.3.4", "X-Forwarded-For": f"10.0.0.{i}"})
    assert r.status_code == 429


def test_clics_ko_fi_comptes(client):
    """Lien Ko-fi du bilan : un clic compté, sans identifiant de joueur ; type ou lieu inconnus écartés."""
    import app.main as m
    assert client.post("/api/evenement", json={"type": "soutien_clic", "donnees": {"ou": "bilan"}}).status_code == 204
    client.post("/api/evenement", json={"type": "soutien_clic", "donnees": {"ou": "ailleurs"}})
    client.post("/api/evenement", json={"type": "inconnu", "donnees": {"ou": "bilan"}})
    assert [tuple(r) for r in m.db.execute("SELECT type, ou FROM evenements")] == [("soutien_clic", "bilan")]
