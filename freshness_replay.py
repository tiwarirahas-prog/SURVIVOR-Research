"""F68 offline validation. Uses only registered, complete development months."""
import csv
import json
import math
import statistics
from bisect import bisect_left
from datetime import date,timedelta
import research_batch as base
import development_update as feed


class Hybrid:
    def fit(self,completed):
        # Pool all three assets. Each label is fully realized before this decision.
        pairs=[(completed[i][a]/completed[i-12][a]-1,completed[i+1][a]/completed[i][a]-1)
               for i in range(12,len(completed)-1) for a in range(3)]
        self.weights=[0.]*3
        if len(pairs)<36: return
        xs,ys=zip(*pairs)
        xbar=statistics.mean(xs); ybar=statistics.mean(ys); scale=statistics.pstdev(xs)
        if not scale: return
        slope=sum((x-xbar)/scale*(y-ybar) for x,y in pairs)/(len(xs)+1)
        for a in range(3):
            x=completed[-1][a]/completed[-13][a]-1
            self.weights[a]=float(x>0 and ybar+slope*(x-xbar)/scale>0)/3


def inputs():
    bars,_=base.load()
    anchor='2019-12-31'
    calendars=[]
    for a in base.ASSETS:
        rows=[]
        for path in feed.chunks(a):
            with path.open() as f: rows.extend(csv.DictReader(f))
        days=[r['date'] for r in rows]
        if days!=sorted(set(days)) or days[0]!=anchor or days[-1]!='2026-07-31':
            raise ValueError('Invalid development coverage')
        calendars.append(days)
        ratio=bars[anchor][a][1]/float(rows[0]['adjclose'])
        for r in rows[1:]:
            bars.setdefault(r['date'],{})[a]=(float(r['adjopen'])*ratio,float(r['adjclose'])*ratio)
    if not all(x==calendars[0] for x in calendars): raise ValueError('Unaligned sessions')
    rates={}
    for path in feed.chunks('DGS1MO'):
        with path.open() as f:
            rates.update({date.fromisoformat(r['date']):float(r['annual_yield_pct']) for r in csv.DictReader(f)})
    dates=sorted(rates); rf={}
    day=date(2020,1,1)
    while day<feed.BOUNDARY:
        prior=dates[bisect_left(dates,day)-1]
        if not timedelta(0)<day-prior<=timedelta(days=7): raise ValueError('Stale bill proxy')
        key=day.strftime('%Y%m');rf[key]=rf.get(key,1)*(1+rates[prior]/100/365)
        day+=timedelta(days=1)
    return bars,{k:v-1 for k,v in rf.items()}


def run():
    bars,rf=inputs()
    out={}
    for label,model in [('trend',base.Trend),('hybrid',Hybrid)]:
        targets=base.features(bars,model)
        for a,b in [(2020,2022),(2023,2025),(2026,2026),(2020,2026)]:
            for fee in (.001,.005):
                part={}
                for mode in ('trend','matched','passive','bills'):
                    m=base.evaluate(bars,rf,targets,a,b,mode,fee)
                    years=b-a+1-(5/12 if b==2026 else 0)
                    m['net']=100*((1+m['cagr']/100)**(b-a+1)-1)
                    m['cagr']=100*((1+m['net']/100)**(1/years)-1)
                    m['turnover']*= (b-a+1)/years
                    part[mode]=m
                out[f'{label}/{a}-{b}/{fee}']=part
    return out


if __name__=='__main__': print(json.dumps(run(),indent=1))
