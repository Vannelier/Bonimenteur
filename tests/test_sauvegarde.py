"""Sauvegarde de la base sur le volume, rapatriement et restauration (app/sauvegarde.py)."""
import gzip
import importlib
import sqlite3
import threading

import pytest
from fastapi.testclient import TestClient

from app import sauvegarde as s

JETON = "j" * 32


def _base(dossier):
    b = sqlite3.connect(dossier / "bonimenteur.db", check_same_thread=False)
    b.execute("CREATE TABLE choix (x)"); b.execute("INSERT INTO choix VALUES (42)"); b.commit()
    return b


def test_copies_tournantes(tmp_path, monkeypatch):
    b = _base(tmp_path)
    for jour in range(1, 20):   # 19 copies datées anciennes, plus une téléversée
        (s.dossier(tmp_path) / f"2026-11-{jour:02d}.db.gz").write_bytes(b"x")
    (s.dossier(tmp_path) / "secours.db.gz").write_bytes(b"x")
    f = s.sauvegarder(b, threading.RLock(), tmp_path)
    datees = sorted(c.name for c in s.dossier(tmp_path).iterdir() if s.DATEE.match(c.name))
    assert len(datees) == s.GARDER and f.name in datees and "2026-11-01.db.gz" not in datees
    assert (s.dossier(tmp_path) / "secours.db.gz").exists()
    assert gzip.decompress(f.read_bytes())[:15] == b"SQLite format 3"


def test_restaurer_une_fois(tmp_path):
    b = _base(tmp_path)
    nom = s.sauvegarder(b, threading.RLock(), tmp_path).name.removesuffix(".db.gz")
    b.execute("DELETE FROM choix"); b.commit(); b.close()
    s.restaurer_au_demarrage(tmp_path, nom)
    assert sqlite3.connect(tmp_path / "bonimenteur.db").execute("SELECT x FROM choix").fetchall() == [(42,)]
    assert list(tmp_path.glob("bonimenteur.db.avant-*"))
    c = sqlite3.connect(tmp_path / "bonimenteur.db"); c.execute("DELETE FROM choix"); c.commit(); c.close()
    s.restaurer_au_demarrage(tmp_path, nom)   # témoin : pas une deuxième fois
    assert sqlite3.connect(tmp_path / "bonimenteur.db").execute("SELECT x FROM choix").fetchall() == []
    s.restaurer_au_demarrage(tmp_path, "../../etc")   # nom invalide : rien


@pytest.fixture()
def site(tmp_path, monkeypatch):
    monkeypatch.setenv("BONIMENTEUR_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ADMIN_JETON", JETON)
    import app.main as m
    importlib.reload(m)
    with TestClient(m.app) as c:
        yield c


def test_admin_protege(site, monkeypatch):
    assert site.get("/admin/sauvegardes").status_code == 404
    assert site.get("/admin/sauvegarde", headers={"Authorization": "Bearer faux"}).status_code == 404
    monkeypatch.setenv("ADMIN_JETON", "")   # sans jeton posé, l'adresse n'existe pas
    assert site.get("/admin/sauvegardes", headers={"Authorization": "Bearer "}).status_code == 404


def test_rapatrier_et_renvoyer(site):
    h = {"Authorization": "Bearer " + JETON}
    site.get("/api/moi")
    r = site.get("/admin/sauvegarde", headers=h)
    assert r.status_code == 200 and r.headers["content-disposition"].startswith("attachment")
    assert gzip.decompress(r.content)[:15] == b"SQLite format 3"
    # Renvoi pour restauration : contrôlé, rangé sous son nom, listé.
    assert site.post("/admin/restauration?nom=secours", headers=h, content=gzip.compress(b"pas une base")).status_code == 422
    assert site.post("/admin/restauration?nom=2026-12-11", headers=h, content=r.content).status_code == 422
    assert site.post("/admin/restauration?nom=secours", headers=h, content=r.content).status_code == 200
    assert "secours" in [c["nom"] for c in site.get("/admin/sauvegardes", headers=h).json()]
    assert site.get("/admin/sauvegarde?nom=secours", headers=h).content == r.content
    assert site.get("/sante").json()["ok"]
