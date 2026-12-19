"""S71 preregistered monthly reversal, using development data only."""
import json

import research_batch as base
from freshness_replay import inputs
from monthly_selection import WINDOWS, compare


class MonthlyReversal:
    def fit(self, completed):
        returns = [last / prior - 1 for prior, last in zip(*completed[-2:])]
        loser = min(range(len(returns)), key=returns.__getitem__)
        self.weights = tuple(
            0.03 if index == loser and returns[loser] < -0.05 else 0.0
            for index in range(len(returns))
        )


def run():
    bars, recent_rates = inputs()
    if max(bars) != '2026-07-31':
        raise ValueError('Unexpected development boundary')
    _, rates = base.load()
    rates.update(recent_rates)
    targets = base.features(bars, MonthlyReversal)
    cases = {}
    for start, end in WINDOWS:
        duration = end - start + 1 - (5 / 12 if end == 2026 else 0)
        active = sum(start <= int(month[:4]) <= end and any(weights)
                     for month, weights in targets.items())
        for fee in (0.005, 0.01):
            # Entry friction plus 30% price shock and doubled exit friction.
            if any(sum(w) * (1 + fee - .70 * (1 - 2 * fee)) > .01 for w in targets.values()):
                raise ValueError('Joint crash scenario exceeds 1% at target')
            metrics = compare(bars, rates, targets, start, end, fee)
            metrics['reversal'] = metrics.pop('trend')
            for mode in ('reversal', 'matched', 'bills'):
                metrics[mode]['turnover'] *= (end - start + 1) / duration
            metrics['active_months'] = active
            cases[f'{start}-{end}/{fee}'] = metrics
    passes_return = all(min(result['excess_bp'].values()) > 25
                        for key, result in cases.items() if not key.startswith('2008-2026/'))
    passes_drawdown = all(result['reversal']['dd'] <= result['matched']['dd']
                          for key, result in cases.items() if key.startswith('2008-2026/'))
    return dict(decision='advance for research review' if passes_return and passes_drawdown else 'reject',
                passes_return=passes_return, passes_drawdown=passes_drawdown, cases=cases)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
