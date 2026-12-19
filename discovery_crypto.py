"""Fixed, offline adapters for the two registered crypto spot research tracks."""
import csv
import datetime as dt
import json
import math
import sqlite3
from contextlib import closing
import statistics as stat
from pathlib import Path

import structural_lab as lab
from walk_forward_models import holm

D=dt.date
ONE=dt.timedelta(days=1)
START=D(2022,1,1)
END=D(2025,12,31)
SYMS=('BTCUSDT','ETHUSDT')
FUND='development_cache/discovery_funding_2021_2025.json'
FLOW='development_cache/signed_spot_flow_audit_2021_2026.sqlite'
INPUTS=[*lab.BTC[:1],*lab.ETH,lab.BILL,FUND,FLOW]
COINS=(lab.BTC[:1],lab.ETH)
def admission(track):
    manifest=json.loads(Path(lab.MAN).read_bytes())['files']
    refs=[*lab.BTC[:1],*lab.ETH,lab.BILL]
    pinned={f:lab.sha(f) for f in refs}
    lab.check(all(pinned[f]==manifest[f] for f in refs),'Changed S79 input')
    names=[Path(__file__).name,'structural_lab.py','walk_forward_models.py',{'A':FUND,'B':FLOW}[track]]
    if track=='A':
        names.append('discovery_funding.py')
    pinned.update({f:lab.sha(f) for f in names})
    return pinned

def inputs(track):
    days=[D(2021,1,1)+ONE*i for i in range((END-D(2021,1,1)).days+1)]
    begin=int(dt.datetime(2020,12,15,8,tzinfo=dt.UTC).timestamp())
    finish=int(dt.datetime(2026,1,1,tzinfo=dt.UTC).timestamp())
    assets=[]
    for files in COINS:
        hourly={}
        clock=begin
        for file in files:
            with open(file) as f:
                for record in csv.DictReader(f):
                    t=int(record['timestamp'])
                    lab.check(t<int(dt.datetime(2026,8,1,tzinfo=dt.UTC).timestamp()),'Wrong input cutoff')
                    if t>=finish:break
                    lab.check(t==clock,'Missing Coinbase interval')
                    clock+=14400
                    hourly[t]=lab.bar([float(record[k]) for k in ('open','high','low','close')]+[0.])
        lab.check(clock==finish,'Incomplete Coinbase coverage')
        bars=[]
        for d in days:
            t=int(dt.datetime.combine(d,dt.time(),dt.UTC).timestamp())
            a=[hourly[t+i*14400] for i in range(6)]
            bars.append([a[1][0],max(v[1] for v in a),min(v[2] for v in a),a[-1][3],0.])
        assets.append(bars)
    if track=='A':
        raw=json.loads(Path(FUND).read_bytes())['series']
        era=int(dt.datetime(2021,1,1,tzinfo=dt.UTC).timestamp())*1000
        features=[]
        for symbol in SYMS:
            values=raw[symbol]['rows']
            lab.check(len(values)==3*len(days),'Unexpected funding count')
            # Scheduled settlement timestamps can lag nominal slots by milliseconds.
            for i,(stamp,rate) in enumerate(values):
                lab.check(abs(stamp-(era+i*28800000))<=60000 and math.isfinite(float(rate)),'Funding cadence mismatch')
            features.append([stat.mean(float(x[1]) for x in values[i:i+3]) for i in range(0,len(values),3)])
    else:
        p=Path(FLOW).resolve()
        with closing(sqlite3.connect(p.as_uri()+'?immutable=1&mode=ro',uri=True)) as db:
            features=[]
            for s in SYMS:
                rows=db.execute('SELECT source_day,quote_volume,taker_buy_quote,proxy_utc_s FROM flow WHERE symbol=? AND source_day BETWEEN ? AND ? ORDER BY source_day',(s,str(days[0]),str(days[-1]))).fetchall()
                lab.check([r[0] for r in rows]==list(map(str,days)),'Missing flow day')
                result=[]
                for d,(_,v,b,t) in zip(days,rows,strict=True):
                    expect=int(dt.datetime.combine(d+2*ONE,dt.time(4),dt.UTC).timestamp())
                    lab.check(0<=b<=v<math.inf and v>0 and t==expect,'Unverified flow join')
                    result.append(b/v)
                features.append(result)
    with open(lab.BILL) as f:
        rates={D.fromisoformat(r['date']):float(r['annual_yield_pct'])/36500 for r in csv.DictReader(f)}
    import bisect
    marks=sorted(rates)
    rf={}
    for d in days:
        previous=marks[bisect.bisect_left(marks,d)-1]
        lab.check(0<(d-previous).days<=7,'Bill proxy stale')
        rf[d]=rates[previous]
    return days,assets,features,rf

