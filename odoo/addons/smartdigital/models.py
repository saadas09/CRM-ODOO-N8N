from odoo import api, fields, models
from psycopg2.errors import UniqueViolation, SerializationFailure


class Lead(models.Model):
    _inherit = 'crm.lead'

    sd_submission_id = fields.Char('Identifiant de soumission', index=True, copy=False)
    sd_service = fields.Char('Service demandé')
    sd_budget = fields.Float('Budget (DH)')
    sd_urgent = fields.Boolean('Projet urgent')
    sd_received = fields.Datetime('Demande reçue le')
    sd_source = fields.Char('Provenance')
    sd_score = fields.Integer('Score / 100')
    sd_category = fields.Char('Catégorie commerciale')
    sd_breakdown = fields.Text('Détail du score et enrichissement')
    sd_handled = fields.Boolean('Pris en charge', tracking=True)
    sd_opt_out = fields.Boolean('Opposition au contact')
    sd_welcome_at = fields.Datetime('Bienvenue envoyée le', copy=False)
    sd_notification_at = fields.Datetime('Notification envoyée le', copy=False)
    sd_followup_at = fields.Datetime('Relance envoyée le', copy=False)
    sd_stop_reason = fields.Char('Raison de fin du suivi', copy=False)

    _sql_constraints = [
        ('sd_submission_unique', 'unique(sd_submission_id)', 'Cette demande existe déjà.')
    ]

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access_rights('create')
        result = self.browse()
        for vals in vals_list:
            key = vals.get('sd_submission_id')
            if key:
                # Serialize simultaneous retries. PostgreSQL unique constraint remains the final guard.
                self.env.cr.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', [key])
                existing = self.with_context(active_test=False).search([('sd_submission_id', '=', key)], limit=1)
                if existing:
                    result += existing
                    continue
            try:
                with self.env.cr.savepoint():
                    result += super().create([vals])
            except UniqueViolation as error:
                if key and error.diag.constraint_name == 'crm_lead_sd_submission_unique':
                    # Odoo RPC retries serialization failures with a fresh snapshot.
                    raise SerializationFailure('Concurrent submission; retry transaction') from error
                raise
        return result
