from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class MovieBooking(models.Model):
    _name = 'movie.booking'
    _description = 'Ticket Booking'
    _order = 'id desc'

    name = fields.Char('Reference', default='New', readonly=True, copy=False)
    show_id = fields.Many2one('movie.show', 'Show', required=True, ondelete='restrict')
    movie_id = fields.Many2one('movie.movie', 'Movie')
    theater_id = fields.Many2one('movie.theater', 'Theater')
    show_time = fields.Datetime(related='show_id.show_time', store=True, string='Show Time')
    customer_id = fields.Many2one('res.partner', 'Customer', required=True)
    booking_date = fields.Datetime('Booking Date', default=fields.Datetime.now, readonly=True)
    normal_qty = fields.Integer('Normal Seats')
    gold_qty = fields.Integer('Gold Seats')
    platinum_qty = fields.Integer('Platinum Seats')
    seat_numbers = fields.Char('Seat Numbers', readonly=True, copy=False)
    seats = fields.Integer('Total Seats', compute='_compute_total', store=True)
    available_seats = fields.Integer(related='show_id.available_seats', string='Available Seats')
    total_amount = fields.Float('Total Amount', compute='_compute_total', store=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
    ], default='draft', required=True, copy=False)

    def _labels(self):
        self.ensure_one()
        return [x for x in (self.seat_numbers or '').split(',') if x]

    @api.depends('normal_qty', 'gold_qty', 'platinum_qty', 'seat_numbers',
                 'show_id.normal_price', 'show_id.gold_price', 'show_id.platinum_price',
                 'show_id.theater_id')
    def _compute_total(self):
        for rec in self:
            show = rec.show_id
            if not show:
                rec.seats = 0
                rec.total_amount = 0.0
                continue
            labels = rec._labels()
            if labels:
                tiers = show.theater_id._seat_tiers()
                rec.seats = len(labels)
                rec.total_amount = sum(show._price_for(tiers.get(label)) for label in labels)
            else:
                rec.seats = rec.normal_qty + rec.gold_qty + rec.platinum_qty
                rec.total_amount = (rec.normal_qty * show.normal_price
                                    + rec.gold_qty * show.gold_price
                                    + rec.platinum_qty * show.platinum_price)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('movie.booking') or 'New'
        return super().create(vals_list)

    @api.constrains('normal_qty', 'gold_qty', 'platinum_qty')
    def _check_quantities(self):
        for rec in self:
            if min(rec.normal_qty, rec.gold_qty, rec.platinum_qty) < 0:
                raise ValidationError(_("Seat quantities cannot be negative."))

    @api.constrains('seat_numbers', 'state', 'show_id')
    def _check_seat_conflict(self):
        for rec in self.filtered(lambda b: b.state == 'confirmed'):
            mine = set(rec._labels())
            invalid = mine - set(rec.show_id.theater_id._seat_tiers())
            if invalid:
                raise ValidationError(_("Invalid seat(s): %s") % ', '.join(sorted(invalid)))
            others = self.search([
                ('show_id', '=', rec.show_id.id),
                ('state', '=', 'confirmed'),
                ('id', '!=', rec.id)])
            for other in others:
                clash = mine & set(other._labels())
                if clash:
                    raise ValidationError(_("Seat(s) already booked: %s") % ', '.join(sorted(clash)))

    def action_confirm(self):
        for rec in self.filtered(lambda b: b.state == 'draft'):
            show = rec.show_id
            tiers = show.theater_id._seat_tiers()
            taken = show._booked_labels()
            if rec._labels():
                chosen = rec._labels()
                clash = [label for label in chosen if label in taken]
                if clash:
                    raise ValidationError(_("Seat(s) already booked: %s") % ', '.join(clash))
            else:
                wanted = {
                    'normal': rec.normal_qty,
                    'gold': rec.gold_qty,
                    'platinum': rec.platinum_qty,
                }
                if not sum(wanted.values()):
                    raise ValidationError(_("Please select at least one seat."))
                chosen = []
                for tier, qty in wanted.items():
                    free = [label for label, t in tiers.items()
                            if t == tier and label not in taken]
                    if len(free) < qty:
                        raise ValidationError(_(
                            "Booking rejected: only %(count)s %(tier)s seat(s) available for this show.",
                            count=len(free), tier=tier.capitalize()))
                    chosen += free[:qty]
            rec.write({'state': 'confirmed', 'seat_numbers': ','.join(chosen)})

    def action_cancel(self):
        self.write({'state': 'cancelled', 'seat_numbers': False})

    def action_draft(self):
        self.write({'state': 'draft'})