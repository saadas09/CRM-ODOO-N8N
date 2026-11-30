> Reprise du 30 novembre sur le PC de Saad : voir [le guide de demonstration](docs/HANDOFF_SAAD.md) et [les resultats verifies](docs/FINAL_ACCEPTANCE.md). Les adresses ci-dessous sont les valeurs par defaut, pas les ports du profil Saad.

# SmartDigital — Parcours client n8n × Odoo

Projet académique réalisé à partir du plan et du PDF fournis : formulaire web, lead CRM, enrichissement et score, bienvenue, notification commerciale, puis relance conditionnelle à J+3.

## Accès locaux

| Service | Adresse |
|---|---|
| Formulaire de démonstration | http://localhost:5678/form/smartdigital-demo |
| n8n | http://localhost:5678 |
| Odoo CRM | http://localhost:8069 |
| E-mails capturés | http://localhost:8025 |

Le compte propriétaire n8n est décrit dans `.local/n8n-owner.json`. Odoo utilise le login `admin` et le mot de passe `ODOO_ADMIN_PASSWORD` de `.env`. L’utilisateur technique est `n8n@smartdigital.test`, mot de passe `ODOO_TECH_PASSWORD`. Ces fichiers locaux ne doivent pas être remis avec les exports.

## Installation reproductible

Prérequis : Docker Desktop démarré avec les conteneurs Linux, Docker Compose, Python 3.10+ et Node.js 20+ pour les vérifications de scoring et les captures navigateur.

Depuis le dossier du projet :

```powershell
python scripts/setup.py
python scripts/build_workflows.py
docker compose up -d db mailpit n8n
python scripts/n8n_local.py
python scripts/bootstrap.py
python scripts/sync_workflows.py
```

`setup.py` conserve un `.env` existant. `bootstrap.py` initialise les modules et les comptes dans la base dédiée `smartdigital` ; il importe les credentials et les deux workflows. `sync_workflows.py` sauvegarde les définitions présentes, publie uniquement la copie de démonstration et réexporte les deux workflows sans secrets ni données épinglées. Ne pas utiliser ces scripts pour réinitialiser une installation Odoo existante étrangère au projet.

Pour les utilisations suivantes :

```powershell
docker compose up -d
docker compose ps
```

Arrêter sans supprimer les données : `docker compose stop`. Les données PostgreSQL, Odoo, Mailpit et n8n sont stockées dans des volumes nommés. Conserver la clé `N8N_ENCRYPTION_KEY` lors d’une restauration ; une nouvelle clé ne déchiffrera pas les credentials existants.

## Démonstration

Les cinq profils sont dans `tests/leads_test.csv`. Soumettre chacun dans le formulaire de démonstration. Dans Odoo, ouvrir la fiche de Sara, onglet **Parcours SmartDigital**, et cocher **Pris en charge** avant l’échéance d’une minute. Les autres fiches doivent rester non traitées.

Résultat attendu pour le lot : cinq leads, scores **100 / 70 / 30 / 30 / 80**, cinq bienvenues, cinq notifications et quatre relances. Sara ne doit pas recevoir de relance. Mailpit capture les messages ; aucune adresse de test n’est contactée sur Internet.

Consulter [le scénario de présentation](docs/demonstration.md), [le rapport de recette](docs/rapport_tests.md) et [la méthode de mesure du temps](docs/mesure_temps.md). Des leads supplémentaires peuvent exister dans le CRM pour les tests de robustesse ; les distinguer du lot principal par leur adresse et leur nom.

## Exports et configuration J+3

- `workflows/workflow_n8n_odoo.json` : version finale, attente de trois jours.
- `workflows/workflow_n8n_odoo_demo.json` : version de démonstration, attente d’une minute.
- `docs/parcours_client.svg` et `docs/parcours_client.mmd` : schéma et source modifiable.

Pour importer les JSON dans une autre instance : installer d’abord Odoo et le module `odoo/addons/smartdigital`, créer les credentials indiqués dans [la configuration](docs/configuration.md), importer les fichiers et réassocier les credentials si leurs identifiants diffèrent. Les exports sont volontairement inactifs. Publier le workflow choisi dans n8n.

Pour le scénario final, dépublier la copie de démonstration puis publier **SmartDigital — Parcours client J+3**. Son formulaire est `/form/smartdigital`. Une relance J+3 nécessite de laisser n8n disponible ; une interruption peut retarder son envoi. Le test de persistance est isolé à deux minutes car les attentes n8n de moins de 65 secondes restent en mémoire.

## Vérifications

```powershell
node tests/test_scoring.cjs
python scripts/verify_demo.py
python scripts/measure.py
```

Le rapport de gain humain reste **non mesuré** tant qu’un opérateur n’a pas renseigné les durées réelles. Le pourcentage d’exemple du PDF ne constitue pas un résultat observé.

## Dépannage

- Docker introuvable : démarrer Docker Desktop et attendre que le moteur Linux soit prêt.
- Odoo indisponible : `docker compose logs --tail 60 odoo db` ; vérifier l’installation du module et l’état de PostgreSQL.
- Formulaire 404 : vérifier que le workflow concerné est publié. Les URL `/form-test/` exigent une écoute manuelle ; utiliser `/form/` pour une démonstration continue.
- Authentification CRM refusée : vérifier base `smartdigital`, URL interne `http://odoo:8069`, utilisateur technique et credentials n8n.
- Aucun message : ouvrir les exécutions n8n et vérifier le SMTP `mailpit:1025`, sans TLS ni authentification.
- Échec après acceptation SMTP : examiner Mailpit avant de reprendre, pour éviter un envoi supplémentaire ambigu.
- Notification interne manquante après une reprise : contrôler Mailpit, puis utiliser `python scripts/retry_notification.py --lead-id ID` pour cette seule notification ; voir `docs/configuration.md`.
- Après modification du module Python : arrêter Odoo, mettre à jour le module avec `-u smartdigital --stop-after-init`, puis redémarrer. Ne pas réinstaller toute la base.