def plans(track,days,assets,features,offset=2,threshold=None):
    out={name:[] for name in ('signal','baseline')}
    first=days.index(START)
    final=len(days)-1
    for a,f in zip(assets,features,strict=True):
        closes=[x[3] for x in a]
        for arm in out:
            orders={}
            entry=None
            if track=='A':
                duration=7
                cutoff=0 if threshold is None else threshold
            else:
                duration=5
                cutoff=.55 if threshold is None else threshold
            for i in range(first,final):
                # Forecast uses only day i and previous completed days.
                execute=i+offset
                if execute>=final:break
                if entry is not None:
                    if execute<entry:continue
                    elapsed=execute-entry
                    normalize=track=='A' and arm=='signal' and stat.mean(f[i-2:i+1])>=cutoff
                    if elapsed>=duration or normalize:
                        orders[execute]=0.
                        entry=None
                    continue
                if track=='A':
                    eligible=closes[i]>stat.mean(closes[i-99:i+1])
                    gate=stat.mean(f[i-2:i+1])<cutoff
                else:
                    # Prior 5-day range width vs its preceding 20 windows, then a close above all five highs.
                    def width(j):
                        return (max(x[1] for x in a[j-4:j+1])-min(x[2] for x in a[j-4:j+1]))/closes[j]
                    eligible=(width(i-1)<stat.median(width(j) for j in range(i-21,i-1))
                              and closes[i]>max(x[1] for x in a[i-5:i]))
                    gate=f[i]>=cutoff
                if eligible and (arm=='baseline' or gate):
                    orders[execute]=1.
                    entry=execute
            out[arm].append({str(days[k]):v for k,v in orders.items()})
    return out

def prepare(track):
    days,assets,features,_=inputs(track)
    thresholds=(-.00001,.00001) if track=='A' else (.53,.57)
    primary=plans(track,days,assets,features)
    dates={d for arm in primary['signal'] for d,v in arm.items() if v}
    lab.check(len(dates)>=12 and len({d[:4] for d in dates})>=3,
              f'Insufficient independent-time entry coverage ({len(dates)} unique dates)')
    return {'primary':primary,'delay':plans(track,days,assets,features,offset=3),
            'lower':plans(track,days,assets,features,threshold=thresholds[0]),
            'upper':plans(track,days,assets,features,threshold=thresholds[1]),
            'forecast_clock':'Completed UTC day D; earliest modeled executable is D+2, 04:00 UTC'}

