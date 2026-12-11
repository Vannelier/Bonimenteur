# Sauvegarde de la base

Les sauvegardes de volume de Railway demandent le plan Pro (constaté le 11/12/2026). À la place,
le serveur envoie lui-même la base vers Cloudflare R2 (`app/sauvegarde.py`) : gratuit jusqu'à
10 Go stockés par mois (developers.cloudflare.com/r2/pricing). Une copie fait quelques Mo
compressée.

## Ce qui part, et quand

- Une copie cohérente de `bonimenteur.db` (API de sauvegarde de SQLite, base ouverte), compressée :
  `bonimenteur/AAAA-MM-JJ.db.gz`. Une par jour ; la même journée s'écrase.
- La clé `sel` (`bonimenteur/sel`) : sans elle, les identifiants publics (`_public`) changent.
- Une minute après chaque démarrage, puis chaque nuit à 4 h (Paris).
- `/sante` dit la dernière sauvegarde envoyée et la dernière erreur (`sauvegarde`).

## Mise en place (une fois)

1. Cloudflare, R2 : créer le bucket `bonimenteur-sauvegardes` (région automatique).
2. Bucket, Settings, Object lifecycle rules : supprimer les objets du préfixe `bonimenteur/2`
   après 30 jours (garde `sel`).
3. R2, Manage API tokens : jeton « Object Read & Write » limité à ce bucket. Noter l'Access Key
   ID, le Secret Access Key et l'endpoint `https://<compte>.r2.cloudflarestorage.com`.
4. Railway, service bonimenteur, Variables : `SAUVEGARDE_S3_ENDPOINT`, `SAUVEGARDE_S3_BUCKET`,
   `SAUVEGARDE_S3_CLE`, `SAUVEGARDE_S3_SECRET`. Le redéploiement envoie une première copie :
   la vérifier sur `/sante` et dans le bucket.

## Restaurer

Sur Railway :

1. Choisir le jour : `python tools/restaurer.py` (mêmes variables en local) ou la liste du bucket.
2. Ajouter la variable `RESTAURER=AAAA-MM-JJ`. Au redémarrage, avant d'ouvrir la base, le
   serveur la remplace par la copie de ce jour. L'ancienne reste dans le volume
   (`bonimenteur.db.avant-<date>`). Un fichier témoin empêche de refaire la restauration.
3. Retirer la variable.

En local : `python tools/restaurer.py AAAA-MM-JJ` écrit `var/restaure-AAAA-MM-JJ.db`.
