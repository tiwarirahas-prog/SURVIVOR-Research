import unittest
from datetime import date
from unittest.mock import patch
from development_update import update
from freshness_replay import Hybrid
from research_batch import features,ASSETS


class FreshnessTests(unittest.TestCase):
    def test_reserved_date_fails_before_network(self):
        with patch('development_update.fetch') as fetch, self.assertRaises(ValueError):
            update('SPY',date(2026,8,2))
        fetch.assert_not_called()

    def test_hybrid_prefix(self):
        bars={f'{2000+i//12}-{i%12+1:02}-20':{a:(100+i,100+i+j) for j,a in enumerate(ASSETS)} for i in range(65)}
        cutoff=sorted(bars)[55]
        expected=features({d:r for d,r in bars.items() if d<=cutoff},Hybrid)
        full=features(bars,Hybrid)
        self.assertEqual(expected,{m:v for m,v in full.items() if m<=cutoff[:7]})
