# Integration contract (Saad / Ayoub / Tarik)

Base: abd0b37e0988e0351e6ab3855b60e0ba3d22d2e9.
Bootstrap group: smartdigital.group_n8n (SmartDigital n8n integration).
Create a dedicated account with this group only; do not add Sales or Settings groups.
ACLs in Odoo are additive. This account may read/create/update submitted CRM leads,
but cannot delete them or administer system parameters. Do not reuse an administrator.

Existing crm.lead fields and sd_submission_id format are unchanged. Archived submissions
are returned unchanged on retry. Concurrent duplicate insert conflicts request an Odoo
RPC transaction retry (SerializationFailure); non-RPC callers must retry the entire transaction.

Proposed integration interface, requiring an integration PR before production:
- crm.lead.sd_reserve_delivery([lead_id], kind), kind = welcome|notification|followup.
  Returns a positive reservation id, or false (do not send).
- Commit the successful RPC before SMTP. Only the winning caller may send.
- crm.lead.sd_finish_delivery([lead_id], reservation_id, outcome), outcome =
  sent|unknown|cancelled. Returns true. Sent writes the corresponding existing sd_*_at.
- unknown, cancelled and abandoned reserved entries never expire or automatically retry.
  Unknown SMTP results require administrator reconciliation; do not resend blindly.
- Repeating the same final outcome is idempotent; changing a final outcome is rejected.
- Existing sent markers prevent reservation. Existing workflows must adopt this interface:
  their read -> SMTP -> write sequence does NOT itself prevent parallel delivery.
- Followup additionally requires welcome, and blocks handled, opposition, archive and won.
- A reservation is permission to attempt at reservation time; status changes after reservation
  cannot recall SMTP. Re-read before SMTP to minimize that window.

No workflow or shared bootstrap changes are included. Tarik merges only after joint acceptance.

## Reproduction / acceptance (2026-11-30)

Dedicated Docker network `saad-odoo-test`, containers prefixed `saad-odoo-`.
Images: odoo:18.0 (reports 18.0-20261124), postgres:16, axllent/mailpit:v1.27.4.
No published ports. PostgreSQL trust authentication is confined to this disposable test network.
Do not use this database configuration in production. No real customer data used.
Mount this checkout's odoo/addons read-only at /mnt/extra-addons.

Commands executed inside the dedicated Odoo containers:
```
odoo --db_host=saad-odoo-db --db_user=odoo -d saad_fresh -i smartdigital --without-demo=all --test-enable --test-tags=/smartdigital --stop-after-init
odoo --db_host=saad-odoo-db --db_user=odoo -d saad_test -u smartdigital --test-enable --test-tags=/smartdigital --stop-after-init
odoo shell --db_host=saad-odoo-db --db_user=odoo -d saad_test --no-http < /mnt/extra-addons/smartdigital/tests/concurrency_probe.py
odoo shell --db_host=saad-odoo-db --db_user=odoo -d saad_test --no-http < /mnt/extra-addons/smartdigital/tests/legacy_race_probe.py
```
Probe scripts use committed fixtures; run once per disposable database.
Concurrency probe: same id returned to both creators, one reservation winner,
unknown SMTP blocked. Archived fixture survives module update (SQL count=1, active=false).
Legacy race probe: two independent readers both send the same type for the same lead;
both fictional messages accepted by Mailpit. This reproduces the workflow algorithm,
not an end-to-end execution of n8n.

Limits: no production data migration, no live n8n RPC end-to-end acceptance, no external SMTP.
Direct upgrade from the module at the base SHA was also executed on saad_baseline:
install old module, run upgrade_probe.py with SD_SEED=1, mount new module, run -u
smartdigital with test tags, run upgrade_probe.py without SD_SEED. All five tests pass;
archived identity, welcome timestamp, handled and opposition flags survive unchanged. Internal User is implied by the
integration group for CRM/mail framework access; standard internal-user rights remain.
The integration group grants no Sales manager or Settings role. Administrator reconciliation
of unknown delivery is deliberately manual; no automatic resend/release endpoint is provided.
Raw test logs stay in Docker and are not committed or attached.

Final results: fresh installation 5 tests, 0 failures/errors; old-release upgrade 5 tests,
0 failures/errors. Both concurrency probes and migration verification passed.
