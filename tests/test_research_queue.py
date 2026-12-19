import json
import sqlite3
import unittest
from unittest.mock import patch

import research_queue as rq


class ResearchQueueTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.q=rq.Queue(self.db)
        self.spec=rq.demo_spec()
        self.ident=self.spec['id']

    def status(self):
        return self.db.execute('SELECT * FROM jobs').fetchone()

    def work(self,phase,spec,forecasts,as_of,limit):
        if phase=='prepare':
            return rq.prepare(spec)
        self.assertEqual(json.loads(self.status()['predictions']),forecasts)
        self.assertTrue(self.db.execute("SELECT 1 FROM journal WHERE status='predicted'").fetchone())
        return rq.score(spec,forecasts,as_of)

    def test_duplicate_id_and_semantically_identical_forecasts(self):
        self.q.add(self.spec)
        for job in [self.spec,dict(self.spec,id='second',hypothesis='Renamed',seconds=40)]:
            with self.assertRaisesRegex(ValueError,'Duplicate'):
                self.q.add(job)

    def test_timestamp_isolation_and_missing_horizon(self):
        self.spec['forecasts'][0]['known']='2026-08-01'
        self.spec['prerequisites']['sha256']=rq.digest(self.spec['forecasts'])
        with self.assertRaisesRegex(ValueError,'reserved'):
            self.q.add(self.spec)
        self.q.add(rq.demo_spec())
        self.assertEqual(self.q.step(self.ident,'2022-12-01',self.work),'predicted')
        self.assertEqual(self.q.step(self.ident,'2022-12-31',self.work),'waiting for mature outcomes')
        self.assertIsNone(self.status()['result'])
        with self.assertRaises(ValueError):
            self.q.step(self.ident,'2026-08-01',self.work)
        with self.assertRaisesRegex(ValueError,'Future'):
            with patch.object(rq,'datetime',wraps=rq.datetime) as clock:
                from datetime import datetime
                clock.now.return_value=datetime(2022,1,1)
                self.q.step(self.ident,'2023-01-01',self.work)

    def test_checkpoint_recovery_across_connections(self):
        fresh=sqlite3.connect(':memory:')
        self.addCleanup(fresh.close)
        self.q.add(self.spec)
        self.db.backup(fresh)
        q=rq.Queue(fresh)
        def interrupt(*_):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            q.step(self.ident,'2023-01-01',interrupt)
        with self.assertRaisesRegex(ValueError,'Previously claimed'):
            q.step(self.ident,'2023-01-01',rq.worker)
        self.assertEqual(q.step(self.ident,'2023-01-01',rq.worker,recover=True),'predicted')
        self.assertEqual(rq.Queue(fresh).step(self.ident,'2023-01-01',rq.worker),'done')
        row=fresh.execute('SELECT * FROM jobs').fetchone()
        self.assertEqual(row['spent'],30)
        self.assertEqual(len(json.loads(row['result'])['outcomes']),24)

    def test_budget_enforced_before_retry(self):
        self.spec['seconds']=2
        self.q.add(self.spec)
        def stop(*_):
            raise KeyboardInterrupt
        for attempt in range(2):
            with self.assertRaises(KeyboardInterrupt):
                self.q.step(self.ident,'2023-01-01',stop,recover=bool(attempt))
        self.assertEqual(self.q.step(self.ident,'2023-01-01',stop,recover=True),'failed')
        self.assertEqual(self.status()['detail'],'Budget exhausted')
        self.assertEqual(self.status()['spent'],2)

    def test_worker_timeout_is_journaled(self):
        self.q.add(self.spec)
        with patch.object(rq.subprocess,'run',side_effect=rq.subprocess.TimeoutExpired('worker',10)):
            self.assertEqual(self.q.step(self.ident,'2023-01-01',rq.worker),'failed')
        self.assertIn('timed out',self.status()['detail'])

    def test_deterministic_scores_and_completed_job_is_not_reexecuted(self):
        self.q.add(self.spec)
        self.q.step(self.ident,'2023-01-01',self.work)
        self.q.step(self.ident,'2023-01-01',self.work)
        result=self.status()['result']
        self.assertEqual(result,rq.encode(rq.score(self.spec,rq.prepare(self.spec),'2023-01-01')))
        self.assertEqual(self.q.step(self.ident,'2023-01-01',lambda *a: self.fail('reran')),'done')
        data=json.loads(result)
        self.assertEqual(set(data['uncertainty']),{'baseline','matched','bills'})
        self.assertIn(data['verdict'],('REJECTED','INCONCLUSIVE'))
        self.assertEqual(len(data['cases']),6)

    def test_spec_mutation_and_unregistered_fields_fail(self):
        with self.assertRaisesRegex(ValueError,'parameter'):
            self.q.add(dict(self.spec,grid=[1,2]))
        self.q.add(self.spec)
        with self.db:
            self.db.execute('UPDATE jobs SET spec=?',(rq.encode(dict(self.spec,seconds=90)),))
        with self.assertRaisesRegex(ValueError,'Frozen specification'):
            self.q.step(self.ident,'2023-01-01',self.work)
