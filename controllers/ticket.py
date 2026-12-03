from odoo import http
from odoo.http import content_disposition, request

from .payment import MovieWebsitePayment


class MovieWebsiteTicket(MovieWebsitePayment):

    @http.route('/movies/booking/<int:booking_id>/ticket', type='http', auth='public',
                website=True)
    def ticket_pdf(self, booking_id, **kw):
        booking = self._own_booking(booking_id)
        if not booking or booking.state != 'confirmed':
            return request.redirect('/movies')
        pdf, _fmt = request.env['ir.actions.report'].sudo()._render_qweb_pdf(
            'movie_ticket_booking.action_report_booking_ticket', [booking.id])
        filename = 'Ticket-%s.pdf' % booking.name.replace('/', '-')
        return request.make_response(pdf, headers=[
            ('Content-Type', 'application/pdf'),
            ('Content-Length', len(pdf)),
            ('Content-Disposition', content_disposition(filename)),
        ])