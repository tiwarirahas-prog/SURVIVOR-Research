import unittest
import discovery_crypto as d
import research_queue as rq

class DiscoveryTests(unittest.TestCase):
    def test_funding_and_flow_admission(self):
        plans=d.prepare('A')
        opens=[t for leg in plans['primary']['signal'] for t,v in leg.items() if v]
        self.assertEqual(len(opens),17)
        with self.assertRaisesRegex(ValueError,'6 unique dates'):
            d.prepare('B')

    def test_outcomes_cannot_score_at_or_after_boundary_or_before_maturity(self):
        for end in ('2025-12-31','2026-08-01'):
            with self.assertRaisesRegex(ValueError,'Unelapsed or reserved'):
                d.score('A',None,end)

    def test_duplicate_signature_ignores_text_and_budget(self):
        s={'kind':'crypto_a','years':[2022,2025]}
        self.assertEqual(rq.fingerprint(s,[]),rq.fingerprint(dict(s,id='renamed',seconds=4),[]))

    def test_reject_modified_prediction_checkpoint_before_scoring(self):
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(':memory:')) as db:
            q=rq.Queue(db)
            spec=rq.demo_spec()
            q.add(spec)
            self.assertEqual(q.step(spec['id'],'2023-01-01',rq.worker),'predicted')
            with db:
                db.execute("UPDATE jobs SET predictions='[]'")
            with self.assertRaisesRegex(ValueError,'Prediction checkpoint hash mismatch'):
                q.step(spec['id'],'2023-01-01',lambda *_: self.fail('Scoring attempted'))
