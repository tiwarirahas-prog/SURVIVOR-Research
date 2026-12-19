"""FORTRESS: offline, paper research only. No network, orders or state writes."""
import csv, hashlib, math
from pathlib import Path
import survivor as v1
import v2_validation as v2
import v3_regime_research as v3
ROOT=Path(__file__).resolve().parent
GAP=.30
GAP_BUDGET=.01

class Fortress:
    def __init__(self, mult=1):
        self.e=v2.engine(mult)
        self.fee=self.e['FEE']; self.slip=self.e['SLIP']
        self.net=(1-self.slip)*(1-self.fee)
    def equity(self,s,p): return self.e['equity'](s,p)
    def mark(self,s,eq,peak=False):
        if peak: s['peak']=max(s['peak'],eq)
        s['ddmax']=max(s['ddmax'],1-eq/s['peak'])
        if eq<=s['peak']*(1-v1.DD)+1e-8: s['halt']=True
        if eq<=s['daystart']*(1-v1.DAILY)+1e-8: s['dayblocked']=True
    def step(self,s,b,sig):
        t,o,h,l,c,v=b
        if s['last'] is not None and t!=s['last']+v1.STEP: raise ValueError('Duplicate or gap in data')
        prevblock=s['dayblocked']
        if s['day']!=v1.date(t):
            s['day']=v1.date(t); s['daystart']=self.equity(s,s['last_close'] or o); s['dayblocked']=False
        cooling=s['cool']>0
        if cooling: s['cool']-=1
        self.mark(s,self.equity(s,o),True)
        exited=False
        if s['pos'] and (s['halt'] or prevblock or s['dayblocked'] or not s['last_bull'] or o<=s['pos']['stop']):
            why='account guard at open' if s['halt'] or prevblock or s['dayblocked'] else 'stop gap' if o<=s['pos']['stop'] else 'trend exit'
            self.e['sell'](s,o,t,why); exited=True
        if not exited and not s['pos'] and s['last_signal'] and not(s['halt'] or s['dayblocked'] or cooling or s['cool']):
            eq=self.equity(s,o); entry=o*(1+self.slip); stop=entry-2*s['last_atr']
            if 0<stop<o:
                costunit=entry*(1+self.fee)
                lossunit=costunit-stop*self.net
                gapunit=costunit-o*(1-GAP)*self.net
                q=min(eq*v1.RISK/lossunit,eq*v1.ALLOC/costunit,s['cash']/costunit,eq*GAP_BUDGET/gapunit)
                if q>0:
                    cost=q*costunit; s['cash']-=cost
                    s['pos']=dict(q=q,entry=entry,cost=cost,stop=stop,t=t,target=float('inf'))
                    self.mark(s,self.equity(s,o))
        if s['pos']:
            p=s['pos']; k=p['q']*self.net
            daily=(s['daystart']*(1-v1.DAILY)-s['cash'])/k
            halt=(s['peak']*(1-v1.DD)-s['cash'])/k
            barrier=max(p['stop'],daily,halt)
            # Open gaps executed at open; continuous intrabar barrier approximation.
            if l<=barrier or s['halt'] or s['dayblocked']:
                fill=min(o,barrier) if not(s['halt'] or s['dayblocked']) else o
                why='drawdown guard' if halt>=max(daily,p['stop']) else 'daily guard' if daily>=p['stop'] else 'stop'
                self.mark(s,self.equity(s,fill)); self.e['sell'](s,fill,t,why)
            else: self.mark(s,self.equity(s,l))
        eq=self.equity(s,c); self.mark(s,eq,True)
        s.update(last=t,last_close=c,last_signal=sig['buy'],last_atr=sig['atr'],last_bull=sig['bull'])
        s['curve'].append([t,round(eq,6)])
        if s['cash']< -1e-8 or not math.isfinite(eq) or eq<0: raise ValueError('Invalid account state')
    def replay(self,rows,a,z,mode):
        signals=v3.signals(rows[:z],mode)
        s=self.e['seed'](rows[a-1],signals[a-1])
        for i in range(a,z): self.step(s,rows[i],signals[i])
        return s

def probe(gap,mult=1):
    f=Fortress(mult); s=f.e['fresh'](0)
    s.update(last_close=100.,last_signal=True,last_atr=.5,last_bull=True)
    sig=dict(buy=False,atr=.5,bull=True)
    f.step(s,(v1.STEP,100,100.1,100,100,1),sig)
    assert s['pos'] and not s['journal']
    alloc=s['pos']['cost']/v1.START*100
    o=100*(1-gap); f.step(s,(2*v1.STEP,o,o,o,o,1),sig)
    assert not s['pos'] and len(s['journal'])==1
    return [-s['journal'][0]['pnl'],s['ddmax']*100,s['dayblocked'],s['halt'],alloc]

