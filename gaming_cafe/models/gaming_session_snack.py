# -*- coding: utf-8 -*-

import logging
from odoo import models, fields, api, _

_logger = logging.getLogger(__name__)


class GamingSessionSnack(models.Model):
    _name = 'gaming.session.snack'
    _description = 'Session Snack Line'
    _order = 'added_time desc'

    session_id = fields.Many2one(
        'gaming.session',
        string='Session',
        required=True,
        ondelete='cascade',
        index=True,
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
        required=True,
    )
    subtotal = fields.Float(
        string='Subtotal',
        compute='_compute_subtotal',
        store=True,
        digits=(10, 2),
    )
    added_time = fields.Datetime(
        string='Added At',
        default=fields.Datetime.now,
    )

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.unit_price = self.product_id.list_price

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        # Deduct stock for each snack line
        for line in lines:
            if line.product_id.type != 'service':
                # Create stock move to deduct inventory
                location_src = self.env.ref('stock.stock_location_stock', raise_if_not_found=False)
                location_dest = self.env.ref('stock.stock_location_customers', raise_if_not_found=False)
                if location_src and location_dest:
                    move = self.env['stock.move'].create({
                        'name': _('Snack: %s → %s') % (
                            line.product_id.name, line.session_id.name
                        ),
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.quantity,
                        'product_uom': line.product_id.uom_id.id,
                        'location_id': location_src.id,
                        'location_dest_id': location_dest.id,
                    })
                    move._action_confirm()
                    move._action_assign()
                    move.move_line_ids.write({'quantity': line.quantity})
                    move._action_done()
        return lines
