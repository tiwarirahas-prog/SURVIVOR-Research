"""Paired year-block bootstrap and leave-one-fund development diagnostic."""
import math
import random
import statistics
from freshness_replay import inputs
import research_batch as base


def run():
    bars,recent_rf=inputs()
    _,rf=base.load()
    rf.update(recent_rf)
    target=base.features(bars,base.Trend)
    out={}
    for omit in (None,*base.ASSETS):
        active=[a!=omit for a in base.ASSETS]
        weights={k:tuple(w*keep for w,keep in zip(v,active)) for k,v in target.items()}
        matched={k:tuple(sum(v)/sum(active)*keep for keep in active) for k,v in weights.items()}
        years=[]
        for y in range(2008,2026):
            pair=[base.evaluate(bars,rf,book,y,y,'trend',.005)['cagr']/100 for book in (weights,matched)]
            years.append(math.log1p(pair[0])-math.log1p(pair[1]))
        rng=random.Random(6801)
        draws=sorted(100*math.expm1(statistics.mean(rng.choices(years,k=len(years)))) for _ in range(5000))
        out[omit or 'full']=dict(annual_relative_pct=100*math.expm1(statistics.mean(years)),
            interval=[draws[124],draws[4874]],positive_years=sum(v>0 for v in years))
    return out
