import unittest
import hourly_stop_replay as replay
import shared_simulation as sim


class ExecutionTests(unittest.TestCase):
    def test_ambiguous_and_opening_fill(self):
        self.assertEqual(replay.execution(105,94,100,95,'touch_stop'),(100,'ambiguous'))
        self.assertEqual(replay.execution(105,94,100,95,'decline_ambiguous'),(None,'ambiguous'))
        for mode in replay.ARMS[1:]:
            self.assertEqual(replay.execution(99,94,100,95,mode),(99,'eligible'))
            self.assertEqual(replay.execution(90,89,100,95,mode),(None,'opening_cancel'))

    def test_gap_uses_open_and_reconciles_cash(self):
        s=sim.initial()
        cost=sim.debit(sim.UNIT,10000)
        s['positions']['BTC']=dict(q=sim.UNIT,stop=9500,limit=10000,cost=cost)
        s['cash']-=cost
        metrics=replay.Metrics()
        bars={'BTC':(9000,9600,8800,9500),'ETH':(100,100,100,100)}
        replay.hour(s,metrics,3600,bars,'touch_stop',False,False)
        self.assertEqual(s['cash'],1000000-cost+sim.proceeds(sim.UNIT,9000))
        self.assertEqual(metrics.count['stops'],1)
        self.assertFalse(s['positions'])
