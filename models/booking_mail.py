import logging

import pytz

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

# Time zone used for the show time printed on tickets and emails.
TICKET_TZ = 'Asia/Kolkata'


class MovieBooking(models.Model):
    _inherit = 'movie.booking'

    show_time_text = fields.Char('Show Time (text)', compute='_compute_show_time_text')

    @api.depends('show_time')
    def _compute_show_time_text(self):
        tz = pytz.timezone(TICKET_TZ)
        for rec in self:
            if rec.show_time:
                local = pytz.utc.localize(rec.show_time).astimezone(tz)
                rec.show_time_text = local.strftime('%A, %d %B %Y, %I:%M %p')
            else:
                rec.show_time_text = ''

    def _send_ticket_email(self):
        template = self.env.ref(
            'movie_ticket_booking.mail_template_booking_ticket', raise_if_not_found=False)
        if not template:
            return
        for rec in self:
            if not rec.customer_id.email:
                continue
            try:
                with self.env.cr.savepoint():
                    template.sudo().send_mail(rec.id, force_send=True)
            except Exception:
                _logger.exception("Could not send the ticket email for booking %s", rec.name)

    def action_confirm(self):
        newly_confirmed = self.filtered(lambda b: b.state == 'draft')
        result = super().action_confirm()
        newly_confirmed.filtered(lambda b: b.state == 'confirmed')._send_ticket_email()
        return result

    def action_send_ticket(self):
        self._send_ticket_email()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Ticket email',
                'message': 'Ticket email triggered. If it does not arrive, check '
                           'Settings > Technical > Emails.',
                'type': 'success',
                'sticky': False,
            },
        }