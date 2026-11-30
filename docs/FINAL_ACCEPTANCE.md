# Recette d integration sur le PC de Saad — 30 novembre 2026

Depart : main `abd0b37e0988e0351e6ab3855b60e0ba3d22d2e9` ; candidat PR #3 recupere
`a889ffb6c2cb46759e4b08c6b607883a77383735`. Source : Aubnsh22:sprint-48h/integration.
Les PR #1 et #2 sont incluses dans son historique. Travail local initial preserve.
Aucun AGENTS.md trouve. Aucune dependance aux conteneurs du laptop d Ayoub.

## Resultats observes

- Demo reelle par formulaire, lot saad-demo-004 : cinq fiches uniques, scores
  100/70/30/30/80, cinq bienvenues, cinq notifications, quatre relances, zero relance
  pour Sara prise en charge, **14 messages du lot** retrouves dans Mailpit.
  La boite contient aussi les messages des essais isoles : son total global est superieur a 14.
- Meme soumission : meme id de fiche. Une reservation reservee ou confirmee ne repart pas.
- Persistance separee : attente 2 minutes observee waiting, redemarrage de n8n,
  reprise et statut success observes. Les credentials sont restes utilisables apres restart.
- Odoo vierge : 5 tests, 0 echec, 0 erreur. Mise a jour avec donnees existantes :
  5 tests, 0 echec, 0 erreur. Archivage, marqueurs et transitions couverts.
- Deux transactions PostgreSQL concurrentes : meme fiche, une reservation gagnante ;
  resultat unknown bloque. Les appelants hors RPC doivent reprendre toute la transaction
  sur SerializationFailure ; Odoo RPC gere sa reprise transactionnelle.
- Compte technique smartdigital.group_n8n : creation/lecture/ecriture/reservation
  autorisees ; suppression et administration des parametres refusees. Les changements
  commerciaux de statut sont effectues par un operateur, pas par ce compte.
- Scoring, exports et tests de reservation JavaScript, compilation Python et
  git diff --check passes.

## Corrections apportees

Le catalogue n8n reel utilise CUSTOM.smartDigitalRpc pour le noeud charge depuis
N8N_CUSTOM_EXTENSIONS. Generateur et deux exports corriges. Les scripts prennent
les ports du profil ; les workflows de test conservent leurs statuts uniquement
localement. Les donnees detaillees et les secrets sont exclus du paquet.
Le pilote SMTP utilise une adresse de lot coherente et n effectue aucun renvoi ambigu.
L installateur attend les API completes avant bootstrap et publication.

## Commandes executees

```
python scripts/setup.py
docker compose up -d db mailpit n8n
python scripts/n8n_local.py
python scripts/bootstrap.py
python scripts/sync_workflows.py
python tests/integration/acceptance.py --batch saad-demo-004
python tests/integration/acceptance.py --batch saad-demo-004 --collect
python tests/integration/rights.py
python scripts/test_persistence.py prepare
python scripts/test_persistence.py verify
node tests/test_scoring.cjs
node tests/n8n/test_workflows.cjs
node tests/n8n/test_reservations.cjs
python -m compileall -q scripts tests/integration
```

Odoo via `docker compose run --rm odoo odoo` :
`-d fresh_acceptance -i smartdigital --without-demo=all --test-enable --test-tags=/smartdigital --stop-after-init --http-port=8079`,
puis `-d smartdigital -u smartdigital --test-enable --test-tags=/smartdigital --stop-after-init --http-port=8079`.
Probe concurrent via `docker compose run --rm -T odoo odoo shell -d smartdigital --no-http`
avec tests/concurrency_probe.py transmis sur stdin. Les journaux sont dans .local seulement.

## Limites et interpretation

La premiere serie a ete interrompue par un restart ; elle n est pas comptee comme
recette reussie. Le lot final ci-dessus a ete execute sans interruption.
Les tests preliminaires ont revele un conflit de chemin entre workflows de validation,
un controle de statut avant disponibilite complete de n8n et une incoherence d adresse
SMTP dans le pilote. Seuls les controles finaux passes sont annonces.

SMTP local Mailpit ; aucune delivrabilite externe evaluee. Un statut change apres
reservation ne peut rappeler un SMTP deja parti. Unknown reste bloque et exige un
rapprochement humain ; aucun renvoi automatique. Les cinq profils ne mesurent pas une
charge de production. Temps humain : **non mesure**.

Docker 29.2.1, Compose 5.0.2, Python 3.12.10, Node 22.14.0 ; images verrouillees par digest
(Odoo 18.0-20261124, n8n 2.43.7, PostgreSQL 16, Mailpit 1.27.4).
Stack dediee sd-saad-final, ports 28069/25678/28025, volumes propres.
Le profil workflow final J+3 partage cette stack dediee ; il est distinct de la demo.
Une tentative de seconde stack J+3 a ete arretee pour limiter la consommation memoire ;
elle n est pas la source de l observation.

Le paquet contient les sources suivies et ces resultats expurges, sans evidence brute,
anciens PDF/ZIP, .env, .local, mots de passe ni comptes de connexion locaux.

## Robustesse finale

Six controles passes : opposition, archive, fermeture, CRM illisible a l echeance
(aucune relance), SMTP arrete (aucun renvoi automatique), et resultat SMTP inconnu.
Ce dernier est simule apres une acceptation reelle Mailpit : la reservation est
marquee unknown, rapprochee avec le message capture, puis une nouvelle reservation
est refusee. Aucune liberation ni reemission de cet envoi n a ete effectuee.

Commandes : `python scripts/test_robustness.py`, puis controles concernes relances
avec `--smtp-only` et `--unknown-only` apres correction des pilotes. Le controle
SMTP final attend l etat terminal de l execution, plutot qu un delai arbitraire.
Les details de destinataire manquant et d echappement du message fictif ont ete
corriges avant la derniere verification du rapprochement. Resultats sans donnees
brutes dans acceptance_summary.json.

Non executes : observation complete 72 heures, SMTP externe, charge de production,
chronometrage humain. Les tests courts ne prouvent aucun de ces points.

## Observation reelle J+3 en cours

Lot saad-j3-001 reellement soumis par formulaire : cinq executions durables en
attente. Derniere echeance observee : **2026-12-03T17:29:52.257Z** (UTC).
Ne pas annoncer de resultat final avant cette date. Collecter avec
`python scripts/j3.py collect`. Metadonnees expurgees dans j3_observation.json.
