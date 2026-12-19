"""Read-only learning dataset audit and bounded forward collection."""
import argparse
import json
import math
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone

import market_observation as obs

MINUTE = obs.MINUTE
HORIZONS = (1, 5, 30)
DELAY = MINUTE


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat() if ms is not None else None


def read_observations(db):
    if (db.execute('PRAGMA application_id').fetchone()[0] != obs.APP_ID
            or db.execute('PRAGMA quick_check').fetchone()[0] != 'ok'
            or db.execute('PRAGMA foreign_key_check').fetchone() is not None):
        raise ValueError('Unrecognized or inconsistent prospective database')
    query = """
        SELECT c.*,s.activation_ms,s.source,f.decision_ms,
               q.bid,q.ask,q.source_ms,q.request_ms AS quote_request_ms,q.receipt_ms AS quote_ms
          FROM candles c JOIN sessions s USING(session_id)
          JOIN features f USING(session_id,symbol,open_ms)
          LEFT JOIN quotes q USING(session_id,symbol,open_ms)
         ORDER BY c.symbol,c.open_ms,f.decision_ms,c.session_id
    """
    records = defaultdict(list)
    for raw in db.execute(query):
        row = dict(raw)
        if (row['source'] != obs.BASE or row['symbol'] not in obs.SYMBOLS
                or row['open_ms'] % MINUTE or row['open_ms'] <= row['activation_ms']
                or row['close_ms'] != row['open_ms'] + MINUTE - 1
                or not row['close_ms'] < row['request_ms'] <= row['receipt_ms'] <= row['decision_ms']
                or row['receipt_ms'] - row['close_ms'] > obs.MAX_AGE_MS):
            raise ValueError('Prospective candle provenance failed')
        if row['quote_ms'] is not None and (
                row['source_ms'] is not None or not row['receipt_ms'] <= row['quote_request_ms'] <= row['quote_ms'] <= row['decision_ms']
                or row['quote_ms'] - row['close_ms'] > obs.MAX_AGE_MS
                or not 0 < row['bid'] <= row['ask']):
            raise ValueError('Quote provenance failed')
        records[row['symbol'], row['open_ms']].append(row)
    if sum(map(len, records.values())) != db.execute('SELECT count(*) FROM candles').fetchone()[0]:
        raise ValueError('Candle feature relationship failed')
    return records


def audit_original_labels(db):
    query = """
        SELECT o.status,o.outcome_ms,o.observed_receipt_ms,o.observed_close_ms,o.close_to_close_return,
               p.decision_ms,p.horizon_open_ms,o.target_open_ms,
               t.close_ms AS target_close,t.receipt_ms AS target_receipt,t.close AS target_price,
               c.close AS source_price
        FROM outcomes o JOIN opportunities p USING(session_id,symbol,open_ms)
        JOIN candles c USING(session_id,symbol,open_ms)
        LEFT JOIN candles t ON t.session_id=o.session_id AND t.symbol=o.symbol AND t.open_ms=o.target_open_ms
    """
    counts = Counter()
    for r in db.execute(query):
        if r['outcome_ms'] <= r['decision_ms'] or r['horizon_open_ms'] != r['target_open_ms']:
            raise ValueError('Original outcome timing failed')
        if r['status'] == 'observed':
            if (r['target_close'] is None or r['observed_close_ms'] != r['target_close']
                    or r['observed_receipt_ms'] != r['target_receipt']
                    or not r['decision_ms'] < r['target_close'] < r['target_receipt'] <= r['outcome_ms']
                    or not math.isclose(r['close_to_close_return'], r['target_price']/r['source_price']-1,
                                        abs_tol=1e-12)):
                raise ValueError('Original observed outcome does not reconcile')
        elif r['status'] != 'unavailable' or any(r[k] is not None for k in (
                'observed_receipt_ms','observed_close_ms','close_to_close_return')):
            raise ValueError('Original unavailable outcome has unexpected values')
        counts[r['status']] += 1
    counts['unresolved'] = db.execute('SELECT count(*) FROM opportunities').fetchone()[0] - counts.total()
    return dict(counts)


def canonicalize(groups):
    rows, duplicates, conflicts = {}, 0, 0
    market_fields = ('open','high','low','close','base_volume','quote_volume',
                     'taker_base_volume','taker_quote_volume','trades')
    for key, group in groups.items():
        duplicates += len(group)-1
        if len({tuple(row[f] for f in market_fields) for row in group}) > 1:
            conflicts += 1
        else:
            rows[key] = group[0]
    return rows, duplicates, conflicts


