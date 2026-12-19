"""E66 offline ETF diagnostics, no orders or simulator configuration."""
import csv
import json
import math
import statistics
from datetime import date, timedelta
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SECTORS='XLB XLE XLF XLI XLK XLP XLU XLV XLY'.split()


def inputs():
    bars={}
    with (ROOT/'etf_prices_1999_2019.csv').open() as f:
        for r in csv.DictReader(f):
            k=r['date']; a=r['symbol']
            factor=float(r['adjclose'])/float(r['close'])
            row=tuple(float(r[v])*factor for v in ('open','high','low','close'))
            day=bars.setdefault(k,{})
            assert a not in day and min(row)>0
            day[a]=row
    assert all(set(b)==set(SECTORS+['SPY']) for b in bars.values())
    ends={}
    for k in sorted(bars): ends[k[:7]]=k
    months=sorted(ends)
    picks={}
    for i in range(14,len(months)):
        past,latest=(bars[ends[months[i-j]]] for j in (14,2))
        gains={a:latest[a][3]/past[a][3]-1 for a in SECTORS}
        winner=max(gains,key=gains.get)
        picks[months[i]]=winner if gains[winner]>0 else None
    return bars,picks


def stats(equity,years,drawdown,exposure,turnover):
    return dict(cagr=100*(equity**(1/years)-1),net=100*(equity-1),dd_pct=100*drawdown,
                mean_exposure_pct=100*statistics.mean(exposure),one_way_notional_per_year=turnover/years)


def panel(bars,picks,days,mode,fee,sleeve):
    cash=peak=1.; dd=turnover=0.; positions={}; weights=[]; last=''
    for day in days:
        b=bars[day]; month=day[:7]
        if month!=last and (mode!='SPY' or not positions or sleeve<1):
            winner=picks[month]
            assets={'rotation':[winner] if winner else [],'equal':SECTORS,'SPY':['SPY'],
                    'signal_matched_SPY':['SPY'] if winner else []}[mode]
            w={a:sleeve/len(assets) for a in assets}
            values={a:q*b[a][0] for a,q in positions.items()}
            before=cash+sum(values.values())
            after=before
            for _ in range(12):
                notional=sum(abs(w.get(a,0)*after-values.get(a,0)) for a in set(w)|set(values))
                after=before-fee*notional
            cash=after*(1-sum(w.values()))
            positions={a:after*v/b[a][0] for a,v in w.items()}
            turnover+=notional/before
        last=month
        market=sum(q*b[a][3] for a,q in positions.items())
        equity=cash+market
        weights.append(market/equity)
        if day==days[-1]:
            turnover+=market/equity
            equity-=market*fee
        peak=max(peak,equity); dd=max(dd,1-equity/peak)
    return stats(equity,int(days[-1][:4])-int(days[0][:4])+1,dd,weights,turnover)


def shadow(bars,picks,days,*,enforce_review=True):
    # USD normalized to one. Daily stop/guard path: opening gap, low, close.
    cash=peak=eq=1.; dd=turn=0.; holding=None; qty=basis=stop=0.
    pnl=[]; cooldown=date.min; halted=False; review=False; review_date=None
    last=''; streak=0; stops=0; weights=[]; fee=.005
    def close(price,day):
        nonlocal cash,qty,holding,turn,review,streak,cooldown,review_date
        gross=qty*price
        turn+=gross/(cash+gross)
        cash+=gross*(1-fee)
        profit=gross*(1-fee)-basis
        pnl.append(profit)
        streak=streak+1 if profit<0 else 0
        if streak==3:
            cooldown=date.fromisoformat(day)+timedelta(days=3)
            streak=0
        if len(pnl)>=30 and sum(pnl[-30:])<0 and not review:
            review=True; review_date=day
        qty=0.; holding=None
    for day in days:
        b=bars[day]; month=day[:7]; ref=eq
        desired=picks[month]; daily=False
        if holding:
            o=b[holding][0]; eq=cash+qty*o*(1-fee)
            peak=max(peak,eq); daily=eq<=.99*ref; halted |= eq<=.95*peak
            if o<=stop or daily or halted or (month!=last and desired!=holding):
                stops+=int(o<=stop)
                close(o,day)
        if month!=last and desired and not holding and not (daily or halted or (review and enforce_review)) and date.fromisoformat(day)>=cooldown:
            p=b[desired][0]; q=.03*cash/p; entry=q*p*(1+fee); barrier=.95*p
            assert entry-q*barrier*(1-fee)<=.0025*cash
            assert entry-q*p*.70*.99<=.01*cash and entry<=.05*cash
            holding=desired;qty=q;basis=entry;stop=barrier
            turn+=q*p/cash;cash-=entry
        if holding:
            o,_,low,c=b[holding]
            barrier=max(stop,(ref*.99-cash)/(qty*(1-fee)),(peak*.95-cash)/(qty*(1-fee)))
            if low<=barrier:
                fill=min(o,barrier)
                eq=cash+qty*fill*(1-fee)
                halted |= eq<=peak*.95+1e-12
                stops+=int(barrier==stop)
                close(fill,day)
        market=qty*b[holding][3] if holding else 0.
        eq=cash+market*(1-fee)
        weights.append(market/eq); peak=max(peak,eq);dd=max(dd,1-eq/peak)
        halted |= eq<=.95*peak
        if day==days[-1] and holding: close(b[holding][3],day)
        last=month
    return dict(**stats(eq,int(days[-1][:4])-int(days[0][:4])+1,dd,weights,turn),
                closes=len(pnl),stops=stops,review=review_date,halt=halted)


def run():
    bars,picks=inputs()
    rf=json.loads((ROOT/'etf_bill_2001_2019.json').read_text())
    result={}
    for lo,hi in [(2001,2019),(2001,2009),(2010,2019)]:
        days=sorted(d for d in bars if lo<=int(d[:4])<=hi)
        report={}
        for mode in ('rotation','equal','SPY','signal_matched_SPY'):
            for fee in (0,.001,.005):
                for sleeve in (1,.03):
                    report[f'{mode}/{fee}/{sleeve}']=panel(bars,picks,days,mode,fee,sleeve)
        bill=peak=1.;dd=0.
        for k,v in sorted(rf.items()):
            if lo<=int(k[:4])<=hi:
                bill*=1+v; peak=max(peak,bill); dd=max(dd,1-bill/peak)
        report['bill']=stats(bill,hi-lo+1,dd,[0],0)
        report['cash']=stats(1,hi-lo+1,0,[0],0)
        report['shadow']=shadow(bars,picks,days)
        result[f'{lo}-{hi}']=report
    return result


if __name__=='__main__': print(json.dumps(run(),indent=2))
