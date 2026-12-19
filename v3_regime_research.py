"""SURVIVOR V3 exploratory regime comparison. No networking, no orders."""
import csv
import hashlib
from pathlib import Path
import survivor as v1
import v2_validation as v2

ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'BTCUSD_COINBASE_4H_2021_2025.csv'
NEW = ROOT / 'BTCUSD_COINBASE_4H_2026_JAN_JUL.csv'
MODES = ('V2', 'SMA200', 'MOM90')

def signals(data, mode):
    out = v2.signals(data)
    total = 0.0
    for i, b in enumerate(data):
        c = b[4]
        total += c
        if i >= 1200:
            total -= data[i-1200][4]
        allowed = (mode == 'V2' or
                   (mode == 'SMA200' and i >= 1199 and c > total/1200) or
                   (mode == 'MOM90' and i >= 540 and c > data[i-540][4]))
        out[i]['buy'] = out[i]['buy'] and allowed
    return out

def main():
    print('PAPER ONLY. Exploratory comparison; all periods already inspected.')
    for path, expected in ((BASE, '34e9671aee2dda42a5d180d78cb801034155df819dc76c2e95f8140a60821e60'), (NEW, 'fddf4d708af9ec7de6c65f5d126118d5ade763f2d09fba55a215c785cae25355')):
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Unexpected dataset: ' + path.name)
    base = v1.load_csv(BASE)
    rows = v1.validate(base + v1.load_csv(NEW))
    split = next(i for i,b in enumerate(rows) if v1.date(b[0]) == '2024-01-01')
    periods = [('2021-23_common',1200,split), ('2024-25',split,len(base)), ('2026_Jan_Jul',len(base),len(rows))]
    print('Common first evaluation date:',v1.stamp(rows[1200][0]))
    for mode in MODES:
        assert signals(rows,mode)[:1800] == signals(rows[:1800],mode)
    print('PASS: prefix consistency for all three signal variants')
    results = []
    for mode in MODES:
        for mult in (1,2):
            engine = v2.engine(mult)
            engine['signals'] = lambda data: signals(data,mode)
            for label,a,b in periods:
                s = engine['replay'](rows,a,b)
                pnl = [x['pnl'] for x in s['journal']]
                loss = -sum(p for p in pnl if p<0)
                pf = f'{sum(p for p in pnl if p>0)/loss:.2f}' if loss else 'N/A'
                ret = (engine['equity'](s,s['last_close'])/v1.START-1)*100
                dd = s['ddmax']*100
                assert s['cash'] >= -1e-8 and all(x[1]>=0 for x in s['curve'])
                print(f'{mode:7} | {mult}x | {label:17} | return {ret:+.2f}% | DD {dd:.2f}% | trades {len(pnl)} | PF {pf}')
                results.append([mode,mult,label,ret,dd,len(pnl),pf,bool(s['halt']),bool(s['pos'])])
    path = ROOT/'v3_regime_results.csv'
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['strategy','cost_multiple','period','return_pct','close_dd_pct','closed_trades','profit_factor','halted','open_position']); w.writerows(results)
    print('COMPLETE. No strategy promoted. Report:',path.name)
if __name__=='__main__':
    main()
