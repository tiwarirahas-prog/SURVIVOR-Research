"""Offline only. Run from project root with -B. No broker, API, or account access."""
import csv, json, math, random, statistics as st, hashlib, re, sys, time, bisect
from collections import defaultdict
from datetime import date, datetime, timedelta, UTC
from pathlib import Path
import structural_inputs as inp
from research_runner import digest
END=date(2026,8,1)
STOP=date(2026,7,31)
START=date(2021,5,1)
EV=date(2022,1,1)
ONE=timedelta(days=1)
BASE='STRUCTURAL_ALPHA_'
OUT=Path('reports/structural_v2.json')
CFG=Path(BASE+'FREEZE.json')
MAN='backups/s79-stable-20261208T203354476201Z/manifest.json'
BTC=['BTCUSD_COINBASE_4H_2021_2025.csv','BTCUSD_COINBASE_4H_2026_JAN_JUL.csv']
ETH=['ETHUSD_COINBASE_4H_2021_2026_JUL.csv']
BILL='development_cache/DGS1MO_2019-12-31_2026-08-01.csv'
Q=str(inp.path.as_posix())
SAFE=['shared_simulation.py','trial_risk.py','SURVIVOR_OFFLINE.cmd']
def check(x,msg='integrity'):
    if not x: raise ValueError(msg)
def sha(f): return digest(Path(f))
def pins():
    m=json.loads(Path(MAN).read_bytes())['files']
    pins={k:m[k] for k in BTC+ETH+[BILL]+SAFE[1:]}
    pins[Q]='81b3956f6b218627c94c1689fbf8f6b27756b29c6829ca03be036bef4ac0c7cf'
    pins[SAFE[0]]='25374bafb5cb829e9443ce85bfb08961b453967389a71fcb206240d445de737d'
    for f,h in pins.items():check(sha(f)==h,f)
    return pins
def bar(row):
    o,h,l,c,div=row
    check(0<l<=min(o,c)<=max(o,c)<=h<math.inf and 0<=div<math.inf,'OHLC')
    return row
def valid(days,grid):
    check(list(days)==list(grid) and days[-1]<END,'session or holdout')
def read():
    pins()
    rates={}
    with open(BILL) as f:
        for r in csv.DictReader(f):
            d=date.fromisoformat(r['date'])
            check(d<END and (not rates or d>next(reversed(rates))))
            rates[d]=float(r['annual_yield_pct'])/100
    dates=list(rates)
    daily={}
    for i in range((STOP-date(2021,1,1)).days):
        d=date(2021,1,1)+ONE*i
        prev=dates[bisect.bisect_left(dates,d)-1]
        check(0<(d-prev).days<=7)
        daily[d]=rates[prev]/365
    coins=[]
    for files in [BTC,ETH]:
        days=defaultdict(list)
        t=1608019200
        for file in files:
            with open(file) as f:
                for r in csv.DictReader(f):
                    check(int(r['timestamp'])==t and t+14400<=inp.stamp(END))
                    d=datetime.fromtimestamp(t,UTC).date()
                    days[d].append(bar([float(r[k]) for k in ('open','high','low','close')]+[0]))
                    t+=14400
        check(len(days.pop(date(2020,12,15)))==4)
        grid=[date(2020,12,16)+i*ONE for i in range((END-date(2020,12,16)).days)]
        valid(list(days),grid)
        check(all(len(v)==6 for v in days.values()))
        coins.append([[v[0][0],max(x[1] for x in v),min(x[2] for x in v),v[-1][3],0] for v in days.values()])
    rows=json.loads(Path(Q).read_bytes())['rows']
    cal=inp.sessions()
    valid([date.fromisoformat(r[0]) for r in rows],cal)
    check(all(tuple(r[1:3])==times for r,times in zip(rows,cal.values())))
    return {'D':(grid,coins),'E':(list(cal),[[bar(r[3:]) for r in rows]])},daily

def signals(rows,key,args):
    c=[r[3] for r in rows]
    tr=[max(h-l,abs(h-c[i-1]),abs(l-c[i-1])) if i else h-l for i,(_,h,l,_,_) in enumerate(rows)]
    flags=[]
    for i,(_,h,l,x,_) in enumerate(rows):
        if key=='E':
            s=(x-l)/(h-l) if h>l else None
            flags.append(0 if s is None else 1 if s<=args[0] else -1 if s>=args[1] else 0)
        else:
            n,k,hold=args
            flags.append(int(i>=max(n-1,24) and x>st.mean(c[i-n+1:i+1]) and x>c[i-1]
                and c[i-4]-c[i-1]>k*st.mean(tr[i-23:i-3])))
    return flags

