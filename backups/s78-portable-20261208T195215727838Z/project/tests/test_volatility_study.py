import unittest

from research_runner import replay
from volatility_study import market_features, schedule_for, boosted_predict


class VolatilityStudyTests(unittest.TestCase):
    def test_feature_uses_only_prior_completed_sessions(self):
        bars={f'2020-01-{i:02}':{'SPY':(100+i,100+i),'IEF':(90+i,90+i),'DBC':(80+i,80+i)}
              for i in range(1,25)}
        expected=market_features(bars)['2020-01-24']
        bars['2020-01-24']['SPY']=(1,1)
        self.assertEqual(market_features(bars)['2020-01-24'],expected)

    def test_weekly_schedule_rebalances_after_weekend_holiday(self):
        days=['2020-09-04','2020-09-08','2020-09-09']
        schedule,decisions=schedule_for(days,'weekly')
        self.assertEqual(decisions,days[:2])
        self.assertEqual(schedule['2020-09-09'],'2020-09-08')

    def test_cost_vector_charges_chosen_asset_on_both_sides(self):
        b={'2020-01-02':{'SPY':(100,100),'IEF':(100,100)}}
        args=(b,{'202001':0},{'2020-01':(0.,1.)},('SPY','IEF'),2020,2020)
        r=replay(*args,(.001,.01),'trend',1)
        self.assertAlmostEqual(r['end_usd'],10000*.99/1.01)

    def test_nonlinear_stumps_capture_a_non_monotone_response(self):
        low,mid,high=boosted_predict([-2,-.5,2]*4,[1,0,1]*4,[-2,-.5,2])
        self.assertGreater(low,mid)
        self.assertGreater(high,mid)
