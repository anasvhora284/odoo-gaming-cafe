# -*- coding: utf-8 -*-

import logging
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class GamingExpense(models.Model):
    _name = 'gaming.expense'
    _description = 'Gaming Café Expense'
    _order = 'date desc'

    name = fields.Char(
        string='Description',
        required=True,
    )
    category = fields.Selection(
        [
            ('rent', 'Rent'),
            ('maintenance', 'Maintenance'),
            ('vendor', 'Vendor Payment'),
            ('utility', 'Utility (Electricity/Internet)'),
            ('other', 'Other'),
        ],
        string='Category',
        required=True,
        default='other',
    )
    amount = fields.Float(
        string='Amount (₹)',
        required=True,
        digits=(10, 2),
    )
    date = fields.Date(
        string='Date',
        default=fields.Date.context_today,
        required=True,
        index=True,
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Paid To',
        help='Landlord, vendor, or service provider',
    )
    method = fields.Selection(
        [
            ('cash', 'Cash'),
            ('upi', 'UPI'),
            ('bank', 'Bank Transfer'),
        ],
        string='Payment Method',
        required=True,
        default='cash',
    )
    reference = fields.Char(
        string='Reference',
        help='Transaction ID, receipt number, etc.',
    )
    notes = fields.Text(string='Notes')
    attachment_ids = fields.Many2many(
        'ir.attachment',
        string='Receipts/Bills',
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
    )

    @api.constrains('amount')
    def _check_amount(self):
        for expense in self:
            if expense.amount <= 0:
                raise ValidationError(
                    _('Expense amount must be greater than ₹0.')
                )
