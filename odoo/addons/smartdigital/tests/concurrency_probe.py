# Run using odoo shell on an isolated fictitious database only.
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from odoo import api, SUPERUSER_ID
from psycopg2.errors import SerializationFailure

registry = env.registry

def parallel(operation):
    barrier = Barrier(2)
    def worker(index):
        for attempt in range(5):
            try:
                with registry.cursor() as cr:
                    local = api.Environment(cr, SUPERUSER_ID, {})
                    if attempt == 0:
                        cr.execute('SELECT id FROM crm_lead LIMIT 1')
                        barrier.wait(timeout=20)
                    result = operation(local)
                    cr.commit()
                    return result
            except SerializationFailure:
                continue
        raise AssertionError('Retries exhausted')
    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(worker, range(2)))

ids = parallel(lambda local: local['crm.lead'].create({'name': 'Fictional concurrent', 'sd_submission_id': 'concurrency-fixture'}).id)
assert ids[0] == ids[1], ids
wins = parallel(lambda local: local['crm.lead'].browse(ids[0]).sd_reserve_delivery('welcome'))
assert sum(bool(value) for value in wins) == 1, wins
lead = env['crm.lead'].browse(ids[0])
lead.sd_finish_delivery(next(value for value in wins if value), 'unknown')
env.cr.commit()
assert not lead.sd_reserve_delivery('welcome')
lead.active = False
env.cr.commit()
print('CONCURRENCY_OK duplicate submission, exclusive reservation, unknown blocked; archived fixture retained')
