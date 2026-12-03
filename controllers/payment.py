from odoo import http
from odoo.exceptions import UserError, ValidationError
from odoo.http import request

from .main import MovieWebsite


class MovieWebsitePayment(MovieWebsite):

    @http.route('/movies/booking/<int:booking_id>/pay', type='http', auth='public',
                website=True, methods=['POST'])
    def pay(self, booking_id, method='', **kw):
        booking = self._own_booking(booking_id)
        if not booking:
            return request.redirect('/movies')
        if booking.state == 'draft':
            try:
                with request.env.cr.savepoint():
                    booking.action_demo_pay(method)
            except (ValidationError, UserError) as exc:
                return request.render(
                    'movie_ticket_booking.booking_checkout',
                    self._checkout_values(booking, error=exc.args[0] if exc.args else str(exc)))
        return request.redirect('/movies/booking/%s' % booking.id)