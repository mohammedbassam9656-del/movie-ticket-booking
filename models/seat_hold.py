from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class MovieShow(models.Model):
    _inherit = 'movie.show'

    def _booked_labels(self):
        """Seats of confirmed bookings plus seats of bookings that are still on hold."""
        self.ensure_one()
        now = fields.Datetime.now()
        skip = set(self.env.context.get('skip_hold_ids', []))
        labels = set()
        for booking in self.booking_ids:
            if booking.state == 'confirmed':
                labels.update(booking._labels())
            elif (booking.state == 'draft' and booking.hold_expires
                  and booking.hold_expires > now and booking.id not in skip):
                labels.update(booking._labels())
        return labels


class MovieBooking(models.Model):
    _inherit = 'movie.booking'

    hold_expires = fields.Datetime('Hold Expires', copy=False, readonly=True)

    def action_confirm(self):
        now = fields.Datetime.now()
        for rec in self:
            if rec.state == 'draft' and rec.hold_expires and rec.hold_expires <= now:
                raise ValidationError(
                    _("Your seat hold has expired. Please select the seats again."))
        result = super(MovieBooking, self.with_context(skip_hold_ids=self.ids)).action_confirm()
        self.filtered(lambda b: b.state == 'confirmed').write({'hold_expires': False})
        return result

    @api.model
    def _cron_release_expired_holds(self):
        expired = self.search([
            ('state', '=', 'draft'),
            ('hold_expires', '!=', False),
            ('hold_expires', '<=', fields.Datetime.now()),
        ])
        expired.write({'state': 'cancelled', 'seat_numbers': False, 'hold_expires': False})