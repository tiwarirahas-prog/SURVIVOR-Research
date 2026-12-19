"""Offline V1 monitor integration tests. No files, network calls or real waits."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch

import survivor as v1


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.rows = [(i*v1.STEP, 100., 101., 99., 100., 1.) for i in range(130)]
        self.signals = v1.signals(self.rows)
        self.state = v1.seed(self.rows[-2], self.signals[-2])

    def poll(self, state, network_error=None, invalid=False):
        saved = []
        with (patch.object(v1.pathlib.Path, 'exists', return_value=True),
              patch.object(v1.pathlib.Path, 'read_text', return_value=json.dumps(state)),
              patch.object(v1, 'fetch', return_value=self.rows, side_effect=network_error) as via_fetch,
              patch.object(v1, 'save', side_effect=saved.append),
              patch.object(v1, 'report'), patch.object(v1.time, 'sleep', side_effect=KeyboardInterrupt),
              contextlib.redirect_stdout(io.StringIO()),
              self.assertRaisesRegex(ValueError, 'SAFE STOP') if invalid else self.assertRaises(KeyboardInterrupt)):
            v1.monitor_loop()
        if invalid:
            self.assertEqual(via_fetch.call_count, 0)
        return saved

    def test_restart_matches_continuous_replay(self):
        saved = self.poll(self.state)
        expected = json.loads(json.dumps(self.state))
        v1.step(expected, self.rows[-1], self.signals[-1])
        self.assertEqual(saved, [expected])
        self.assertEqual(self.poll(saved[0]), [])

    def test_network_failure_preserves_checkpoint(self):
        self.assertEqual(self.poll(self.state, OSError('offline')), [])

    def test_missing_overlap_preserves_checkpoint(self):
        self.state['last'] = -v1.STEP
        self.assertEqual(self.poll(self.state), [])

    def test_restart_rejects_unexplained_cash(self):
        self.state['cash'] += 1000.
        self.assertEqual(self.poll(self.state, invalid=True), [], 'Cash drift must block checkpoint advancement')

    def test_restart_rejects_journal_count_mismatch(self):
        self.state['trade_count'] = 9
        self.assertEqual(self.poll(self.state, invalid=True), [], 'Trade count must reconcile before restart')

    def test_null_checkpoint_cannot_initialize_new_account(self):
        self.assertEqual(self.poll(None, invalid=True), [])

    def test_valid_open_and_closed_trade_rounding(self):
        self.state.update(last_signal=True, last_atr=2., last_bull=True)
        s = self.poll(self.state)[0]
        self.assertGreater(s['pos']['cost'], 0)
        self.assertEqual(self.poll(s), [])
        s['last_bull'] = False
        candle = self.rows[-1]
        self.rows.append((candle[0]+v1.STEP, *candle[1:]))
        closed = self.poll(s)[0]
        self.assertEqual(closed['trade_count'], 1)
        self.assertEqual(self.poll(closed), [])
