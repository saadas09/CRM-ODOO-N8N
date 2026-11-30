# Seed using old module, then verify using upgraded module on disposable DB.
import os
key = 'fictional-upgrade-fixture'
Lead = env['crm.lead'].with_context(active_test=False)
if os.environ.get('SD_SEED') == '1':
    Lead.create({'name': 'Fictional legacy archive', 'sd_submission_id': key,
                 'active': False, 'sd_welcome_at': '2026-01-01 00:00:00',
                 'sd_handled': True, 'sd_opt_out': True})
    env.cr.commit()
    print('UPGRADE_SEEDED')
else:
    lead = Lead.search([('sd_submission_id', '=', key)])
    assert len(lead) == 1 and not lead.active
    assert lead.sd_handled and lead.sd_opt_out
    assert str(lead.sd_welcome_at) == '2026-01-01 00:00:00'
    assert Lead.create({'name': 'Retry', 'sd_submission_id': key}) == lead
    assert not lead.sd_reserve_delivery('followup')
    print('UPGRADE_VERIFIED archived identity and legacy markers preserved')
