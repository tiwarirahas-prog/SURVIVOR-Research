"""Synthetic checks against the unchanged Fortress execution engine."""
import unittest

import survivor as v1
from v5_fortress import Fortress, probe


class RiskTests(unittest.TestCase):
    def setUp(self):
        self.engine = Fortress()
        self.state = self.engine.e['fresh'](0)
        self.state.update(last_close=100., last_signal=True, last_atr=2., last_bull=True)
        self.signal = dict(buy=False, atr=2., bull=True)

    def bar(self, index, price=100., low=None, high=None):
        self.engine.step(self.state, (index*v1.STEP, price, high or price,
                                     low or price, price, 1.), self.signal)

    def test_position_and_cash(self):
        self.bar(1)
        p = self.state['pos']
        self.assertGreater(p['q'], 0)
        self.assertLessEqual(p['cost'], v1.START*v1.ALLOC)
        self.assertAlmostEqual(self.state['cash'] + p['cost'], v1.START)
        self.assertLessEqual(p['cost'] - p['q']*p['stop']*self.engine.net,
                             v1.START*v1.RISK + 1e-8)

    def test_fees_slippage_and_round_trip_reconciliation(self):
        for multiple in (1, 2):
            with self.subTest(cost=multiple):
                f = Fortress(multiple)
                s = f.e['fresh'](0)
                s.update(last_signal=True, last_atr=2., last_bull=True)
                f.step(s, (v1.STEP, 100, 101, 99, 100, 1), dict(self.signal, bull=False))
                q = s['pos']['q']
                fee, slip = multiple*.004, multiple*.001
                paid = q*100*(1+slip)*(1+fee)
                self.assertAlmostEqual(s['cash'], 10000-paid)
                f.step(s, (2*v1.STEP, 102, 103, 101, 102, 1), self.signal)
                pnl = q*102*(1-slip)*(1-fee)-paid
                self.assertIsNone(s['pos'])
                self.assertAlmostEqual(s['cash'], 10000+pnl)
                self.assertAlmostEqual(s['journal'][0]['pnl'], pnl, places=4)

    def test_stop_fill_inside_bar(self):
        self.bar(1)
        stop = self.state['pos']['stop']
        self.bar(2, low=90)
        trade = self.state['journal'][0]
        self.assertEqual(trade['reason'], 'stop')
        self.assertAlmostEqual(trade['exit_price'], stop*(1-v1.SLIP), places=4)

    def test_gap_budget_and_tail_loss(self):
        for cost in (1, 2):
            self.assertLessEqual(probe(.30, cost)[0], 100.01)
            self.assertGreater(probe(.60, cost)[0], 100.)

    def test_drawdown_halt_persists_and_vetoes_entry(self):
        self.state.update(cash=8300., day=v1.date(v1.STEP), daystart=9250.,
                          pos=dict(q=10., entry=100., cost=1000., stop=60., t=0))
        self.bar(1, low=80, high=101)
        self.assertGreaterEqual(self.state['ddmax']+1e-9, .08)
        self.assertTrue(self.state['halt'])
        self.assertIsNone(self.state['pos'])
        self.state.update(last_signal=True, dayblocked=False)
        self.bar(2)
        self.assertIsNone(self.state['pos'])
        self.assertEqual(len(self.state['journal']), 1)