def tests(rows):
    for mult in (1,2):
        assert probe(.30,mult)[0]<=100.01
        assert probe(.60,mult)[0]>100
        f=Fortress(mult); s=f.e['fresh'](0)
        s.update(last_close=100.,last_signal=True,last_atr=2.,last_bull=True)
        sig=dict(buy=False,atr=2.,bull=True)
        f.step(s,(v1.STEP,100,120,90,100,1),sig)
        assert not s['pos'] and -s['journal'][0]['pnl']<=25.01
        try: f.step(s,(v1.STEP,100,120,90,100,1),sig)
        except ValueError: pass
        else: raise AssertionError('duplicate accepted')
        # Manually inject a pre-existing position to exercise intrabar account guard.
        s=f.e['fresh'](0); s.update(cash=9000.,last_close=100.,last_bull=True,day=v1.date(v1.STEP),pos=dict(q=10.,entry=100.,cost=1000.,stop=60.,t=0,target=float('inf')))
        f.step(s,(v1.STEP,100,101,80,100,1),sig)
        assert not s['pos'] and s['dayblocked'] and s['journal'][0]['reason']=='daily guard'
        # 8% halt: position already near the account threshold.
        s=f.e['fresh'](0); s.update(cash=8300.,last_close=100.,last_bull=True,day=v1.date(v1.STEP),daystart=9250.,pos=dict(q=10.,entry=100.,cost=1000.,stop=60.,t=0,target=float('inf')))
        f.step(s,(v1.STEP,100,101,80,100,1),sig)
        assert not s['pos'] and s['halt']
        assert f.replay(rows,1200,1800,'V2')==f.replay(rows[:1800],1200,1800,'V2')
    print('PASS: gap cap, larger gap can exceed cap, stop, duplicate rejection, intrabar daily guard, halt, prefix replay')

def main():
    print('PAPER ONLY. FORTRESS risk comparison; all data previously inspected.')
    for path,digest in ((v3.BASE,'34e9671aee2dda42a5d180d78cb801034155df819dc76c2e95f8140a60821e60'),(v3.NEW,'fddf4d708af9ec7de6c65f5d126118d5ade763f2d09fba55a215c785cae25355')):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest: raise ValueError('Unexpected data '+path.name)
    base=v1.load_csv(v3.BASE); rows=v1.validate(base+v1.load_csv(v3.NEW))
    tests(rows)
    print('Gap cap: 30% drop from entry open, 1% entry-equity budget. Not a guaranteed cap.')
    for gap in (.05,.10,.30,.60):
        loss,dd,blocked,halt,alloc=probe(gap)
        print(f'GAP {gap*100:.0f}% | loss ${loss:.2f} | monitored DD {dd:.2f}% | allocation {alloc:.2f}% | daily block {blocked} | halt {halt}')
    result=[]
    for mode in v3.MODES:
        for mult in (1,2):
            f=Fortress(mult); e=f.e; e['signals']=lambda data: v3.signals(data,mode)
            for label,a,z in [('2021Jul-2025',1200,len(base)),('2026Jan-Jul',len(base),len(rows))]:
                for version,s in [('original',e['replay'](rows,a,z)),('fortress',f.replay(rows,a,z,mode))]:
                    p=[x['pnl'] for x in s['journal']]; loss=-sum(x for x in p if x<0); pf=sum(x for x in p if x>0)/loss if loss else None
                    ret=(f.equity(s,s['last_close'])/v1.START-1)*100
                    dd=s['ddmax']*100
                    print(f'{mode:7} | {mult}x | {label:14} | {version:8} | return {ret:+.2f}% | DD {dd:.2f}% | trades {len(p)} | PF {pf:.2f}' if pf is not None else f'{mode:7} | {mult}x | {label:14} | {version:8} | return {ret:+.2f}% | DD {dd:.2f}% | trades {len(p)} | PF N/A')
                    result.append([mode,mult,label,version,ret,dd,len(p),pf,s['halt']])
    with (ROOT/'v5_fortress_results.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['strategy','cost_multiple','period','engine','return_pct','dd_pct','trades','profit_factor','halted']); w.writerows(result)
    print('COMPLETE. Original DD uses closes; FORTRESS DD includes observed opens and modelled lows/exits. No orders. No strategy promoted.')
if __name__=='__main__': main()
