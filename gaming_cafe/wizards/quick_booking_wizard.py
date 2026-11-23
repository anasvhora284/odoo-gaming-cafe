# -*- coding: utf-8 -*-

from datetime import timedelta
from odoo import models, fields, api, _
from odoo.exceptions import UserError


class QuickBookingWizard(models.TransientModel):
    _name = 'gaming.quick.booking.wizard'
    _description = 'Quick Booking / Walk-in Wizard'

    customer_id = fields.Many2one(
        'res.partner',
        string='Customer',
    )
    customer_phone = fields.Char(
        string='Phone',
        related='customer_id.phone',
    )
    new_customer_name = fields.Char(string='New Customer Name')
    new_customer_phone = fields.Char(string='New Customer Phone')
    is_new_customer = fields.Boolean(string='New Customer?')

    station_id = fields.Many2one(
        'gaming.station',
        string='Station',
        required=True,
        domain="[('active', '=', True), ('is_maintenance', '=', False)]",
    )
    rate_id = fields.Many2one(
        'gaming.rate',
        string='Rate',
        required=True,
        domain="[('station_type', '=', station_type)]",
    )
    station_type = fields.Selection(
        related='station_id.station_type',
    )

    start_time = fields.Datetime(
        string='Start Time',
        default=fields.Datetime.now,
        required=True,
    )
    end_time = fields.Datetime(
        string='End Time',
        compute='_compute_end_time',
        store=True,
        readonly=False,
    )
    num_players = fields.Integer(
        string='Players',
        default=1,
        required=True,
    )
    source = fields.Selection(
        [
            ('booking', 'Booking (for later)'),
            ('walkin', 'Walk-in (start now)'),
        ],
        string='Type',
        default='walkin',
        required=True,
    )

    # Payment
    prepayment_amount = fields.Float(
        string='Pre-payment Amount',
        digits=(10, 2),
    )
    prepayment_method = fields.Selection(
        [
            ('cash', 'Cash'),
            ('upi', 'UPI'),
        ],
        string='Payment Method',
        default='cash',
    )

    gaming_amount = fields.Float(
        string='Gaming Amount',
        compute='_compute_gaming_amount',
    )

    @api.depends('rate_id')
    def _compute_gaming_amount(self):
        for wiz in self:
            wiz.gaming_amount = wiz.rate_id.price if wiz.rate_id else 0

    @api.depends('start_time', 'rate_id')
    def _compute_end_time(self):
        for wiz in self:
            if wiz.start_time and wiz.rate_id:
                wiz.end_time = wiz.start_time + timedelta(
                    minutes=wiz.rate_id.duration_minutes
                )
            else:
                wiz.end_time = False

    @api.onchange('station_id')
    def _onchange_station_id(self):
        self.rate_id = False
        if self.station_id:
            rate = self.env['gaming.rate'].search([
                ('station_type', '=', self.station_id.station_type),
            ], limit=1, order='duration_minutes asc')
            if rate:
                self.rate_id = rate.id

    def action_confirm(self):
        self.ensure_one()

        # Create new customer if needed
        customer = self.customer_id
        if self.is_new_customer and self.new_customer_name:
            customer = self.env['res.partner'].create({
                'name': self.new_customer_name,
                'phone': self.new_customer_phone,
                'customer_rank': 1,
            })

        if not customer:
            raise UserError(_('Please select or create a customer.'))

        # Determine initial state
        if self.source == 'walkin':
            state = 'playing'
        else:
            state = 'booked'

        # Create session
        session = self.env['gaming.session'].create({
            'customer_id': customer.id,
            'station_id': self.station_id.id,
            'rate_id': self.rate_id.id,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'num_players': self.num_players,
            'source': self.source,
            'state': state,
        })

        # Create pre-payment if provided
        if self.prepayment_amount > 0:
            self.env['gaming.payment'].create({
                'session_id': session.id,
                'amount': self.prepayment_amount,
                'method': self.prepayment_method,
                'payment_type': 'prepayment',
            })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'gaming.session',
            'res_id': session.id,
            'view_mode': 'form',
            'target': 'current',
        }
