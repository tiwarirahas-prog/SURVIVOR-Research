"""Read-only risk and simulated cost attribution for FORTRESS SQLite journals."""
import argparse
import json
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from types import FunctionType

import shared_simulation as engine
from offline_app import check_database, read_only, diagnostic_policy


def budget(state, pending):
    equity = state['equity']
    reserved = sum(p['cost'] for p in pending.values())
    cash = state['cash'] - reserved
    assets = state['positions'] | pending
    stop = {}
    marked = {}
    stressed = 0
    for asset, order in assets.items():
        quantity = order['q']
        price = state['marks'][asset]
        marked[asset] = (quantity * price + engine.UNIT - 1) // engine.UNIT
        stop[asset] = max(0, order['cost'] - engine.proceeds(quantity, order['stop']))
        stressed += engine.shock_proceeds(order, price, asset in pending)
    shock = equity - cash - stressed
    return dict(
        equity_cents=equity, unreserved_cash_cents=cash, reserved_cents=reserved,
        open_orders=deepcopy(state['positions']), pending_orders=deepcopy(pending),
        marked_notional_cents=marked, stop_used_by_asset_cents=stop,
        per_asset_stop_limit_cents=equity//400, per_asset_notional_limit_cents=equity//20,
        stop_used_cents=sum(stop.values()), stop_remaining_cents=equity//200-sum(stop.values()),
        shock_used_cents=shock, shock_remaining_cents=equity//100-shock,
        gross_remaining_cents=equity//10-sum(marked.values()),
    )


def fills(prior, state):
    trades = []
    for asset, action in state['decisions']:
        if action not in ('fill', 'exit'):
            continue
        position = (state if action == 'fill' else prior)['positions'][asset]
        q = position['q']
        mark = state['marks'][asset]
        notional = q * mark / engine.UNIT
        cash = position['cost'] if action == 'fill' else engine.proceeds(q, mark)
        trades.append(dict(asset=asset, action=action, simulated_cash_cents=cash,
                           all_in_friction_vs_mark_cents=(cash-notional if action=='fill' else notional-cash),
                           realized_pnl_cents=cash-position['cost'] if action=='exit' else None))
    return trades


def audit(path):
    state = engine.initial()
    rows, checks = [], []

    def observe(current, proposed):
        reason = engine.veto(current, proposed)
        checks.append(dict(
            proposed_orders=deepcopy(proposed),
            existing=budget(current, current['pending']),
            including_proposal=budget(current, proposed),
            engine_veto=reason or None,
        ))
        return reason

    # Copy the namespace for the diagnostic alone. All decisions still use the
    # original engine code and veto; the writable simulation is never opened.
    advance = FunctionType(engine.advance.__code__, dict(vars(engine), veto=observe))
    with closing(read_only(path)) as db, db:
        db.execute('BEGIN')
        check_database(db)
        for t, payload in db.execute('SELECT t,payload FROM bars ORDER BY t'):
            prior = deepcopy(state)
            prices, intents = json.loads(payload)
            checks.clear()
            advance(state, t, prices, intents)
            entries = {asset: order for asset, order in intents.items() if isinstance(order, list)}
            decisions = state['decisions']
            offset = len(decisions)-len(entries)
            raw_checks = [(i, asset, action) for i, (asset, action) in enumerate(decisions)
                          if action in ('cash','position limit','portfolio limit','reserve','fill')]
            events = []
            for (i, asset, action), check in zip(raw_checks, checks, strict=True):
                notional = check['including_proposal']['marked_notional_cents'][asset]
                events.append(dict(asset=asset, phase='entry' if i>=offset else 'fill',
                                   decision=action, requested_marked_notional_cents=notional,
                                   approved_marked_notional_cents=notional if action in ('reserve','fill') else 0,
                                   **check))
            trades = fills(prior, state)
            realized = sum(x['realized_pnl_cents'] or 0 for x in trades)
            rows.append(dict(
                timestamp_utc_seconds=t, opening_equity_cents=prior['equity'],
                observed_marks_cents=prices, opening_cash_cents=prior['cash'],
                opening_positions=prior['positions'], opening_reservations=prior['pending'],
                entry_signals=entries, intents=intents,
                decisions=decisions, evaluated_capacity=events,
                close=budget(state,state['pending']), fills=trades,
                realized_pnl_cents=realized,
                realized_pnl_bp_of_prior_equity=10000*realized/prior['equity'] if prior['equity'] else None,
                equity_change_cents=state['equity']-prior['equity'],
            ))
        recorded_policy = diagnostic_policy(db, state)
    return dict(policy=recorded_policy, decisions=rows, verified_checkpoint=state,
                scope='Recorded intents only. Absent intents do not reveal foregone signals. '
                      'Capacity is signed budget headroom, not executable notional. Costs are simulated.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ledger', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.ledger), indent=2, allow_nan=False))
