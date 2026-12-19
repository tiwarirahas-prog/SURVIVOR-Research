"""Optional JSONL decision and outcome records for manual development replay."""
import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from capacity_attribution import audit
from offline_app import ASSETS, LIMIT, import_rows, managed, replay, validate_bars

FIELDS = ('strategy_id', 'completed_data_through_utc_seconds', 'signal',
          'expected_edge_bp', 'volatility_pct', 'bid_ask_cents', 'cost_assumptions_bp')

# These describe S79 modeled spot execution, not historical quotes or estimated spread.
FORTRESS_COST_BP = dict(entry_fee=40, exit_fee=40, entry_slippage=10, exit_slippage=10,
                       modeled_spread=None, shock_exit_fee=80, shock_exit_slippage=20)


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def context(row, metadata):
    if not isinstance(metadata, dict) or metadata.keys() - set(FIELDS):
        raise ValueError('Unknown or invalid decision-time fields')
    data = {field: metadata.get(field) for field in FIELDS}
    boundary = data['completed_data_through_utc_seconds']
    if boundary is not None and (type(boundary) is not int or not 0 <= boundary <= row['timestamp'] < LIMIT):
        raise ValueError('Completed-data boundary must be at or before the pre-holdout decision')
    if (not isinstance(data['strategy_id'], str) or not data['strategy_id'].strip()
            or boundary is None or data['signal'] not in ('signal', 'no-signal')):
        raise ValueError('Provide strategy_id, completed-data boundary and signal/no-signal')
    if data['signal'] == 'no-signal' and row.get('intents'):
        raise ValueError('A no-signal decision cannot contain order intents')
    for field in ('expected_edge_bp', 'volatility_pct'):
        value = data[field]
        if value is not None and (not number(value) or (field=='volatility_pct' and value<0)):
            raise ValueError(f'Invalid {field}')
    quotes = data['bid_ask_cents']
    if quotes is not None:
        if not isinstance(quotes, dict) or quotes.keys()-ASSETS:
            raise ValueError('Quote assets must be BTC or ETH')
        for value in quotes.values():
            if (not isinstance(value, list) or len(value)!=2
                    or any(type(x) is not int or x<=0 for x in value) or value[0]>value[1]):
                raise ValueError('Quotes need positive [bid, ask] integer cents')
    costs = data['cost_assumptions_bp']
    if costs is not None and (not isinstance(costs, dict) or costs.keys()-{'fee','spread','slippage'}
                              or any(v is not None and (not number(v) or v<0) for v in costs.values())):
        raise ValueError('Cost assumptions accept nonnegative fee, spread and slippage in bp per side')
    return data


def export_records(ledger, captured=None):
    data = audit(ledger)
    captured = captured or {}
    records = []
    for row in data['decisions']:
        t = row['timestamp_utc_seconds']
        time = datetime.fromtimestamp(t, timezone.utc).isoformat()
        envelope = dict(schema_version=1, policy_sha256=data['policy'], timestamp_utc=time,
                        timestamp_utc_seconds=t)
        metadata = captured.get(t, dict.fromkeys(FIELDS))
        entries = row['entry_signals']
        requests = {asset: dict(quantity_atomic=order[0], limit_cents=order[1], stop_cents=order[2])
                    for asset, order in entries.items()}
        records.append(dict(
            kind='decision', **envelope, **metadata,
            metadata_source='replay_input' if t in captured else 'unavailable',
            observed_marks_cents=row['observed_marks_cents'],
            fortress_cost_assumptions_bp_per_side=FORTRESS_COST_BP,
            portfolio_equity_before_mark_cents=row['opening_equity_cents'],
            cash_before_mark_cents=row['opening_cash_cents'],
            open_positions_before_mark=row['opening_positions'],
            pending_before_mark=row['opening_reservations'],
            requested_entries=requests, submitted_intents=row['intents'],
        ))
        approvals = {event['asset']: event['approved_marked_notional_cents']
                     for event in row['evaluated_capacity'] if event['phase']=='entry'}
        records.append(dict(
            kind='outcome', **envelope, engine_decisions=row['decisions'],
            approved_entry_marked_notional_cents={asset: approvals.get(asset, 0) for asset in requests},
            evaluated_capacity=row['evaluated_capacity'], account_after_mark=row['close'],
            fills=row['fills'], realized_pnl_cents=row['realized_pnl_cents'],
            realized_pnl_bp_of_prior_equity=row['realized_pnl_bp_of_prior_equity'],
            equity_change_cents=row['equity_change_cents'],
            pending_order_dispositions=[
                dict(asset=asset, action='cancelled' if row['intents'].get(asset) in ('cancel','exit')
                     else 'expired_at_next_mark', detail='engine recorded cancel')
                for asset, action in row['decisions'] if action=='cancel'
            ],
        ))
    return records


def capture_replay(account, source):
    prepared = import_rows(source)
    if any(not isinstance(row, dict) for row in prepared):
        raise ValueError('Each replay input must be an object')
    rows = [{key: value for key, value in row.items() if key!='decision'} for row in prepared]
    validate_bars(rows)
    captured = {row['timestamp']:context(row, source_row['decision'])
                for row, source_row in zip(rows, prepared, strict=True)}
    path = managed('accounts', account)
    if path.exists():
        raise FileExistsError('Use a new account for a decision-ledger replay')
    replay(account, rows)
    return export_records(path, captured)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode', required=True)
    sub.add_parser('inspect').add_argument('ledger', type=Path)
    capture = sub.add_parser('capture')
    capture.add_argument('account')
    capture.add_argument('input', type=Path)
    args = parser.parse_args()
    records = export_records(args.ledger) if args.mode=='inspect' else capture_replay(args.account,args.input)
    for record in records:
        print(json.dumps(record, sort_keys=True, separators=(',', ':'), allow_nan=False))
