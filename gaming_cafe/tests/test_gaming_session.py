from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install', 'gaming_cafe')
class TestGamingSession(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env['res.partner'].create({'name': 'Test Player'})
        cls.station = cls.env['gaming.station'].create({
            'name': 'T-PS5', 'code': 'T-PS5', 'station_type': 'normal',
        })
        cls.rate = cls.env['gaming.rate'].create({
            'station_type': 'normal', 'duration_minutes': 60,
            'price': 150, 'extra_player_charge': 50,
        })
        cls.snack = cls.env.ref('gaming_cafe.product_cold_drink')
        cls.start = fields.Datetime.now() - timedelta(hours=2)

    def _session(self, **kw):
        vals = {
            'customer_id': self.customer.id,
            'station_id': self.station.id,
            'rate_id': self.rate.id,
            'start_time': self.start,
            'end_time': self.start + timedelta(minutes=60),
            'state': 'playing',
        }
        vals.update(kw)
        return self.env['gaming.session'].create(vals)

    def test_total_includes_players_snacks_and_overtime(self):
        s = self._session(num_players=3)
        self.env['gaming.session.snack'].create({
            'session_id': s.id, 'product_id': self.snack.id,
            'quantity': 2, 'unit_price': 40,
        })
        s.action_end()
        # force a 12 minute overrun: 12 * (150 / 60) = 30
        s.actual_end_time = s.end_time + timedelta(minutes=12)
        self.assertEqual(s.gaming_amount, 150)
        self.assertEqual(s.extra_player_charge, 100)  # 2 extra players
        self.assertEqual(s.snack_amount, 80)
        self.assertAlmostEqual(s.extra_time_amount, 30)
        self.assertAlmostEqual(s.total_amount, 360)

    def test_payment_totals_split_and_refund(self):
        s = self._session()
        Pay = self.env['gaming.payment']
        Pay.create({'session_id': s.id, 'amount': 100, 'method': 'cash',
                    'payment_type': 'prepayment'})
        Pay.create({'session_id': s.id, 'amount': 80, 'method': 'upi',
                    'payment_type': 'postpayment'})
        Pay.create({'session_id': s.id, 'amount': 30, 'method': 'cash',
                    'payment_type': 'refund'})
        self.assertEqual(s.paid_amount, 150)  # 180 received - 30 refunded
        self.assertEqual(s.total_cash, 100)
        self.assertEqual(s.total_upi, 80)
        self.assertEqual(s.balance_amount, 0)

    def test_cannot_complete_with_balance(self):
        s = self._session()
        s.action_end()
        with self.assertRaises(UserError):
            s.action_complete()
        self.env['gaming.payment'].create({
            'session_id': s.id, 'amount': s.total_amount, 'method': 'upi',
            'payment_type': 'postpayment',
        })
        s.action_complete()
        self.assertEqual(s.state, 'done')

    def test_overlapping_sessions_rejected(self):
        self._session()
        with self.assertRaises(ValidationError):
            self._session(
                start_time=self.start + timedelta(minutes=30),
                end_time=self.start + timedelta(minutes=90),
            )

    def test_station_state_follows_session(self):
        s = self._session()
        self.assertEqual(self.station.state, 'playing')
        s.action_end()
        self.assertEqual(self.station.state, 'available')

    def test_snack_creates_stock_move(self):
        s = self._session()
        before = self.env['stock.move'].search_count(
            [('product_id', '=', self.snack.id)])
        self.env['gaming.session.snack'].create({
            'session_id': s.id, 'product_id': self.snack.id,
            'quantity': 1, 'unit_price': 40,
        })
        after = self.env['stock.move'].search_count(
            [('product_id', '=', self.snack.id)])
        self.assertEqual(after, before + 1)

    def test_quick_booking_walkin_with_prepayment(self):
        wiz = self.env['gaming.quick.booking.wizard'].create({
            'customer_id': self.customer.id,
            'station_id': self.station.id,
            'rate_id': self.rate.id,
            'prepayment_amount': 100,
            'prepayment_method': 'upi',
        })
        res = wiz.action_confirm()
        s = self.env['gaming.session'].browse(res['res_id'])
        self.assertEqual(s.state, 'playing')
        self.assertEqual(s.paid_amount, 100)
        self.assertEqual(s.total_upi, 100)
