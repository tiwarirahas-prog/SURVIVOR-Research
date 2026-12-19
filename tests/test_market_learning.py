import sqlite3
from contextlib import closing
import unittest

import market_learning as learning


M = learning.MINUTE


def sample(symbol, minutes, session="live"):
    return {(symbol, i*M): dict(session_id=session, decision_ms=(i+1)*M+1500,
                                 quote_ms=(i+1)*M+1200, ask=100+i, bid=99+i)
            for i in minutes}


class LearningTests(unittest.TestCase):
    def test_delayed_quotes_and_all_horizons(self):
        rows = sample("BTCUSDT", range(33))
        results = list(learning.labels(rows))
        for result, horizon in zip(results, (1, 5, 30)):
            self.assertEqual(result["status"], "quote_proxy")
            self.assertEqual(result["entry_open_ms"], 2*M)
            self.assertEqual(result["exit_open_ms"], (2+horizon)*M)
            self.assertGreaterEqual(result["entry_receipt_ms"], result["decision_ms"]+M)
            self.assertAlmostEqual(result["spread_inclusive_proxy_return"], (101+horizon)/102-1)
        self.assertEqual(results[-1]["status"], "beyond_session_coverage")

    def test_gaps_quotes_and_session_end(self):
        rows = sample("BTCUSDT", [0, 1, 3, 4])
        self.assertEqual(next(learning.labels(rows))["status"], "missing_candle")
        rows.update(sample("BTCUSDT", [2]))
        rows["BTCUSDT", 2*M]["quote_ms"] = None
        self.assertEqual(next(learning.labels(rows))["status"], "missing_quote")
        rows.update(sample("BTCUSDT", [2, 3, 4], session="restart"))
        self.assertEqual(next(learning.labels(rows))["status"], "beyond_session_coverage")

    def test_nonoverlap_counts_correlated_pairs_jointly(self):
        rows = sample("BTCUSDT", range(8)) | sample("ETHUSDT", range(8))
        quality = learning.quality(list(learning.labels(rows)))["1"]
        self.assertEqual(quality["labels"]["quote_proxy"], 10)
        self.assertEqual(quality["nonoverlapping_episodes"], 2)
        self.assertFalse(quality["baseline_review_ready"])


    def test_forecast_coverage_keeps_observation_only_records_separate(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE opportunities (
                    session_id, symbol, open_ms, prediction, model_version,
                    uncertainty, estimated_cost_bps, horizon_open_ms
                );
                CREATE TABLE outcomes (
                    session_id, symbol, open_ms, status, target_open_ms
                );
                INSERT INTO opportunities VALUES
                    ('a', 'BTCUSDT', 0, NULL, NULL, NULL, NULL, 60),
                    ('b', 'BTCUSDT', 0, 0.0, 'model-v1', 0.2, 15.0, 60),
                    ('c', 'BTCUSDT', 0, 0.1, 'model-v1', NULL, 15.0, 60),
                    ('d', 'BTCUSDT', 0, 0.1, 'model-v1', 0.2, NULL, 60);
                INSERT INTO outcomes VALUES
                    ('a', 'BTCUSDT', 0, 'observed', 60),
                    ('b', 'BTCUSDT', 0, 'observed', 60),
                    ('c', 'BTCUSDT', 0, 'observed', 120),
                    ('d', 'BTCUSDT', 0, 'unavailable', 60);
            """)
            self.assertEqual(learning.forecast_coverage(db), {
                "opportunities": 4,
                "predictions_recorded": 3,
                "predictions_with_review_metadata": 1,
                "predictions_with_original_outcome": 1,
                "forecast_skill": "not_evaluated",
            })
