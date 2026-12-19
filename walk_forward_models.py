"""Reusable monthly walk-forward research on the approved development cache."""
import json
import math
import random
import statistics
import time

import research_batch as base
from freshness_replay import inputs
from monthly_selection import compare

CANDIDATES = ('trend', 'ridge', 'logistic', 'hybrid')
WINDOWS = ((2010, 2019), (2020, 2026), (2010, 2026))
COSTS = (0.005, 0.01)
ROUND_TRIP = (1 + COSTS[0]) / (1 - COSTS[0]) - 1


def observations(bars, assets=base.ASSETS, period_months=1):
    opens, closes = {}, {}
    for day in sorted(bars):
        month_number = int(day[5:7])-1
        month = f'{day[:4]}-{1+(month_number//period_months)*period_months:02}'
        opens.setdefault(month, tuple(bars[day][a][0] for a in assets))
        closes[month] = tuple(bars[day][a][1] for a in assets)
    months = list(closes)
    rows = []
    lookback = 12 // period_months + 1
    for i in range(lookback, len(months)):
        month = months[i]
        completed = [closes[m] for m in months[i-lookback:i]]
        features = []
        for series in zip(*completed):
            monthly = [math.log(y/x) for x,y in zip(series, series[1:])]
            features.append((series[-1]/series[-2]-1, series[-1]/series[0]-1,
                             statistics.stdev(monthly)))
        # For final development valuation use the last close. That label is
        # never fitted because training labels precede the decision.
        end = opens[months[i+1]] if i+1 < len(months) else closes[month]
        realized = tuple(y/x-1 for x,y in zip(opens[month], end))
        rows.append((month, tuple(features), realized))
    return rows


def sigmoid(x):
    return 1 / (1 + math.exp(-max(-40, min(x, 40))))


def fit_scores(training, current, ridge_penalty=1., logistic_l2=0.1):
    samples = [(x,y) for _,xs,ys in training for x,y in zip(xs,ys)]
    xs, ys = zip(*samples)
    columns = list(zip(*xs))
    means = [statistics.mean(c) for c in columns]
    scales = [statistics.pstdev(c) or 1.0 for c in columns]

    def scale(row):
        return tuple((x-m)/s for x,m,s in zip(row,means,scales))

    design = [scale(x) for x in xs]
    n = len(ys)
    intercept = statistics.mean(ys)
    slopes = [0.0]*3
    residual = [y-intercept for y in ys]
    zcols = list(zip(*design))
    # Coordinate descent for the three standardized ridge slopes.
    for _ in range(40):
        for j,column in enumerate(zcols):
            old = slopes[j]
            new = (sum(x*r for x,r in zip(column,residual)) + old*sum(x*x for x in column)) / (n+ridge_penalty)
            slopes[j] = new
            residual = [r-(new-old)*x for r,x in zip(residual,column)]
    bias = 0.0
    beta = [0.0]*3
    labels = [y > ROUND_TRIP for y in ys]
    for _ in range(120):
        errors = [sigmoid(bias+sum(w*x for w,x in zip(beta,row)))-y
                  for row,y in zip(design,labels)]
        bias -= 0.25*statistics.fmean(errors)
        beta = [w-0.25*(sum(x*err for x,err in zip(col,errors))/n+logistic_l2*w)
                for w,col in zip(beta,zcols)]
    scored = [scale(x) for x in current]
    return ([intercept+sum(w*x for w,x in zip(slopes,row)) for row in scored],
            [sigmoid(bias+sum(w*x for w,x in zip(beta,row))) for row in scored])