def schedule(flags,start,last,delay,hold):
    orders={};active=False;entry=-1;locked=-1
    for i in range(start,last):
        if i<locked:continue
        if active and ((hold and i-entry+1>=hold) or (not hold and flags[i]<0)):
            locked=i+delay;orders[locked]=0;active=False
        elif not active and flags[i]==1:
            locked=entry=i+delay;orders[entry]=1;active=True
    return {i:v for i,v in orders.items() if i<last}

def trade(cash,q,p,w,f):
    check(0<=w<=1 and p>0 and cash>=0 and q>=0 and 0<=f<1,'bad trade')
    old=q*p
    delta=(w*(cash+old)-old)/(1+w*f if w*(cash+old)>=old else 1-w*f)
    cost=abs(delta)*f
    after=cash-delta-cost
    check(after>=-1e-12 and old+delta>=-1e-12)
    return max(0,after),max(0,(old+delta)/p),abs(delta),cost

def action(q,split,div):
    check(split>0 and div>=0)
    return q*split,q*div

def leg(days,rows,start,end,orders,f,rates,credit=True):
    cash=1.;q=0.;due=defaultdict(float);trades=[];records=[];entry=None
    for i in range(start,end+1):
        d=days[i];o,h,l,c,div=rows[i]
        interest=0.
        if i>start and credit:
            day=days[i-1]
            while day<d:
                inc=cash*rates[day];cash+=inc;interest+=inc;day+=ONE
        q,amount=action(q,1,div)
        if amount:due[i+30]+=amount
        cash+=due.pop(i,0)
        if q and entry:entry[3]+=amount
        vol=fee=0.
        w=0 if i==end else orders.get(i)
        if w is not None:
            cash,q,vol,fee=trade(cash,q,o,w,f)
            if w==1 and entry is None and q:entry=[i,vol+fee,q,0.]
            if w==0 and entry:
                j,cost,units,pay=entry
                trades.append([str(days[j]),str(d),(d-days[j]).days,(units*o*(1-f)+pay)/cost-1,units*o*(1-f)+pay-cost])
                entry=None
        val=q*c
        nav=cash+val+sum(due.values())
        check(nav>0 and cash>=0 and 0<=val<=nav)
        records.append((nav,val,vol,fee,interest))
    return records,trades

def portfolio(days,assets,start,end,plans,bp,rates,credit=True):
    legs=[leg(days,a,start,end,p,bp/10000,rates,credit) for a,p in zip(assets,plans,strict=True)]
    data=[tuple(map(st.mean,zip(*v))) for v in zip(*(r for r,t in legs))]
    ts=sorted([[*t[:4],t[4]/len(legs),k] for k,(_,tr) in enumerate(legs) for t in tr],key=lambda t:t[1])
    return data,ts

def ratio(a,b):return a/b if b>1e-14 else None
def prod(r):return math.prod(1+x for x in r)-1
def changes(rows):
    return [r[0]/(rows[i-1][0] if i else 1)-1 for i,r in enumerate(rows)]
def group(ds,r,fmt):
    v=defaultdict(list)
    for d,x in zip(ds,r):v[d.strftime(fmt)].append(x)
    return {k:prod(x) for k,x in v.items()}
def stats(ds,rows,rf,control,annual):
    r=changes(rows);n=len(ds);years=(ds[-1]-ds[0]).days/365.2425
    cg=rows[-1][0]**(1/years)-1
    peak=1.;dd=0.;high=ds[0];uw=0
    for d,(v,*_) in zip(ds,rows):
        if v>=peak:peak=v;high=d
        dd=max(dd,1-v/peak);uw=max(uw,(d-high).days)
    ex=[a-b for a,b in zip(r,rf)]
    active=[a-b for a,b in zip(r,control)]
    def ir(x):return ratio(st.mean(x)*math.sqrt(annual),st.stdev(x))
    return dict(cagr=cg,vol=st.stdev(r)*math.sqrt(annual),sharpe=ir(ex),information=ir(active),
        sortino=ratio(st.mean(ex)*math.sqrt(annual),math.sqrt(st.mean(min(0,x)**2 for x in ex))),
        calmar=ratio(cg,dd),dd=dd,underwater_days=uw,
        exposure=st.mean(x[1]/x[0] for x in rows[:-1]),
        turnover=sum(x[2]/(rows[i-1][0] if i else 1) for i,x in enumerate(rows))/years,
        cost=sum(x[3] for x in rows),interest=sum(x[4] for x in rows),
        worst_day=min(r),worst_week=min(group(ds,r,'%G-%V').values()),worst_month=min(group(ds,r,'%Y-%m').values()),
        es5=st.mean(sorted(r)[:math.ceil(n*.05)]),annual=group(ds,r,'%Y'))
