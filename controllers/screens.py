from odoo import http
from odoo.http import request

from .main import _duration_text, _image, _local
from .ticket import MovieWebsiteTicket


class MovieWebsiteScreens(MovieWebsiteTicket):

    @http.route()
    def movie_detail(self, movie_id, **kw):
        movie = self._get_movie(movie_id)
        cinemas = {}
        for show in self._future_shows(movie):
            screen = show.theater_id
            cinema = screen.cinema_id
            key = cinema.id or -screen.id
            local = _local(show.show_time)
            entry = cinemas.setdefault(key, {
                'name': cinema.name or screen.name,
                'location': cinema.location or screen.location,
                'image': _image(cinema or screen, 'image_128'),
                'days': {},
            })
            entry['days'].setdefault(local.date(), []).append({
                'show': show,
                'time': local.strftime('%I:%M %p'),
                'screen': screen.screen_name if cinema else '',
                'available': show.available_seats,
            })
        blocks = []
        for entry in cinemas.values():
            blocks.append({
                'name': entry['name'],
                'location': entry['location'],
                'image': entry['image'],
                'days': [(day.strftime('%a, %d %b %Y'), shows)
                         for day, shows in entry['days'].items()],
            })
        return request.render('movie_ticket_booking.movie_detail_screens', {
            'movie': movie,
            'poster': _image(movie, 'image_512'),
            'duration': _duration_text(movie.duration),
            'blocks': blocks,
        })
