import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from offline_app import DEMO, LIMIT, database_copy, validate_bars, verified_state
from shared_simulation import ROOT, Simulation


class OfflineRecoveryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.source = self.folder/'source.sqlite'
        self.export = self.folder/'export.sqlite'
        self.restored = self.folder/'restored.sqlite'
        self.sim = Simulation(self.source,create=True)

    def advance(self, sim, row):
        return sim.bar(row['timestamp'],row['prices'],row.get('intents'))

    def test_pending_order_export_restores_and_restarts(self):
        pending = self.advance(self.sim,DEMO[0])
        self.assertIn('BTC',pending['pending'])
        exported = database_copy(self.source,self.export)
        filled = self.advance(self.sim,DEMO[1])
        self.assertIn('BTC',filled['positions'])
        final = self.advance(self.sim,DEMO[2])
        self.assertFalse(final['positions'])
        database_copy(self.export,self.restored,exported['sha256'])
        self.assertEqual(verified_state(self.restored),pending)
        self.assertEqual(self.advance(Simulation(self.restored),DEMO[1]),filled)
        self.assertEqual(self.advance(Simulation(self.restored),DEMO[2]),final)
        self.assertEqual(self.advance(Simulation(self.restored),DEMO[2]),final)
        with self.assertRaises(FileExistsError):
            database_copy(self.export,self.restored)

    def test_bad_hash_or_checkpoint_never_publishes_account(self):
        database_copy(self.source,self.export)
        with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'):
            database_copy(self.export,self.restored,'0'*64)
        with closing(sqlite3.connect(self.export)) as db, db:
            db.execute('UPDATE checkpoint SET state=?',(json.dumps({}),))
        with self.assertRaisesRegex(ValueError,'recovered risk state mismatch'):
            database_copy(self.export,self.restored)
        self.assertFalse(self.restored.exists())

    def test_reserved_bar_is_refused_by_import_and_export(self):
        row = dict(DEMO[0],timestamp=LIMIT)
        with self.assertRaisesRegex(ValueError,'reserved period'):
            validate_bars([row])
        self.advance(self.sim,row)
        with self.assertRaisesRegex(ValueError,'reserved timestamp'):
            database_copy(self.source,self.export)
        self.assertFalse(self.export.exists())
