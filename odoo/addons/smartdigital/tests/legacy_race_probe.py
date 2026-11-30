# Demonstrate the existing read-marker/send/write race using fictional Mailpit mail.
import smtplib
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from odoo import api, SUPERUSER_ID
barrier = Barrier(2)
registry = env.registry
lead = env['crm.lead'].create({'name': 'Fictional legacy race', 'sd_submission_id': 'legacy-race-fixture'})
env.cr.commit()
lead_id = lead.id

def send(index):
    with registry.cursor() as cr:
        local = api.Environment(cr, SUPERUSER_ID, {})
        eligible = not local['crm.lead'].browse(lead_id).sd_welcome_at
        barrier.wait(timeout=20)
        if eligible:
            with smtplib.SMTP('saad-odoo-mailpit', 1025) as smtp:
                smtp.sendmail('sender@example.test', ['recipient@example.test'], 'Subject: Fictional legacy race\r\n\r\nTest only')
        return eligible
with ThreadPoolExecutor(max_workers=2) as pool:
    results = list(pool.map(send, range(2)))
assert results == [True, True], results
print('LEGACY_RACE_CONFIRMED two sends accepted by isolated Mailpit')
