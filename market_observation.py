"""Bounded public spot observation. This module has no trading interfaces."""

import argparse
import json
import math
import sqlite3
import time
import uuid
from collections import deque
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
DIRECTORY = ROOT / 'prospective_research'
DATABASE = DIRECTORY / 'observations.sqlite'
BASE = 'https://data-api.binance.vision'
SYMBOLS = ('BTCUSDT', 'ETHUSDT')
TIME = '/api/v3/time'
KLINES = '/api/v3/klines'
BOOK = '/api/v3/ticker/bookTicker'
MINUTE = 60_000
SETTLE_MS = 1_000
MAX_AGE_MS = 15_000
MAX_SECONDS = 600
DEFAULT_SECONDS = 180
WARMUP_CLOSES = 6
VERSION = 'spot-flow-observe-v1'
APP_ID = 0x53564F42

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions(
  session_id TEXT PRIMARY KEY, activation_ms INTEGER NOT NULL, venue_ms INTEGER,
  first_open_ms INTEGER NOT NULL, requested_seconds INTEGER NOT NULL, source TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS candles(
  session_id TEXT NOT NULL REFERENCES sessions, symbol TEXT NOT NULL,
  open_ms INTEGER NOT NULL, close_ms INTEGER NOT NULL, request_ms INTEGER NOT NULL,
  receipt_ms INTEGER NOT NULL, open REAL NOT NULL, high REAL NOT NULL, low REAL NOT NULL,
  close REAL NOT NULL, base_volume REAL NOT NULL, quote_volume REAL NOT NULL, trades INTEGER NOT NULL,
  taker_base_volume REAL NOT NULL, taker_quote_volume REAL NOT NULL,
  signed_base_volume REAL NOT NULL, imbalance REAL,
  PRIMARY KEY(session_id,symbol,open_ms)
);
CREATE TABLE IF NOT EXISTS quotes(
  session_id TEXT NOT NULL, symbol TEXT NOT NULL, open_ms INTEGER NOT NULL,
  request_ms INTEGER NOT NULL, receipt_ms INTEGER NOT NULL, source_ms INTEGER,
  bid REAL NOT NULL, ask REAL NOT NULL, bid_size REAL NOT NULL, ask_size REAL NOT NULL,
  spread_bps REAL NOT NULL,
  PRIMARY KEY(session_id,symbol,open_ms),
  FOREIGN KEY(session_id,symbol,open_ms) REFERENCES candles
);
CREATE TABLE IF NOT EXISTS features(
  session_id TEXT NOT NULL, symbol TEXT NOT NULL, open_ms INTEGER NOT NULL,
  decision_ms INTEGER NOT NULL, feature_version TEXT NOT NULL, contiguous_closes INTEGER NOT NULL,
  close REAL NOT NULL, base_volume REAL NOT NULL, signed_base_volume REAL NOT NULL, imbalance REAL,
  spread_bps REAL, realized_vol REAL, trend_return REAL, regime TEXT NOT NULL,
  PRIMARY KEY(session_id,symbol,open_ms),
  FOREIGN KEY(session_id,symbol,open_ms) REFERENCES candles
);
CREATE TABLE IF NOT EXISTS opportunities(
  session_id TEXT NOT NULL, symbol TEXT NOT NULL, open_ms INTEGER NOT NULL,
  decision_ms INTEGER NOT NULL, strategy_version TEXT NOT NULL, model_version TEXT,
  status TEXT NOT NULL, reason TEXT NOT NULL, prediction REAL, uncertainty REAL,
  estimated_cost_bps REAL, bid REAL, ask REAL, horizon_open_ms INTEGER NOT NULL,
  PRIMARY KEY(session_id,symbol,open_ms),
  FOREIGN KEY(session_id,symbol,open_ms) REFERENCES features
);
CREATE TABLE IF NOT EXISTS outcomes(
  session_id TEXT NOT NULL, symbol TEXT NOT NULL, open_ms INTEGER NOT NULL,
  target_open_ms INTEGER NOT NULL, outcome_ms INTEGER NOT NULL, status TEXT NOT NULL,
  observed_close_ms INTEGER, observed_receipt_ms INTEGER, close_to_close_return REAL, reason TEXT,
  PRIMARY KEY(session_id,symbol,open_ms),
  FOREIGN KEY(session_id,symbol,open_ms) REFERENCES opportunities
);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions,
  event_ms INTEGER NOT NULL, symbol TEXT, open_ms INTEGER, kind TEXT NOT NULL, detail TEXT NOT NULL
);
"""
TABLES = ('sessions', 'candles', 'quotes', 'features', 'opportunities', 'outcomes', 'events')


def utc_ms():
    return time.time_ns() // 1_000_000


def as_utc(milliseconds):
    if milliseconds is None:
        return None
    return datetime.fromtimestamp(milliseconds / 1000, timezone.utc).isoformat(timespec='milliseconds')


def first_open_ms(activation_ms):
    return (activation_ms // MINUTE + 1) * MINUTE


def candle_bounds(activation_ms, request_ms):
    open_ms = (request_ms - SETTLE_MS) // MINUTE * MINUTE - MINUTE
    close_ms = open_ms + MINUTE - 1
    if open_ms < first_open_ms(activation_ms) or request_ms - close_ms > MAX_AGE_MS:
        return None
    return open_ms, close_ms


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_json(endpoint, params, timeout):
    if endpoint not in (TIME, KLINES, BOOK):
        raise ValueError('Endpoint is outside the public allowlist')
    if endpoint == TIME:
        valid = not params
    elif endpoint == BOOK:
        valid = set(params) == {'symbol'} and params['symbol'] in SYMBOLS
    else:
        valid = (set(params) == {'symbol', 'interval', 'startTime', 'endTime', 'limit'}
                 and params['symbol'] in SYMBOLS and params['interval'] == '1m'
                 and params['limit'] == 1 and type(params['startTime']) is int
                 and params['startTime'] % MINUTE == 0
                 and (params['startTime'], params['endTime']) == candle_bounds(0, utc_ms()))
    if not valid:
        raise ValueError('Invalid public request parameters')
    url = BASE + endpoint + ('?' + urlencode(params) if params else '')
    req = Request(url, headers={'Accept': 'application/json', 'Cache-Control': 'no-cache'})
    with build_opener(ProxyHandler({}), NoRedirect()).open(req, timeout=timeout) as reply:
        if int(reply.headers.get('Age', '0')) > 0:
            raise ValueError('Cached public response reported by HTTP Age')
        if reply.headers.get_content_type() != 'application/json':
            raise ValueError('Expected public JSON response')
        body = reply.read(8193)
    if len(body) > 8192:
        raise ValueError('Public response exceeds size limit')
    return json.loads(body)


def decimal_value(value, field, *, positive=False):
    if type(value) is not str or not value or len(value) > 40:
        raise ValueError(f'Invalid {field}')
    parts = value.split('.')
    if len(parts) > 2 or any(not p.isascii() or not p.isdecimal() for p in parts):
        raise ValueError(f'Invalid {field}')
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f'Invalid {field}') from exc
    if positive and number <= 0:
        raise ValueError(f'Invalid {field}')
    return number


def parse_candle(payload, open_ms, received_ms):
    if payload == []:
        return None
    if type(payload) is not list or len(payload) != 1:
        raise ValueError('Expected one scoped candle')
    row = payload[0]
    if type(row) is not list or len(row) != 12:
        raise ValueError('Invalid candle shape')
    start, price_open, high, low, close, base, end, quote, trades, taker_base, taker_quote, _ = row
    if (type(start) is not int or type(end) is not int or start != open_ms
            or start % MINUTE or end != start + MINUTE - 1 or not end < received_ms):
        raise ValueError('Wrong or incomplete candle timestamps')
    po, hi, lo, pc = [decimal_value(v, 'OHLC price', positive=True) for v in (price_open, high, low, close)]
    bv, qv, tb, tq = [decimal_value(v, 'volume') for v in (base, quote, taker_base, taker_quote)]
    if not lo <= min(po, pc) <= max(po, pc) <= hi or not (tb <= bv and tq <= qv):
        raise ValueError('Inconsistent candle price or volume')
    if (type(trades) is not int or not 0 <= trades < 2**63
            or (trades == 0) != (bv == qv == 0) or (bv == 0) != (qv == 0)):
        raise ValueError('Inconsistent candle trade count')
    signed = tb * 2 - bv
    return dict(open_ms=start, close_ms=end, open=float(po), high=float(hi), low=float(lo),
                close=float(pc), base_volume=float(bv), quote_volume=float(qv), trades=trades,
                taker_base_volume=float(tb), taker_quote_volume=float(tq),
                signed_base_volume=float(signed), imbalance=float(signed / bv) if bv else None)


def parse_quote(payload, symbol):
    if type(payload) is not dict or payload.get('symbol') != symbol or symbol not in SYMBOLS:
        raise ValueError('Unexpected quote symbol')
    fields = ('bidPrice', 'askPrice', 'bidQty', 'askQty')
    bid, ask, bid_size, ask_size = [decimal_value(payload.get(k), k, positive=True) for k in fields]
    if ask < bid:
        raise ValueError('Crossed best bid and ask')
    spread = (ask - bid) * 20_000 / (ask + bid)
    return dict(source_ms=None, bid=float(bid), ask=float(ask), bid_size=float(bid_size),
                ask_size=float(ask_size), spread_bps=float(spread))


def checked_path(path):
    path = Path(path).absolute()
    if path.resolve() != path or not path.is_relative_to(DIRECTORY):
        raise ValueError('Prospective database must be inside the dedicated project directory')
    return path


def connect_write(path=DATABASE):
    path = checked_path(path)
    DIRECTORY.mkdir(exist_ok=True)
    db = sqlite3.connect(path.as_uri() + '?mode=rwc', uri=True)
    try:
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        app_id = db.execute('PRAGMA application_id').fetchone()[0]
        if app_id == 0 and not db.execute('SELECT 1 FROM sqlite_master LIMIT 1').fetchone():
            for statement in SCHEMA.split(';'):
                if statement.strip():
                    db.execute(statement)
            for table in TABLES:
                for verb in ('UPDATE', 'DELETE'):
                    db.execute(f'CREATE TRIGGER protect_{table}_{verb} BEFORE {verb} ON {table} '
                               "BEGIN SELECT RAISE(ABORT, 'Prospective records are append-only'); END")
            db.execute(f'PRAGMA application_id={APP_ID}')
        elif app_id != APP_ID:
            raise ValueError('Unrecognized prospective database')
        db.commit()
    except BaseException:
        db.close()
        raise
    return db


def insert(db, table, **record):
    fields = ','.join(record)
    placeholders = ','.join('?' for _ in record)
    db.execute(f'INSERT INTO {table}({fields}) VALUES({placeholders})', tuple(record.values()))


def event(db, session_id, event_ms, kind, detail, *, symbol=None, open_ms=None):
    insert(db, 'events', session_id=session_id, event_ms=event_ms, symbol=symbol,
           open_ms=open_ms, kind=kind, detail=detail)


def finish_outcome(db, session_id, symbol, target_open, receipt, candle):
    row = db.execute(
        'SELECT o.open_ms,f.close,o.decision_ms FROM opportunities AS o '
        'JOIN features AS f USING(session_id,symbol,open_ms) '
        'WHERE o.session_id=? AND o.symbol=? AND o.horizon_open_ms=?',
        (session_id, symbol, target_open),
    ).fetchone()
    if row is None:
        return
    open_ms, price, decision_ms = row
    observed = candle is not None and candle['close_ms'] > decision_ms
    insert(db, 'outcomes', session_id=session_id, symbol=symbol, open_ms=open_ms,
           target_open_ms=target_open, outcome_ms=receipt, status='observed' if observed else 'unavailable',
           observed_close_ms=candle['close_ms'] if observed else None,
           observed_receipt_ms=receipt if observed else None,
           close_to_close_return=candle['close'] / price - 1 if observed else None,
           reason=None if observed else 'Exact forward close unavailable after decision')


def record(db, session_id, symbol, candle, requested, received, quote, quote_requested,
           quote_received, decision, history):
    open_ms = candle['open_ms']
    key = dict(session_id=session_id, symbol=symbol, open_ms=open_ms)
    finish_outcome(db, session_id, symbol, open_ms, received, candle)
    insert(db, 'candles', session_id=session_id, symbol=symbol, request_ms=requested,
           receipt_ms=received, **candle)
    if quote is not None:
        insert(db, 'quotes', **key, request_ms=quote_requested, receipt_ms=quote_received, **quote)
    if history and history[-1][0] != open_ms - MINUTE:
        history.clear()
    history.append((open_ms, candle['close']))
    vol = trend = None
    regime = 'warmup'
    if len(history) == WARMUP_CLOSES:
        prices = [price for _, price in history]
        returns = [math.log(after / before) for before, after in zip(prices, prices[1:])]
        vol = math.sqrt(sum(r * r for r in returns))
        trend = prices[-1] / prices[0] - 1
        regime = 'up' if trend > 0 else 'down' if trend < 0 else 'flat'
    insert(db, 'features', **key, decision_ms=decision, feature_version=VERSION,
           contiguous_closes=len(history), close=candle['close'], base_volume=candle['base_volume'],
           signed_base_volume=candle['signed_base_volume'], imbalance=candle['imbalance'],
           spread_bps=quote['spread_bps'] if quote else None, realized_vol=vol,
           trend_return=trend, regime=regime)
    has_imbalance = candle['imbalance'] is not None
    insert(db, 'opportunities', **key, decision_ms=decision, strategy_version=VERSION, model_version=None,
           status='research_lead' if has_imbalance else 'abstained',
           reason=('Observed flow only; no validated prediction or execution-cost model' if has_imbalance
                   else 'No traded volume for signed imbalance'),
           prediction=None, uncertainty=None, estimated_cost_bps=None, bid=quote['bid'] if quote else None,
           ask=quote['ask'] if quote else None, horizon_open_ms=open_ms + MINUTE)


def timeout_left(deadline, monotonic):
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise TimeoutError('Session time budget expired')
    return min(remaining, 2.0)


def collect(db, session_id, symbol, open_ms, activation, deadline, fetch, clock, monotonic, history):
    requested = clock()
    if candle_bounds(activation, requested) != (open_ms, open_ms + MINUTE - 1):
        with db:
            event(db, session_id, requested, 'gap', 'Current candle request window expired',
                  symbol=symbol, open_ms=open_ms)
            finish_outcome(db, session_id, symbol, open_ms, requested, None)
        return
    try:
        payload = fetch(KLINES, dict(symbol=symbol, interval='1m', startTime=open_ms,
                                    endTime=open_ms + MINUTE - 1, limit=1), timeout_left(deadline, monotonic))
        received = clock()
        if monotonic() > deadline:
            raise TimeoutError('Candle receipt exceeded the session time budget')
        if received < requested or received - (open_ms + MINUTE - 1) > MAX_AGE_MS:
            raise ValueError('Stale candle receipt or local clock moved backwards')
        candle = parse_candle(payload, open_ms, received)
        if candle is None:
            raise ValueError('Scoped completed candle missing')
    except (OSError, ValueError) as exc:
        with db:
            received = clock()
            kind = 'stale' if 'stale' in str(exc).lower() else 'gap'
            event(db, session_id, received, kind, str(exc), symbol=symbol, open_ms=open_ms)
            finish_outcome(db, session_id, symbol, open_ms, received, None)
        if isinstance(exc, HTTPError) and exc.code in (418, 429, 451, 403):
            raise
        return
    quote = None
    quote_requested = clock()
    quote_received = None
    stop_error = None
    try:
        if quote_requested < received or quote_requested - candle['close_ms'] > MAX_AGE_MS:
            raise ValueError('Quote request window expired')
        payload = fetch(BOOK, dict(symbol=symbol), timeout_left(deadline, monotonic))
        quote_received = clock()
        if monotonic() > deadline:
            raise TimeoutError('Quote receipt exceeded the session time budget')
        if (not quote_requested <= quote_received or quote_received - quote_requested > 2_000
                or quote_received - candle['close_ms'] > MAX_AGE_MS):
            raise ValueError('Stale quote receipt or local clock moved backwards')
        quote = parse_quote(payload, symbol)
    except (OSError, ValueError) as exc:
        with db:
            event(db, session_id, clock(), 'quote_unavailable', str(exc), symbol=symbol, open_ms=open_ms)
        if isinstance(exc, HTTPError) and exc.code in (418, 429, 451, 403):
            stop_error = exc
    with db:
        record(db, session_id, symbol, candle, requested, received, quote, quote_requested, quote_received,
               max(clock(), received, quote_received or received), history)
    if stop_error:
        raise stop_error


def observe(seconds=DEFAULT_SECONDS, *, path=DATABASE, fetch=fetch_json, clock=utc_ms,
            monotonic=time.monotonic, sleep=time.sleep):
    if type(seconds) is not int or not 1 <= seconds <= MAX_SECONDS:
        raise ValueError(f'Observation duration must be 1–{MAX_SECONDS} seconds')
    start = monotonic()
    deadline = start + seconds
    activated = clock()
    session = uuid.uuid4().hex
    venue_ms = None
    startup_error = None
    try:
        payload = fetch(TIME, {}, timeout_left(deadline, monotonic))
        clock_sample = clock()
        if (type(payload) is not dict or type(payload.get('serverTime')) is not int
                or not activated <= clock_sample or abs(payload['serverTime'] - clock_sample) > 2_000):
            raise ValueError('Venue and local clocks could not be reconciled within 2 seconds')
        venue_ms = payload['serverTime']
    except (OSError, ValueError) as exc:
        startup_error = str(exc)
    local_ready = clock()
    # The venue sampled time after the local request began. Its sample plus the
    # entire elapsed interval bounds venue time at activation from above.
    venue_upper = venue_ms + max(0, local_ready - activated) + 1 if venue_ms is not None else activated
    activation = max(local_ready, venue_upper, activated)
    first = first_open_ms(activation)
    next_open = first
    history = {symbol: deque(maxlen=WARMUP_CLOSES) for symbol in SYMBOLS}
    completed = 'duration_elapsed'
    with closing(connect_write(path)) as db:
        with db:
            insert(db, 'sessions', session_id=session, activation_ms=activation, venue_ms=venue_ms,
                   first_open_ms=first, requested_seconds=seconds, source=BASE)
        try:
            if startup_error is not None:
                completed = 'source_unavailable'
                with db:
                    event(db, session, clock(), 'source_unavailable', startup_error)
            else:
                while monotonic() < deadline:
                    now = clock()
                    if abs((now - activated) - (monotonic() - start) * 1000) > 2_000:
                        completed = 'clock_error'
                        with db:
                            event(db, session, now, 'clock_error', 'Wall clock diverged from monotonic elapsed time')
                        break
                    ready = next_open + MINUTE + SETTLE_MS
                    if now < ready:
                        wait = min((ready - now) / 1000, deadline - monotonic(), 1.0)
                        if wait <= 0:
                            break
                        sleep(wait)
                        continue
                    for symbol in SYMBOLS:
                        if monotonic() >= deadline:
                            break
                        collect(db, session, symbol, next_open, activation, deadline,
                                fetch, clock, monotonic, history[symbol])
                    next_open += MINUTE
        except KeyboardInterrupt:
            completed = 'operator_stopped'
        except (HTTPError, URLError) as exc:
            completed = 'source_unavailable'
            with db:
                event(db, session, clock(), 'source_unavailable', str(exc))
        finally:
            with db:
                event(db, session, clock(), 'session_end', completed)
        return session_summary(db, session)


def session_summary(db, session):
    row = db.execute('SELECT * FROM sessions WHERE session_id=?', (session,)).fetchone()
    end = db.execute("SELECT event_ms,detail FROM events WHERE session_id=? AND kind='session_end'",
                     (session,)).fetchone()
    return dict(session_id=row[0], activation_ms=row[1], activation_utc=as_utc(row[1]),
                source_clock_sample_ms=row[2], first_open_ms=row[3], first_open_utc=as_utc(row[3]),
                session_state='ended' if end else 'no_end_recorded',
                end_utc=as_utc(end[0]) if end else None, end_reason=end[1] if end else None,
                requested_seconds=row[4], source=row[5],
                counts={table: db.execute(f'SELECT COUNT(*) FROM {table} WHERE session_id=?',
                                          (session,)).fetchone()[0] for table in TABLES[1:]},
                event_counts=dict(db.execute('SELECT kind,COUNT(*) FROM events WHERE session_id=? GROUP BY kind',
                                              (session,))),
                events=[dict(event_ms=t, symbol=symbol, open_ms=open_ms, kind=kind, detail=detail)
                        for t,symbol,open_ms,kind,detail in db.execute(
                            'SELECT event_ms,symbol,open_ms,kind,detail FROM events WHERE session_id=? ORDER BY id',
                            (session,))],
                latest=[dict(symbol=symbol, open_ms=t, source_close_ms=source_close, source_close_utc=as_utc(source_close),
                             receipt_ms=receipt, receipt_utc=as_utc(receipt), close=price, base_volume=volume,
                             imbalance=imbalance, spread_bps=spread, bid=bid, ask=ask, quote_source_ms=quote_source,
                             quote_receipt_ms=quote_receipt, quote_receipt_utc=as_utc(quote_receipt),
                             realized_vol=vol, trend_return=trend, regime=regime)
                        for (symbol,t,source_close,receipt,price,volume,imbalance,spread,bid,ask,
                             quote_source,quote_receipt,vol,trend,regime) in db.execute(
                            'SELECT f.symbol,f.open_ms,c.close_ms,c.receipt_ms,f.close,f.base_volume,'
                            'f.imbalance,f.spread_bps,q.bid,q.ask,q.source_ms,q.receipt_ms,'
                            'f.realized_vol,f.trend_return,f.regime FROM features f '
                            'JOIN candles c USING(session_id,symbol,open_ms) '
                            'LEFT JOIN quotes q USING(session_id,symbol,open_ms) '
                            'WHERE f.session_id=? AND f.open_ms=('
                            'SELECT MAX(open_ms) FROM features WHERE session_id=f.session_id AND symbol=f.symbol)'
                            'ORDER BY f.symbol', (session,))])


def status(path=DATABASE):
    path = checked_path(path)
    saved = dict(database=str(path), view='saved_local_observation', connectivity_checked=False)
    if not path.is_file():
        return dict(**saved, sessions=0, latest_session=None)
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db, db:
        if db.execute('PRAGMA application_id').fetchone()[0] != APP_ID:
            raise ValueError('Unrecognized prospective database')
        db.execute('BEGIN')
        latest = db.execute('SELECT session_id FROM sessions ORDER BY rowid DESC LIMIT 1').fetchone()
        return dict(**saved, sessions=db.execute('SELECT COUNT(*) FROM sessions').fetchone()[0],
                    latest_session=session_summary(db, latest[0]) if latest else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('status', help='Read local prospective observation status')
    run = commands.add_parser('observe', help='Run one foreground observation session')
    run.add_argument('--seconds', type=int, default=DEFAULT_SECONDS, choices=range(1, MAX_SECONDS + 1),
                     metavar='1–600')
    args = parser.parse_args()
    try:
        result = status() if args.command == 'status' else observe(args.seconds)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f'Observation error: {exc}\n')
    print(json.dumps(result, indent=2, allow_nan=False))
    if args.command == 'observe' and any(
        result['event_counts'].get(k) for k in ('source_unavailable', 'clock_error')
    ):
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

