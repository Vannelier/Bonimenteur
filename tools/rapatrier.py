"""Rapatrie une copie de la base du site sur cette machine (docs/sauvegarde.md).

    ADMIN_JETON=... python tools/rapatrier.py                     # copie faite à l'instant
    ADMIN_JETON=... python tools/rapatrier.py --liste             # copies du volume
    ADMIN_JETON=... python tools/rapatrier.py --nom 2026-12-11    # une copie du volume
    ADMIN_JETON=... python tools/rapatrier.py --envoyer f.db.gz --nom secours   # pour restaurer

Écrit dans ./sauvegardes/ (ou --dossier). Site : https://bonimenteur.fr (ou --site).
Sans dépendance : à lancer à la main, ou chaque jour par le planificateur de la machine (cron,
Planificateur de tâches).
"""
import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

a = argparse.ArgumentParser()
a.add_argument("--site", default="https://bonimenteur.fr")
a.add_argument("--dossier", default="sauvegardes")
a.add_argument("--nom", default="")
a.add_argument("--liste", action="store_true")
a.add_argument("--envoyer", default="")
o = a.parse_args()
jeton = os.environ.get("ADMIN_JETON") or sys.exit("ADMIN_JETON manquant.")
entetes = {"Authorization": "Bearer " + jeton, "User-Agent": "rapatrier"}


def appel(chemin, data=None):
    req = urllib.request.Request(o.site.rstrip("/") + chemin, data=data, headers=entetes, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read(), r.headers


if o.envoyer:
    if not o.nom:
        sys.exit("--nom requis avec --envoyer (lettres, chiffres, - et _ ; pas une date).")
    print(json.loads(appel(f"/admin/restauration?nom={o.nom}", Path(o.envoyer).read_bytes())[0]))
elif o.liste:
    for c in json.loads(appel("/admin/sauvegardes")[0]):
        print(f"{c['nom']:<24} {c['octets'] / 1e6:6.1f} Mo")
else:
    contenu, h = appel("/admin/sauvegarde" + (f"?nom={o.nom}" if o.nom else ""))
    nom = h.get_filename() or f"{o.nom or 'bonimenteur'}.db.gz"
    sortie = Path(o.dossier) / nom
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_bytes(contenu)
    print(sortie, f"{len(contenu) / 1e6:.1f} Mo")
