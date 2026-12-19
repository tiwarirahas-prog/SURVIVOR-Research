"""S73 bounded volatility selection, using the shared replay and validation tools."""
import math
import statistics
import time
from datetime import date

import research_runner as runner
import walk_forward_models as wf

ASSETS = ('SPY','IEF','DBC')
COSTS = {'raw':(0.,0.,0.),'base':(.0002,.0003,.0006),
         'adverse':(.001,.0015,.0025),'severe':(.005,.005,.01)}
WINDOWS = ((2008,2019),(2020,2026),(2008,2026))
SLEEVE = .03


def validate(cfg):
    if cfg!={'study':'s73_volatility','hypothesis':'S73 fixed low realized volatility selection hypothesis','max_seconds':60}:
        raise ValueError('S73 specification is fixed')
    return cfg


def market_features(bars):
    days = sorted(bars)
    logs = {asset:[math.log(bars[day][asset][1]) for day in days] for asset in ASSETS}
    result = {}
    for i in range(21,len(days)):
        result[days[i]] = tuple(statistics.stdev(y-x for x,y in zip(vals[i-21:i-1],vals[i-20:i]))
                                for vals in logs.values())
    return result


def schedule_for(days, horizon):
    result, groups = {}, {}
    for day in days:
        stamp = date.fromisoformat(day)
        period = {'daily':day,'weekly':stamp.isocalendar()[:2],'monthly':day[:7]}[horizon]
        first = groups.setdefault(period,day)
        result[day] = first
    return result, list(groups.values())


def boosted_predict(x,y,test):
    # Train fixed residual stumps on standardized input with immutable splits.
    mean = statistics.fmean(y)
    residual = [v-mean for v in y]
    pred = [mean]*len(test)
    for _ in range(12):
        best = None
        for cut in (-1.,0.,1.):
            left = [r for v,r in zip(x,residual) if v<=cut]
            right = [r for v,r in zip(x,residual) if v>cut]
            if not left or not right:
                continue
            l,r = statistics.fmean(left),statistics.fmean(right)
            reduction = len(left)*l*l + len(right)*r*r
            if best is None or reduction>best[0]:
                best = reduction,cut,l,r
        if best is None:
            break
        _,cut,l,r = best
        residual = [e-.25*(l if a<=cut else r) for a,e in zip(x,residual)]
        pred = [p+.25*(l if a<=cut else r) for a,p in zip(test,pred)]
    return pred


def monthly_models(bars, vol, decisions):
    names = ('linear_expanding','linear_36','boosted_stumps')
    result = {name:{} for name in names}
    features, labels = [],[]
    past = [d for d in decisions if d in vol]
    for i,day in enumerate(past):
        values = vol[day]
        median = statistics.median(values) or 1.
        features.append([math.log(max(v,1e-12)/median) for v in values])
        if i+1<len(past):
            realized = [bars[past[i+1]][a][0]/bars[day][a][0]-1 for a in ASSETS]
        else:
            realized = [bars[max(bars)][a][1]/bars[day][a][0]-1 for a in ASSETS]
        labels.append([r-statistics.fmean(realized) for r in realized])
        eligible = max(0,i-2)
        for name in names:
            if eligible<24:
                result[name][day] = (0.,)*3
                continue
            start = max(0,eligible-36) if name=='linear_36' else 0
            raw = [v for row in features[start:eligible] for v in row]
            y = [v for row in labels[start:eligible] for v in row]
            center, scale = statistics.fmean(raw), statistics.pstdev(raw) or 1.
            x = [(v-center)/scale for v in raw]
            test = [(v-center)/scale for v in features[i]]
            if name=='boosted_stumps':
                pred = boosted_predict(x,y,test)
            else:
                intercept = statistics.fmean(y)
                slope = sum(v*(r-intercept) for v,r in zip(x,y))/(1+sum(v*v for v in x))
                pred = [intercept+slope*v for v in test]
            winner = max(range(3),key=pred.__getitem__)
            result[name][day] = tuple(SLEEVE if j==winner else 0. for j in range(3))
    return result


