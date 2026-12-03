from datetime import timedelta

from odoo import api, fields, models

# A show is cleaned up this many hours after its start time has passed.
PAST_SHOW_GRACE_HOURS = 0


class MovieShow(models.Model):
    _inherit = 'movie.show'

    active = fields.Boolean(default=True)

    @api.depends('movie_id.name', 'theater_id.name', 'show_time')
    @api.depends_context('tz')
    def _compute_display_name(self):
        for show in self:
            when = ''
            if show.show_time:
                local = fields.Datetime.context_timestamp(show, show.show_time)
                when = local.strftime('%d %b %Y, %I:%M %p')
            show.display_name = "%s | %s | %s" % (
                show.movie_id.name or '',
                show.theater_id.name or '',
                when,
            )

    @api.model
    def _cron_cleanup_past_shows(self):
        cutoff = fields.Datetime.now() - timedelta(hours=PAST_SHOW_GRACE_HOURS)
        past = self.search([('show_time', '<', cutoff)])
        with_bookings = past.filtered('booking_ids')
        with_bookings.write({'active': False})
        (past - with_bookings).unlink()