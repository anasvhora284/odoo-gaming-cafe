# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class EndSessionWizard(models.TransientModel):
    _name = 'gaming.end.session.wizard'
    _description = 'End Session & Collect Payment'

    session_id = fields.Many2one(
        'gaming.session',
        string='Session',
        required=True,
        default=lambda self: self.env.context.get('active_id'),
    )
    session_name = fields.Char(related='session_id.name')
    customer_name = fields.Char(related='session_id.customer_id.name')
    station_name = fields.Char(related='session_id.station_id.name')

    gaming_amount = fields.Float(
        related='session_id.gaming_amount',
        string='Gaming',
    )
    snack_amount = fields.Float(
        related='session_id.snack_amount',
        string='Snacks',
    )
    extra_player_charge = fields.Float(
        related='session_id.extra_player_charge',
        string='Extra Players',
    )
    total_amount = fields.Float(
        related='session_id.total_amount',
        string='Total',
    )
    paid_amount = fields.Float(
        related='session_id.paid_amount',
        string='Already Paid',
    )
    balance_amount = fields.Float(
        related='session_id.balance_amount',
        string='Balance Due',
    )

    # Collect remaining payment
    collect_payment = fields.Boolean(
        string='Collect Remaining Payment',
        default=True,
    )
    payment_amount = fields.Float(
        string='Payment Amount',
        compute='_compute_payment_amount',
        store=True,
        readonly=False,
    )
    payment_method = fields.Selection(
        [
            ('cash', 'Cash'),
            ('upi', 'UPI'),
        ],
        string='Payment Method',
        default='cash',
    )
    payment_reference = fields.Char(string='Reference')
    force_complete = fields.Boolean(
        string='Force Complete (skip balance check)',
        default=False,
    )

    @api.depends('session_id.balance_amount')
    def _compute_payment_amount(self):
        for wiz in self:
            wiz.payment_amount = max(0, wiz.session_id.balance_amount)

    def action_end_and_complete(self):
        self.ensure_one()
        session = self.session_id

        # End the session first if still playing
        if session.state in ('playing', 'overtime'):
            session.action_end()

        # Collect payment if requested
        if self.collect_payment and self.payment_amount > 0:
            self.env['gaming.payment'].create({
                'session_id': session.id,
                'amount': self.payment_amount,
                'method': self.payment_method,
                'payment_type': 'postpayment',
                'reference': self.payment_reference,
            })

        # Complete the session
        if self.force_complete:
            session.action_force_complete()
        else:
            try:
                session.action_complete()
            except UserError:
                # If balance remains, just leave as pending_payment
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Session Ended'),
                        'message': _('Session ended but balance of ₹%.2f remains.') % session.balance_amount,
                        'type': 'warning',
                        'sticky': False,
                        'next': {'type': 'ir.actions.act_window_close'},
                    },
                }

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Session Completed'),
                'message': _('Session %s completed. Total: ₹%.2f') % (
                    session.name, session.total_amount
                ),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }
