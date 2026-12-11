from odoo import api, models


class MovieShow(models.Model):
    _inherit = 'movie.show'

    @api.model
    def _demo_notification(self, message, kind='success'):
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {'title': 'Demo shows', 'message': message, 'type': kind, 'sticky': False},
        }