def trades(ts):
    r=[t[3] for t in ts];wins=[x for x in r if x>0];loss=[x for x in r if x<0]
    streak=longest=0
    for x in r:
        streak=streak+1 if x<0 else 0; longest=max(longest,streak)
    avg=lambda x:st.mean(x) if x else None
    return dict(count=len(r),days=avg([t[2] for t in ts]),win_rate=ratio(len(wins),len(r)),
        avg_win=avg(wins),avg_loss=avg(loss),pf=ratio(sum(wins),-sum(loss)),expectancy=avg(r),loss_streak=longest,
        largest3_share=ratio(sum(sorted(wins)[-3:]),sum(wins)),
        leg_trading_pnl={k:sum(t[4] for t in ts if t[-1]==k) for k in set(t[-1] for t in ts)})

PARAM={'D':(100,2.5,5),'E':(.1,.5)}
def cases(k):
    p=PARAM[k]
    yield 'gross',p,0,1,True
    for bp in [15,25,30,50]:yield str(bp),p,bp,1,True
    yield 'delay',p,30,2,True
    yield 'no_yield',p,30,1,False
    for j,x in enumerate(p):
        for pct in [80,120]:
            v=list(p);v[j]=round(x*pct/100) if type(x)==int else x*pct/100
            yield f'p{j}_{pct}',tuple(v),30,1,True

def bootstrap(a,b,annual):
    x=[math.log1p(i)-math.log1p(j) for i,j in zip(a,b)]
    n=len(x);L=21 if annual==252 else 30
    rng=random.Random(42)
    cum=[0.]
    for v in x+x[:L]:cum.append(cum[-1]+v)
    k,rem=divmod(n,L)
    block=[cum[i+L]-cum[i] for i in range(n)]
    obs=sum(x);vals=[]
    for _ in range(10000):
        j=rng.randrange(n)
        vals.append(sum(block[rng.randrange(n)] for _ in range(k))+cum[j+rem]-cum[j])
    vals.sort()
    return dict(block=L,complete_blocks=k,annual_log_gap=obs*annual/n,lower95=vals[499]*annual/n,
        lower_family=vals[124]*annual/n,p=(1+sum(v>=2*obs for v in vals))/10001)

def diagnostics(days,assets,start,ds,s,b,p):
    m=defaultdict(list)
    for j,d in enumerate(ds):
        i=start+j
        if i<100: continue
        trend=st.mean(a[i-1][3]/a[i-100][3]-1 for a in assets)
        vol=st.mean(st.stdev([math.log(a[z][3]/a[z-1][3]) for z in range(i-20,i)]) for a in assets)
        labels=['bull' if trend>.1 else 'bear' if trend<-.1 else 'sideways']
        if vol>(.04 if len(assets)==2 else .02):labels.append('high_vol')
        if j<len(ds)-1 and all(a[i][3]/a[i-1][3]<=-.05 for a in assets):labels.append('crash')
        for tag in labels:m[tag].append(j)
    def report(idx):
        return dict(n=len(idx),**{name:prod(r[j] for j in idx) for name,r in [('signal',s),('bills',b),('passive',p)]})
    out={tag:report(idx) for tag,idx in m.items()}
    out['omit_year']={y:report([i for i,d in enumerate(ds) if d.year!=y]) for y in sorted(set(d.year for d in ds))}
    out['rolling']=[]
    for i in range(63,len(ds)+1):
        v=1.;peak=1.;dd=0.
        for x in s[i-63:i]:
            v*=1+x;peak=max(peak,v);dd=max(dd,1-v/peak)
        out['rolling'].append([str(ds[i-1]),dd,prod(s[i-63:i])-prod(p[i-63:i]),prod(s[i-63:i])-prod(b[i-63:i])])
    return out

