# -*- coding: utf-8 -*-

import logging
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class GamingRate(models.Model):
    _name = 'gaming.rate'
    _description = 'Gaming Rate / Pricing Rule'
    _order = 'station_type, duration_minutes'

    name = fields.Char(
        string='Rate Name',
        compute='_compute_name',
        store=True,
    )
    station_type = fields.Selection(
        [
            ('normal', 'Normal PS5'),
            ('racing', 'Racing Setup'),
        ],
        string='Station Type',
        required=True,
        default='normal',
    )
    duration_minutes = fields.Integer(
        string='Duration (Minutes)',
        required=True,
        default=60,
    )
    price = fields.Float(
        string='Price (₹)',
        required=True,
        digits=(10, 2),
    )
    extra_player_charge = fields.Float(
        string='Extra Player Charge (₹)',
        default=50.0,
        digits=(10, 2),
        help='Additional charge per extra player (multiplayer)',
    )
    active = fields.Boolean(default=True)
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
    )

    # Technical field for reverse O2M from station
    station_type_related = fields.Selection(
        related='station_type',
        string='Station Type Related',
        store=True,
    )

    @api.depends('station_type', 'duration_minutes')
    def _compute_name(self):
        type_labels = dict(self._fields['station_type'].selection)
        for rate in self:
            type_name = type_labels.get(rate.station_type, '')
            if rate.duration_minutes >= 60:
                hours = rate.duration_minutes / 60
                duration_str = f"{hours:.0f} hour{'s' if hours > 1 else ''}"
            else:
                duration_str = f"{rate.duration_minutes} min"
            rate.name = f"{type_name} - {duration_str}"

    @api.constrains('duration_minutes')
    def _check_duration(self):
        for rate in self:
            if rate.duration_minutes <= 0:
                raise ValidationError(_('Duration must be greater than 0 minutes.'))

    @api.constrains('price')
    def _check_price(self):
        for rate in self:
            if rate.price <= 0:
                raise ValidationError(_('Price must be greater than ₹0.'))

    def get_per_minute_rate(self):
        """Return per-minute rate for overtime calculation."""
        self.ensure_one()
        return self.price / self.duration_minutes if self.duration_minutes else 0
