from odoo import fields, models


class MovieMovie(models.Model):
    _name = 'movie.movie'
    _inherit = ['image.mixin']
    _description = 'Movie'
    _order = 'name'

    name = fields.Char('Title', required=True)
    genre = fields.Char('Genre')
    duration = fields.Float('Duration (hours)')
    release_date = fields.Date('Release Date')
    active = fields.Boolean(default=True)
    show_ids = fields.One2many('movie.show', 'movie_id', string='Shows')
    upcoming_show_ids = fields.Many2many(
        'movie.show', compute='_compute_upcoming_show_ids', string='Upcoming Shows')

    def _compute_upcoming_show_ids(self):
        now = fields.Datetime.now()
        for movie in self:
            shows = movie.show_ids.filtered(lambda s: s.show_time and s.show_time >= now)
            movie.upcoming_show_ids = shows.sorted(
                key=lambda s: (s.theater_id.name or '', s.show_time))