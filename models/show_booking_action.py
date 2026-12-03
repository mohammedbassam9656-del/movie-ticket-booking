from odoo import models


class MovieShow(models.Model):
    _inherit = 'movie.show'

    def action_book(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Book Tickets',
            'res_model': 'movie.booking',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_show_id': self.id,
                'default_customer_id': self.env.user.partner_id.id,
            },
        }