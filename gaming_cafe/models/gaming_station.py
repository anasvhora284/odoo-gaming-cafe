# -*- coding: utf-8 -*-

import logging
from odoo import models, fields, api, _

_logger = logging.getLogger(__name__)


class GamingStation(models.Model):
    _name = 'gaming.station'
    _description = 'Gaming Station'
    _order = 'sequence, name'

    name = fields.Char(
        string='Station Name',
        required=True,
        index=True,
        help='e.g. PS5-01, PS5-02, Racing',
    )
    code = fields.Char(
        string='Code',
        required=True,
        index=True,
        help='Short unique code for the station',
    )
    sequence = fields.Integer(string='Sequence', default=10)
    station_type = fields.Selection(
        [
            ('normal', 'Normal PS5'),
            ('racing', 'Racing Setup'),
        ],
        string='Station Type',
        required=True,
        default='normal',
    )
    equipment = fields.Text(
        string='Equipment Details',
        help='Description of equipment at this station',
    )
    active = fields.Boolean(default=True)
    state = fields.Selection(
        [
            ('available', 'Available'),
            ('playing', 'Playing'),
            ('booked', 'Booked'),
            ('maintenance', 'Under Maintenance'),
        ],
        string='Status',
        compute='_compute_state',
        store=True,
        default='available',
    )
    current_session_id = fields.Many2one(
        'gaming.session',
        string='Current Session',
        compute='_compute_current_session',
        store=True,
    )
    session_ids = fields.One2many(
        'gaming.session',
        'station_id',
        string='Sessions',
    )
    session_count = fields.Integer(
        string='Total Sessions',
        compute='_compute_session_count',
    )
    is_maintenance = fields.Boolean(
        string='Maintenance Mode',
        default=False,
        help='Manually set station to maintenance mode',
    )
    color = fields.Integer(string='Color', compute='_compute_color')
    rate_ids = fields.One2many(
        'gaming.rate',
        'station_type_related',
        string='Applicable Rates',
        compute='_compute_rate_ids',
    )
    notes = fields.Text(string='Notes')

    _code_uniq = models.Constraint(
        'unique(code)',
        'Station code must be unique!',
    )
    _name_uniq = models.Constraint(
        'unique(name)',
        'Station name must be unique!',
    )

    @api.depends('session_ids.state', 'is_maintenance')
    def _compute_state(self):
        for station in self:
            if station.is_maintenance:
                station.state = 'maintenance'
                continue
            active_session = self.env['gaming.session'].search([
                ('station_id', '=', station.id),
                ('state', 'in', ['playing', 'overtime']),
            ], limit=1)
            if active_session:
                station.state = 'playing'
                continue
            booked_session = self.env['gaming.session'].search([
                ('station_id', '=', station.id),
                ('state', '=', 'booked'),
            ], limit=1)
            if booked_session:
                station.state = 'booked'
                continue
            station.state = 'available'

    @api.depends('session_ids.state')
    def _compute_current_session(self):
        for station in self:
            station.current_session_id = self.env['gaming.session'].search([
                ('station_id', '=', station.id),
                ('state', 'in', ['playing', 'overtime']),
            ], limit=1, order='start_time desc')

    def _compute_session_count(self):
        for station in self:
            station.session_count = self.env['gaming.session'].search_count([
                ('station_id', '=', station.id),
                ('state', '=', 'done'),
            ])

    def _compute_color(self):
        color_map = {
            'available': 10,   # green
            'playing': 1,      # red
            'booked': 3,       # yellow
            'maintenance': 0,  # grey
        }
        for station in self:
            station.color = color_map.get(station.state, 0)

    def _compute_rate_ids(self):
        Rate = self.env['gaming.rate']
        for station in self:
            station.rate_ids = Rate.search([
                ('station_type', '=', station.station_type),
            ])

    def action_set_maintenance(self):
        self.ensure_one()
        if self.state == 'playing':
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Cannot set maintenance'),
                    'message': _('Station is currently in use. End the session first.'),
                    'type': 'warning',
                    'sticky': False,
                },
            }
        self.is_maintenance = True

    def action_end_maintenance(self):
        self.ensure_one()
        self.is_maintenance = False

    def action_view_sessions(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Sessions - %s') % self.name,
            'res_model': 'gaming.session',
            'view_mode': 'list,form',
            'domain': [('station_id', '=', self.id)],
            'context': {'default_station_id': self.id},
        }