def forecast(rows, first='2010-01', *, variants=None, deadline=None, min_training=24):
    variants = variants or {name:(name,1.,0.1) for name in CANDIDATES}
    portfolios = {name:{} for name in variants}
    raw = {name:[] for name in variants}
    settings = {(ridge, logit) for family,ridge,logit in variants.values() if family!='trend'}
    for i,(month,xs,realized) in enumerate(rows):
        if month < first:
            continue
        # A row k is labelled at k+1 open. Keep k+1 <= i-2.
        training = rows[:max(0,i-2)]
        if settings and len(training) < min_training:
            raise ValueError(f'Insufficient pre-decision training history for {month}')
        if deadline is not None and time.monotonic()>=deadline:
            raise TimeoutError('Registered runtime budget exhausted')
        models = {p:(fit_scores(training,xs) if p==(1.,0.1) else fit_scores(training,xs,*p))
                  for p in settings}
        for name,(family,penalty,regularizer) in variants.items():
            if family=='trend':
                score = [x[1] for x in xs]
            else:
                score = models[penalty,regularizer][int(family=='logistic')]
            allowed = [j for j in range(len(xs)) if family!='hybrid' or xs[j][1]>0]
            top = max(allowed,key=score.__getitem__) if allowed else None
            threshold = 0.5 if family=='logistic' else ROUND_TRIP
            if family=='trend':
                weights = tuple(0.01 if x[1]>0 else 0.0 for x in xs)
            else:
                weights = tuple(0.03 if j==top and score[j]>threshold else 0.0 for j in range(len(xs)))
            portfolios[name][month] = weights
            total = sum(weights)
            selected = sum(w*r for w,r in zip(weights,realized))/total if total else None
            net = ((1+selected)*(1-COSTS[0])/(1+COSTS[0])-1 if selected is not None else None)
            rank_gap = realized[top]-statistics.fmean(realized) if top is not None else None
            raw[name].append((rank_gap, net))
    return portfolios,raw


def summary(raw):
    rank = [x for x,_ in raw if x is not None]
    net = [y for _,y in raw if y is not None]
    return dict(scored_months=len(rank), active_months=len(net),
                top_vs_equal_bp=10000*statistics.fmean(rank) if rank else None,
                active_round_trip_bp=10000*statistics.fmean(net) if net else None)


def uncertainty(gaps):
    point = statistics.mean(gaps)
    rng = random.Random(7201)
    boot = sorted(statistics.fmean(rng.choices(gaps,k=len(gaps))) for _ in range(5000))
    p = (1+sum(draw-point>=point for draw in boot))/(1+len(boot))
    return dict(mean_relative_bp=10000*math.expm1(point),
                interval_bp=[10000*math.expm1(boot[i]) for i in (124,4874)],
                positive_years=sum(gap>0 for gap in gaps), p=p)


def holm(tests):
    largest = 0.
    for rank,name in enumerate(sorted(tests,key=lambda key:tests[key]['p'])):
        largest = max(largest,min(1.,(len(tests)-rank)*tests[name]['p']))
        tests[name]['holm_p'] = largest


def run():
    bars, recent = inputs()
    if max(bars) != '2026-07-31':
        raise ValueError('Unexpected development boundary')
    _,rates = base.load()
    rates.update(recent)
    portfolios,raw = forecast(observations(bars))
    results,tests = {},{}
    for name,weights in portfolios.items():
        if any(sum(w)*(1+max(COSTS)-0.70*(1-2*max(COSTS)))>0.01 for w in weights.values()):
            raise ValueError('Target exceeds joint crash budget')
        cases = {f'{a}-{b}/{fee}':compare(bars,rates,weights,a,b,fee)
                 for a,b in WINDOWS for fee in COSTS}
        if max(weights) == '2026-07':
            for start in (2010,2020):
                for fee in COSTS:
                    duration = 2026-start+1
                    for arm in ('trend','matched','bills'):
                        cases[f'{start}-2026/{fee}'][arm]['turnover'] *= duration/(duration-5/12)
        gaps = []
        for year in range(2010,2026):
            pair = compare(bars,rates,weights,year,year,0.01)
            gaps.append(math.log(pair['trend']['end_usd']/pair['matched']['end_usd']))
        tests[name] = uncertainty(gaps)
        results[name] = dict(cases=cases, prediction=summary(raw[name]),
            passes_economic=all(min(case['excess_bp'].values())>25 for key,case in cases.items()
                                if not key.startswith('2010-2026/')),
            passes_drawdown=all(case['trend']['dd']<=case['matched']['dd'] for key,case in cases.items()
                                if key.startswith('2010-2026/')))
    holm(tests)
    for name,r in results.items():
        r['uncertainty'] = tests[name]
        r['decision'] = ('advance for research review' if r['passes_economic'] and r['passes_drawdown']
                         and tests[name]['holm_p']<0.05 else 'reject advancement')
    ranked = sorted(results,key=lambda name:-results[name]['cases']['2010-2026/0.01']['excess_bp']['matched'])
    return dict(ranked=ranked,candidates=results)


if __name__ == '__main__':
    print(json.dumps(run(),indent=2))
