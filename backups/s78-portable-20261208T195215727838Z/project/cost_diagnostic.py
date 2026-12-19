"""F62 preregistered offline cost counterfactual. Print CSV to stdout."""
import csv
import math
import sys

import survivor as v1
import v3_regime_research as v3
import v6_multiasset as v6
from v5_fortress import Fortress


def measure():
    btc, split26 = v6.btc_data()
    eth = v6.aligned(v1.load_csv(v6.ETH), btc)
    split24 = next(i for i, row in enumerate(btc) if v1.date(row[0]) == '2024-01-01')
    periods = [('2021Jul-2023', 1200, split24), ('2024-25', split24, split26),
               ('2026Jan-Jul', split26, len(btc))]
    with v6.REPORT.open(newline='') as f:
        reference = {(r['asset'], r['strategy'], int(r['cost_multiple']), r['period']): r
                     for r in csv.DictReader(f)}
    verified = set()
    results = []
    for asset, rows in [('BTC', btc), ('ETH', eth)]:
        for mode in v3.MODES:
            signals = v3.signals(rows, mode)
            for cost in (0, 1, 2):
                engine = Fortress(cost)
                for label, start, end in periods:
                    s = engine.e['seed'](rows[start-1], signals[start-1])
                    for i in range(start, end):
                        engine.step(s, rows[i], signals[i])
                    net = (engine.equity(s, s['last_close'])/v1.START-1)*100
                    count = len(s['journal'])
                    if cost:
                        key = (asset, mode, cost, label)
                        ref = reference[key]
                        if count != int(ref['closed_trades']) or not math.isclose(net, float(ref['return_pct']), abs_tol=1e-9):
                            raise ValueError(f'Baseline mismatch for {key}')
                        verified.add(key)
                    results.append((asset, mode, cost, label, net, count))
    if verified != set(reference) or len(verified) != 36 or len(results) != 54:
        raise ValueError('Incomplete diagnostic')
    return results


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('asset', 'strategy', 'cost_multiple', 'period', 'return_pct', 'closed_trades'))
    writer.writerows(measure())
