from datetime import datetime, timedelta

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

DEMO_TZ = 'Asia/Kolkata'
DEMO_DAYS = 5
DEMO_TIMES = [(10, 30), (14, 0), (18, 30), (22, 0)]   # 10:30 AM, 2:00 PM, 6:30 PM, 10:00 PM

# Layouts used when demo screens are created automatically.
SCREEN_PRESETS = {
    2: {'seats_per_row': 10, 'normal_rows': 3, 'gold_rows': 3, 'platinum_rows': 2},
    3: {'seats_per_row': 8, 'normal_rows': 3, 'gold_rows': 2, 'platinum_rows': 1},
}


class MovieTheater(models.Model):
    """A 'theater' record is one screen of a cinema (it owns the seat layout)."""
    _inherit = 'movie.theater'

    cinema_id = fields.Many2one('movie.cinema', 'Cinema')
    screen_name = fields.Char('Screen', default='Screen 1')
    name = fields.Char(compute='_compute_name', store=True, readonly=False, precompute=True)
    location = fields.Char(compute='_compute_location', store=True, readonly=False)

    @api.depends('cinema_id.name', 'screen_name')
    def _compute_name(self):
        for rec in self:
            if rec.cinema_id:
                rec.name = "%s – %s" % (rec.cinema_id.name, rec.screen_name or 'Screen')
            else:
                rec.name = rec.name or False

    @api.depends('cinema_id.location')
    def _compute_location(self):
        for rec in self:
            if rec.cinema_id:
                rec.location = rec.cinema_id.location
            else:
                rec.location = rec.location or False

    @api.model
    def _convert_to_cinemas(self):
        """Give every stand-alone theater its own cinema (as 'Screen 1'). Safe to run again."""
        Cinema = self.env['movie.cinema']
        for theater in self.search([('cinema_id', '=', False)]):
            cinema = Cinema.create({
                'name': theater.name,
                'location': theater.location,
                'image_1920': theater.image_1920,
            })
            theater.write({'cinema_id': cinema.id, 'screen_name': 'Screen 1'})

    @api.model
    def _ensure_screens(self, count=3):
        """Make sure every cinema has Screen 1..count (used for the demo)."""
        for cinema in self.env['movie.cinema'].search([]):
            existing = set(cinema.theater_ids.mapped('screen_name'))
            for number in range(1, count + 1):
                label = 'Screen %s' % number
                if label in existing:
                    continue
                values = dict(SCREEN_PRESETS.get(number, SCREEN_PRESETS[2]))
                values.update({'cinema_id': cinema.id, 'screen_name': label})
                self.create(values)


class MovieShow(models.Model):
    _inherit = 'movie.show'

    @api.constrains('theater_id', 'show_time')
    def _check_screen_free(self):
        for show in self:
            clash = self.search_count([
                ('theater_id', '=', show.theater_id.id),
                ('show_time', '=', show.show_time),
                ('id', '!=', show.id),
            ])
            if clash:
                raise ValidationError(_("This screen already has a show at that time."))

    @api.model
    def generate_demo_shows(self):
        self.env['movie.theater']._convert_to_cinemas()
        self.env['movie.theater']._ensure_screens(3)

        movies = self.env['movie.movie'].search([], order='id')
        screens = self.env['movie.theater'].search([('cinema_id', '!=', False)],
                                                   order='cinema_id, id')
        if not movies or not screens:
            return self._demo_notification('Add at least one movie and one cinema first.', 'warning')

        tz = pytz.timezone(DEMO_TZ)
        now_utc = fields.Datetime.now()
        today_local = pytz.utc.localize(now_utc).astimezone(tz).date()
        total_screens = len(screens)
        created = 0
        for day in range(DEMO_DAYS):
            for slot, (hour, minute) in enumerate(DEMO_TIMES):
                local = tz.localize(datetime.combine(
                    today_local + timedelta(days=day),
                    datetime.min.time()).replace(hour=hour, minute=minute))
                show_time = local.astimezone(pytz.utc).replace(tzinfo=None)
                if show_time <= now_utc:
                    continue
                used = set()
                for index, movie in enumerate(movies):
                    base = (index * 2 + slot + day) % total_screens
                    screen = None
                    for offset in range(total_screens):
                        candidate = screens[(base + offset) % total_screens]
                        if candidate.id not in used:
                            screen = candidate
                            break
                    if not screen:
                        continue   # more movies than screens in this time slot
                    used.add(screen.id)
                    if self.search_count([('theater_id', '=', screen.id),
                                          ('show_time', '=', show_time)]):
                        continue
                    self.create({
                        'movie_id': movie.id,
                        'theater_id': screen.id,
                        'show_time': show_time,
                    })
                    created += 1
        return self._demo_notification(
            '%s new show(s) created for the next %s days.' % (created, DEMO_DAYS))
