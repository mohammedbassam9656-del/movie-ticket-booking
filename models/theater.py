import string

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class MovieTheater(models.Model):
    _name = 'movie.theater'
    _inherit = ['image.mixin']
    _description = 'Theater'
    _order = 'name'

    name = fields.Char('Theater Name', required=True)
    location = fields.Char('Location')
    seats_per_row = fields.Integer('Seats per Row', default=10)
    normal_rows = fields.Integer('Normal Rows', default=3)
    gold_rows = fields.Integer('Gold Rows', default=3)
    platinum_rows = fields.Integer('Platinum Rows', default=2)
    capacity = fields.Integer('Seating Capacity', compute='_compute_capacity', store=True)
    active = fields.Boolean(default=True)

    @api.depends('seats_per_row', 'normal_rows', 'gold_rows', 'platinum_rows')
    def _compute_capacity(self):
        for rec in self:
            rows = rec.normal_rows + rec.gold_rows + rec.platinum_rows
            rec.capacity = rec.seats_per_row * rows

    @api.constrains('seats_per_row', 'normal_rows', 'gold_rows', 'platinum_rows')
    def _check_layout(self):
        for rec in self:
            values = (rec.seats_per_row, rec.normal_rows, rec.gold_rows, rec.platinum_rows)
            if min(values) < 0:
                raise ValidationError(_("Rows and seats cannot be negative."))
            total_rows = rec.normal_rows + rec.gold_rows + rec.platinum_rows
            if total_rows == 0 or rec.seats_per_row == 0:
                raise ValidationError(_("The theater needs at least one row and one seat per row."))
            if total_rows > 26:
                raise ValidationError(_("A theater can have at most 26 rows (A-Z)."))

    def _get_rows(self):
        """List of (row_letter, tier). Front rows (near the screen) first."""
        self.ensure_one()
        tiers = (['normal'] * self.normal_rows
                 + ['gold'] * self.gold_rows
                 + ['platinum'] * self.platinum_rows)
        return [(string.ascii_uppercase[i], tier) for i, tier in enumerate(tiers)]

    def _seat_tiers(self):
        """Dict {seat_label: tier}, e.g. {'A1': 'normal', ...}."""
        self.ensure_one()
        return {
            "%s%s" % (letter, number): tier
            for letter, tier in self._get_rows()
            for number in range(1, self.seats_per_row + 1)
        }