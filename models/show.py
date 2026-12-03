from odoo import api, fields, models

TIER_COLORS = {'normal': '#6c757d', 'gold': '#d4a017', 'platinum': '#7b3fb5'}


class MovieShow(models.Model):
    _name = 'movie.show'
    _description = 'Movie Show'
    _order = 'show_time desc'

    movie_id = fields.Many2one('movie.movie', 'Movie', required=True, ondelete='restrict')
    theater_id = fields.Many2one('movie.theater', 'Theater', required=True, ondelete='restrict')
    show_time = fields.Datetime('Show Time', required=True)
    normal_price = fields.Float('Normal Price', required=True, default=100.0)
    gold_price = fields.Float('Gold Price', required=True, default=150.0)
    platinum_price = fields.Float('Platinum Price', required=True, default=200.0)
    capacity = fields.Integer(related='theater_id.capacity', string='Capacity')
    booking_ids = fields.One2many('movie.booking', 'show_id', string='Bookings')
    booked_seats = fields.Integer('Booked Seats', compute='_compute_seats')
    available_seats = fields.Integer('Available Seats', compute='_compute_seats')
    seat_map = fields.Html('Seat Map', compute='_compute_seat_map', sanitize=False)

    def _price_for(self, tier):
        self.ensure_one()
        return {
            'normal': self.normal_price,
            'gold': self.gold_price,
            'platinum': self.platinum_price,
        }.get(tier, 0.0)

    def _booked_labels(self):
        self.ensure_one()
        labels = set()
        for booking in self.booking_ids.filtered(lambda b: b.state == 'confirmed'):
            labels.update(booking._labels())
        return labels

    @api.depends('booking_ids.seat_numbers', 'booking_ids.state', 'theater_id.capacity')
    def _compute_seats(self):
        for show in self:
            booked = len(show._booked_labels())
            show.booked_seats = booked
            show.available_seats = show.theater_id.capacity - booked

    @api.depends('booking_ids.seat_numbers', 'booking_ids.state',
                 'theater_id.seats_per_row', 'theater_id.normal_rows',
                 'theater_id.gold_rows', 'theater_id.platinum_rows',
                 'normal_price', 'gold_price', 'platinum_price')
    def _compute_seat_map(self):
        for show in self:
            theater = show.theater_id
            if not theater or not show.id:
                show.seat_map = False
                continue
            booked = show._booked_labels()
            html = [
                '<div style="text-align:center; overflow-x:auto; padding:10px;">',
                '<div style="margin:0 auto 22px; width:70%; padding:6px; background:#343a40;'
                'color:#fff; letter-spacing:6px; border-radius:0 0 50% 50% / 0 0 25px 25px;">'
                'SCREEN</div>',
            ]
            last_tier = None
            for letter, tier in theater._get_rows():
                if tier != last_tier:
                    html.append(
                        '<div style="margin:12px 0 4px; font-weight:bold; color:%s;">'
                        '%s - %s</div>' % (TIER_COLORS[tier], tier.upper(), show._price_for(tier)))
                    last_tier = tier
                html.append('<div style="white-space:nowrap;">')
                html.append('<span style="display:inline-block; width:24px; font-weight:bold;">%s</span>' % letter)
                for number in range(1, theater.seats_per_row + 1):
                    label = "%s%s" % (letter, number)
                    color = '#dc3545' if label in booked else TIER_COLORS[tier]
                    opacity = '0.45' if label in booked else '1'
                    html.append(
                        '<span title="%s" style="display:inline-block; width:28px; height:28px;'
                        'margin:2px; line-height:28px; font-size:11px; color:#fff; border-radius:5px;'
                        'background:%s; opacity:%s;">%s</span>' % (label, color, opacity, number))
                html.append('</div>')
            html.append(
                '<div style="margin-top:16px; font-size:12px;">'
                '<span style="background:#6c757d;color:#fff;padding:2px 8px;border-radius:4px;">Normal</span> '
                '<span style="background:#d4a017;color:#fff;padding:2px 8px;border-radius:4px;">Gold</span> '
                '<span style="background:#7b3fb5;color:#fff;padding:2px 8px;border-radius:4px;">Platinum</span> '
                '<span style="background:#dc3545;color:#fff;padding:2px 8px;border-radius:4px;opacity:.6;">Booked</span>'
                '</div></div>')
            show.seat_map = ''.join(html)

    @api.depends('movie_id.name', 'theater_id.name', 'show_time')
    def _compute_display_name(self):
        for show in self:
            show.display_name = "%s | %s | %s" % (
                show.movie_id.name or '',
                show.theater_id.name or '',
                fields.Datetime.to_string(show.show_time) if show.show_time else '',
            )