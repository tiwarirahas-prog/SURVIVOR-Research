"""Read-only integrity checks for legacy SURVIVOR V1 JSON checkpoints."""
import math


def number(value, label):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"Invalid {label}")
    return value


def reconcile(state, starting_cash, fee, slippage, step):
    """Check what the historical, rounded V1 journal can independently explain."""
    if not isinstance(state, dict):
        raise ValueError("Expected a saved paper account")
    journal = state['journal']
    if not isinstance(journal, list) or type(state['trade_count']) is not int or state['trade_count'] != len(journal):
        raise ValueError("Trade count disagrees with journal")
    for flag in ('dayblocked', 'halt', 'last_signal', 'last_bull'):
        if type(state[flag]) is not bool:
            raise ValueError(f"Invalid checkpoint flag {flag}")
    last = state['last']
    if type(last) is not int or last % step:
        raise ValueError("Invalid checkpoint timestamp")
    close = number(state['last_close'], 'last close')
    cash = number(state['cash'], 'cash')
    if close <= 0 or cash < -1e-8:
        raise ValueError("Invalid close or negative cash")
    open_cost = liquidation = 0.
    position = state['pos']
    if position is not None:
        qty = number(position['q'], 'quantity')
        entry = number(position['entry'], 'entry price')
        open_cost = number(position['cost'], 'open cost')
        if min(qty, entry, open_cost) <= 0 or not math.isclose(open_cost, qty*entry*(1+fee), rel_tol=1e-12):
            raise ValueError("Position cost disagrees with quantity and entry")
        liquidation = qty*close*(1-slippage)*(1-fee)
    expected = starting_cash + math.fsum(number(row['pnl'], 'realized P&L') for row in journal) - open_cost
    # V1 records each completed P&L rounded to four decimal places.
    if abs(cash-expected) > len(journal)*0.00005 + 1e-7:
        raise ValueError("Cash disagrees with realized P&L and open cost")
    curve = state['curve']
    if not isinstance(curve, list):
        raise ValueError("Invalid saved equity curve")
    if curve:
        timestamp, equity = curve[-1]
        if timestamp != last or abs(number(equity, 'last equity')-cash-liquidation) > 0.00000051:
            raise ValueError("Last equity mark disagrees with account")
    elif position is not None or journal:
        raise ValueError("Missing equity history")