def evaluate(k,market,rates):
    days,assets=market
    annual=365 if k=='D' else 252
    start=bisect.bisect_left(days,START);cut=bisect.bisect_left(days,EV);end=len(days)-1
    check(days[end]==STOP)
    def plans(args,delay):
        return [schedule(signals(a,k,args),start,end,delay,args[2] if k=='D' else None) for a in assets]
    def weight(plan):
        w=0;total=0
        for i in range(start,cut):
            w=plan.get(i,w);total+=w
        return total/(cut-start)
    weights=[weight(p) for p in plans(PARAM[k],1)]
    out=dict(weights=weights,scenarios={},inference={})
    for label,args,bp,delay,credit in cases(k):
        # Separate, flat starts. Only decisions made within the split are eligible.
        for phase,lo,hi in [('evaluation',cut,end),('discovery',start,cut-1)]:
            if phase=='discovery' and label!='30':continue
            ds=days[lo:hi+1]
            orders=[schedule(signals(a,k,args),lo,hi,delay,args[2] if k=='D' else None) for a in assets]
            pas=[{i:w for i in range(lo,hi) if i==lo or days[i].month!=days[i-1].month} for w in weights]
            arms={'signal':orders,'passive':pas,'buy_hold':[{lo:1} for a in assets],
                  'bills':[{} for a in assets],'zero':[{} for a in assets]}
            series={};returns={}
            for name,plan in arms.items():
                rows,ts=portfolio(days,assets,lo,hi,plan,bp,rates,credit if name=='signal' else name!='zero')
                series[name]=rows;returns[name]=changes(rows)
                if name=='signal':fills=ts
            result={name:stats(ds,rows,returns['bills'],returns['passive'],annual) for name,rows in series.items()}
            s=result['signal'];s.update(trades(fills))
            result.update(args=args,bp=bp,delay=delay,start=str(ds[0]),end=str(ds[-1]),
                mismatch=s['exposure']-result['passive']['exposure'],
                gaps={name:s['cagr']-result[name]['cagr'] for name in ['bills','passive','buy_hold']})
            if phase=='discovery':out[phase]=result;continue
            out['scenarios'][label]=result
            if label=='30':
                out['trades']=fills
                out['daily']=[[str(d),*[series[name][i][0] for name in arms],*series['signal'][i][1:]] for i,d in enumerate(ds)]
                out['inference']={name:bootstrap(returns['signal'],returns[name],annual) for name in ('bills','passive')}
                out['diagnostics']=diagnostics(days,assets,lo,ds,returns['signal'],returns['bills'],returns['passive'])
                out['segments']={tag:{name:prod(x for d,x in zip(ds,r) if y1<=d.year<=y2) for name,r in returns.items()}
                    for tag,y1,y2 in [('validation',2022,2023),('internal',2024,2026)]}
                out['tail']={shock:max(r[1]/r[0] for r in series['signal'])*shock for shock in (.3,.6)}
                out['gap'] = min([0]+[min(a[i][0]/a[i-1][3]-1 for i in range(days.index(date.fromisoformat(t[0]))+1,days.index(date.fromisoformat(t[1]))+1)) for t in fills for a in [assets[t[-1]]]])
    return out

def verdict(results):
    tests=sorted([(v['p'],k,b) for k,r in results.items() for b,v in r['inference'].items()])
    adj=0
    for i,(p,k,b) in enumerate(tests):
        adj=max(adj,min(1,p*(len(tests)-i)))
        results[k]['inference'][b]['holm']=adj
    for k,r in results.items():
        cases0=r['scenarios'];main=cases0['30'];s=main['signal']
        def wins(x):return min(x['gaps'][b] for b in ('bills','passive'))>0
        def leads(x):return x['signal']>max(x['bills'],x['passive'])
        tests0={label:wins(v) for label,v in cases0.items() if label not in ['gross','no_yield']}
        tests0.update(sharpe=(s['sharpe'] or 0)>1,drawdown=s['dd']<.5*main['buy_hold']['dd'],
            comparable=abs(main['mismatch'])<=.05,statistics=all(v['holm']<.05 and v['lower_family']>0 for v in r['inference'].values()),
            segments=all(map(leads,r['segments'].values())),years=all(map(leads,r['diagnostics']['omit_year'].values())),
            winners=(s['largest3_share'] or 1)<.5,sample=s['count']>=100)
        r['gates']=tests0
        r['failed']=[n for n,v in tests0.items() if not v]
        r['drag']={l:cases0['gross']['signal']['cagr']-cases0[l]['signal']['cagr'] for l in ['15','25','30','50']}
        r['configurations']=len(cases0)+1
        r['signal_merit']='SUPPORTED' if all(tests0[t] for t in ('statistics','comparable','segments','30')) else 'INCONCLUSIVE'
        r['economic_merit']='REJECTED' if not all(tests0[t] for t in ('15','25','30','50','delay')) else 'INCONCLUSIVE' if r['failed'] else 'SUPPORTED'
        r['deployment']='NOT QUALIFIED'

