"""Exercise frozen data and deterministic synthetic candles offline."""
import copy
import math
import io
from unittest.mock import patch
import unittest

import survivor as v1
import v3_regime_research as v3
import v6_multiasset as v6
from v5_fortress import Fortress


class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, _ = v6.btc_data()
        cls.rows = cls.rows[:2000]

    def test_missing_duplicate_and_corrupt_candles(self):
        rows = self.rows[:120]
        for bad in (rows[:50]+rows[51:], rows[:50]+rows[49:],
                    rows[:-1]+[(rows[-1][0], 100, 95, 90, 100, 1)],
                    rows[:-1]+[(*rows[-1][:5], math.nan)]):
            with self.assertRaises(ValueError):
                v1.validate(bad)

    def test_cross_asset_alignment(self):
        rows = self.rows[:120]
        self.assertEqual(v6.aligned(rows, rows), rows)
        shifted = [(b[0]+v1.STEP, *b[1:]) for b in rows]
        with self.assertRaises(ValueError):
            v6.aligned(shifted, rows)

    def test_signal_prefixes_on_indicator_boundaries(self):
        for mode in v3.MODES:
            signals = v3.signals(self.rows, mode)
            for end in (100, 540, 541, 1199, 1200, 1201, 1800):
                with self.subTest(mode=mode, end=end):
                    self.assertEqual(signals[:end], v3.signals(self.rows[:end], mode))

    def test_chronological_replay_and_duplicate_veto(self):
        for mode in v3.MODES:
            f = Fortress()
            s = f.replay(self.rows, 1200, 1800, mode)
            self.assertEqual(s, f.replay(self.rows[:1800], 1200, 1800, mode))
            before = copy.deepcopy(s)
            with self.assertRaises(ValueError):
                f.step(s, self.rows[1799], {})
            self.assertEqual(before, s)

    def test_csv_rejects_fractional_epoch_before_binary_rounding(self):
        lines = [','.join(map(str, bar)) for bar in self.rows[:120]]
        lines[-1] = lines[-1].replace(str(self.rows[119][0]), str(self.rows[119][0])+'.00000000001', 1)
        with patch('builtins.open', return_value=io.StringIO('\n'.join(lines))):
            with self.assertRaisesRegex(ValueError, 'whole UTC epoch seconds'):
                v1.load_csv('synthetic')
        self.assertEqual(v1.candle_timestamp('14400.0'), v1.STEP)
