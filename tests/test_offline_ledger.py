import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from offline_ledger import Fill, OfflineLedger, ROOT, UNITS


from trial_risk import TrialBudget


def buy(ledger, fill):
    budget = TrialBudget(10000, 10000, 3000, 10000, 0)
    marks = {asset: (fill.timestamp, fill.price_cents) for asset in ('BTC', 'ETH')}
    return ledger.record(fill, budget=budget, marks=marks)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'synthetic.sqlite'
        self.ledger = OfflineLedger(self.path, 10000, create=True)
        self.buy = Fill('b', 1, 'BTC', 'buy', UNITS, 7000, 1)

    def test_retry_reopen_and_exit(self):
        self.assertTrue(buy(self.ledger, self.buy))
        restarted = OfflineLedger(self.path, 10000)
        self.assertFalse(restarted.record(self.buy))
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            restarted.record(replace(self.buy, price_cents=6900))
        restarted.record(Fill('s', 2, 'BTC', 'sell', UNITS, 7200, 3))
        self.assertEqual(restarted.balances(), (10196, {}, 2))

    def test_concurrent_assets_cannot_spend_same_cash(self):
        def attempt(fill):
            try:
                return buy(self.ledger, fill)
            except ValueError as e:
                self.assertIn('Insufficient shared cash', str(e))
                return False
        with ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(attempt, [self.buy, replace(self.buy, event_id='e', asset='ETH')]))
        self.assertCountEqual(outcomes, [True, False])
        cash, holdings, count = self.ledger.balances()
        self.assertEqual((cash, sum(holdings.values()), count), (2999, UNITS, 1))

    def test_checkpoint_drift_blocks_resume_and_next_fill(self):
        with closing(self.ledger.connect()) as db, db:
            db.execute('UPDATE checkpoint SET cash=cash+1')
        for action in (lambda: OfflineLedger(self.path, 10000), lambda: self.ledger.record(self.buy)):
            with self.assertRaisesRegex(ValueError, 'replay disagree'):
                action()
        with closing(self.ledger.connect()) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM fills').fetchone(), (0,))

    def test_reject_short_sale_out_of_order_and_unexpected_seed(self):
        buy(self.ledger, self.buy)
        for fill in (replace(self.buy, event_id='s', asset='ETH', side='sell'),
                     replace(self.buy, event_id='early', timestamp=0)):
            with self.assertRaises(ValueError):
                self.ledger.record(fill)
        with self.assertRaises(ValueError):
            OfflineLedger(self.path, 9900)
        self.assertEqual(self.ledger.balances(), (2999, {'BTC': UNITS}, 1))

    def test_process_death_before_commit_and_retry_after_commit(self):
        # Kill the writer inside the actual transaction, between journal and checkpoint.
        script = """import os, sys
from offline_ledger import OfflineLedger, Fill, UNITS
ledger=OfflineLedger(sys.argv[1],10000)
connect=ledger.connect
def crash_connection():
    db=connect()
    db.create_function('crash', 0, lambda: os._exit(73))
    db.execute('CREATE TEMP TRIGGER interrupt BEFORE UPDATE ON checkpoint BEGIN SELECT crash(); END')
    return db
ledger.connect=crash_connection
from trial_risk import TrialBudget
ledger.record(Fill('b',1,'BTC','buy',UNITS,7000,1), budget=TrialBudget(10000,10000,3000,10000,0), marks={'BTC':(1,7000)})
"""
        result = subprocess.run([sys.executable, '-B', '-c', script, str(self.path)], cwd=ROOT)
        self.assertEqual(result.returncode, 73)
        self.assertEqual(self.ledger.balances(), (10000, {}, 0))
        self.assertTrue(buy(self.ledger, self.buy))
        self.assertFalse(OfflineLedger(self.path, 10000).record(self.buy))
        self.assertEqual(self.ledger.balances(), (2999, {'BTC': UNITS}, 1))

    def test_independent_joint_crash_veto(self):
        budget = TrialBudget(6000, 9000, 3000, 2000, 0)
        marks = {'BTC': (1, 4000), 'ETH': (1, 4000)}
        btc = replace(self.buy, price_cents=4000, fee_cents=0)
        self.ledger.record(btc, budget=budget, marks=marks)
        with self.assertRaisesRegex(ValueError, 'Joint crash veto'):
            self.ledger.record(replace(btc, event_id='e', asset='ETH'), budget=budget, marks=marks)
        self.assertEqual(self.ledger.balances(), (6000, {'BTC': UNITS}, 1))

    def test_missing_policy_marks_and_single_asset_veto(self):
        budget = TrialBudget(1000, 9000, 3000, 2000, 10)
        for policy, marks in [(None, {}), (budget, {}), (budget, {'BTC':(0,7000)}),
                              (budget, {'BTC':(1,7000)})]:
            with self.assertRaises(ValueError):
                self.ledger.record(self.buy, budget=policy, marks=marks)
        self.assertEqual(self.ledger.balances(), (10000, {}, 0))

    def test_gross_cap_blocks_second_buy_even_if_crash_budget_allows(self):
        budget = TrialBudget(6000, 7000, 1000, 2000, 0)
        marks = {'BTC':(1,4000), 'ETH':(1,4000)}
        first = replace(self.buy, price_cents=4000, fee_cents=0)
        self.ledger.record(first, budget=budget, marks=marks)
        with self.assertRaisesRegex(ValueError, 'Gross exposure veto'):
            self.ledger.record(replace(first, asset='ETH', event_id='e'), budget=budget, marks=marks)
        self.assertEqual(self.ledger.balances()[2], 1)
