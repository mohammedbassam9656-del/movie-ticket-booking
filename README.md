# 🎬 Movie Ticket Booking for Odoo 17

A custom Odoo 17 module for booking movie tickets, with a BookMyShow-style seat map,
a public booking website, seat holds, demo payment, ticket PDFs and confirmation emails.

**▶ Demo video:** [https://youtu.be/LpJs9j5hY1k]

![Seat selection](docs/01-seat-map.png)

## Features

### For customers (website)
- Browse movies, then pick a **cinema, date, time and screen** (Screen 1 / 2 / 3)
- Click-to-select **seat map** with three tiers: **Normal / Gold / Platinum**, each with its own price
- **10-minute seat hold** with a live countdown, so two people cannot book the same seat
- **Simulated payment** (UPI / card / net banking / pay at counter) with a payment reference
- **Ticket PDF** with QR code, plus a **confirmation email** with the ticket attached
- Sign-up and login using Odoo's built-in customer accounts
- Installable as an app (**PWA**) with an offline page

### For staff (Odoo backend)
- Cinemas, screens (each screen has its own seat layout), movies with posters, show timings
- Same clickable seat map in the booking form (an **OWL field widget**)
- Kanban views with images, booking states (draft / confirmed / cancelled), refund status on cancel
- **Reports:** showtimes (PDF), bookings per show (pivot), revenue (graph and pivot)
- Scheduled jobs: release expired holds, clean up past shows (archived if they have bookings)
- One-click **Generate Demo Shows** for demos

## Screenshots

| Movies | Choose show | Seat map |
|---|---|---|
| ![Movies](docs/02-movies.png) | ![Shows](docs/03-shows.png) | ![Seats](docs/01-seat-map.png) |

| Payment | Ticket PDF | Revenue report |
|---|---|---|
| ![Payment](docs/04-payment.png) | ![Ticket](docs/05-ticket.png) | ![Revenue](docs/06-revenue.png) |

## Data model

```mermaid
erDiagram
    CINEMA ||--o{ SCREEN : has
    SCREEN ||--o{ SHOW : hosts
    MOVIE ||--o{ SHOW : "is played in"
    SHOW ||--o{ BOOKING : receives
    CUSTOMER ||--o{ BOOKING : makes
```

| Model | Purpose |
|---|---|
| `movie.cinema` | A cinema with its screens |
| `movie.theater` | One screen: seats per row and number of Normal / Gold / Platinum rows |
| `movie.movie` | Movie, genre, duration, poster |
| `movie.show` | Movie + screen + time, price per tier, live seat availability |
| `movie.booking` | Customer booking: seats, total, state, hold expiry, payment info |

## Technical highlights
- **No double booking:** the show row is locked (`SELECT ... FOR UPDATE`) while seats are checked,
  held seats count as taken until they expire, and a constraint rejects overlapping confirmed seats.
- **OWL 2 field widget** for the backend seat map; plain JavaScript on the website.
- **Server-side pricing:** prices and seat validity are always recalculated on the server.
- **Public routes** use controlled `sudo()`; bookings are only visible to their owner (session / partner check).
- **QWeb PDF report** with a QR code, and a `mail.template` that attaches the ticket.
- **Cron jobs** for hold expiry and past-show cleanup.
- Times are stored in UTC and shown in the local time zone with AM/PM.

## Installation
1. Copy this folder into your Odoo 17 `custom_addons` directory and add it to `addons_path`.
2. Start Odoo and install the module:
   ```bash
   python odoo-bin --addons-path=addons,custom_addons -d mydb -i movie_ticket_booking
   ```
3. Open **Movie Booking → Generate Demo Shows**, then visit `http://localhost:8069/movies`.

Notes:
- PDF reports need the patched **wkhtmltopdf** (0.12.6.1).
- Confirmation emails need an outgoing mail server (Settings → Technical → Outgoing Mail Servers).
- Enable **Customer Account → Free sign up** in Settings to allow visitors to register.
- Payment is **simulated** (demo only). Real gateways can be added through Odoo's payment framework.

## Project structure
```
movie_ticket_booking/
├── controllers/   website routes: movies, seats, hold, demo payment, ticket PDF, PWA
├── data/          sequences, cron jobs, mail template, demo data
├── models/        cinema, screen, show, booking, seat hold, payment, email
├── report/        showtimes and ticket PDFs (QWeb)
├── security/      access rights
├── static/        OWL seat picker, website JS/CSS, PWA files, demo images
└── views/         backend views and website templates
```

## Author
Mohammed Bassam  · [mohammedbassam9656-del]

License: LGPL-3
