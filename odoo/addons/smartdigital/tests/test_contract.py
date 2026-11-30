from odoo.tests.common import TransactionCase
from odoo.exceptions import AccessError


class TestContract(TransactionCase):
    def test_duplicate_archive(self):
        lead = self.env['crm.lead'].create({'name': 'Fictional', 'sd_submission_id': 'test-archive'})
        lead.active = False
        same = self.env['crm.lead'].create({'name': 'Retry', 'sd_submission_id': 'test-archive'})
        self.assertEqual(lead, same)
        self.assertFalse(same.active)

    def test_reservation(self):
        lead = self.env['crm.lead'].create({'name': 'Fictional', 'sd_submission_id': 'test-reserve'})
        reservation = lead.sd_reserve_delivery('welcome')
        self.assertTrue(reservation)
        self.assertFalse(lead.sd_reserve_delivery('welcome'))
        lead.sd_finish_delivery(reservation, 'unknown')
        self.assertFalse(lead.sd_reserve_delivery('welcome'))
        self.assertFalse(lead.sd_welcome_at)

    def test_followup_stops(self):
        lead = self.env['crm.lead'].create({'name': 'Fictional', 'sd_submission_id': 'test-stop', 'sd_welcome_at': '2026-01-01 00:00:00'})
        for values in ({'sd_handled': True}, {'sd_handled': False, 'sd_opt_out': True}, {'sd_opt_out': False, 'active': False}):
            lead.write(values)
            self.assertFalse(lead.sd_reserve_delivery('followup'))

    def test_rights(self):
        user = self.env['res.users'].create({'name': 'Fictional integration', 'login': 'fictional-n8n', 'groups_id': [(6, 0, [self.env.ref('smartdigital.group_n8n').id])]})
        lead = self.env['crm.lead'].with_user(user).create({'name': 'Fictional', 'sd_submission_id': 'test-rights'})
        lead.write({'sd_score': 50})
        self.assertEqual(lead.read(['name', 'sd_score'])[0]['sd_score'], 50)
        reservation = lead.sd_reserve_delivery('welcome')
        self.assertTrue(reservation)
        lead.sd_finish_delivery(reservation, 'sent')
        self.assertTrue(lead.sd_welcome_at)
        self.assertTrue(lead.sd_reserve_delivery('followup'))
        with self.assertRaises(AccessError):
            lead.unlink()
        with self.assertRaises(AccessError):
            self.env['ir.config_parameter'].with_user(user).set_param('fictional', 'denied')
    def test_sent_transition_and_legacy_marker(self):
        from odoo.exceptions import ValidationError
        lead = self.env['crm.lead'].create({'name': 'Fictional transitions', 'sd_submission_id': 'test-transitions'})
        reservation = lead.sd_reserve_delivery('notification')
        lead.sd_finish_delivery(reservation, 'sent')
        stamp = lead.sd_notification_at
        lead.sd_finish_delivery(reservation, 'sent')
        self.assertEqual(stamp, lead.sd_notification_at)
        with self.assertRaises(ValidationError):
            lead.sd_finish_delivery(reservation, 'unknown')
        self.assertFalse(lead.sd_reserve_delivery('notification'))
        lead.sd_welcome_at = '2026-01-01 00:00:00'
        self.assertFalse(lead.sd_reserve_delivery('welcome'))
        lead.probability = 100
        self.assertFalse(lead.sd_reserve_delivery('followup'))
