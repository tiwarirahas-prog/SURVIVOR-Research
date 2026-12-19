"""Offline, development-only batch runner. A model fits on completed months only."""
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parent
ASSETS=('SPY','IEF','DBC')
INPUTS=('trend_inputs_2006_2019.csv','etf_prices_1999_2019.csv','etf_bill_2001_2019.json')
OUT=ROOT/'reports/t67_batch.json'


class Trend:
    def fit(self, completed):
        # This fixed trend rule has no estimated coefficients.
        self.weights=[float(end>start)/3 for start,end in zip(completed[-13],completed[-1])]


def features(bars,model_type):
    ends={}
    for day in sorted(bars):
        ends[day[:7]]=[bars[day][a][1] for a in ASSETS]
    history=[]; targets={}
    for month,row in sorted(ends.items()):
        if len(history)>=13:
            model=model_type()
            model.fit(tuple(history))
            targets[month]=tuple(model.weights)
        history.append(tuple(row))
    return targets


def load():
    bars={}
    def insert(d,a,o,c):
        book=bars.setdefault(d,{})
        if a in book or min(o,c)<=0 or not math.isfinite(o+c): raise ValueError(d)
        book[a]=(o,c)
    with (ROOT/INPUTS[0]).open() as f:
        for r in csv.DictReader(f): insert(r['date'],r['symbol'],float(r['adjopen']),float(r['adjclose']))
    with (ROOT/INPUTS[1]).open() as f:
        for r in csv.DictReader(f):
            if r['symbol']=='SPY' and '2006'<=r['date']<'2020':
                c=float(r['adjclose']);insert(r['date'],'SPY',float(r['open'])*c/float(r['close']),c)
    first=max(min(d for d,row in bars.items() if a in row) for a in ASSETS)
    bars={d:r for d,r in bars.items() if d>=first}
    assert max(bars)=='2019-12-31' and all(set(r)==set(ASSETS) for r in bars.values())
    return bars,json.loads((ROOT/INPUTS[2]).read_text())


def evaluate(bars,rf,targets,start,end,mode,cost):
    days=sorted(d for d in bars if start<=int(d[:4])<=end)
    counts=Counter(d[:7] for d in days)
    qty=[0.]*3;cash=peak=1.;dd=0.;last='';turn=0.;exposure=0.
    for day in days:
        month=day[:7]; b=bars[day]
        if month!=last:
            signal=targets[month]
            weights={'trend':signal,'matched':[sum(signal)/3]*3,'passive':[1/3]*3,'bills':[0]*3}[mode]
            old=[q*b[a][0] for q,a in zip(qty,ASSETS)]
            before=cash+sum(old); after=before
            for _ in range(12):
                volume=sum(abs(w*after-v) for w,v in zip(weights,old))
                after=before-volume*cost
            qty=[w*after/b[a][0] for w,a in zip(weights,ASSETS)]
            cash=after*(1-sum(weights));turn+=volume/before
        cash*=(1+rf[month.replace('-','')])**(1/counts[month])
        value=sum(q*b[a][1] for q,a in zip(qty,ASSETS))
        eq=cash+value;exposure+=value/eq
        if day==days[-1]: turn+=value/eq;eq-=value*cost
        peak=max(peak,eq);dd=max(dd,1-eq/peak);last=month
    return dict(cagr=100*(eq**(1/(end-start+1))-1),dd=100*dd,exposure=100*exposure/len(days),turnover=turn/(end-start+1))


def run():
    digest=hashlib.sha256()
    for p in [Path(__file__),*(ROOT/x for x in INPUTS)]:
        digest.update(hashlib.sha256(p.read_bytes()).digest())
    key=digest.hexdigest()
    if OUT.exists():
        saved=json.loads(OUT.read_text())
        if saved['key']!=key: raise ValueError('Inputs or experiment changed; register a new version')
        return saved
    bars,rf=load()
    targets=features(bars,Trend)
    rows={}
    for start,end in ((2008,2013),(2014,2019),(2008,2019)):
        for fee in (.001,.005):
            ranked={m:evaluate(bars,rf,targets,start,end,m,fee) for m in ('trend','matched','passive','bills')}
            rows[f'{start}-{end}/{fee}']=dict(sorted(ranked.items(),key=lambda x:-x[1]['cagr']))
    passed=all(rows[k]['trend']['cagr']>rows[k]['matched']['cagr']+.5 for k in ('2008-2013/0.005','2014-2019/0.005'))
    full=rows['2008-2019/0.005']
    result=dict(key=key,status='advance to research review' if passed and full['trend']['dd']<=full['matched']['dd'] else 'reject',ranked=rows)
    with OUT.open('x') as f: json.dump(result,f,indent=2)
    return result

if __name__=='__main__': print(json.dumps(run(),indent=1))
