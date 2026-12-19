"""P65 registered development screens. Run locally with python -B pivot_study.py."""
import csv, json, math, statistics
from datetime import datetime, timezone
from unittest.mock import patch
from pathlib import Path
import shared_simulation as sim
import hourly_stop_replay as h
import hourly_study as cache
import v3_regime_research as v3
import v6_multiasset as v6
import survivor as v1

A=('BTC','ETH')
DAY=86400
def epoch(y,m=1,d=1):
    return int(datetime(y,m,d,tzinfo=timezone.utc).timestamp())

def prepare():
    btc,_=v6.btc_data()
    rows=dict(BTC=btc,ETH=v6.aligned(v1.load_csv(v6.ETH),btc))
    data={a:cache.load(folder,files) for a,folder,files in [
        ('BTC','cache_coinbase_hourly',[v3.BASE.name,v3.NEW.name]),
        ('ETH','cache_coinbase_eth_hourly',[v6.ETH.name])]}
    rules={}
    for mode in (*v3.MODES,'Monthly'):
        rules[mode]={}
        for a,r in rows.items():
            sig=v3.signals(r,mode) if mode!='Monthly' else None
            for i,b in enumerate(r):
                t=b[0]+sim.STEP
                if t<epoch(2021,7,4): continue
                table=rules[mode].setdefault(t,{})
                if sig:
                    z=sig[i]
                    table[a]=(z['buy'],not z['bull'],round(200*z['atr']))
                elif t%DAY==0 and datetime.fromtimestamp(t,timezone.utc).day==1:
                    trs=[]
                    for j in range(i-83,i+1,6):
                        group=r[j:j+6]
                        prev=r[j-1][4]
                        trs.append(max(prev,max(k[2] for k in group))-min(prev,min(k[3] for k in group)))
                    table[a]=(b[4]/r[i-540][4]-1,round(200*statistics.mean(trs)))
        if mode=='Monthly':
            for table in rules[mode].values():
                if table:
                    win=max(A,key=lambda a:table[a][0])
                    for a in A:
                        active=a==win and table[a][0]>0
                        table[a]=(active,not active,table[a][1])
    return data,rules

def replay(data,signals,start,end,arm):
    s=sim.initial(); m=h.Metrics(); pnl={a:[] for a in A}; weights=dict.fromkeys(A,0.)
    days=[]; ambiguous=0
    def sell(a,t,reason):
        p=s['positions'][a]; price=s['marks'][a]
        pnl[a].append(sim.proceeds(p['q'],price)-p['cost'])
        h.exit_position(s,m,a,price,t,reason)
    for t in range(start,end,3600):
        bars={a:data[a][t] for a in A}
        exits=set()
        if t%sim.STEP==0:
            s['pending'].clear()
            prior={a:data[a][t-3600][3] for a in A}
            s['marks']=prior
            for a,(buy,leave,dist) in signals[t].items():
                if leave: exits.add(a)
                if buy and not h.guarded(s) and t>=s['cooldown'] and a not in s['positions']:
                    p=prior[a]; limit=p*995//1000; q=s['equity']*sim.UNIT//(100*p)
                    order=dict(limit=limit,stop=limit-dist,q=q,cost=sim.debit(q,limit))
                    if 0<order['stop']<limit and not sim.veto(s,s['pending']|{a:order}): s['pending'][a]=order
        if t%DAY==0: s.update(daily=False,daystart=s['equity'])
        if s['positions'] or s['pending']:
            # Synchronized linear descent supplies an explicit joint ordering of crossings.
            levels={0.,1.}
            for a in A:
                o,_,lo,_=bars[a]
                p=s['pending'].get(a)
                if p and arm=='decline' and o>p['limit'] and lo<=p['stop']:
                    ambiguous+=1; del s['pending'][a]
                elif p and o>p['limit'] and lo<=p['stop']: ambiguous+=1
                for item in (p,s['positions'].get(a)):
                    if item and lo<o:
                        levels.update((o-k)/(o-lo) for k in (item['stop'],item['limit']) if lo<=k<=o)
            for level in [*sorted(levels),None]:
                prices={a:(b[3] if level is None else round(b[0]+level*(b[2]-b[0]))) for a,b in bars.items()}
                h.mark(s,m,prices)
                for a in sorted(list(s['positions'])):
                    if prices[a]<=s['positions'][a]['stop'] or h.guarded(s) or a in exits:
                        sell(a,t+3600,'exit')
                for a,p in sorted(list(s['pending'].items())):
                    if h.guarded(s) or t<s['cooldown'] or prices[a]<=p['stop']:
                        del s['pending'][a]
                    elif prices[a]<=p['limit']:
                        del s['pending'][a]
                        p=dict(p,cost=sim.debit(p['q'],prices[a]))
                        if not sim.veto(s,s['pending']|{a:p}):
                            s['cash']-=p['cost']; s['positions'][a]=p
                            h.mark(s,m,prices)
                exits.clear()
        for a,p in s['positions'].items():
            weights[a]+=p['q']*bars[a][3]/sim.UNIT/s['equity']
        if (t+3600)%DAY==0: days.append(s['equity'])
    profits=sum(pnl.values(),[]); losses=-sum(x for x in profits if x<0)
    daily=[b/a-1 for a,b in zip([1000000]+days,days)]
    sd=statistics.stdev(daily)
    return dict(net=100*(s['equity']/1000000-1),dd=100*m.dd,n=len(profits),pf=sum(x for x in profits if x>0)/losses if losses else None,
        expectancy_usd=statistics.mean(profits)/100 if profits else None,sharpe=math.sqrt(365)*statistics.mean(daily)/sd if sd else None,
        asset_pnl_usd={a:(sum(pnl[a])+(sim.proceeds(s['positions'][a]['q'],s['marks'][a])-s['positions'][a]['cost'] if a in s['positions'] else 0))/100 for a in A},
        closed={a:len(pnl[a]) for a in A},weights={a:w*3600/(end-start) for a,w in weights.items()},ambiguous=ambiguous,review=s['review'],halt=s['halt'])