def low_weights(vol, decisions, assets, budget):
    indices = [ASSETS.index(a) for a in assets]
    result = {}
    for d in decisions:
        if d in vol:
            winner = min(range(len(assets)),key=lambda j:vol[d][indices[j]])
            result[d] = tuple(budget if j==winner else 0. for j in range(len(assets)))
        else:
            result[d] = (0.,)*len(assets)
    return result


def pair(bars,rates,targets,assets,lo,hi,cost,schedule):
    fees = tuple(COSTS[cost][ASSETS.index(a)] for a in assets)
    arms = {mode:runner.replay(bars,rates,targets,assets,lo,hi,fees,mode,1,schedule=schedule)
            for mode in ('trend','matched','bills')}
    arms['excess_bp'] = {mode:100*(arms['trend']['cagr']-arms[mode]['cagr'])
                        for mode in ('matched','bills')}
    return arms


def evaluate(cfg):
    start = time.monotonic()
    bars,rates = runner.pinned_inputs()
    if max(bars)!='2026-07-31':
        raise ValueError('Unexpected development boundary')
    if SLEEVE*(1+max(COSTS['severe'])-.70*(1-2*max(COSTS['severe'])))>.01:
        raise ValueError('Target exceeds joint crash budget')
    vol = market_features(bars)
    schedules = {h:schedule_for(sorted(bars),h) for h in ('daily','weekly','monthly')}
    definitions = {h:(s,low_weights(vol,ds,ASSETS,SLEEVE)) for h,(s,ds) in schedules.items()}
    monthly,decisions = schedules['monthly']
    for name,weights in monthly_models(bars,vol,decisions).items():
        definitions[name] = monthly,{d:weights.get(d,(0.,)*3) for d in decisions}
    out,tests={},{}
    for name,(schedule,targets) in definitions.items():
        if time.monotonic()-start>cfg['max_seconds']:
            raise TimeoutError('Registered runtime budget exhausted')
        cases = {f'{lo}-{hi}/{cost}':pair(bars,rates,targets,ASSETS,lo,hi,cost,schedule)
                 for lo,hi in WINDOWS for cost in COSTS}
        gaps=[]
        for y in range(2008,2026):
            p=pair(bars,rates,targets,ASSETS,y,y,'adverse',schedule)
            gaps.append(math.log(p['trend']['end_usd']/p['matched']['end_usd']))
        tests[name] = wf.uncertainty(gaps)
        out[name] = dict(cases=cases,active_decisions=sum(d>='2008' and any(v) for d,v in targets.items()))
    wf.holm(tests)
    for name, entry in out.items():
        cases = entry['cases']
        economic = all(min(cases[k]['excess_bp'].values())>25 for k in ('2008-2019/adverse','2020-2026/adverse'))
        full = cases['2008-2026/adverse']
        dd = full['trend']['dd']<=full['matched']['dd']
        entry.update(uncertainty=tests[name],decision='advance for research review'
                     if economic and dd and tests[name]['holm_p']<.05 else 'reject advancement')
    omissions = {}
    for omit in ASSETS:
        remaining = tuple(a for a in ASSETS if a!=omit)
        target = low_weights(vol,decisions,remaining,SLEEVE)
        omissions[omit] = pair(bars,rates,target,remaining,2008,2026,'base',monthly)
    full = low_weights(vol,decisions,ASSETS,1.)
    scale = {cost:pair(bars,rates,full,ASSETS,2008,2026,cost,monthly) for cost in ('raw','base')}
    if time.monotonic()-start>cfg['max_seconds']:
        raise TimeoutError('Registered runtime budget exhausted')
    ranked=sorted(out,key=lambda n:-out[n]['cases']['2008-2026/adverse']['excess_bp']['matched'])
    return dict(candidates=out,ranked=ranked,leave_one_out=omissions,full_exposure_diagnostic=scale,costs_per_side=COSTS)
