import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from shared_simulation import ROOT, STEP, UNIT, Simulation, advance, initial


class ReservationTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)/'account.sqlite'
        self.sim=Simulation(self.path,create=True)
        self.prices={'BTC':10000,'ETH':10000}
        self.order=[2*UNIT,10000,9500]

    def test_discount_cannot_subsidize_an_oversized_second_order(self):
        batch={'BTC':[4*UNIT,5000,4900], 'ETH':[4*UNIT,10000,9900]}
        s=self.sim.bar(0,self.prices,batch)
        self.assertEqual(s['decisions'],[['BTC','reserve'],['ETH','portfolio limit']])
        self.assertEqual(Simulation(self.path).state(),s)
        self.assertEqual(self.sim.bar(STEP,self.prices)['decisions'],[['BTC','cancel']])

    def test_discounted_orders_consume_joint_shock_budget(self):
        # Each $200 purchase fits alone. Two simultaneous fills exceed $100 risk.
        order=[4*UNIT,5000,4900]
        s=self.sim.bar(0,self.prices,dict.fromkeys(self.prices,order))
        self.assertEqual(set(s['pending']),{'BTC'})
        s=Simulation(self.path).bar(STEP,dict.fromkeys(self.prices,5000))
        self.assertEqual(s['decisions'],[['BTC','fill']])
        self.assertEqual(Simulation(self.path).state(),s)

    def test_s79_demo_is_readable_but_cannot_resume_under_changed_policy(self):
        from offline_app import DEMO, verified_state
        for row in DEMO:
            expected=self.sim.bar(row['timestamp'],row['prices'],row.get('intents'))
        with closing(self.sim.connect()) as db,db:
            db.execute('UPDATE checkpoint SET policy=?',('465017ef8a63861caeeae9280b45b03b7e77f9b1515446aff55111701cc36c92',))
        self.assertEqual(verified_state(self.path),expected)
        with self.assertRaises(ValueError):
            self.sim.bar(3*STEP,self.prices)
        with closing(self.sim.connect()) as db,db:
            db.execute("UPDATE checkpoint SET policy='unknown'")
        with self.assertRaises(ValueError):
            verified_state(self.path)

    def test_joint_reservations_and_restart(self):
        batch={'ETH':self.order,'BTC':self.order}
        s=self.sim.bar(0,self.prices,batch)
        self.assertEqual(set(s['pending']),{'BTC'})
        self.assertEqual(s['cash'],1000000)
        resumed=Simulation(self.path)
        self.assertEqual(resumed.bar(0,self.prices,batch),s)
        s=resumed.bar(STEP,self.prices)
        self.assertEqual(set(s['positions']),{'BTC'})
        self.assertFalse(s['pending'])
        self.assertEqual(s['cash'],979899)
        self.assertEqual(Simulation(self.path).state(),s)

    def test_cancel_expire_and_conflicting_retry(self):
        self.sim.bar(0,self.prices,{'BTC':self.order})
        with self.assertRaises(ValueError):
            self.sim.bar(0,self.prices)
        s=self.sim.bar(STEP,self.prices,{'BTC':'cancel','ETH':self.order})
        self.assertEqual(s['cash'],1000000)
        s=self.sim.bar(2*STEP,dict(self.prices,ETH=10001))
        self.assertEqual((s['cash'],s['pending'],s['positions']),(1000000,{},{}))

    def test_peak_daily_and_halt_survive_restart(self):
        self.sim.bar(0,self.prices,{'BTC':self.order})
        self.sim.bar(STEP,self.prices)
        self.sim.bar(2*STEP,dict(self.prices,BTC=60000))
        s=self.sim.bar(3*STEP,dict(self.prices,BTC=1000),{'ETH':self.order})
        self.assertTrue(s['halt'] and s['daily'])
        self.assertFalse(s['pending'] or s['positions'])
        for i in range(4,7):
            s=Simulation(self.path).bar(i*STEP,self.prices,{'ETH':self.order})
        self.assertFalse(s['daily'])
        self.assertTrue(s['halt'])
        self.assertFalse(s['pending'])

    def test_deterioration_and_cooldown_replay(self):
        s=initial()
        i=0
        while len(s['pnl']) < 30:
            self.assertLess(i,400)
            request='exit' if s['positions'] else [UNIT//100,10000,9500]
            s=self.sim.bar(i*STEP,self.prices,{'BTC':request})
            if s['cooldown']>i*STEP:
                self.assertFalse(s['pending'])
            i+=1
        self.assertTrue(s['review'])
        self.assertLess(sum(s['pnl']),0)
        self.assertGreater(s['cooldown'],0)
        self.assertEqual(Simulation(self.path).state(),s)

    def test_atomic_failure_and_tampered_checkpoint(self):
        s=self.sim.bar(0,self.prices,{'BTC':self.order})
        with closing(self.sim.connect()) as db,db:
            db.execute("CREATE TRIGGER fail BEFORE UPDATE ON checkpoint BEGIN SELECT RAISE(ABORT,'interrupted'); END")
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            self.sim.bar(STEP,self.prices)
        self.assertEqual(Simulation(self.path).state(),s)
        with closing(self.sim.connect()) as db,db:
            db.execute('DROP TRIGGER fail')
            db.execute("UPDATE checkpoint SET state='{}'")
        with self.assertRaises(ValueError):
            Simulation(self.path)
        with self.assertRaises(ValueError):
            self.sim.bar(STEP,self.prices)