def synthetic():
    passed=[]
    def ok(name,x):check(x,name);passed.append(name)
    def reject(name,fn):
        try:fn()
        except ValueError:passed.append(name);return
        raise AssertionError(name)
    ds=[date(2021,1,1)+ONE*i for i in range(40)]
    zero=dict.fromkeys(ds,0)
    def run(seq,orders,fee=0,r=zero):
        return leg(ds,[[v]*4+[0] for v in seq],0,len(seq)-1,orders,fee,r)[0]
    ok('flat',run([1,2],{})[-1][0]==1)
    ok('constant',run([1,1],{0:1})[-1][0]==1)
    ok('rise',run([1,2],{0:1})[-1][0]==2)
    ok('fall',run([2,1],{0:1})[-1][0]==.5)
    r=run([1,1,1],{0:1},.01)
    ok('entry',math.isclose(r[0][0],1/1.01))
    ok('exit',math.isclose(r[-1][0],.99/1.01))
    a,q,v,c=trade(0,1,1,0,.01)
    ok('rotation',math.isclose(trade(a,0,2,1,.01)[1]*2,.99/1.01))
    r=run([1,2,1],{0:.5})
    ok('drift',r[1][1]/r[1][0]==2/3)
    ok('no trade',r[1][2]==0)
    ok('carry',math.isclose(run([1,1,1],{},0,dict.fromkeys(ds,.01))[-1][0],1.0201))
    reject('gap in calendar',lambda:valid(ds[1:],ds))
    reject('duplicate',lambda:valid(ds+[ds[-1]],ds))
    reject('overweight',lambda:trade(1,0,1,1.1,0))
    reject('short',lambda:trade(1,0,1,-.1,0))
    reject('invalid price',lambda:bar([2,1,1,1,0]))
    ok('split',action(3,2,.5)==(6,1.5))
    rows=[[10]*4+[0] for _ in ds];rows[2]=[9]*4+[1]
    r,t=leg(ds,rows,0,39,{0:1,2:0},0,zero)
    ok('ex entitlement',r[2][0]==1 and t[0][3]==0)
    ok('no ex entry dividend',leg(ds,rows,0,39,{2:1,3:0},0,zero)[0][2][0]==1)
    ok('shift',schedule([1,-1,0,0,0],0,4,1,None)=={1:1,2:0})
    ok('delay',schedule([1,-1,-1,0,0,0],0,5,2,None)=={2:1,4:0})
    ok('five bars',schedule([1]*10,0,9,1,5)=={1:1,6:0,7:1})
    ok('gap exit',run([10,6,10],{0:1,1:0})[-1][0]<.61)
    for k,p in PARAM.items():
        rows=[[10,11,9,10,0] for _ in range(140)]
        flags=signals(rows,k,p)
        ok(k+' prefix',signals(rows[:125],k,p)==flags[:125])
        rows[125]=[1,2,1,1,0]
        ok(k+' future',signals(rows,k,p)[:125]==flags[:125])
    reject('holdout',lambda:valid([END],[END]))
    ok('undefined IBS',signals([[1,1,1,1,0]],'E',PARAM['E'])==[0])
    ok('bootstrap null',bootstrap([0.]*100,[0.]*100,252)['p']==1)
    return passed

def freeze():
    pins0=pins()
    for f in [MAN,'structural_inputs.py','structural_lab.py','research_runner.py','development_update.py',BASE+'LAB_V2.md',BASE+'DATA_ADMISSION.md',BASE+'VALIDATION.md',BASE+'D.md',BASE+'E.md']:
        pins0[f]=sha(f)
    return pins0

def main():
    begin=time.monotonic()
    cmd=sys.argv[1]
    if cmd=='test':
        print('synthetic',len(synthetic()))
        markets,rates=read()
        for k,(ds,assets) in markets.items():print(k,len(ds),ds[0],ds[-1],len(assets))
        return
    check(cmd in ('freeze','check','run') and not OUT.exists())
    frozen=freeze()
    if cmd=='freeze':
        with CFG.open('x') as f:json.dump(frozen,f,indent=2)
        print(sha(CFG));return
    check(sha(CFG)==sys.argv[2] and json.loads(CFG.read_bytes())==frozen)
    check(all(re.fullmatch('[0-9a-f]{64}',v) for v in frozen.values()))
    tests=synthetic();markets,rates=read()
    print('verified',len(frozen),'synthetic',len(tests))
    if cmd=='check':return
    results={k:evaluate(k,markets[k],rates) for k in PARAM}
    verdict(results)
    check(freeze()==frozen)
    with OUT.open('x') as f:
        json.dump(dict(seconds=time.monotonic()-begin,tests=tests,freeze=sha(CFG),results=results),f,allow_nan=False)
    print(sha(OUT))
if __name__=='__main__':main()