def passive(data,start,end,w,cost):
    cash=1.; qty=dict.fromkeys(A,0.)
    for t in range(start,end,DAY):
        if t!=start and datetime.fromtimestamp(t,timezone.utc).day!=1: continue
        p={a:data[a][t][0] for a in A}
        equity=cash+sum(qty[a]*p[a] for a in A)
        for a in A:
            target=equity*w[a]/p[a]; change=(target-qty[a])*p[a]
            cash-=change+abs(change)*cost;qty[a]=target
    return 100*(cash+sum(qty[a]*data[a][end-3600][3]*(1-cost) for a in A)-1)

def industries():
    with (sim.ROOT/'industry_monthly_1988_2019.csv').open() as f:
        rows=list(csv.reader(f))[1:]
    dates=[int(r[0]) for r in rows]
    returns=[[float(x)/100 for x in r[1:]] for r in rows]
    assert len(set(dates))==384 and all(len(r)==10 and min(r)>-.99 for r in returns)
    out=[]
    for year in (1990,2000,2010):
        for cost in (.001,.005):
            for strategy in ('rotation','equal'):
                eq=peak=1.; dd=0.; held=[0.]*10
                for i,date in enumerate(dates):
                    if not year<=date//100<year+10: continue
                    score=[math.prod(1+r[j] for r in returns[i-13:i-1])-1 for j in range(10)]
                    win=score.index(max(score))
                    w=[.1 if strategy=='equal' else float(j==win and score[win]>0) for j in range(10)]
                    turn=sum(abs(a-b) for a,b in zip(held,w))
                    growth=1+sum(a*b for a,b in zip(w,returns[i]))
                    eq*= (1-turn*cost)*growth
                    held=[v*(1+r)/growth for v,r in zip(w,returns[i])]
                    if date==(year+9)*100+12: eq*=1-cost*sum(held)
                    peak=max(peak,eq); dd=max(dd,1-eq/peak)
                out.append([year,cost,strategy,100*(eq**.1-1),100*dd])
    return out

def run():
    data,rules=prepare(); results=[]
    bounds=[epoch(2021,7,4),epoch(2024),epoch(2026),cache.END]
    for mult in (1,2):
        def debit(q,p):
            den=sim.UNIT*10000**2
            return (q*p*(10000+10*mult)*(10000+40*mult)+den-1)//den
        def proceeds(q,p,remaining_pct=100,stress=False):
            k=mult*(2 if stress else 1)
            return q*p*remaining_pct*(10000-10*k)*(10000-40*k)//(100*sim.UNIT*10000**2)
        with patch.object(sim,'debit',debit),patch.object(sim,'proceeds',proceeds):
            for mode,sigs in rules.items():
                for arm in ('touch','decline'):
                    prev=None
                    for fold,(a,b) in enumerate([*zip(bounds,bounds[1:]),(bounds[0],bounds[-1])]):
                        r=replay(data,sigs,a,b,arm)
                        if fold in (1,2): r['passive_pct']=passive(data,a,b,prev,.005*mult)
                        prev=r['weights']
                        results.append(dict(mode=mode,arm=arm,mult=mult,fold=fold,**r))
    return dict(crypto=results,industry_cagr_dd=industries())

if __name__=='__main__': print(json.dumps(run(),indent=1))