def labels(rows):
    last_open = {}
    for (symbol, opening), row in rows.items():
        key = symbol, row['session_id']
        last_open[key] = max(last_open.get(key, opening), opening)
    for (symbol, opening), source in rows.items():
        eligible = source['decision_ms'] + DELAY
        entry_open = (eligible // MINUTE) * MINUTE
        for horizon in HORIZONS:
            exit_open = entry_open + horizon * MINUTE
            base = dict(symbol=symbol, session_id=source['session_id'], signal_open_ms=opening, decision_ms=source['decision_ms'],
                        entry_open_ms=entry_open, exit_open_ms=exit_open, horizon_minutes=horizon)
            if exit_open > last_open[symbol, source['session_id']]:
                yield {**base,'status':'beyond_session_coverage'}
                continue
            segment = [rows.get((symbol,t)) for t in range(opening,exit_open+1,MINUTE)]
            if any(row is None or row['session_id'] != source['session_id'] for row in segment):
                yield {**base,'status':'missing_candle'}
                continue
            entry, exit = rows[symbol, entry_open], rows[symbol, exit_open]
            if entry['quote_ms'] is None or exit['quote_ms'] is None:
                yield {**base,'status':'missing_quote'}
                continue
            if entry['quote_ms'] < eligible or exit['quote_ms'] <= entry['quote_ms']:
                yield {**base,'status':'invalid_quote_timing'}
                continue
            yield {**base,'status':'quote_proxy','entry_receipt_ms':entry['quote_ms'],
                   'exit_receipt_ms':exit['quote_ms'],'entry_ask':entry['ask'],'exit_bid':exit['bid'],
                   'spread_inclusive_proxy_return':exit['bid']/entry['ask']-1}


def nonoverlap(records):
    keep, previous_end = [], -1
    for row in sorted(records,key=lambda r:(r['exit_receipt_ms'],r['decision_ms'],r['symbol'])):
        if row['decision_ms'] >= previous_end:
            keep.append(row)
            previous_end = row['exit_receipt_ms']
    return keep


def quality(derived):
    result = {}
    for minutes in HORIZONS:
        window = [r for r in derived if r['horizon_minutes']==minutes]
        counts = Counter(r['status'] for r in window)
        eligible = [r for r in window if r['status']=='quote_proxy']
        disjoint = nonoverlap(eligible)
        dates = sorted({utc(row['decision_ms'])[:10] for row in disjoint})
        mature = len(window)-counts['beyond_session_coverage']
        coverage = len(eligible)/mature if mature else 0
        middle = dates[len(dates)//2] if dates else ''
        later = sum(utc(r['decision_ms'])[:10] >= middle for r in disjoint)
        earlier = len(disjoint)-later
        blockers = [reason for passed,reason in (
            (len(disjoint)>=100,'fewer than 100 non-overlapping elapsed-time episodes'),
            (len(dates)>=30,'fewer than 30 represented UTC dates'),
            (min(later,earlier)>=30,'fewer than 30 episodes in either chronological block'),
            (coverage>=.75,'less than 75% usable matured labels')) if not passed]
        result[str(minutes)] = dict(labels=dict(counts), maturity_coverage=coverage,
            overlapping_proxy_labels=len(eligible)-len(disjoint),
            nonoverlapping_episodes=len(disjoint), represented_days=len(dates),
            baseline_review_ready=not blockers, blockers=blockers)
    return result


def forecast_coverage(db):
    """Count recorded forecasts and matched outcomes without scoring either."""
    row = db.execute("""
        SELECT count(*) AS opportunities,
               count(o.prediction) AS predictions_recorded,
               count(CASE WHEN o.prediction IS NOT NULL
                               AND o.model_version IS NOT NULL
                               AND o.uncertainty IS NOT NULL
                               AND o.estimated_cost_bps IS NOT NULL
                          THEN 1 END) AS predictions_with_review_metadata,
               count(CASE WHEN o.prediction IS NOT NULL
                               AND y.status='observed'
                               AND y.target_open_ms=o.horizon_open_ms
                          THEN 1 END) AS predictions_with_original_outcome
          FROM opportunities o
          LEFT JOIN outcomes y USING(session_id,symbol,open_ms)
    """).fetchone()
    inventory = dict(zip(
        ('opportunities', 'predictions_recorded', 'predictions_with_review_metadata',
         'predictions_with_original_outcome'), row, strict=True))
    inventory['forecast_skill'] = 'not_evaluated'
    return inventory


def report(path=obs.DATABASE, include_labels=False):
    path=obs.checked_path(path)
    if not path.is_file():
        return {'database':str(path),'dataset':'prospective','status':'no_observations',
                'preregistration_ready':False}
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        db.execute('BEGIN')
        groups=read_observations(db)
        original=audit_original_labels(db)
        forecasts=forecast_coverage(db)
        sessions=dict(db.execute("SELECT detail,count(*) FROM events WHERE kind='session_end' GROUP BY detail"))
        data_events=dict(db.execute("SELECT kind,count(*) FROM events WHERE kind<>'session_end' GROUP BY kind"))
        session_count=db.execute('SELECT count(*) FROM sessions').fetchone()[0]
    rows,duplicates,conflicts=canonicalize(groups)
    derived=list(labels(rows))
    timeline={}
    for symbol in obs.SYMBOLS:
        points=sorted(t for s,t in rows if s==symbol)
        gaps = sum((b-a)//MINUTE-1 for a,b in zip(points,points[1:]))
        by_session = defaultdict(list)
        for (asset, opening), group in groups.items():
            if asset == symbol:
                for row in group:
                    by_session[row['session_id']].append(opening)
        interior_gaps = sum((max(stamps)-min(stamps))//MINUTE+1-len(stamps)
                            for stamps in by_session.values())
        timeline[symbol]=dict(unique_minutes=len(points),first_utc=utc(points[0]) if points else None,
                              last_utc=utc(points[-1]) if points else None,
                              missing_grid_minutes_including_stopped_periods=gaps,
                              interior_missing_session_minutes=interior_gaps,
                              last_receipt_utc=utc(rows[symbol,points[-1]]['receipt_ms']) if points else None)
    value=dict(database=str(path),dataset='prospective',sessions=session_count,known_session_ends=sessions,
        sessions_without_end=session_count-sum(sessions.values()),duplicate_minutes=duplicates, data_events=data_events,
        conflicting_minutes_excluded=conflicts,coverage=timeline,original_next_minute=original,
        forecast_coverage=forecasts,
        spread_marks=sum(row['quote_ms'] is not None for row in rows.values()),
        execution_data='Local receipt-stamped bid/ask proxies. Exchange quote time, fill and actual fees unavailable.',
        delay_seconds=DELAY//1000,readiness=quality(derived),preregistration_ready=False,
        preregistration_blocker='Requires independent-regime review, effect-size power and validated execution costs. Counts are coverage screens, not proof of independence.',
        checked_live_connectivity=False)
    if include_labels:
        value['labels']=derived
    return value


def collect(seconds):
    started=time.monotonic()
    next_report=started+30
    print(f'Observing fresh public data for up to {seconds} seconds. Ctrl+C stops collection.',file=sys.stderr,flush=True)
    def wait(seconds_to_sleep):
        nonlocal next_report
        time.sleep(seconds_to_sleep)
        now=time.monotonic()
        if now>=next_report:
            latest = obs.status()['latest_session']
            marks = latest['latest'] if latest else []
            age = max(0, (obs.utc_ms()-max(r['receipt_ms'] for r in marks))//1000) if marks else None
            candles = latest['counts']['candles'] if latest else 0
            freshness = f'{age}s since latest receipt' if age is not None else 'awaiting first completed minute'
            print(f'{int(now-started)}s elapsed, {candles} candles saved, {freshness}.',
                  file=sys.stderr,flush=True)
            next_report=now+30
    return obs.observe(seconds,sleep=wait)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    capture=sub.add_parser('collect')
    capture.add_argument('--seconds',type=int,default=180,choices=range(1,obs.MAX_SECONDS+1),metavar='1-600')
    audit=sub.add_parser('report')
    audit.add_argument('--labels',action='store_true',help='Include regenerable label records in JSON')
    args=parser.parse_args()
    try:
        result=collect(args.seconds) if args.command=='collect' else report(include_labels=args.labels)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1,f'Learning dataset error: {exc}\n')
    print(json.dumps(result,indent=2,allow_nan=False))
    if args.command=='collect' and any(result['event_counts'].get(k) for k in ('source_unavailable','clock_error')):
        return 1
    return 0


if __name__=='__main__':
    raise SystemExit(main())
