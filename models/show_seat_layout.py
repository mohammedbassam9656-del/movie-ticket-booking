from odoo import api, fields, models


class MovieShow(models.Model):
    _inherit = 'movie.show'

    seat_preview = fields.Char('Seat Preview', compute='_compute_seat_preview')

    @api.depends('theater_id')
    def _compute_seat_preview(self):
        for show in self:
            show.seat_preview = False

    def get_seat_layout(self):
        self.ensure_one()
        theater = self.theater_id
        per_row = theater.seats_per_row
        rows = []
        last_tier = None
        for letter, tier in theater._get_rows():
            rows.append({
                'letter': letter,
                'tier': tier,
                'first_of_tier': tier != last_tier,
                'seats': [
                    {
                        'label': "%s%s" % (letter, number),
                        'number': number,
                        'aisle': per_row > 4 and number == per_row // 2,
                    }
                    for number in range(1, per_row + 1)
                ],
            })
            last_tier = tier
        return {
            'rows': rows,
            'prices': {
                'normal': self.normal_price,
                'gold': self.gold_price,
                'platinum': self.platinum_price,
            },
            'booked': sorted(self._booked_labels()),
        }