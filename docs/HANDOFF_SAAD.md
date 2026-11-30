# SmartDigital — remise et demonstration depuis le PC de Saad

Le rapport de reference est `docs/FINAL_ACCEPTANCE.md`. Les anciens fichiers sous
`evidence/` proviennent d'une recette anterieure et ne prouvent pas cette integration.
Ils sont exclus du paquet de remise. Temps humain : **non mesure**.

Technologies : Odoo 18, PostgreSQL 16, n8n et Mailpit dans Docker Compose ; Python
pour l'installation et la recette, JavaScript pour le scoring et le noeud RPC.
Le CRM reserve chaque type d'envoi dans une transaction avant SMTP. Un resultat
inconnu bloque la reprise jusqu'au rapprochement Mailpit par un administrateur.

## Reprise demain sur ce PC

```powershell
cd C:\Users\hmssa\Desktop\smartdigital-integration
docker compose up -d
docker compose ps
```

- Formulaire demo : http://localhost:25678/form/smartdigital-demo
- Odoo : http://localhost:28069
- Mailpit : http://localhost:28025
- n8n : http://localhost:25678

Les acces restent uniquement dans `.env` et `.local/n8n-owner.json` sur ce PC.
Les conserver avec les volumes et la cle de chiffrement ; ne pas les joindre au paquet.
Ne pas redemarrer n8n pendant la demo a 1 minute : cette attente courte reste en memoire.
Le test a 2 minutes controle separement la reprise durable.

Pour soumettre un nouveau lot fictif et verifier automatiquement les 14 messages :
```powershell
$env:SD_CHROMIUM="$env:LOCALAPPDATA/ms-playwright/chromium-1200/chrome-win64/chrome.exe"
python tests/integration/acceptance.py --batch presentation-001
```
Choisir un nom de lot neuf. Pour verifier le lot deja execute :
`python tests/integration/acceptance.py --batch saad-demo-004 --collect`.
Le test coche la prise en charge de Sara avant l'echeance.

## Installation sur un environnement neuf

```powershell
python scripts/setup.py
```
Ajouter dans le `.env` ignore un nom Compose unique et trois ports libres, par exemple
`COMPOSE_PROJECT_NAME=sd-saad-final`, `ODOO_PORT=28069`, `N8N_PORT=25678`, `MAILPIT_PORT=28025`.
Puis :
```powershell
python scripts/install.py
python -m pip install playwright
python -m playwright install chromium
```
Le navigateur deja installe sur Saad peut etre selectionne avec SD_CHROMIUM ci-dessus.
L'installateur conserve les secrets existants et attend la disponibilite des services.
Le premier chargement des images et des catalogues peut prendre plusieurs minutes.

## J+3, profil workflow separe

Le workflow final a son propre formulaire `/form/smartdigital`, son identifiant
`smartdigital-final` et un delai de 3 jours. Il partage la stack dediee, mais pas le
workflow de demonstration ni son lot. L'observation reelle ne sera conclue qu'apres
72 heures. Les attentes a 1 et 2 minutes ne constituent pas cette observation.
Voir FINAL_ACCEPTANCE.md pour le lot et l'etat observes.
Pour collecter, apres l'echeance :
`python scripts/j3.py collect`.
Garder Docker et le PC disponibles ; conserver `.env` et les volumes.

## Verifications supplementaires

```powershell
node tests/test_scoring.cjs
node tests/n8n/test_workflows.cjs
node tests/n8n/test_reservations.cjs
python tests/integration/rights.py
python scripts/test_persistence.py prepare
# Attendre plus de 2 minutes apres le redemarrage, puis :
python scripts/test_persistence.py verify
```
Les tests de panne ne doivent etre executes qu'apres les demonstrations :
`python scripts/test_robustness.py`. Ils arretent temporairement Odoo et Mailpit de
cette stack uniquement. Aucun renvoi automatique n'est autorise sur resultat ambigu.
