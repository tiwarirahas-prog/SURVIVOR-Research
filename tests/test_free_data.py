from datetime import UTC, datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import patch

from survivor_data_lib.crypto_vision import SAMPLE_DAY, audit, bounds, sample
from survivor_data_lib.schema import development_window, utc


def row(key, ms, maker):
    return [str(key), "10", "2", str(key), str(key), str(ms), maker, "True"]


class FreeDataTests(TestCase):
    def test_reserved_day_is_blocked_before_fetch(self):
        with patch("survivor_data_lib.crypto_vision.read_public") as read:
            with self.assertRaises(ValueError):
                sample("BTCUSDT", SAMPLE_DAY.replace(year=2027))
            read.assert_not_called()
        before = datetime(2026, 7, 31, tzinfo=UTC)
        development_window(before, before + timedelta(days=1))
        with self.assertRaises(ValueError):
            development_window(before, before + timedelta(days=1, milliseconds=1))

    def test_utc_requires_explicit_timezone(self):
        with self.assertRaises(ValueError):
            utc(datetime(2024, 1, 15))
        eastern_offset = timezone(timedelta(hours=-5))
        self.assertEqual(utc(datetime(2024, 1, 15, 5, tzinfo=eastern_offset)),
                         datetime(2024, 1, 15, 10, tzinfo=UTC))

    def test_direction_duplicates_and_malformed_rows(self):
        ms = int(bounds(SAMPLE_DAY)[0].timestamp()) * 1000
        buy, sell = row(1, ms, "False"), row(2, ms + 1, "True")
        stats, bars = audit([buy, buy, sell, [], row(3, ms, "sell")], SAMPLE_DAY)
        self.assertEqual((stats["duplicates"], stats["malformed"],
                          stats["missing_required_fields"]), (1, 2, 1))
        self.assertEqual((stats["buyer_maker_count"], stats["non_buyer_maker_count"]), (1, 1))
        self.assertEqual((bars[15][0]["taker_buy"], bars[15][0]["taker_sell"]), ("2", "2"))

    def test_prefix_is_invariant_at_each_close(self):
        ms = int(bounds(SAMPLE_DAY)[0].timestamp()) * 1000
        for width in (15, 60, 240):
            close = ms + width * 60_000
            past = [row(1, close - 1, "False")]
            _, prefix = audit(past, SAMPLE_DAY)
            _, extended = audit(past + [row(2, close, "True")], SAMPLE_DAY)
            self.assertEqual(prefix[width][0], extended[width][0])
            self.assertEqual(extended[width][1]["taker_sell"], "2")

    def test_discontinuities_are_reported(self):
        ms = int(bounds(SAMPLE_DAY)[0].timestamp()) * 1000
        stats, _ = audit([row(1, ms + 2, "False"), row(3, ms, "True")], SAMPLE_DAY)
        self.assertEqual(stats["skipped_aggregate_ids"], 1)
        self.assertEqual(stats["skipped_underlying_ids"], 1)
        self.assertEqual(stats["time_reversals"], 1)
