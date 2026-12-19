import tempfile
import unittest
from pathlib import Path

import capacity_attribution as diagnostic
import shared_simulation as engine


class CapacityAttributionTests(unittest.TestCase):
    def test_pending_shock_uses_entry_limit_but_positions_use_mark(self):
        state=engine.initial()
        state['marks']={'BTC':10000}
        order=dict(q=4*engine.UNIT,limit=5000,stop=4900,cost=engine.debit(4*engine.UNIT,5000))
        pending=diagnostic.budget(state,{'BTC':order})
        self.assertEqual(pending['shock_used_cents'],order['cost']-engine.proceeds(order['q'],5000,70,True))
        state['positions']={'BTC':order}
        state['cash']-=order['cost']
        engine.mark(state)
        held=diagnostic.budget(state,{})
        self.assertEqual(held['shock_used_cents'],engine.proceeds(order['q'],10000)-engine.proceeds(order['q'],10000,70,True))

    def test_read_only_replay_preserves_decisions_and_accounts_for_costs(self):
        with tempfile.TemporaryDirectory(dir=engine.ROOT) as folder:
            path = Path(folder) / 'capacity.sqlite'
            sim = engine.Simulation(path, create=True)
            marks = {'BTC': 10000, 'ETH': 10000}
            requests = {asset: [2*engine.UNIT, 10000, 9800] for asset in marks}
            for step, prices, intents in [
                (0, marks, requests), (1, marks, {}), (2, {'BTC': 9700, 'ETH': 10000}, {}),
            ]:
                expected = sim.bar(step*engine.STEP, prices, intents)
                original = path.read_bytes()
                result = diagnostic.audit(path)
                self.assertEqual(result['verified_checkpoint'], expected)
                self.assertEqual(path.read_bytes(), original)
            entry, fill, exit_row = result['decisions']
            self.assertEqual(entry['decisions'], [['BTC', 'reserve'], ['ETH', 'portfolio limit']])
            rejected = entry['evaluated_capacity'][1]
            self.assertEqual(rejected['approved_marked_notional_cents'], 0)
            self.assertLess(rejected['including_proposal']['shock_remaining_cents'], 0)
            self.assertEqual(fill['fills'][0]['all_in_friction_vs_mark_cents'], 101)
            self.assertEqual(exit_row['fills'][0]['all_in_friction_vs_mark_cents'], 97)
            self.assertEqual(exit_row['realized_pnl_cents'], -798)
