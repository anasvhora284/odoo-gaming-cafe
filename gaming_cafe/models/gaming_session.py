# -*- coding: utf-8 -*-

import logging
from datetime import timedelta

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError

_logger = logging.getLogger(__name__)


class GamingSession(models.Model):
    _name = 'gaming.session'
    _description = 'Gaming Session'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, start_time desc'

    # ── Identity ──────────────────────────────────────────────
    name = fields.Char(
        string='Session #',
        readonly=True,
        copy=False,
        default='New',
        index=True,
    )
    active = fields.Boolean(default=True)

    # ── Customer ──────────────────────────────────────────────
    customer_id = fields.Many2one(
        'res.partner',
        string='Customer',
        required=True,
        tracking=True,
        index=True,
    )
    customer_phone = fields.Char(
        string='Phone',
        related='customer_id.phone',
        readonly=True,
    )

    # ── Station & Rate ────────────────────────────────────────
    station_id = fields.Many2one(
        'gaming.station',
        string='Station',
        required=True,
        tracking=True,
        index=True,
    )
    station_type = fields.Selection(
        related='station_id.station_type',
        store=True,
        string='Station Type',
    )
    rate_id = fields.Many2one(
        'gaming.rate',
        string='Rate',
        tracking=True,
        domain="[('station_type', '=', station_type)]",
    )

    # ── Timing ────────────────────────────────────────────────
    date = fields.Date(
        string='Date',
        default=fields.Date.context_today,
        required=True,
        tracking=True,
        index=True,
    )
    start_time = fields.Datetime(
        string='Start Time',
        tracking=True,
    )
    end_time = fields.Datetime(
        string='Scheduled End',
        tracking=True,
    )
    actual_end_time = fields.Datetime(
        string='Actual End Time',
        tracking=True,
    )
    duration_planned = fields.Float(
        string='Planned Duration (min)',
        compute='_compute_duration_planned',
        store=True,
    )
    duration_actual = fields.Float(
        string='Actual Duration (min)',
        compute='_compute_duration_actual',
        store=True,
    )
    extra_time = fields.Float(
        string='Extra Time (min)',
        compute='_compute_extra_time',
        store=True,
    )

    # ── Players ───────────────────────────────────────────────
    num_players = fields.Integer(
        string='Number of Players',
        default=1,
        required=True,
    )
    extra_player_charge = fields.Float(
        string='Extra Player Charge',
        compute='_compute_extra_player_charge',
        store=True,
        digits=(10, 2),
    )

    # ── Amounts ───────────────────────────────────────────────
    gaming_amount = fields.Float(
        string='Gaming Amount',
        compute='_compute_gaming_amount',
        store=True,
        digits=(10, 2),
        tracking=True,
    )
    snack_amount = fields.Float(
        string='Snack Amount',
        compute='_compute_snack_amount',
        store=True,
        digits=(10, 2),
    )
    extra_time_amount = fields.Float(
        string='Extra Time Charge',
        compute='_compute_extra_time_amount',
        store=True,
        digits=(10, 2),
    )
    total_amount = fields.Float(
        string='Total Amount',
        compute='_compute_total_amount',
        store=True,
        digits=(10, 2),
        tracking=True,
    )
    paid_amount = fields.Float(
        string='Paid Amount',
        compute='_compute_paid_amount',
        store=True,
        digits=(10, 2),
    )
    balance_amount = fields.Float(
        string='Balance Due',
        compute='_compute_balance_amount',
        store=True,
        digits=(10, 2),
    )
    total_cash = fields.Float(
        string='Cash Received',
        compute='_compute_payment_split',
        store=True,
        digits=(10, 2),
    )
    total_upi = fields.Float(
        string='UPI Received',
        compute='_compute_payment_split',
        store=True,
        digits=(10, 2),
    )

    # ── Lines ─────────────────────────────────────────────────
    payment_ids = fields.One2many(
        'gaming.payment',
        'session_id',
        string='Payments',
    )
    snack_ids = fields.One2many(
        'gaming.session.snack',
        'session_id',
        string='Snacks',
    )

    # ── Status ────────────────────────────────────────────────
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('booked', 'Booked'),
            ('playing', 'Playing'),
            ('overtime', 'Overtime'),
            ('pending_payment', 'Pending Payment'),
            ('done', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        required=True,
        tracking=True,
        index=True,
    )

    # ── Cancellation ──────────────────────────────────────────
    cancel_reason = fields.Text(string='Cancellation Reason')
    refund_amount = fields.Float(
        string='Refund Amount',
        digits=(10, 2),
    )

    # ── Source ────────────────────────────────────────────────
    source = fields.Selection(
        [
            ('booking', 'Booking'),
            ('walkin', 'Walk-in'),
        ],
        string='Source',
        default='booking',
        required=True,
    )

    notes = fields.Text(string='Notes')
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
    )

    # ── SQL Constraints ───────────────────────────────────────
    _name_uniq = models.Constraint(
        'unique(name)',
        'Session reference must be unique!',
    )

    # ══════════════════════════════════════════════════════════
    # CRUD Overrides
    # ══════════════════════════════════════════════════════════

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'gaming.session'
                ) or 'New'
        return super().create(vals_list)

    # ══════════════════════════════════════════════════════════
    # Compute Methods
    # ══════════════════════════════════════════════════════════

    @api.depends('start_time', 'end_time')
    def _compute_duration_planned(self):
        for session in self:
            if session.start_time and session.end_time:
                delta = session.end_time - session.start_time
                session.duration_planned = delta.total_seconds() / 60
            else:
                session.duration_planned = 0

    @api.depends('start_time', 'actual_end_time')
    def _compute_duration_actual(self):
        for session in self:
            if session.start_time and session.actual_end_time:
                delta = session.actual_end_time - session.start_time
                session.duration_actual = delta.total_seconds() / 60
            else:
                session.duration_actual = 0

    @api.depends('duration_planned', 'duration_actual')
    def _compute_extra_time(self):
        for session in self:
            if session.duration_actual > session.duration_planned:
                session.extra_time = session.duration_actual - session.duration_planned
            else:
                session.extra_time = 0

    @api.depends('num_players', 'rate_id.extra_player_charge')
    def _compute_extra_player_charge(self):
        for session in self:
            extra = max(0, session.num_players - 1)
            charge = session.rate_id.extra_player_charge if session.rate_id else 50.0
            session.extra_player_charge = extra * charge

    @api.depends('rate_id.price')
    def _compute_gaming_amount(self):
        for session in self:
            session.gaming_amount = session.rate_id.price if session.rate_id else 0

    @api.depends('snack_ids.subtotal')
    def _compute_snack_amount(self):
        for session in self:
            session.snack_amount = sum(session.snack_ids.mapped('subtotal'))

    @api.depends('extra_time', 'rate_id')
    def _compute_extra_time_amount(self):
        for session in self:
            if session.extra_time > 0 and session.rate_id:
                per_minute = session.rate_id.get_per_minute_rate()
                session.extra_time_amount = round(session.extra_time * per_minute, 2)
            else:
                session.extra_time_amount = 0

    @api.depends('gaming_amount', 'snack_amount', 'extra_time_amount', 'extra_player_charge')
    def _compute_total_amount(self):
        for session in self:
            session.total_amount = (
                session.gaming_amount
                + session.snack_amount
                + session.extra_time_amount
                + session.extra_player_charge
            )

    @api.depends('payment_ids.amount', 'payment_ids.payment_type')
    def _compute_paid_amount(self):
        for session in self:
            payments = session.payment_ids.filtered(
                lambda p: p.payment_type != 'refund'
            )
            refunds = session.payment_ids.filtered(
                lambda p: p.payment_type == 'refund'
            )
            session.paid_amount = (
                sum(payments.mapped('amount')) - sum(refunds.mapped('amount'))
            )

    @api.depends('total_amount', 'paid_amount')
    def _compute_balance_amount(self):
        for session in self:
            session.balance_amount = session.total_amount - session.paid_amount

    @api.depends('payment_ids.amount', 'payment_ids.method', 'payment_ids.payment_type')
    def _compute_payment_split(self):
        for session in self:
            valid_payments = session.payment_ids.filtered(
                lambda p: p.payment_type != 'refund'
            )
            session.total_cash = sum(
                valid_payments.filtered(lambda p: p.method == 'cash').mapped('amount')
            )
            session.total_upi = sum(
                valid_payments.filtered(lambda p: p.method == 'upi').mapped('amount')
            )

    # ══════════════════════════════════════════════════════════
    # Onchange
    # ══════════════════════════════════════════════════════════

    @api.onchange('station_id')
    def _onchange_station_id(self):
        """Reset rate when station changes and set domain."""
        self.rate_id = False
        if self.station_id:
            rates = self.env['gaming.rate'].search([
                ('station_type', '=', self.station_id.station_type),
            ], limit=1, order='duration_minutes asc')
            if rates:
                self.rate_id = rates.id

    @api.onchange('rate_id')
    def _onchange_rate_id(self):
        """Auto-set end_time based on rate duration."""
        if self.rate_id and self.start_time:
            self.end_time = self.start_time + timedelta(
                minutes=self.rate_id.duration_minutes
            )

    @api.onchange('start_time')
    def _onchange_start_time(self):
        """Recalculate end_time when start changes."""
        if self.start_time and self.rate_id:
            self.end_time = self.start_time + timedelta(
                minutes=self.rate_id.duration_minutes
            )

    # ══════════════════════════════════════════════════════════
    # Constraints
    # ══════════════════════════════════════════════════════════

    @api.constrains('start_time', 'end_time')
    def _check_start_end(self):
        for session in self:
            if session.start_time and session.end_time:
                if session.end_time <= session.start_time:
                    raise ValidationError(
                        _('End time must be after start time.')
                    )

    @api.constrains('station_id', 'start_time', 'end_time', 'state')
    def _check_station_availability(self):
        """Prevent overlapping sessions on the same station."""
        for session in self:
            if session.state in ('cancelled', 'done', 'draft'):
                continue
            if not session.start_time or not session.end_time:
                continue
            domain = [
                ('station_id', '=', session.station_id.id),
                ('id', '!=', session.id),
                ('state', 'not in', ['cancelled', 'done', 'draft']),
                ('start_time', '<', session.end_time),
                ('end_time', '>', session.start_time),
            ]
            if self.search_count(domain):
                raise ValidationError(
                    _('Station "%s" is already booked during this time slot!')
                    % session.station_id.name
                )

    @api.constrains('num_players')
    def _check_num_players(self):
        for session in self:
            if session.num_players < 1:
                raise ValidationError(
                    _('Number of players must be at least 1.')
                )

    # ══════════════════════════════════════════════════════════
    # State Transitions
    # ══════════════════════════════════════════════════════════

    def action_book(self):
        """Draft → Booked"""
        for session in self:
            if session.state != 'draft':
                raise UserError(_('Only draft sessions can be booked.'))
            if not session.start_time or not session.end_time:
                raise UserError(
                    _('Please set start and end times before booking.')
                )
            session.write({'state': 'booked'})
            session.message_post(body=_('Session booked.'))

    def action_start(self):
        """Booked/Draft → Playing"""
        for session in self:
            if session.state not in ('draft', 'booked'):
                raise UserError(
                    _('Only draft or booked sessions can be started.')
                )
            vals = {'state': 'playing'}
            if not session.start_time:
                now = fields.Datetime.now()
                vals['start_time'] = now
                if session.rate_id:
                    vals['end_time'] = now + timedelta(
                        minutes=session.rate_id.duration_minutes
                    )
            session.write(vals)
            session.message_post(body=_('Session started.'))

    def action_end(self):
        """Playing/Overtime → Pending Payment"""
        for session in self:
            if session.state not in ('playing', 'overtime'):
                raise UserError(
                    _('Only active sessions can be ended.')
                )
            session.write({
                'state': 'pending_payment',
                'actual_end_time': fields.Datetime.now(),
            })
            session.message_post(body=_(
                'Session ended. Duration: %.0f minutes.'
            ) % session.duration_actual)

    def action_complete(self):
        """Pending Payment → Done (balance must be 0)"""
        for session in self:
            if session.state != 'pending_payment':
                raise UserError(
                    _('Only sessions pending payment can be completed.')
                )
            if session.balance_amount > 0.01:
                raise UserError(
                    _('Outstanding balance of ₹%.2f. Please collect payment first.')
                    % session.balance_amount
                )
            session.write({'state': 'done'})
            session.message_post(body=_(
                'Session completed. Total: ₹%.2f'
            ) % session.total_amount)

    def action_force_complete(self):
        """Force complete even with balance (supervisor override)."""
        for session in self:
            if session.state != 'pending_payment':
                raise UserError(
                    _('Only sessions pending payment can be completed.')
                )
            session.write({'state': 'done'})
            if session.balance_amount > 0:
                session.message_post(body=_(
                    'Session force-completed with outstanding balance of ₹%.2f'
                ) % session.balance_amount)
            else:
                session.message_post(body=_('Session completed.'))

    def action_cancel(self):
        """Any state → Cancelled"""
        for session in self:
            if session.state == 'done':
                raise UserError(
                    _('Completed sessions cannot be cancelled.')
                )
            session.write({'state': 'cancelled'})
            session.message_post(body=_('Session cancelled.'))

    def action_reset_draft(self):
        """Cancelled → Draft"""
        for session in self:
            if session.state != 'cancelled':
                raise UserError(
                    _('Only cancelled sessions can be reset to draft.')
                )
            session.write({'state': 'draft'})
            session.message_post(body=_('Session reset to draft.'))

    def action_extend_30(self):
        """Extend session by 30 minutes."""
        self._extend_session(30)

    def action_extend_60(self):
        """Extend session by 60 minutes."""
        self._extend_session(60)

    def _extend_session(self, minutes):
        for session in self:
            if session.state not in ('playing', 'overtime', 'booked'):
                raise UserError(
                    _('Only active or booked sessions can be extended.')
                )
            if session.end_time:
                session.end_time = session.end_time + timedelta(minutes=minutes)
                session.message_post(body=_(
                    'Session extended by %d minutes. New end: %s'
                ) % (minutes, session.end_time))

    # ══════════════════════════════════════════════════════════
    # Cron: Overtime Detection
    # ══════════════════════════════════════════════════════════

    @api.model
    def _cron_check_overtime(self):
        """Mark sessions past their end_time as overtime."""
        now = fields.Datetime.now()
        overtime_sessions = self.search([
            ('state', '=', 'playing'),
            ('end_time', '<', now),
        ])
        if overtime_sessions:
            overtime_sessions.write({'state': 'overtime'})
            for session in overtime_sessions:
                session.message_post(body=_(
                    'Session is in OVERTIME! Scheduled end was %s'
                ) % session.end_time)
            _logger.info(
                'Marked %d sessions as overtime', len(overtime_sessions)
            )

    # ══════════════════════════════════════════════════════════
    # Helpers
    # ══════════════════════════════════════════════════════════

    @api.model
    def get_available_stations(self, date, start_time, end_time):
        """Return stations available during the given time slot."""
        occupied_stations = self.search([
            ('state', 'not in', ['cancelled', 'done', 'draft']),
            ('start_time', '<', end_time),
            ('end_time', '>', start_time),
        ]).mapped('station_id')

        all_stations = self.env['gaming.station'].search([
            ('active', '=', True),
            ('is_maintenance', '=', False),
        ])
        return all_stations - occupied_stations

    @api.model
    def get_dashboard_data(self):
        """Return data for the gaming dashboard."""
        stations = self.env['gaming.station'].search([('active', '=', True)])
        today = fields.Date.context_today(self)
        today_sessions = self.search([
            ('date', '=', today),
            ('state', '=', 'done'),
        ])
        result = {
            'stations': [],
            'today_revenue': sum(today_sessions.mapped('total_amount')),
            'today_cash': sum(today_sessions.mapped('total_cash')),
            'today_upi': sum(today_sessions.mapped('total_upi')),
            'today_sessions': len(today_sessions),
        }
        for station in stations:
            station_sessions = self.search([
                ('station_id', '=', station.id),
                ('state', 'in', ['booked', 'playing', 'overtime']),
            ], order='start_time asc', limit=1)
            station_data = {
                'id': station.id,
                'name': station.name,
                'state': station.state,
                'state_label': dict(station._fields['state'].selection).get(
                    station.state, station.state
                ),
                'station_type': station.station_type,
            }
            if station_sessions:
                s = station_sessions
                station_data.update({
                    'session_id': s.id,
                    'customer': s.customer_id.name,
                    'start_time': s.start_time,
                    'end_time': s.end_time,
                    'state': s.state,
                    'state_label': dict(s._fields['state'].selection).get(
                        s.state, s.state
                    ),
                })
            result['stations'].append(station_data)

        # Upcoming bookings
        now = fields.Datetime.now()
        upcoming = self.search([
            ('state', '=', 'booked'),
            ('start_time', '>=', now),
        ], order='start_time asc', limit=5)
        result['upcoming'] = [{
            'id': s.id,
            'name': s.name,
            'customer': s.customer_id.name,
            'station': s.station_id.name,
            'start_time': s.start_time,
            'duration': s.duration_planned,
            'amount': s.gaming_amount,
        } for s in upcoming]

        return result
