# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AddSnackWizard(models.TransientModel):
    _name = 'gaming.add.snack.wizard'
    _description = 'Add Snack to Session'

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
    line_ids = fields.One2many(
        'gaming.add.snack.wizard.line',
        'wizard_id',
        string='Snacks',
    )

    def action_add_snacks(self):
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_('Please add at least one snack.'))

        for line in self.line_ids:
            self.env['gaming.session.snack'].create({
                'session_id': self.session_id.id,
                'product_id': line.product_id.id,
                'quantity': line.quantity,
                'unit_price': line.unit_price,
            })

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Snacks Added'),
                'message': _('%d snack(s) added to %s') % (
                    len(self.line_ids), self.session_id.name
                ),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }


class AddSnackWizardLine(models.TransientModel):
    _name = 'gaming.add.snack.wizard.line'
    _description = 'Add Snack Wizard Line'

    wizard_id = fields.Many2one(
        'gaming.add.snack.wizard',
        string='Wizard',
        required=True,
        ondelete='cascade',
    )
    product_id = fields.Many2one(
        'product.product',
        string='Snack',
        required=True,
        domain="[('categ_id.name', '=', 'Gaming Café Snacks')]",
    )
    quantity = fields.Float(
        string='Qty',
        default=1,
        required=True,
    )
    unit_price = fields.Float(
        string='Unit Price',
        digits=(10, 2),
    )
    subtotal = fields.Float(
        string='Subtotal',
        compute='_compute_subtotal',
    )

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.unit_price = self.product_id.list_price
