"""Sauvegarde de la base, sans service extérieur (décision de l'auteur, 11/12/2026).

Les sauvegardes de volume de Railway demandent le plan Pro (constaté le 11/12/2026). À la place :
- chaque nuit, une copie cohérente de SQLite (API de sauvegarde, base ouverte), compressée, dans
  `sauvegardes/AAAA-MM-JJ.db.gz` du volume ; les GARDER dernières restent. Protège d'une erreur
  ou d'une corruption, pas de la perte du volume ;
- contre la perte du volume : l'auteur rapatrie une copie sur sa machine (`tools/rapatrier.py`,
  `/admin/sauvegarde`, protégé par ADMIN_JETON) et peut la renvoyer (`/admin/restauration`).
Restauration : `RESTAURER=<nom>` au démarrage (docs/sauvegarde.md).
"""
import datetime as dt
import gzip
import re
import sqlite3
import tempfile
import threading
import time
from pathlib import Path
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
HEURE = 4        # 4 h, heure de Paris : peu de joueurs
GARDER = 5       # copies datées gardées sur le volume : cinq jours (choix de l'auteur, 11/12/2026)
NOM = re.compile(r"^[A-Za-z0-9_-]{1,40}$")   # nom d'une copie, sans « .db.gz »
DATEE = re.compile(r"^\d{4}-\d{2}-\d{2}\.db\.gz$")


def dossier(donnees: Path) -> Path:
    d = donnees / "sauvegardes"
    d.mkdir(parents=True, exist_ok=True)
    return d


def copie(base: sqlite3.Connection, verrou) -> bytes:
    """Copie cohérente de la base ouverte, compressée."""
    with tempfile.TemporaryDirectory() as d:
        cible = sqlite3.connect(Path(d) / "copie.db")
        with verrou:
            base.backup(cible)
        cible.close()
        return gzip.compress((Path(d) / "copie.db").read_bytes(), compresslevel=6)


def copies(donnees: Path) -> list[Path]:
    """Les copies du volume, la plus récente en dernier."""
    return sorted(dossier(donnees).glob("*.db.gz"), key=lambda f: (f.stat().st_mtime, f.name))


def sauvegarder(base, verrou, donnees: Path) -> Path:
    """Copie du jour (la même journée s'écrase), puis seules les GARDER dernières copies datées
    restent. Les copies téléversées pour une restauration ne sont pas comptées."""
    f = dossier(donnees) / (dt.datetime.now(PARIS).strftime("%Y-%m-%d") + ".db.gz")
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_bytes(copie(base, verrou))
    tmp.replace(f)
    datees = sorted(c for c in dossier(donnees).iterdir() if DATEE.match(c.name))
    for vieille in datees[:-GARDER]:
        vieille.unlink()
    return f


def verifier(contenu: bytes) -> bytes:
    """Une copie téléversée doit être une base SQLite compressée et intègre ; renvoie la base."""
    brut = gzip.decompress(contenu)
    if not brut.startswith(b"SQLite format 3\x00"):
        raise ValueError("pas une base SQLite")
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "v.db").write_bytes(brut)
        c = sqlite3.connect(Path(d) / "v.db")
        ok = c.execute("PRAGMA integrity_check").fetchone()[0] == "ok" and \
            c.execute("SELECT 1 FROM sqlite_master WHERE name = 'choix'").fetchone()
        c.close()
    if not ok:
        raise ValueError("base abîmée ou étrangère")
    return brut


def restaurer_au_demarrage(donnees: Path, nom: str):
    """RESTAURER=<nom> : avant d'ouvrir la base, la remplace par `sauvegardes/<nom>.db.gz`.
    Une fois seulement (fichier témoin) ; l'ancienne base reste à côté, renommée."""
    if not nom or not NOM.match(nom):
        return
    source = dossier(donnees) / f"{nom}.db.gz"
    temoin = donnees / f"restaure-{nom}"
    if temoin.exists() or not source.exists():
        return
    contenu = verifier(source.read_bytes())
    horodatage = time.strftime("%Y%m%d-%H%M%S")
    for suffixe in ("", "-wal", "-shm"):
        f = donnees / ("bonimenteur.db" + suffixe)
        if f.exists():
            f.rename(donnees / f"bonimenteur.db{suffixe}.avant-{horodatage}")
    (donnees / "bonimenteur.db").write_bytes(contenu)
    temoin.write_text(horodatage)


ETAT = {"derniere": None, "erreur": None}


def _attente() -> float:
    """Secondes jusqu'au prochain HEURE h à Paris."""
    maintenant = dt.datetime.now(PARIS)
    prochaine = maintenant.replace(hour=HEURE, minute=0, second=0, microsecond=0)
    if prochaine <= maintenant:
        prochaine += dt.timedelta(days=1)
    return (prochaine - maintenant).total_seconds()


def demarrer(base, verrou, donnees: Path):
    """Fil de fond : une copie une minute après le démarrage (un déploiement n'attend pas 4 h),
    puis chaque nuit."""
    def boucle():
        attente = 60
        while True:
            time.sleep(attente)
            try:
                ETAT.update(derniere=sauvegarder(base, verrou, donnees).name, erreur=None)
            except Exception as e:   # disque plein… : on retente la nuit suivante ; l'erreur se lit sur /sante
                ETAT["erreur"] = f"{type(e).__name__}: {e}"[:200]
            attente = _attente()

    fil = threading.Thread(target=boucle, name="sauvegarde", daemon=True)
    fil.start()
    return fil
