from odoo import api, fields, models


class MovieCinema(models.Model):
    _name = 'movie.cinema'
    _inherit = ['image.mixin']
    _description = 'Cinema'
    _order = 'name'

    name = fields.Char('Cinema Name', required=True)
    location = fields.Char('Location')
    active = fields.Boolean(default=True)
    theater_ids = fields.One2many('movie.theater', 'cinema_id', string='Screens')
    screen_count = fields.Integer('Screens', compute='_compute_screen_count')

    @api.depends('theater_ids')
    def _compute_screen_count(self):
        for cinema in self:
            cinema.screen_count = len(cinema.theater_ids)
