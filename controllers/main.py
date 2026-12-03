from datetime import timedelta

import pytz
from werkzeug.exceptions import NotFound

from odoo import _, fields, http
from odoo.exceptions import UserError, ValidationError
from odoo.http import request
from odoo.tools.image import image_data_uri

# Show times are displayed in this time zone on the website.
DISPLAY_TZ = 'Asia/Kolkata'
MAX_SEATS_PER_BOOKING = 10
HOLD_MINUTES = 10
PLACEHOLDER = '/web/static/img/placeholder.png'


def _local(dt):
    return pytz.utc.localize(dt).astimezone(pytz.timezone(DISPLAY_TZ))


def _image(record, field):
    data = record[field]
    return image_data_uri(data) if data else PLACEHOLDER


def _duration_text(hours):
    if not hours:
        return ''
    total_minutes = int(round(hours * 60))
    return '%dh %02dm' % (total_minutes // 60, total_minutes % 60)


class MovieWebsite(http.Controller):

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------
    def _future_shows(self, movie=None):
        domain = [('show_time', '>=', fields.Datetime.now())]
        if movie:
            domain.append(('movie_id', '=', movie.id))
        return request.env['movie.show'].sudo().search(domain, order='show_time asc')

    def _get_movie(self, movie_id):
        movie = request.env['movie.movie'].sudo().browse(movie_id).exists()
        if not movie or not movie.active:
            raise NotFound()
        return movie

    def _get_partner(self, name, phone, email):
        user = request.env.user
        if not user._is_public():
            return user.partner_id
        Partner = request.env['res.partner'].sudo()
        partner = Partner.search([('email', '=ilike', email.strip())], limit=1)
        if not partner:
            partner = Partner.create({
                'name': name.strip(),
                'phone': phone.strip(),
                'email': email.strip(),
            })
        return partner

    def _own_booking(self, booking_id):
        booking = request.env['movie.booking'].sudo().browse(booking_id).exists()
        user = request.env.user
        allowed = booking and (
            booking_id in request.session.get('movie_booking_ids', [])
            or (not user._is_public() and booking.customer_id == user.partner_id))
        return booking if allowed else None

    def _seat_values(self, show, **extra):
        layout = show.get_seat_layout()
        user = request.env.user
        partner = None if user._is_public() else user.partner_id
        values = {
            'show': show,
            'movie': show.movie_id,
            'theater': show.theater_id,
            'when': _local(show.show_time).strftime('%A, %d %B %Y, %I:%M %p'),
            'layout': layout,
            'prices_txt': {tier: '%g' % price for tier, price in layout['prices'].items()},
            'max_seats': MAX_SEATS_PER_BOOKING,
            'name': partner.name if partner else '',
            'phone': partner.phone if partner else '',
            'email': partner.email if partner else '',
            'error': False,
        }
        values.update(extra)
        return values

    def _checkout_values(self, booking, error=False):
        now = fields.Datetime.now()
        if booking.state == 'cancelled':
            status = 'cancelled'
        elif not booking.hold_expires or booking.hold_expires <= now:
            status = 'expired'
        else:
            status = 'hold'
        seconds = int((booking.hold_expires - now).total_seconds()) if status == 'hold' else 0
        return {
            'booking': booking,
            'status': status,
            'seconds': seconds,
            'when': _local(booking.show_id.show_time).strftime('%A, %d %B %Y, %I:%M %p'),
            'poster': _image(booking.movie_id, 'image_256'),
            'error': error,
        }

    # ------------------------------------------------------------------
    # pages
    # ------------------------------------------------------------------
    @http.route('/movies', type='http', auth='public', website=True, sitemap=True)
    def movies(self, **kw):
        movies = request.env['movie.movie'].sudo().search([('active', '=', True)])
        upcoming = self._future_shows()
        items = []
        for movie in movies:
            items.append({
                'movie': movie,
                'poster': _image(movie, 'image_256'),
                'duration': _duration_text(movie.duration),
                'show_count': len(upcoming.filtered(lambda s: s.movie_id == movie)),
            })
        return request.render('movie_ticket_booking.movies_list', {'items': items})

    @http.route('/movies/<int:movie_id>', type='http', auth='public', website=True)
    def movie_detail(self, movie_id, **kw):
        movie = self._get_movie(movie_id)
        theaters = {}
        for show in self._future_shows(movie):
            local = _local(show.show_time)
            entry = theaters.setdefault(show.theater_id.id, {
                'theater': show.theater_id,
                'image': _image(show.theater_id, 'image_128'),
                'days': {},
            })
            entry['days'].setdefault(local.date(), []).append({
                'show': show,
                'time': local.strftime('%I:%M %p'),
                'available': show.available_seats,
            })
        blocks = []
        for entry in theaters.values():
            blocks.append({
                'theater': entry['theater'],
                'image': entry['image'],
                'days': [(day.strftime('%a, %d %b %Y'), shows)
                         for day, shows in entry['days'].items()],
            })
        return request.render('movie_ticket_booking.movie_detail', {
            'movie': movie,
            'poster': _image(movie, 'image_512'),
            'duration': _duration_text(movie.duration),
            'blocks': blocks,
        })

    @http.route('/movies/show/<int:show_id>', type='http', auth='public', website=True)
    def show_seats(self, show_id, **kw):
        show = request.env['movie.show'].sudo().browse(show_id).exists()
        if not show:
            raise NotFound()
        if show.show_time < fields.Datetime.now():
            return request.redirect('/movies/%s' % show.movie_id.id)
        return request.render('movie_ticket_booking.show_seats', self._seat_values(show))

    @http.route('/movies/book', type='http', auth='public', website=True,
                methods=['POST'])
    def book(self, show_id=0, seats='', name='', phone='', email='', **kw):
        show = request.env['movie.show'].sudo().browse(int(show_id or 0)).exists()
        if not show:
            return request.redirect('/movies')

        def fail(message):
            return request.render('movie_ticket_booking.show_seats', self._seat_values(
                show, error=message, name=name, phone=phone, email=email))

        labels = []
        for label in seats.split(','):
            label = label.strip()
            if label and label not in labels:
                labels.append(label)

        if not (name.strip() and phone.strip() and email.strip()):
            return fail(_("Please fill in your name, phone number and email."))
        if show.show_time < fields.Datetime.now():
            return fail(_("This show has already started."))
        if not labels:
            return fail(_("Please select at least one seat."))
        if len(labels) > MAX_SEATS_PER_BOOKING:
            return fail(_("You can book at most %s seats at a time.") % MAX_SEATS_PER_BOOKING)
        if any(label not in show.theater_id._seat_tiers() for label in labels):
            return fail(_("Invalid seat selection."))

        partner = self._get_partner(name, phone, email)
        try:
            with request.env.cr.savepoint():
                # Lock the show row so two visitors cannot take the same seat at once.
                request.env.cr.execute(
                    "SELECT id FROM movie_show WHERE id = %s FOR UPDATE", [show.id])
                show.invalidate_recordset()
                taken = show._booked_labels()
                clash = [label for label in labels if label in taken]
                if clash:
                    raise ValidationError(_(
                        "Sorry, seat(s) %s were just taken. Please choose other seats.")
                        % ', '.join(clash))
                booking = request.env['movie.booking'].sudo().create({
                    'show_id': show.id,
                    'customer_id': partner.id,
                    'seat_numbers': ','.join(labels),
                    'hold_expires': fields.Datetime.now() + timedelta(minutes=HOLD_MINUTES),
                })
        except (ValidationError, UserError) as exc:
            return fail(exc.args[0] if exc.args else str(exc))

        booking_ids = request.session.get('movie_booking_ids', [])
        booking_ids.append(booking.id)
        request.session['movie_booking_ids'] = booking_ids
        return request.redirect('/movies/booking/%s' % booking.id)

    @http.route('/movies/booking/<int:booking_id>', type='http', auth='public',
                website=True)
    def confirmation(self, booking_id, **kw):
        booking = self._own_booking(booking_id)
        if not booking:
            return request.redirect('/movies')
        if booking.state == 'confirmed':
            return request.render('movie_ticket_booking.booking_confirmation', {
                'booking': booking,
                'when': _local(booking.show_id.show_time).strftime('%A, %d %B %Y, %I:%M %p'),
                'poster': _image(booking.movie_id, 'image_256'),
            })
        return request.render('movie_ticket_booking.booking_checkout',
                              self._checkout_values(booking))

    @http.route('/movies/booking/<int:booking_id>/confirm', type='http', auth='public',
                website=True, methods=['POST'])
    def confirm(self, booking_id, **kw):
        booking = self._own_booking(booking_id)
        if not booking:
            return request.redirect('/movies')
        if booking.state == 'draft':
            try:
                with request.env.cr.savepoint():
                    booking.action_confirm()
            except (ValidationError, UserError) as exc:
                return request.render(
                    'movie_ticket_booking.booking_checkout',
                    self._checkout_values(booking, error=exc.args[0] if exc.args else str(exc)))
        return request.redirect('/movies/booking/%s' % booking.id)

    @http.route('/movies/booking/<int:booking_id>/cancel', type='http', auth='public',
                website=True, methods=['POST'])
    def cancel(self, booking_id, **kw):
        booking = self._own_booking(booking_id)
        if not booking:
            return request.redirect('/movies')
        movie_id = booking.movie_id.id
        if booking.state == 'draft':
            booking.action_cancel()
            booking.write({'hold_expires': False})
        return request.redirect('/movies/%s' % movie_id)