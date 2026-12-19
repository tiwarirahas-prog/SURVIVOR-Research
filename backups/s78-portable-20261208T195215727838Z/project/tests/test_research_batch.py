import unittest
from research_batch import ASSETS, Trend, features, evaluate


class BatchTests(unittest.TestCase):
    def test_signal_excludes_decision_month(self):
        days={f'{2000+i//12}-{1+i%12:02}-20':{a:(100+i,100+i) for a in ASSETS} for i in range(15)}
        targets=features(days,Trend)
        last=max(days)
        days[last]={a:(1,1) for a in ASSETS}
        self.assertEqual(features(days,Trend),targets)
        self.assertEqual(targets[last[:7]],(1/3,)*3)

    def test_equal_allocation_matches_for_all_positive_signals(self):
        b={'2008-01-02':{a:(100,101+i) for i,a in enumerate(ASSETS)}}
        args=(b,{'200801':.001},{'2008-01':(1/3,)*3},2008,2008)
        self.assertEqual(evaluate(*args,'trend',.005),evaluate(*args,'matched',.005))
