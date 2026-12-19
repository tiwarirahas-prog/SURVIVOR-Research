"""Deterministic observation checks, without external network access."""
import unittest
from unittest.mock import patch

import market_observation as obs


def candle(open_ms):
    return [[open_ms, '100', '105', '99', '103', '20',
             open_ms+59999, '2040', 30, '12', '1220', '0']]


class ObservationTests(unittest.TestCase):
    def test_activation_and_only_latest_closed_post_activation_minute(self):
        activation=1700000000123
        first=obs.first_open_ms(activation)
        self.assertGreater(first,activation)
        self.assertEqual(first % 60000,0)
        self.assertIsNone(obs.candle_bounds(activation,first+60000))
        bounds=obs.candle_bounds(activation,first+61000)
        self.assertEqual(bounds,(first,first+59999))
        later=obs.candle_bounds(activation,first+181000)
        self.assertEqual(later,(first+120000,first+179999))
        aligned=1700000040000
        self.assertEqual(obs.first_open_ms(aligned),aligned+60000)

    def test_valid_completed_candle_and_integrity_failures(self):
        opening=1700000040000
        result=obs.parse_candle(candle(opening),opening,opening+61000)
        self.assertEqual(result['open_ms'],opening)
        self.assertEqual(result['close_ms'],opening+59999)
        self.assertIsNone(obs.parse_candle([],opening,opening+61000))
        for index,value in [(0,opening-60000),(2,'90'),(3,'104'),
                            (4,'NaN'),(5,'-1'),(6,opening+60000),
                            (8,-1),(9,'21')]:
            rows=candle(opening)
            rows[0][index]=value
            with self.subTest(index=index), self.assertRaises(ValueError):
                obs.parse_candle(rows,opening,opening+61000)
        with self.assertRaises(ValueError):
            obs.parse_candle(candle(opening)*2,opening,opening+61000)
        with self.assertRaises(ValueError):
            obs.parse_candle(candle(opening),opening,opening+59000)

    def test_quote_does_not_invent_exchange_timestamp(self):
        quote=dict(symbol='BTCUSDT',bidPrice='100',bidQty='2',
                   askPrice='101',askQty='3')
        result=obs.parse_quote(quote,'BTCUSDT')
        self.assertIsNone(result['source_ms'])
        self.assertGreater(result['spread_bps'],0)
        for changes in (dict(symbol='ETHUSDT'),dict(bidPrice='102'),
                        dict(askPrice='NaN'),dict(bidQty='-1')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                obs.parse_quote(dict(quote,**changes),'BTCUSDT')

    def test_synthetic_foreground_session_and_restart(self):
        import sqlite3
        import tempfile
        from pathlib import Path
        from contextlib import closing

        class Time:
            start = 1700000040000
            elapsed = 0.0
            def clock(self):
                return self.start + round(self.elapsed*1000)
            def monotonic(self):
                return self.elapsed
            def sleep(self, value):
                self.elapsed += value

        t=Time()
        calls=[]
        def fetch(endpoint, params, timeout):
            calls.append((endpoint, dict(params), t.clock()))
            if endpoint==obs.TIME:
                return {'serverTime':t.clock()}
            if endpoint==obs.KLINES:
                return candle(params['startTime'])
            return dict(symbol=params['symbol'], bidPrice='100', bidQty='2',
                        askPrice='101', askQty='3')

        with tempfile.TemporaryDirectory(dir=obs.ROOT) as folder:
            root=Path(folder)
            dbpath=root/'test.sqlite'
            with patch.object(obs,'DIRECTORY',root):
                first=obs.observe(185,path=dbpath,fetch=fetch,clock=t.clock,
                                  monotonic=t.monotonic,sleep=t.sleep)
                self.assertEqual(first['counts']['candles'],4)
                self.assertEqual(first['counts']['quotes'],4)
                self.assertEqual(first['counts']['features'],4)
                self.assertEqual(first['counts']['opportunities'],4)
                self.assertEqual(first['counts']['outcomes'],2)
                self.assertEqual(obs.status(dbpath)['latest_session'],first)
                with closing(sqlite3.connect(dbpath)) as db:
                    self.assertEqual(db.execute('SELECT count(*) FROM quotes WHERE source_ms IS NOT NULL').fetchone()[0],0)
                    self.assertEqual(db.execute('SELECT count(*) FROM opportunities WHERE prediction IS NOT NULL').fetchone()[0],0)
                    self.assertEqual(db.execute("SELECT count(*) FROM outcomes WHERE status='observed'").fetchone()[0],2)
                    tables={row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                    self.assertFalse({'orders','fills','positions'} & tables)
                    with self.assertRaises(sqlite3.IntegrityError):
                        db.execute('DELETE FROM sessions')
                requests=[(params,at) for endpoint,params,at in calls if endpoint==obs.KLINES]
                self.assertEqual(len(requests),4)
                self.assertTrue(all(params['startTime']>=first['first_open_ms'] for params,at in requests))
                self.assertTrue(all(params['endTime']<at for params,at in requests))
                t.elapsed+=20
                second=obs.observe(1,path=dbpath,fetch=fetch,clock=t.clock,
                                   monotonic=t.monotonic,sleep=t.sleep)
                state=obs.status(dbpath)
                self.assertEqual(state['sessions'],2)
                self.assertEqual(state['latest_session']['session_id'],second['session_id'])
                self.assertGreater(second['activation_ms'],first['activation_ms'])

    def test_missing_or_stale_candle_rejected(self):
        from collections import deque
        from contextlib import closing
        import tempfile
        from pathlib import Path

        activation=1700000040000
        opening=obs.first_open_ms(activation)
        request=opening+61000
        with tempfile.TemporaryDirectory(dir=obs.ROOT) as folder:
            root=Path(folder)
            with patch.object(obs,'DIRECTORY',root):
                with closing(obs.connect_write(root/'test.sqlite')) as db:
                    with db:
                        obs.insert(db,'sessions',session_id='test',activation_ms=activation,
                                   venue_ms=activation,first_open_ms=opening,
                                   requested_seconds=180,source=obs.BASE)
                    called=[]
                    def stale_fetch(endpoint,params,timeout):
                        called.append(endpoint)
                        return candle(opening)
                    clock_values=iter((request,request+16000,request+16000))
                    obs.collect(db,'test','BTCUSDT',opening,activation,100,
                                stale_fetch,lambda: next(clock_values),lambda:0,deque(maxlen=6))
                    self.assertEqual(called,[obs.KLINES])
                    self.assertEqual(db.execute('SELECT count(*) FROM candles').fetchone()[0],0)
                    self.assertEqual(db.execute("SELECT count(*) FROM events WHERE kind='stale'").fetchone()[0],1)

    def test_missing_forward_candle_records_unavailable_outcome(self):
        from collections import deque
        from contextlib import closing
        import tempfile
        from pathlib import Path

        activation=1700000040000
        opening=obs.first_open_ms(activation)
        first_received=opening+61000
        with tempfile.TemporaryDirectory(dir=obs.ROOT) as folder:
            root=Path(folder)
            with patch.object(obs,'DIRECTORY',root):
                with closing(obs.connect_write(root/'test.sqlite')) as db:
                    with db:
                        obs.insert(db,'sessions',session_id='test',activation_ms=activation,
                                   venue_ms=activation,first_open_ms=opening,
                                   requested_seconds=180,source=obs.BASE)
                        parsed=obs.parse_candle(candle(opening),opening,first_received)
                        obs.record(db,'test','BTCUSDT',parsed,first_received,first_received,
                                   None,first_received,None,first_received,deque(maxlen=6))
                    later=opening+121000
                    def no_bar(endpoint,params,timeout):
                        return []
                    obs.collect(db,'test','BTCUSDT',opening+60000,activation,100,
                                no_bar,lambda:later,lambda:0,deque(maxlen=6))
                    row=db.execute('SELECT status,close_to_close_return FROM outcomes').fetchone()
                    self.assertEqual(row,('unavailable',None))
                    self.assertEqual(db.execute('SELECT count(*) FROM candles').fetchone()[0],1)

    def test_endpoint_allowlist_rejects_history_before_request(self):
        with patch('market_observation.build_opener') as opener:
            for endpoint,params in [
                ('https://bad.example',{}),
                (obs.KLINES,{'symbol':'BTCUSDT','interval':'1m','startTime':1,
                             'endTime':2,'limit':100}),
                (obs.BOOK,{'symbol':'INVALID'})]:
                with self.assertRaises(ValueError):
                    obs.fetch_json(endpoint,params,1)
            opener.assert_not_called()

    def test_late_reply_cannot_commit_candle(self):
        from collections import deque
        from contextlib import closing
        import tempfile
        from pathlib import Path

        activation=1700000040000
        opening=obs.first_open_ms(activation)
        now=opening+61000
        elapsed=[0]
        def delayed_fetch(endpoint,params,timeout):
            elapsed[0]=3
            return candle(opening)
        with tempfile.TemporaryDirectory(dir=obs.ROOT) as folder:
            root=Path(folder)
            with patch.object(obs,'DIRECTORY',root):
                with closing(obs.connect_write(root/'test.sqlite')) as db:
                    with db:
                        obs.insert(db,'sessions',session_id='test',activation_ms=activation,
                                   venue_ms=activation,first_open_ms=opening,
                                   requested_seconds=180,source=obs.BASE)
                    obs.collect(db,'test','BTCUSDT',opening,activation,2,delayed_fetch,
                                lambda:now,lambda:elapsed[0],deque(maxlen=6))
                    self.assertEqual(db.execute('SELECT count(*) FROM candles').fetchone()[0],0)
                    self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone()[0],1)

    def test_status_explicitly_reports_no_live_connectivity_check(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory(dir=obs.ROOT) as folder:
            root=Path(folder)
            with patch.object(obs,'DIRECTORY',root):
                result=obs.status(root/'absent.sqlite')
                self.assertEqual(result['view'],'saved_local_observation')
                self.assertFalse(result['connectivity_checked'])
                self.assertEqual(result['sessions'],0)


    def test_cancellation_closes_session_and_preserves_committed_observation(self):
        import tempfile
        from pathlib import Path

        initial = 1700000040123
        elapsed = [0.0]

        def clock():
            return initial + round(elapsed[0] * 1000)

        def wait(seconds):
            elapsed[0] += seconds
            if elapsed[0] >= 123:
                raise KeyboardInterrupt

        def fetch(endpoint, params, timeout):
            if endpoint == obs.TIME:
                return {'serverTime': clock()}
            if endpoint == obs.KLINES:
                return candle(params['startTime'])
            return dict(symbol=params['symbol'], bidPrice='100', bidQty='2',
                        askPrice='101', askQty='3')

        with tempfile.TemporaryDirectory(dir=obs.ROOT) as directory:
            folder = Path(directory)
            with patch.object(obs, 'DIRECTORY', folder):
                database = folder/'test.sqlite'
                summary = obs.observe(180, path=database, fetch=fetch, clock=clock,
                                      monotonic=lambda: elapsed[0], sleep=wait)
                self.assertEqual(summary['end_reason'], 'operator_stopped')
                self.assertEqual(summary['counts']['candles'], 2)
                self.assertEqual(obs.status(database)['latest_session'], summary)

    def test_well_formed_historical_transport_request_never_reaches_network(self):
        opening = 1700000040000
        params = dict(symbol='BTCUSDT', interval='1m',
                      startTime=opening, endTime=opening+59999, limit=1)
        with patch.object(obs, 'utc_ms', return_value=opening+121000):
            with patch.object(obs, 'build_opener') as opener:
                with self.assertRaises(ValueError):
                    obs.fetch_json(obs.KLINES, params, 1)
                opener.assert_not_called()
