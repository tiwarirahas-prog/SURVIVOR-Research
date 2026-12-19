"""Independent budget checks for synthetic shared-capital buy trials. No defaults."""
from dataclasses import dataclass

BPS = 10_000
ASSET_UNITS = 100_000_000


@dataclass(frozen=True)
class TrialBudget:
    single_bps: int
    gross_bps: int
    crash_bps: int
    max_crash_loss_bps: int
    exit_cost_bps: int

    def __post_init__(self):
        for value in (self.single_bps, self.gross_bps, self.crash_bps, self.max_crash_loss_bps):
            if type(value) is not int or not 0 < value <= BPS:
                raise ValueError('Invalid synthetic risk threshold')
        if type(self.exit_cost_bps) is not int or not 0 <= self.exit_cost_bps < BPS:
            raise ValueError('Invalid exit cost')


def check_buy(budget, timestamp, marks, cash_before, held_before, cash_after, held_after):
    if not isinstance(budget, TrialBudget) or not isinstance(marks, dict):
        raise ValueError('Missing synthetic budget or marks')
    before = cash_before
    values = []
    stressed_equity = cash_after
    for asset, qty in held_after.items():
        mark = marks.get(asset)
        if not isinstance(mark, tuple) or len(mark) != 2:
            raise ValueError('Missing synchronized mark')
        t, price = mark
        if type(t) is not int or t != timestamp or type(price) is not int or price <= 0:
            raise ValueError('Invalid or stale mark')
        before += held_before.get(asset, 0)*price//ASSET_UNITS
        value = qty*price
        # Round risk exposure up and stressed liquidation proceeds down.
        values.append((value + ASSET_UNITS-1)//ASSET_UNITS)
        stressed_equity += value*(BPS-budget.crash_bps)*(BPS-budget.exit_cost_bps)//(ASSET_UNITS*BPS**2)
    if max(values)*BPS > before*budget.single_bps:
        raise ValueError('Single-asset exposure veto')
    if sum(values)*BPS > before*budget.gross_bps:
        raise ValueError('Gross exposure veto')
    if (before-stressed_equity)*BPS > before*budget.max_crash_loss_bps:
        raise ValueError('Joint crash veto')
