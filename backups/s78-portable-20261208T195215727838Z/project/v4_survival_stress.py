"""Offline survival research. No orders, no networking, no strategy tuning."""
import csv
import hashlib
import math
import random
from pathlib import Path
import survivor as v1
import v2_validation as v2
import v3_regime_research as v3

ROOT = Path(__file__).resolve().parent
TRIALS, DAYS, BLOCK, SEED = 3000, 365, 14, 20261208

def daily_returns(state):
    day_ends = {}
    for t, eq in state['curve']:
        day_ends[v1.date(t)] = eq
    prev = v1.START
    out = []
    for eq in day_ends.values():
        if prev <= 0 or eq <= 0:
            raise ValueError('Nonpositive equity; cannot bootstrap')
        out.append(eq / prev - 1)
        prev = eq
    return out

def quantile(xs, p):
    xs = sorted(xs)
    i = (len(xs)-1)*p
    j = int(i)
    return xs[j] + (xs[min(j+1,len(xs)-1)]-xs[j])*(i-j)

def bootstrap(rs, trials=TRIALS, days=DAYS, block=BLOCK):
    if len(rs)<block or any(not math.isfinite(r) or r<=-1 for r in rs):
        raise ValueError('Invalid bootstrap observations')
    rng=random.Random(SEED)
    endings, drawdowns = [], []
    for _ in range(trials):
        eq=peak=1.; dd=0.; remaining=days
        while remaining:
            i=rng.randrange(len(rs)-block+1)
            take=min(remaining,block)
            for r in rs[i:i+take]:
                eq*=1+r
                peak=max(peak,eq)
                dd=max(dd,1-eq/peak)
            remaining-=take
        endings.append((eq-1)*100)
        drawdowns.append(dd*100)
    return [quantile(endings,.05),quantile(endings,.5),quantile(endings,.95),
            100*sum(x < -1e-9 for x in endings)/trials,quantile(drawdowns,.95),
            100*sum(x>=v1.DD*100 for x in drawdowns)/trials]

def gap_probe(gap):
    e=v2.engine(1)
    s=e['fresh'](0)
    s.update(last_close=100.,last_signal=True,last_atr=.5,last_bull=True)
    sig={'buy':False,'atr':.5,'bull':True}
    e['step'](s,(v1.STEP,100,100.1,100,100,1),sig)
    assert s['pos'] and not s['journal']
    o=100*(1-gap)
    e['step'](s,(2*v1.STEP,o,o,o,o,1),sig)
    assert not s['pos'] and len(s['journal'])==1
    return [-s['journal'][0]['pnl'],s['ddmax']*100,s['dayblocked'],s['halt'],s['journal'][0]['reason']]

def selftest():
    assert bootstrap([0.]*30,10,20,5)==[0.,0.,0.,0.,0.,0.]
    r=bootstrap([-.01]*30,10,20,5)
    assert abs(r[1]-(.99**20-1)*100)<1e-8 and r[3]==100 and r[5]==100
    assert gap_probe(.6)[3] and gap_probe(.6)[0]>v1.START*v1.RISK
    print('PASS: bootstrap zero/constant checks, severe gap halt')

def main():
    print('PAPER ONLY. Exploratory survival stress. No strategy promoted.')
    for path, expected in ((v3.BASE,'34e9671aee2dda42a5d180d78cb801034155df819dc76c2e95f8140a60821e60'),(v3.NEW,'fddf4d708af9ec7de6c65f5d126118d5ade763f2d09fba55a215c785cae25355')):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError('Unexpected dataset: '+path.name)
    selftest()
    base=v1.load_csv(v3.BASE)
    rows=v1.validate(base+v1.load_csv(v3.NEW))
    print(f'{TRIALS} paths per scenario; {DAYS} days per path; {BLOCK}-day blocks; fixed seed {SEED}')
    print('Historical daily marked equity returns; synthetic paths do NOT reapply account risk guards.')
    results=[]
    for mode in v3.MODES:
        for mult in (1,2):
            e=v2.engine(mult)
            e['signals']=lambda data: v3.signals(data,mode)
            for label,a,z in [('2021Jul-2026Jul',1200,len(rows)),('2026Jan-Jul',len(base),len(rows))]:
                s=e['replay'](rows,a,z)
                rs=daily_returns(s)
                q=bootstrap(rs)
                print(f'{mode:7} | {mult}x | {label:15} | days {len(rs):4} | P05 {q[0]:+6.2f}% | median {q[1]:+6.2f}% | P95 {q[2]:+6.2f}% | loss {q[3]:5.1f}% | DD95 {q[4]:5.2f}% | DD>=8 {q[5]:5.1f}%',flush=True)
                results.append([mode,mult,label,len(rs),s['trade_count'],*q])
    with (ROOT/'v4_survival_results.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['strategy','cost_multiple','sample','sample_days','closed_trades','return_p05_pct','return_median_pct','return_p95_pct','loss_path_pct','max_daily_dd_p95_pct','dd_at_least_8_path_pct']); w.writerows(results)
    print('\nSYNTHETIC GAP PROBE: planned risk $25; no assumption that gaps are probable')
    gaps=[]
    for gap in (.05,.10,.30,.60):
        r=gap_probe(gap)
        print(f'Price gap -{gap*100:.0f}% | loss ${r[0]:.2f} | DD {r[1]:.2f}% | daily block {r[2]} | halt {r[3]} | {r[4]}')
        gaps.append([gap*100,*r])
    with (ROOT/'v4_gap_results.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['gap_pct','loss_usd','close_dd_pct','daily_blocked','halted','exit_reason']); w.writerows(gaps)
    print('COMPLETE. Reports: v4_survival_results.csv, v4_gap_results.csv')

if __name__=='__main__':
    main()
