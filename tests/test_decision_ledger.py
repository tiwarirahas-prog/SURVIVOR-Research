import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import decision_ledger as ledger
import offline_app
from shared_simulation import ROOT, Simulation


class DecisionLedgerTests(unittest.TestCase):
    def test_capture_matches_manual_replay_and_separates_outcomes(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            root = Path(directory)

            def account_path(folder, name):
                return root / (name + '.sqlite')

            rows = [dict(row, decision=dict(
                strategy_id='synthetic-1',
                completed_data_through_utc_seconds=row['timestamp'],
                signal='signal' if row.get('intents') else 'no-signal',
            )) for row in offline_app.DEMO]
            source = root / 'inputs.jsonl'
            source.write_text(''.join(json.dumps(row)+'\n' for row in rows),encoding='utf8')
            with patch.object(ledger,'managed',account_path), patch.object(offline_app,'managed',account_path):
                baseline = offline_app.replay('plain',offline_app.DEMO)
                captured = ledger.capture_replay('observed',source)
            path = root/'observed.sqlite'
            self.assertEqual(Simulation(path).state(),baseline)
            self.assertEqual(path.read_bytes(),(root/'plain.sqlite').read_bytes())
            self.assertEqual([row['kind'] for row in captured],['decision', 'outcome']*3)
            self.assertEqual(captured[2]['signal'],'no-signal')
            self.assertIsNone(captured[0]['expected_edge_bp'])
            self.assertIsNone(captured[0]['bid_ask_cents'])
            self.assertNotIn('fills',captured[0])
            self.assertNotIn('signal',captured[1])
            self.assertEqual(captured[3]['fills'][0]['action'],'fill')
            self.assertEqual(captured[-1]['realized_pnl_cents'],-1196)
            inspected = ledger.export_records(path)
            self.assertEqual(inspected,ledger.export_records(path))
            self.assertIsNone(inspected[2]['signal'])
            self.assertIsNone(inspected[2]['completed_data_through_utc_seconds'])

    def test_synthetic_lifecycle_matches_uninstrumented_replay(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            root = Path(directory)

            def account_path(folder, name):
                return root / (name + '.sqlite')

            prices = {'BTC': 10000, 'ETH': 10000}
            large = [2*offline_app.UNIT, 10000, 9800]
            resting = [offline_app.UNIT//2, 9900, 9700]
            requests = [{}, {'BTC': large, 'ETH': large}, {'ETH': resting},
                        {'ETH': resting}, {'ETH': 'cancel'}, {'BTC': 'exit'}]
            rows = [dict(timestamp=i*offline_app.STEP, prices=prices, intents=intents)
                    for i, intents in enumerate(requests)]
            payload = [dict(row, decision=dict(
                strategy_id='synthetic-lifecycle',
                completed_data_through_utc_seconds=row['timestamp'],
                signal='signal' if row['intents'] else 'no-signal',
            )) for row in rows]
            source = root/'input.jsonl'
            source.write_text(''.join(json.dumps(row)+'\n' for row in payload), encoding='utf8')
            with patch.object(ledger,'managed',account_path), patch.object(offline_app,'managed',account_path):
                expected = offline_app.replay('control', rows)
                records = ledger.capture_replay('observed', source)
            path = root/'observed.sqlite'
            self.assertEqual(Simulation(path).state(), expected)
            self.assertEqual(path.read_bytes(), (root/'control.sqlite').read_bytes())

            decisions, outcomes = records[::2], records[1::2]
            self.assertEqual(decisions[0]['signal'], 'no-signal')
            self.assertEqual(outcomes[0]['engine_decisions'], [])
            self.assertEqual(outcomes[1]['engine_decisions'], [['BTC','reserve'], ['ETH','portfolio limit']])
            self.assertEqual(outcomes[1]['approved_entry_marked_notional_cents'], {'BTC':20000,'ETH':0})
            self.assertEqual(outcomes[2]['fills'][0]['action'], 'fill')
            self.assertEqual(outcomes[2]['fills'][0]['all_in_friction_vs_mark_cents'], 101)
            self.assertEqual(outcomes[3]['pending_order_dispositions'][0]['action'], 'expired_at_next_mark')
            self.assertEqual(outcomes[4]['pending_order_dispositions'][0]['action'], 'cancelled')
            self.assertEqual(outcomes[4]['account_after_mark']['reserved_cents'], 0)
            self.assertEqual(outcomes[5]['realized_pnl_cents'], -201)
            self.assertTrue(all('fills' not in row for row in decisions))
            self.assertTrue(all('signal' not in row for row in outcomes))
            self.assertEqual(ledger.export_records(path)[1::2], outcomes)

    def test_invalid_timestamp_anywhere_prevents_account_or_output(self):
        from contextlib import redirect_stdout
        from datetime import datetime, timezone
        from io import StringIO

        future = int(datetime(2099, 1, 1, tzinfo=timezone.utc).timestamp())
        limit, step = offline_app.LIMIT, offline_app.STEP
        cases = (
            ('first sealed mark', limit-step, limit, limit),
            ('future wall-clock mark', future-step, future, future),
            ('future completed-data boundary', 0, step, 2*step),
        )
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            root = Path(directory)
            source = root / 'inputs.jsonl'
            for name, first, second, bad_boundary in cases:
                with self.subTest(name=name):
                    rows = [{'timestamp': t, 'prices': {'BTC': 10000, 'ETH': 10000},
                             'decision': {'strategy_id': 'synthetic-guard',
                                          'signal': 'no-signal',
                                          'completed_data_through_utc_seconds': boundary}}
                            for t, boundary in ((first, first), (second, bad_boundary))]
                    source.write_text(''.join(json.dumps(row)+'\n' for row in rows), encoding='utf8')
                    output = StringIO()
                    with patch.object(ledger, 'managed') as managed, patch.object(ledger, 'replay') as replay:
                        with redirect_stdout(output), self.assertRaisesRegex(ValueError,'reserved period|boundary'):
                            ledger.capture_replay('GuardCheck', source)
                        managed.assert_not_called()
                        replay.assert_not_called()
                    self.assertEqual(output.getvalue(),'')
                    self.assertEqual(list(root.iterdir()),[source])

    def test_rejects_future_boundary_and_invented_no_signal(self):
        row = offline_app.DEMO[0]
        with self.assertRaisesRegex(ValueError,'before'):
            ledger.context(row,dict(completed_data_through_utc_seconds=1))
        with self.assertRaisesRegex(ValueError,'cannot contain'):
            ledger.context(row,dict(strategy_id='demo', completed_data_through_utc_seconds=0,
                                    signal='no-signal'))
