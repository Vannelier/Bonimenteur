# Sauvegarde de la base

Sans service extérieur (décision de l'auteur, 11/12/2026). Les sauvegardes de volume de Railway
demandent le plan Pro (constaté le 11/12/2026). Code : `app/sauvegarde.py`.

## Deux étages

| | Où | Protège de |
|---|---|---|
| Copies datées | volume Railway, `sauvegardes/AAAA-MM-JJ.db.gz`, 14 dernières (`GARDER`) | erreur, base abîmée, mauvais déploiement |
| Copies rapatriées | machine de l'auteur, `tools/rapatrier.py` | perte du volume ou du service |

- Copie cohérente de SQLite (API de sauvegarde, base ouverte), compressée.
- Une minute après chaque démarrage, puis chaque nuit à 4 h (Paris) ; la même journée s'écrase.
- `/sante` dit la dernière copie et la dernière erreur (`sauvegarde`).

## Mise en place (une fois)

1. Railway, service bonimenteur, Variables : `ADMIN_JETON`, 24 caractères au moins
   (`python -c "import secrets; print(secrets.token_urlsafe(32))"`). Sans lui, les adresses
   `/admin/…` répondent 404.
2. Sur sa machine, garder le même jeton dans la variable `ADMIN_JETON`.
3. Rapatrier : `python tools/rapatrier.py` écrit `sauvegardes/bonimenteur-<date>.db.gz`. À lancer
   chaque jour par le planificateur de la machine (cron, Planificateur de tâches) ou à la main.

## Restaurer

Une copie du volume :

1. `python tools/rapatrier.py --liste`, choisir le jour.
2. Railway : variable `RESTAURER=AAAA-MM-JJ`. Au redémarrage, avant d'ouvrir la base, le serveur
   la remplace par cette copie. L'ancienne reste dans le volume (`bonimenteur.db.avant-<date>`).
   Un fichier témoin empêche de refaire la restauration.
3. Retirer la variable.

Une copie de la machine (volume perdu) :

1. `python tools/rapatrier.py --envoyer sauvegardes/<fichier>.db.gz --nom secours`. Le serveur
   vérifie que c'est une base Bonimenteur intègre.
2. `RESTAURER=secours`, redémarrer, retirer la variable.