def score(track,predictions,as_of):
    lab.check(D.fromisoformat(as_of)>END and D.fromisoformat(as_of)<D(2026,8,1),'Unelapsed or reserved outcome')
    days,assets,_,rf=inputs(track)
    first=days.index(START);last=len(days)-1
    ix={str(d):i for i,d in enumerate(days)}
    ds=days[first:]
    cases={}
    summaries={}
    for name,bp,key in [(str(bp),bp,'primary') for bp in (0,15,30,50,100)]+[(k,50,k) for k in ('delay','lower','upper')]:
        raw=predictions[key]
        plans0={arm:[{ix[d]:w for d,w in a.items()} for a in vv] for arm,vv in raw.items()}
        weights=[0.,0.]
        eq={}
        for i in range(first,last):
            old=sum(weights)
            for j,a in enumerate(plans0['signal']):
                weights[j]=a.get(i,weights[j])
            if old!=sum(weights):eq[i]=sum(weights)/2
        arms=plans0|{'matched':[eq,eq],'bills':[{},{}],'buy_hold':[{first:1.},{first:1.}]}
        paths={}; trades={}
        for arm,p in arms.items():
            r,t=lab.portfolio(days,assets,first,last,p,bp,rf)
            paths[arm]=r
            trades[arm]=t
        returns={arm:lab.changes(r) for arm,r in paths.items()}
        metrics={arm:lab.stats(ds,r,returns['bills'],returns['matched'],365) for arm,r in paths.items()}
        s=metrics['signal'];s.update(lab.trades(trades['signal']))
        s['entry_dates']=len({t[0] for t in trades['signal']})
        windows={}
        # Remove boundary-crossing holding intervals from both diagnostic folds.
        boundary='2024-01-01'
        crossing=[(t[0],t[1]) for arm in ('signal','baseline','matched') for t in trades[arm]
                  if t[0]<boundary<=t[1]]
        for tag,lo,hi in [('validation',2022,2023),('confirmation',2024,2025)]:
            windows[tag]={arm:lab.prod([r for d,r in zip(ds,rr) if lo<=d.year<=hi
                                         and not any(a<=str(d)<=b for a,b in crossing)])
                          for arm,rr in returns.items()}
        gaps={arm:10000*(s['cagr']-metrics[arm]['cagr']) for arm in ('baseline','bills','matched','buy_hold')}
        cases[name]=dict(metrics=metrics,excess_bp=gaps,windows=windows)
        if name=='50':
            summaries={'intervals':{arm:lab.bootstrap(returns['signal'],returns[arm],365)
                                    for arm in ('baseline','bills','matched')},
                       'fills':trades['signal']}
    tests={k:v for k,v in summaries['intervals'].items()}
    holm(tests)
    # Conservative Bonferroni accounts for up to six family comparisons (two tracks).
    for v in tests.values():v['programme_p']=min(1,6*v['p'])
    arms=('baseline','matched','bills')
    core=cases['50']
    reasons=[]
    if any(min(cases[k]['excess_bp'][a] for a in arms)<=0 for k in ('50','100','delay','lower','upper')):
        reasons.append('Nonpositive required base, stress, delayed or parameter-sensitivity excess')
    if any(w['signal']<=max(w[a] for a in arms) for w in core['windows'].values()):
        reasons.append('Chronological consistency failure')
    if abs(core['metrics']['signal']['exposure']-core['metrics']['matched']['exposure'])>5e-2:
        reasons.append('Actual mean exposure differs by over five percentage points')
    if core['metrics']['signal']['dd']>core['metrics']['matched']['dd']:
        reasons.append('Drawdown above matched passive')
    uncertainty=any(v['programme_p']>=.05 or v['lower95']<=0 for v in tests.values())
    episodes=0
    until=''
    for entry,exit_day,*_ in sorted(summaries['fills']):
        if entry>=until:
            episodes+=1
        until=max(until,exit_day)
    econ='REJECTED' if reasons else 'INCONCLUSIVE' if uncertainty else 'RESEARCH REVIEW'
    if uncertainty:reasons.append('Uncertainty and multiplicity gate failed')
    break_even={}
    for arm in arms:
        knots=[(x,cases[str(x)]['excess_bp'][arm]) for x in (0,15,30,50,100)]
        cross=next((x+(y-x)*g/(g-h) for (x,g),(y,h) in zip(knots,knots[1:]) if g>0>=h),None)
        break_even[arm]={'interpolated_bp':cross,'positive_gross':knots[0][1]>0}
    return dict(track=track,verdict=econ,reasons=reasons,cases=cases,break_even=break_even,nonoverlap_clusters=episodes,
                statistical='INCONCLUSIVE' if uncertainty else 'SUPPORTED',deployment='NOT QUALIFIED',**summaries)
