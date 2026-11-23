# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AddPaymentWizard(models.TransientModel):
    _name = 'gaming.add.payment.wizard'
    _description = 'Add Payment to Session'

    session_id = fields.Many2one(
        'gaming.session',
        string='Session',
        required=True,
        default=lambda self: self.env.context.get('active_id'),
    )
    session_name = fields.Char(
        related='session_id.name',
        string='Session #',
    )
    customer_name = fields.Char(
        related='session_id.customer_id.name',
        string='Customer',
    )
    balance_amount = fields.Float(
        related='session_id.balance_amount',
        string='Balance Due',
    )
    total_amount = fields.Float(
        related='session_id.total_amount',
        string='Total Amount',
    )

    amount = fields.Float(
        string='Payment Amount (₹)',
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
        ],
        string='Payment Type',
        required=True,
        default='postpayment',
    )
    reference = fields.Char(string='Reference / UPI ID')

    @api.onchange('session_id')
    def _onchange_session_id(self):
        if self.session_id:
            self.amount = self.session_id.balance_amount
            # Auto-detect payment type
            if self.session_id.state in ('draft', 'booked'):
                self.payment_type = 'prepayment'
            else:
                self.payment_type = 'postpayment'

    def action_add_payment(self):
        self.ensure_one()
        if self.amount <= 0:
            raise UserError(_('Payment amount must be greater than ₹0.'))

        self.env['gaming.payment'].create({
            'session_id': self.session_id.id,
            'amount': self.amount,
            'method': self.method,
            'payment_type': self.payment_type,
            'reference': self.reference,
        })

        # Auto-complete if balance is now zero
        msg_type = 'success'
        message = _('Payment of ₹%.2f recorded via %s.') % (
            self.amount, dict(self._fields['method'].selection).get(self.method)
        )

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Payment Recorded'),
                'message': message,
                'type': msg_type,
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }
