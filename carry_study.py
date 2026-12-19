"""S74 preregistered cross-market distribution-yield carry."""
import csv
import math
import time
from bisect import bisect_right
from datetime import date,timedelta

import research_runner as runner
from walk_forward_models import uncertainty

ROSTER = (('SPY','EFA','EEM'),('IEF','LQD','HYG'),('VNQ','VNQI'))
ASSETS = sum(ROSTER,())
DATA = runner.ROOT/'carry_development_2011_2026.csv'
HASH = '0a901b34b0a828f508fb87e776584aa59939562b0dc2ceda217878e32f6feea8'
BASE = (2,4,5,3,5,6,5,10)
COST_BP = {'raw':(0,)*len(BASE),'base':BASE,'adverse':tuple(3*x for x in BASE),
           'severe':(100,)*len(BASE)}
WINDOWS = ((2013,2019),(2020,2026),(2013,2026))


def validate(cfg):
    if cfg!={'study':'s74_carry','hypothesis':'S74 preregistered distribution-yield carry','max_seconds':60}:
        raise ValueError('S74 specification is fixed')
    if runner.digest(DATA)!=HASH:
        raise ValueError('Distribution cache checksum mismatch')
    return cfg


def market_data(pinned):
    bars, close, payouts = {},{},{}
    with DATA.open(encoding='utf-8',newline='') as f:
        for row in csv.DictReader(f):
            day,asset = row['date'],row['symbol']
            if not '2011-01-01'<=day<'2026-08-01' or asset not in ASSETS:
                raise ValueError('Unexpected observation')
            opening, market, adjusted, distribution = (float(row[x]) for x in ('open','close','adjclose','distribution'))
            if not all(math.isfinite(v) for v in (opening,market,adjusted,distribution)) or min(opening,market,adjusted)<=0 or distribution<0:
                raise ValueError('Invalid ETF data')
            by_day = bars.setdefault(day,{})
            if asset in by_day:
                raise ValueError('Duplicate price')
            by_day[asset] = opening*adjusted/market,adjusted
            close.setdefault(day,{})[asset] = market
            payouts.setdefault(day,{})[asset] = distribution
    days = sorted(bars)
    if max(days)!='2026-07-31' or any(set(bars[d])!=set(ASSETS) for d in days):
        raise ValueError('Unaligned ETF sessions')
    overlap = [d for d in days if d in pinned]
    errors = [abs(bars[d][a][1]/bars[p][a][1]-pinned[d][a][1]/pinned[p][a][1])
              for p,d in zip(overlap,overlap[1:]) for a in ('SPY','IEF')]
    # Different provider vintages can slightly revise adjusted series.
    if len(overlap)!=len(days) or max(errors)>.005:
        raise ValueError('Existing SPY/IEF return history failed reconciliation')
    return days,bars,close,payouts,max(errors)


def allocation(days,close,payouts):
    prefix = {a:[0.] for a in ASSETS}
    for day in days:
        for a,payments in prefix.items():
            payments.append(payments[-1]+payouts[day][a])
    targets, passive, selected = {},{},{}
    for i,day in enumerate(days):
        month = day[:7]
        if i<5 or day[:4]<'2013' or month in targets:
            continue
        anchor = i-5
        cutoff = (date.fromisoformat(days[anchor])-timedelta(days=365)).isoformat()
        first = bisect_right(days,cutoff,hi=anchor+1)
        winners = [max(group,key=lambda a:(prefix[a][anchor+1]-prefix[a][first])/close[days[anchor]][a])
                   for group in ROSTER]
        selected[month] = winners
        targets[month] = tuple(.01 if a in winners else 0. for a in ASSETS)
        passive[month] = tuple(.01/len(group) for group in ROSTER for _ in group)
    return targets, passive, selected


def pair(bars,rates,targets,passive,assets,lo,hi,scenario):
    fees = tuple(COST_BP[scenario][ASSETS.index(a)]/10000 for a in assets)
    result = {name:runner.replay(bars,rates,book,assets,lo,hi,fees,mode,1)
              for name,book,mode in (('carry',targets,'trend'),('matched',passive,'trend'),('bills',passive,'bills'))}
    result['excess_bp'] = {name:100*(result['carry']['cagr']-result[name]['cagr'])
                           for name in ('matched','bills')}
    return result


def evaluate(cfg):
    start = time.monotonic()
    pinned,rates = runner.pinned_inputs()
    days,bars,close,payouts,revision = market_data(pinned)
    signal, passive,selected = allocation(days,close,payouts)
    max_fee = max(COST_BP['severe'])/10000
    max_shock = max(sum(weights)*(1+max_fee-.70*(1-2*max_fee)) for weights in signal.values())
    if max_shock>.01:
        raise ValueError('Joint stress budget exceeded')
    cases = {f'{lo}-{hi}/{cost}':pair(bars,rates,signal,passive,ASSETS,lo,hi,cost)
             for lo,hi in WINDOWS for cost in COST_BP}
    year_gaps = []
    for year in range(2013,2026):
        row = pair(bars,rates,signal,passive,ASSETS,year,year,'adverse')
        year_gaps.append(math.log(row['carry']['end_usd']/row['matched']['end_usd']))
    inference = uncertainty(year_gaps)
    full = cases['2013-2026/adverse']
    advance = (all(min(cases[k]['excess_bp'].values())>25 for k in ('2013-2019/adverse','2020-2026/adverse'))
               and full['carry']['dd']<=full['matched']['dd'] and inference['p']<.05)
    sleeves = {}
    for group in ROSTER:
        subset = {month:tuple(.01 if a in chosen else 0 for a in group) for month,chosen in selected.items()}
        equal = {month:(.01/len(group),)*len(group) for month in selected}
        sleeves['/'.join(group)] = pair(bars,rates,subset,equal,group,2013,2026,'adverse')['excess_bp']
    if time.monotonic()-start>cfg['max_seconds']:
        raise TimeoutError('Registered budget exhausted')
    outcome = 'advance for research review' if advance else 'reject advancement'
    return dict(ranked=['distribution_carry'],candidates={'distribution_carry':dict(decision=outcome,
                cases=cases,uncertainty=inference)},sleeve_diagnostic=sleeves,cost_bp_per_side=COST_BP,
                first_session=days[0],last_session=days[-1],sessions=len(days),monthly_decisions=len(selected),
                max_shock_pct=100*max_shock,max_spy_ief_daily_revision_bp=10000*revision)
