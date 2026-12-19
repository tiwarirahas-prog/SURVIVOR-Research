import unittest

from carry_study import ASSETS, ROSTER, allocation


class DistributionCarryTests(unittest.TestCase):
    def test_signal_uses_fifth_prior_session_and_preserves_sleeve_weights(self):
        days=['2011-12-22','2012-12-20','2012-12-21','2012-12-24','2012-12-26',
              '2012-12-27','2012-12-28','2012-12-31','2013-01-02']
        prices={d:dict.fromkeys(ASSETS,100.) for d in days}
        events={d:dict.fromkeys(ASSETS,0.) for d in days}
        events['2011-12-22']['SPY']=200.
        events['2012-12-24']['EFA']=2.
        events['2012-12-26']['EEM']=250.
        targets,matched,selected=allocation(days,prices,events)
        self.assertEqual(selected['2013-01'],['EFA','IEF','VNQ'])
        i=0
        for group in ROSTER:
            interval=slice(i,i+len(group))
            self.assertAlmostEqual(sum(targets['2013-01'][interval]),.01)
            self.assertAlmostEqual(sum(matched['2013-01'][interval]),.01)
            i+=len(group)
