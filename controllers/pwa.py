import json

from odoo import http
from odoo.http import request

ICON_PATH = '/movie_ticket_booking/static/pwa'

OFFLINE_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Offline</title>
<style>
body{font-family:Arial,sans-serif;display:flex;align-items:center;justify-content:center;
height:100vh;margin:0;background:#f8f9fa;color:#333;text-align:center}
button{margin-top:16px;padding:10px 22px;border:0;border-radius:8px;background:#1ea83c;
color:#fff;font-size:16px}
</style></head>
<body><div><h2>You are offline</h2>
<p>Please check your internet connection to book tickets.</p>
<button onclick="location.reload()">Try again</button></div></body></html>"""

SERVICE_WORKER_JS = r"""
var CACHE = "mtb-pwa-v1";
var OFFLINE_URL = "/movies/offline";
var PRECACHE = [OFFLINE_URL, "/movie_ticket_booking/static/pwa/icon-192.png"];

self.addEventListener("install", function (event) {
    event.waitUntil(
        caches.open(CACHE)
            .then(function (cache) { return cache.addAll(PRECACHE); })
            .then(function () { return self.skipWaiting(); })
    );
});

self.addEventListener("activate", function (event) {
    event.waitUntil(
        caches.keys()
            .then(function (keys) {
                return Promise.all(keys.filter(function (key) { return key !== CACHE; })
                    .map(function (key) { return caches.delete(key); }));
            })
            .then(function () { return self.clients.claim(); })
    );
});

function isStatic(url) {
    return url.pathname.indexOf("/web/assets/") === 0
        || url.pathname.indexOf("/web/static/") === 0
        || url.pathname.indexOf("/movie_ticket_booking/static/") === 0;
}

self.addEventListener("fetch", function (event) {
    var request = event.request;
    if (request.method !== "GET") {
        return;
    }
    var url = new URL(request.url);
    if (url.origin !== self.location.origin) {
        return;
    }

    // Pages: always from the network (they contain live seat data and private
    // booking details). Only when offline show the offline page.
    if (request.mode === "navigate") {
        event.respondWith(
            fetch(request).catch(function () { return caches.match(OFFLINE_URL); })
        );
        return;
    }

    // Static files: network first, cached copy when offline.
    if (isStatic(url)) {
        event.respondWith(
            fetch(request).then(function (response) {
                if (response && response.status === 200) {
                    var copy = response.clone();
                    caches.open(CACHE).then(function (cache) { cache.put(request, copy); });
                }
                return response;
            }).catch(function () {
                return caches.match(request).then(function (cached) {
                    return cached || Response.error();
                });
            })
        );
    }
});
"""


class MoviePWA(http.Controller):

    @http.route('/movies/manifest.webmanifest', type='http', auth='public',
                methods=['GET'], sitemap=False)
    def manifest(self, **kw):
        data = {
            'name': 'Movie Ticket Booking',
            'short_name': 'Movies',
            'description': 'Book movie tickets online',
            'start_url': '/movies',
            'scope': '/movies',
            'display': 'standalone',
            'orientation': 'portrait',
            'background_color': '#ffffff',
            'theme_color': '#1e1b4b',
            'icons': [
                {'src': ICON_PATH + '/icon-192.png', 'sizes': '192x192',
                 'type': 'image/png', 'purpose': 'any'},
                {'src': ICON_PATH + '/icon-512.png', 'sizes': '512x512',
                 'type': 'image/png', 'purpose': 'any'},
                {'src': ICON_PATH + '/icon-maskable-512.png', 'sizes': '512x512',
                 'type': 'image/png', 'purpose': 'maskable'},
            ],
        }
        return request.make_response(json.dumps(data), headers=[
            ('Content-Type', 'application/manifest+json; charset=utf-8'),
            ('Cache-Control', 'no-cache'),
        ])

    @http.route('/movies/sw.js', type='http', auth='public', methods=['GET'],
                sitemap=False)
    def service_worker(self, **kw):
        return request.make_response(SERVICE_WORKER_JS, headers=[
            ('Content-Type', 'application/javascript; charset=utf-8'),
            ('Service-Worker-Allowed', '/movies'),
            ('Cache-Control', 'no-cache'),
        ])

    @http.route('/movies/offline', type='http', auth='public', methods=['GET'],
                sitemap=False)
    def offline(self, **kw):
        return request.make_response(OFFLINE_HTML, headers=[
            ('Content-Type', 'text/html; charset=utf-8'),
        ])
