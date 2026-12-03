from odoo import api, fields, models


class MovieBooking(models.Model):
    _inherit = 'movie.booking'

    customer_id = fields.Many2one(default=lambda self: self.env.user.partner_id)
    seat_numbers = fields.Char(readonly=False)
    available_theater_ids = fields.Many2many(
        'movie.theater', compute='_compute_available', string='Available Theaters')
    available_show_ids = fields.Many2many(
        'movie.show', compute='_compute_available', string='Available Shows')

    @api.depends('movie_id', 'theater_id')
    def _compute_available(self):
        now = fields.Datetime.now()
        Show = self.env['movie.show']
        for rec in self:
            shows = Show.search([
                ('movie_id', '=', rec.movie_id.id),
                ('show_time', '>=', now)]) if rec.movie_id else Show.browse()
            rec.available_theater_ids = shows.theater_id
            rec.available_show_ids = shows.filtered(lambda s: s.theater_id == rec.theater_id)

    @api.onchange('show_id')
    def _onchange_show_id(self):
        if self.show_id:
            self.movie_id = self.show_id.movie_id
            self.theater_id = self.show_id.theater_id
        self.seat_numbers = False

    @api.onchange('movie_id', 'theater_id')
    def _onchange_movie_theater(self):
        show = self.show_id
        if show and (show.movie_id != self.movie_id or show.theater_id != self.theater_id):
            self.show_id = False
            self.seat_numbers = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('show_id') and not (vals.get('movie_id') and vals.get('theater_id')):
                show = self.env['movie.show'].browse(vals['show_id'])
                vals.setdefault('movie_id', show.movie_id.id)
                vals.setdefault('theater_id', show.theater_id.id)
        return super().create(vals_list)