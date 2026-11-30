from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class Dispatch(models.Model):
    _name = 'smartdigital.dispatch'
    _description = 'Transactional delivery reservation'

    lead_id = fields.Many2one('crm.lead', required=True, ondelete='restrict')
    kind = fields.Selection([(k, k) for k in ('welcome', 'notification', 'followup')], required=True)
    state = fields.Selection([(s, s) for s in ('reserved', 'unknown', 'sent', 'cancelled')], default='reserved', required=True)
    _sql_constraints = [('lead_kind_unique', 'unique(lead_id, kind)', 'Delivery already reserved.')]


class DeliveryLead(models.Model):
    _inherit = 'crm.lead'

    def sd_reserve_delivery(self, kind):
        self.ensure_one()
        if kind not in ('welcome', 'notification', 'followup'):
            raise ValidationError('Invalid delivery kind')
        self.check_access('write')
        # A real update forces stale REPEATABLE READ transactions to retry.
        self.env.cr.execute('UPDATE crm_lead SET write_date=NOW() WHERE id=%s', [self.id])
        self.invalidate_recordset()
        marker = 'sd_' + kind + '_at'
        if self[marker] or not self.active or self.sd_opt_out:
            return False
        if kind == 'followup' and (self.sd_handled or self.probability >= 100 or self.stage_id.is_won or not self.sd_welcome_at):
            return False
        reservations = self.env['smartdigital.dispatch'].sudo()
        if reservations.search_count([('lead_id', '=', self.id), ('kind', '=', kind)]):
            return False
        return reservations.create({'lead_id': self.id, 'kind': kind}).id

    def sd_finish_delivery(self, reservation_id, outcome):
        self.ensure_one()
        self.check_access('write')
        if outcome not in ('sent', 'unknown', 'cancelled'):
            raise ValidationError('Invalid outcome')
        reservation = self.env['smartdigital.dispatch'].sudo().browse(reservation_id).exists()
        if not reservation or reservation.lead_id != self:
            raise AccessError('Invalid reservation')
        self.env.cr.execute('UPDATE crm_lead SET write_date=NOW() WHERE id=%s', [self.id])
        reservation.invalidate_recordset()
        if reservation.state == outcome:
            return True
        if reservation.state != 'reserved':
            raise ValidationError('Reconciliation by administrator required')
        reservation.write({'state': outcome})
        if outcome == 'sent':
            self.write({'sd_' + reservation.kind + '_at': fields.Datetime.now()})
        return True

    def unlink(self):
        if self.env.user.has_group('smartdigital.group_n8n') and not self.env.su:
            raise AccessError('Technical accounts cannot delete leads')
        return super().unlink()
