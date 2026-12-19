"""Queued factor diagnostics. No strategy replay."""
import datetime as dt
import math, random, statistics as st
from collections import defaultdict
from pathlib import Path
import discovery_crypto as source
import structural_lab as lab
NAMES=('funding','flow','relative','compression','downside')
H=(1,5,20)
def pins():
    return source.admission('A') | source.admission('B') | {f:lab.sha(f) for f in ('factor_review.py','FACTOR_FREEZE.md')}
def prepare():
    days,assets,f,_=source.inputs('A')
    _,_,flow,_=source.inputs('B')
    c=[[r[3] for r in a] for a in assets]; out=[]
    for j,a in enumerate(c):
        for i in range(25,len(a)):
            r=[math.log(a[k]/a[k-1]) for k in range(i-19,i+1)]
            mag=[abs(x) for x in r]
            out.append([j,i,a[i]/a[i-20]-1,st.mean(mag),-st.mean(f[j][i-2:i+1]),flow[j][i],
                        a[i]/a[i-20]-c[1-j][i]/c[1-j][i-20],-st.mean(mag[-5:])/max(1e-12,st.mean(mag)),
                        st.mean(-x for x in r)])
    # Signed downside-minus-upside requires magnitude asymmetry, not return direction.
    for row in out:
        j,i=row[:2];a=c[j]
        r=[math.log(a[k]/a[k-1]) for k in range(i-19,i+1)]
        row[-1]=st.mean(max(-x,0)**2-max(x,0)**2 for x in r)
    return out
def rank(x):
    v=sorted((x,i) for i,x in enumerate(x)); out=[0.]*len(v);i=0
    while i<len(v):
        j=i+1
        while j<len(v) and v[j][0]==v[i][0]:j+=1
        for k in range(i,j):out[v[k][1]]=(i+j-1)/2
        i=j
    return out
def ic(a,b):
    try:return st.correlation(rank(a),rank(b))
    except st.StatisticsError:return None
def infer(blocks):
    z=list(blocks.values()); n=len(z); k=sum(len(v) for v in z)
    s=[sum(v) for v in z];obs=sum(s)/k
    rng=random.Random(42);hits=0;boot=[]
    for _ in range(1999):
        hits+=sum(v*(1 if rng.getrandbits(1) else -1) for v in s)>=sum(s)
        ix=rng.choices(range(n),k=n)
        boot.append(sum(s[i] for i in ix)/sum(len(z[i]) for i in ix))
    boot.sort()
    return obs,(hits+1)/2000,[boot[49],boot[1949]],n
def score(rows,asof):
    lab.check(dt.date(2025,12,31)<dt.date.fromisoformat(asof)<dt.date(2026,8,1),'Unelapsed or reserved')
    ds,a,_,_=source.inputs('A'); last=len(ds)
    out=[]
    for lag in (2,3):
        for h in H:
            outcome=lambda j,i:a[j][i+lag+h][0]/a[j][i+lag][0]-1
            for k,name in enumerate(NAMES,4):
                blocks=defaultdict(list);raw=[[],[]]; xs=[];ys=[];years={};dates=set()
                for year in range(2022,2026):
                    yr=[]; yearstart=next(i for i,d in enumerate(ds) if d.year==year)
                    for asset in (0,1):
                        train=[r for r in rows if r[0]==asset and r[1]+lag+h<yearstart]
                        m,v,f=[st.median(r[col] for r in train) for col in (2,3,k)]
                        cell=lambda r:(r[2]>m,r[3]>v)
                        hist=defaultdict(list)
                        for r in train:hist[cell(r)].append(outcome(*r[:2]))
                        pools={key:st.mean(v) for key,v in hist.items()}
                        groups=defaultdict(list)
                        for r in rows:
                            j,i=r[:2];end=i+lag+h
                            if j!=asset or (i-yearstart)%h or end>=last or ds[i].year!=year or ds[end].year!=year:continue
                            y=outcome(j,i);g=int(r[k]>f)
                            if cell(r) not in pools:continue
                            xs.append(r[k]);ys.append(y);raw[g].append(y);dates.add(i)
                            groups[(i-yearstart)//60].append((g,y-pools[cell(r)]))
                        for period,values in groups.items():
                            # High-minus-low via paired group means within asset and time block.
                            lo=[x for g,x in values if not g];hi=[x for g,x in values if g]
                            if lo and hi:
                                d=st.mean(hi)-st.mean(lo);blocks[year,period].append(d);yr.append(d)
                    years[year]=st.mean(yr) if yr else None
                point,p,ci,n=infer(blocks) if blocks else (None,1,[None,None],0)
                out.append(dict(factor=name,horizon=h,lag=lag,ic=ic(xs,ys),conditional=[st.mean(g) if g else None for g in raw],
                            incremental=point,p_adjusted=min(1,p*30),ci=ci,clusters=n,dates=len(dates),years=years))
    for r in out:
        paired=next(x for x in out if x['lag']==3 and x['horizon']==r['horizon'] and x['factor']==r['factor'])
        def pass0(x):return x['p_adjusted']<.05 and x['ci'][0]>0 and all(v is not None and v>0 for v in x['years'].values())
        r['advance']=r['lag']==2 and pass0(r) and pass0(paired) and (r['conditional'][1] or 0)>.01
    return dict(verdict='RESEARCH REVIEW' if any(r['advance'] for r in out) else 'INCONCLUSIVE',comparisons=out,
                redundancy={n:{m:ic([r[i+4] for r in rows],[r[j+4] for r in rows]) for j,m in enumerate(NAMES[:i])}
                            for i,n in enumerate(NAMES)})
