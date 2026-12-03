import secrets

from odoo import _, fields, models
from odoo.exceptions import ValidationError

DEMO_METHODS = ('upi', 'card', 'netbanking', 'counter')


class MovieBooking(models.Model):
    _inherit = 'movie.booking'

    payment_method = fields.Selection([
        ('upi', 'UPI'),
        ('card', 'Card'),
        ('netbanking', 'Net Banking'),
        ('counter', 'Pay at counter'),
    ], string='Payment Method', copy=False)
    payment_state = fields.Selection([
        ('unpaid', 'Unpaid'),
        ('paid', 'Paid'),
        ('refunded', 'Refunded'),
    ], string='Payment', default='unpaid', required=True, copy=False)
    payment_ref = fields.Char('Payment Reference', copy=False, readonly=True)
    paid_date = fields.Datetime('Paid On', copy=False, readonly=True)

    def action_demo_pay(self, method):
        """Simulated payment: no money is moved, the booking is just confirmed and marked paid."""
        self.ensure_one()
        if method not in DEMO_METHODS:
            raise ValidationError(_("Please choose a payment method."))
        values = {'payment_method': method}
        if method != 'counter':
            values.update({
                'payment_state': 'paid',
                'payment_ref': 'DEMO-%s' % secrets.token_hex(4).upper(),
                'paid_date': fields.Datetime.now(),
            })
        self.write(values)
        # Raises (and the caller rolls everything back) if the hold expired.
        self.action_confirm()

    def action_cancel(self):
        for rec in self.filtered(lambda b: b.payment_state == 'paid'):
            rec.payment_state = 'refunded'
        return super().action_cancel()