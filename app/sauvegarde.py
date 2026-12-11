"""Sauvegarde de la base vers un stockage S3 (Cloudflare R2), une fois par jour.

Les sauvegardes de volume de Railway demandent le plan Pro (constaté le 11/12/2026) : celle-ci
est gratuite tant qu'elle tient dans les 10 Go de R2 (developers.cloudflare.com/r2/pricing).
Copie cohérente de SQLite (API de sauvegarde, la base reste ouverte), compressée, envoyée sous
`bonimenteur/AAAA-MM-JJ.db.gz`, avec la clé `sel` (identifiants publics, `_public`).
Restauration : `tools/restaurer.py` (docs/sauvegarde.md).

Variables : SAUVEGARDE_S3_ENDPOINT (https://<compte>.r2.cloudflarestorage.com),
SAUVEGARDE_S3_BUCKET, SAUVEGARDE_S3_CLE, SAUVEGARDE_S3_SECRET. Sans elles, rien ne part.
Client S3 écrit à la main (signature AWS v4, PUT, GET, liste) : pas de dépendance de plus.
"""
import datetime as dt
import gzip
import hashlib
import hmac
import os
import sqlite3
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo

PARIS = ZoneInfo("Europe/Paris")
HEURE = 4            # 4 h, heure de Paris : peu de joueurs
PREFIXE = "bonimenteur/"


def reglages() -> dict | None:
    r = {k: os.environ.get("SAUVEGARDE_S3_" + k.upper(), "").strip() for k in ("endpoint", "bucket", "cle", "secret")}
    return r if all(r.values()) else None


def _signer(r: dict, methode: str, cle: str, requete: dict | None = None, corps: bytes = b"") -> urllib.request.Request:
    """Requête signée (AWS Signature v4, région « auto » de R2)."""
    hote = urllib.parse.urlparse(r["endpoint"]).netloc
    chemin = "/" + r["bucket"] + ("/" + urllib.parse.quote(cle, safe="/-_.~") if cle else "")
    qs = "&".join(f"{urllib.parse.quote(k, safe='-_.~')}={urllib.parse.quote(str(v), safe='-_.~')}"
                  for k, v in sorted((requete or {}).items()))
    maintenant = dt.datetime.now(dt.timezone.utc)
    amz, jour = maintenant.strftime("%Y%m%dT%H%M%SZ"), maintenant.strftime("%Y%m%d")
    empreinte = hashlib.sha256(corps).hexdigest()
    entetes = {"host": hote, "x-amz-content-sha256": empreinte, "x-amz-date": amz}
    noms = ";".join(sorted(entetes))
    canon = "\n".join([methode, chemin, qs, "".join(f"{k}:{entetes[k]}\n" for k in sorted(entetes)), noms, empreinte])
    portee = f"{jour}/auto/s3/aws4_request"
    a_signer = "\n".join(["AWS4-HMAC-SHA256", amz, portee, hashlib.sha256(canon.encode()).hexdigest()])
    k = ("AWS4" + r["secret"]).encode()
    for m in (jour, "auto", "s3", "aws4_request"):
        k = hmac.new(k, m.encode(), hashlib.sha256).digest()
    signature = hmac.new(k, a_signer.encode(), hashlib.sha256).hexdigest()
    entetes["authorization"] = f"AWS4-HMAC-SHA256 Credential={r['cle']}/{portee}, SignedHeaders={noms}, Signature={signature}"
    url = r["endpoint"].rstrip("/") + chemin + ("?" + qs if qs else "")
    return urllib.request.Request(url, data=corps if methode == "PUT" else None, method=methode,
                                  headers={k: v for k, v in entetes.items() if k != "host"})


def envoyer(r: dict, cle: str, corps: bytes):
    with urllib.request.urlopen(_signer(r, "PUT", cle, corps=corps), timeout=120) as rep:
        rep.read()


def lire(r: dict, cle: str) -> bytes:
    with urllib.request.urlopen(_signer(r, "GET", cle), timeout=120) as rep:
        return rep.read()


def lister(r: dict) -> list[str]:
    with urllib.request.urlopen(_signer(r, "GET", "", {"list-type": "2", "prefix": PREFIXE}), timeout=60) as rep:
        arbre = ET.fromstring(rep.read())
    return sorted(e.text for e in arbre.iter() if e.tag.endswith("Key"))


def copie(base: sqlite3.Connection, verrou) -> bytes:
    """Copie cohérente de la base ouverte, compressée."""
    with tempfile.TemporaryDirectory() as d:
        cible = sqlite3.connect(Path(d) / "copie.db")
        with verrou:
            base.backup(cible)
        cible.close()
        return gzip.compress((Path(d) / "copie.db").read_bytes(), compresslevel=6)


def sauvegarder(base, verrou, donnees: Path, r: dict | None = None) -> str:
    """Une sauvegarde : base et clé `sel`. Renvoie le nom de l'objet envoyé."""
    r = r or reglages()
    jour = dt.datetime.now(PARIS).strftime("%Y-%m-%d")
    cle = f"{PREFIXE}{jour}.db.gz"
    envoyer(r, cle, copie(base, verrou))
    sel = donnees / "sel"
    if sel.exists():
        envoyer(r, PREFIXE + "sel", sel.read_bytes())
    return cle


def restaurer_au_demarrage(donnees: Path):
    """Variable RESTAURER=AAAA-MM-JJ : avant d'ouvrir la base, la remplace par la sauvegarde de ce
    jour. Une fois seulement (fichier témoin) ; l'ancienne base reste à côté, renommée."""
    jour, r = os.environ.get("RESTAURER", "").strip(), reglages()
    if not jour or not r:
        return
    temoin = donnees / f"restaure-{jour}"
    if temoin.exists():
        return
    donnees.mkdir(parents=True, exist_ok=True)
    contenu = gzip.decompress(lire(r, f"{PREFIXE}{jour}.db.gz"))
    base = donnees / "bonimenteur.db"
    horodatage = time.strftime("%Y%m%d-%H%M%S")
    for suffixe in ("", "-wal", "-shm"):
        f = donnees / ("bonimenteur.db" + suffixe)
        if f.exists():
            f.rename(donnees / f"bonimenteur.db{suffixe}.avant-{horodatage}")
    base.write_bytes(contenu)
    sel = donnees / "sel"
    if not sel.exists():
        try:
            sel.write_bytes(lire(r, PREFIXE + "sel"))
        except Exception:
            pass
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
    """Fil de fond : une sauvegarde au démarrage (un déploiement n'attend pas 4 h), puis chaque nuit."""
    if not reglages():
        return None

    def boucle():
        attente = 60
        while True:
            time.sleep(attente)
            try:
                ETAT.update(derniere=sauvegarder(base, verrou, donnees), erreur=None)
            except Exception as e:   # réseau, clés : on retente la nuit suivante, l'erreur se lit sur /sante
                ETAT["erreur"] = f"{type(e).__name__}: {e}"[:200]
            attente = _attente()

    fil = threading.Thread(target=boucle, name="sauvegarde", daemon=True)
    fil.start()
    return fil
