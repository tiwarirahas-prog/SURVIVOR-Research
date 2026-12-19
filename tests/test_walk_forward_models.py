import unittest
from unittest.mock import patch
from datetime import datetime,timezone

from research_runner import fortress_replay,replay
from shared_simulation import STEP, UNIT
from walk_forward_models import observations

from walk_forward_models import forecast, holm


class WalkForwardTests(unittest.TestCase):
    def test_fit_excludes_two_latest_label_rows(self):
        x = ((.1,.2,.3),)*3
        rows = [(f'{2007+i//12}-{i%12+1:02}',x,(.01*i,)*3) for i in range(37)]
        calls = []
        def spy(training, point):
            calls.append(training)
            return [1]*3, [1]*3
        with patch('walk_forward_models.fit_scores', side_effect=spy):
            forecast(rows, first='2010-01')
        self.assertEqual(calls, [rows[:34]])

    def test_holm_is_monotone_in_raw_p_order(self):
        tests = {str(p):{'p':p} for p in (.01,.012,.03,.07)}
        holm(tests)
        self.assertEqual([v['holm_p'] for v in tests.values()], [.04,.04,.06,.07])

    def test_quarterly_observations_use_prior_completed_quarters(self):
        bars = {f'{2000+i//12}-{i%12+1:02}-10':{'SPY':(100+i,100+i),'IEF':(200+i,200+i)}
                for i in range(24)}
        rows = observations(bars, ('SPY','IEF'), 3)
        a = next(r for r in rows if r[0]=='2001-04')
        self.assertAlmostEqual(a[1][0][1],114/102-1)
        self.assertAlmostEqual(a[2][0],118/115-1)

    def test_cash_carry_identical_at_zero_risky_exposure(self):
        bars={'2010-01-04':{a:(100,102) for a in ('SPY','IEF')}}
        rates={'201001':.01}
        targets={'2010-01':(0.,0.)}
        args=(bars,rates,targets,('SPY','IEF'),2010,2010,.005)
        self.assertEqual(replay(*args,'trend',1),replay(*args,'matched',1))
        self.assertAlmostEqual(replay(*args,'bills',1)['end_usd'],10100)

    def test_actual_fortress_replay_reserves_fills_and_stops(self):
        start=int(datetime(2026,7,30,tzinfo=timezone.utc).timestamp())
        marks=[(start+i*STEP,{'BTC':p,'ETH':10000}) for i,p in enumerate((10000,10000,8900))]
        def intent(t,state):
            return {'BTC':[UNIT,10000,9000]} if state['last'] is None else {}
        end,actions=fortress_replay(marks,intent)
        self.assertEqual(actions,{'reserve':1,'fill':1,'exit':1})
        self.assertEqual(end['positions'],{})
        with self.assertRaisesRegex(ValueError,'Reserved'):
            fortress_replay([(start+12*STEP,{'BTC':10000,'ETH':10000})],intent)
