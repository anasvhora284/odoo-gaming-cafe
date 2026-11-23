# -*- coding: utf-8 -*-

import logging
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class GamingPayment(models.Model):
    _name = 'gaming.payment'
    _description = 'Gaming Session Payment'
    _order = 'date desc'

    session_id = fields.Many2one(
        'gaming.session',
        string='Session',
        required=True,
        ondelete='cascade',
        index=True,
    )
    amount = fields.Float(
        string='Amount (₹)',
        required=True,
        digits=(10, 2),
    )
    method = fields.Selection(
        [
            ('cash', 'Cash'),
            ('upi', 'UPI'),
        ],
        string='Payment Method',
        required=True,
        default='cash',
    )
    payment_type = fields.Selection(
        [
            ('prepayment', 'Pre-payment'),
            ('postpayment', 'Post-payment'),
            ('refund', 'Refund'),
        ],
        string='Payment Type',
        required=True,
        default='prepayment',
    )
    date = fields.Datetime(
        string='Payment Date',
        default=fields.Datetime.now,
        required=True,
    )
    reference = fields.Char(
        string='Reference',
        help='UPI transaction ID or receipt number',
    )
    notes = fields.Text(string='Notes')

    # Related fields for reporting
    customer_id = fields.Many2one(
        related='session_id.customer_id',
        store=True,
        string='Customer',
    )
    station_id = fields.Many2one(
        related='session_id.station_id',
        store=True,
        string='Station',
    )
    session_date = fields.Date(
        related='session_id.date',
        store=True,
        string='Session Date',
    )

    @api.constrains('amount')
    def _check_amount(self):
        for payment in self:
            if payment.amount <= 0:
                raise ValidationError(
                    _('Payment amount must be greater than ₹0.')
                )
