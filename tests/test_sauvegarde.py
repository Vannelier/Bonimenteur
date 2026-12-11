"""Sauvegarde de la base vers un stockage S3 (app/sauvegarde.py), contre un faux S3 local."""
import gzip
import sqlite3
import threading
import xml.sax.saxutils as sx
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import pytest

from app import sauvegarde as s


@pytest.fixture()
def s3(monkeypatch):
    objets = {}

    class Gestion(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_PUT(self):
            assert self.headers["Authorization"].startswith("AWS4-HMAC-SHA256 Credential=CLE/")
            objets[urlparse(self.path).path] = self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(200); self.end_headers()

        def do_GET(self):
            u = urlparse(self.path)
            if "list-type" in parse_qs(u.query):
                corps = "<ListBucketResult>" + "".join(f"<Contents><Key>{sx.escape(k.split('/', 2)[2])}</Key></Contents>" for k in objets) + "</ListBucketResult>"
                corps = corps.encode()
            elif u.path in objets:
                corps = objets[u.path]
            else:
                self.send_response(404); self.end_headers(); return
            self.send_response(200); self.send_header("Content-Length", str(len(corps))); self.end_headers(); self.wfile.write(corps)

    serveur = ThreadingHTTPServer(("127.0.0.1", 0), Gestion)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    for k, v in {"ENDPOINT": f"http://127.0.0.1:{serveur.server_port}", "BUCKET": "boni", "CLE": "CLE", "SECRET": "SECRET"}.items():
        monkeypatch.setenv("SAUVEGARDE_S3_" + k, v)
    yield objets
    serveur.shutdown()


def test_sans_reglages_rien_ne_part(monkeypatch):
    for k in ("ENDPOINT", "BUCKET", "CLE", "SECRET"):
        monkeypatch.delenv("SAUVEGARDE_S3_" + k, raising=False)
    assert s.reglages() is None and s.demarrer(None, None, None) is None


def test_sauvegarder_puis_restaurer(s3, tmp_path, monkeypatch):
    base = sqlite3.connect(tmp_path / "bonimenteur.db")
    base.execute("CREATE TABLE t (x)"); base.execute("INSERT INTO t VALUES (42)"); base.commit()
    (tmp_path / "sel").write_text("ab" * 32)
    cle = s.sauvegarder(base, threading.RLock(), tmp_path)
    assert cle in s.lister(s.reglages()) and "bonimenteur/sel" in s.lister(s.reglages())
    assert gzip.decompress(s3["/boni/" + cle])[:15] == b"SQLite format 3"
    # La base change, puis on restaure le jour sauvegardé au démarrage.
    base.execute("DELETE FROM t"); base.commit(); base.close()
    jour = cle.split("/")[1].split(".")[0]
    monkeypatch.setenv("RESTAURER", jour)
    s.restaurer_au_demarrage(tmp_path)
    assert sqlite3.connect(tmp_path / "bonimenteur.db").execute("SELECT x FROM t").fetchall() == [(42,)]
    assert list(tmp_path.glob("bonimenteur.db.avant-*")) and (tmp_path / f"restaure-{jour}").exists()
    # Une seule fois : un redémarrage avec la même variable ne refait rien.
    sqlite3.connect(tmp_path / "bonimenteur.db").execute("DELETE FROM t").connection.commit()
    s.restaurer_au_demarrage(tmp_path)
    assert sqlite3.connect(tmp_path / "bonimenteur.db").execute("SELECT x FROM t").fetchall() == []
