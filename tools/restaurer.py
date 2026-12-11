"""Sauvegardes de la base (app/sauvegarde.py) : les lister, en télécharger une (docs/sauvegarde.md).

    python tools/restaurer.py                 # liste
    python tools/restaurer.py 2026-12-11      # télécharge var/restaure-2026-12-11.db

Mêmes variables SAUVEGARDE_S3_* que le serveur.
"""
import gzip
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import sauvegarde as s  # noqa: E402

r = s.reglages()
if not r:
    sys.exit("Variables SAUVEGARDE_S3_ENDPOINT, _BUCKET, _CLE, _SECRET manquantes.")
if len(sys.argv) < 2:
    print("\n".join(s.lister(r)) or "Aucune sauvegarde.")
else:
    sortie = Path("var") / f"restaure-{sys.argv[1]}.db"
    sortie.parent.mkdir(exist_ok=True)
    sortie.write_bytes(gzip.decompress(s.lire(r, f"{s.PREFIXE}{sys.argv[1]}.db.gz")))
    print(sortie)
