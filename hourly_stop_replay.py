"""H64 offline fixed-intent replay. All cash and price arithmetic in cents."""
import json
from collections import Counter
import hourly_study as cache
import shared_simulation as sim

H = 3600
ARMS = ('four_hour', 'touch_stop', 'decline_ambiguous')


class Metrics:
    def __init__(self):
        self.peak = self.grid_peak = 1000000
        self.dd = self.grid_dd = 0.
        self.count = Counter()

    def observe(self, s, grid=False):
        equity = s['equity']
        self.peak = max(self.peak, equity)
        self.dd = max(self.dd, 1-equity/self.peak)
        if grid:
            self.grid_peak = max(self.grid_peak, equity)
            self.grid_dd = max(self.grid_dd, 1-equity/self.grid_peak)


def mark(s, m, marks):
    s['marks'].update(marks)
    sim.mark(s)
    m.observe(s)


def exit_position(s, m, a, price, t, reason):
    mark(s,m,{a:price})
    p=s['positions'].pop(a)
    revenue=sim.proceeds(p['q'], price)
    pnl=revenue-p['cost']
    s['cash']+=revenue
    s['pnl']=(s['pnl']+[pnl])[-30:]
    s['review'] |= len(s['pnl'])==30 and sum(s['pnl'])<0
    s['streak']=s['streak']+1 if pnl<0 else 0
    if s['streak']==3:
        # Round intrahour exit time up to the next known bar boundary.
        s.update(streak=0,cooldown=((t+sim.STEP-1)//sim.STEP+13)*sim.STEP)
    m.count[reason]+=1
    mark(s,m,{a:price})


def guarded(s):
    return s['daily'] or s['halt'] or s['review']


def execution(opening, low, limit, stop, mode):
    if opening<=stop:
        return None,'opening_cancel'
    if low>limit:
        return None,'waiting'
    ambiguous = opening>limit and low<=stop
    if ambiguous and mode=='decline_ambiguous':
        return None,'ambiguous'
    return min(opening,limit),'ambiguous' if ambiguous else 'eligible'


def hour(s,m,t,bars,mode,entry_window,terminal):
    openings={a:b[0] for a,b in bars.items()}
    if t%86400==0:
        s.update(daystart=s['equity'],daily=False)
    mark(s,m,openings)
    for a,p in sorted(list(s['positions'].items())):
        o,_,low,_=bars[a]
        if guarded(s) or low<=p['stop']:
            risk=guarded(s)
            price=o if risk else min(o,p['stop'])
            exit_position(s,m,a,price,t+H,'risk_exits' if risk else 'stops')
    for a,p in sorted(list(s['pending'].items())):
        if guarded(s) or t<s['cooldown'] or not entry_window:
            del s['pending'][a]
            continue
        o,_,low,_=bars[a]
        price,kind=execution(o,low,p['limit'],p['stop'],mode)
        if kind=='waiting':
            continue
        del s['pending'][a]
        if kind=='ambiguous':
            m.count['ambiguous']+=1
        if price is None:
            continue
        proposal=dict(p,cost=sim.debit(p['q'],price))
        mark(s,m,{a:price})
        if guarded(s) or sim.veto(s,s['pending'] | {a:proposal}):
            continue
        s['cash']-=proposal['cost']
        s['positions'][a]=proposal
        m.count['fills']+=1
        mark(s,m,{a:price})
        if low<=p['stop']:
            exit_position(s,m,a,p['stop'],t+H,'stops')
    closes={a:b[3] for a,b in bars.items()}
    mark(s,m,closes)
    for a in sorted(list(s['positions'])):
        if terminal or guarded(s):
            exit_position(s,m,a,closes[a],t+H,'risk_exits' if guarded(s) else 'scheduled_exits')
    if guarded(s):
        s['pending'].clear()
    m.observe(s,grid=(t+H)%sim.STEP==0)


def episode(data,t,mode,s,m):
    prices={a:h[t-H][3] for a,h in data.items()}
    orders={a:[10000*sim.UNIT//p,p*995//1000,p*995*98//100000] for a,p in prices.items()}
    sim.advance(s,t,prices,orders)
    m.observe(s,True)
    if mode=='four_hour':
        for offset in (4,8):
            prices={a:h[t+(offset-1)*H][3] for a,h in data.items()}
            positions=dict(s['positions'])
            sim.advance(s,t+offset*H,prices,{a:'exit' for a in prices} if offset==8 else {})
            for a,action in s['decisions']:
                if action=='fill':
                    m.count['fills']+=1
                if action=='exit':
                    m.count['stops' if prices[a]<=positions[a]['stop'] else 'scheduled_exits']+=1
            m.observe(s,True)
    else:
        for i in range(8):
            bars={a:h[t+i*H] for a,h in data.items()}
            hour(s,m,t+i*H,bars,mode,i<4,i==7)
            if i==3:
                s['pending'].clear()
        s['last']=t+8*H
    assert not s['positions'] and not s['pending']


def run():
    data={'BTC':cache.load('cache_coinbase_hourly',['BTCUSD_COINBASE_4H_2021_2025.csv','BTCUSD_COINBASE_4H_2026_JAN_JUL.csv']),
          'ETH':cache.load('cache_coinbase_eth_hourly',['ETHUSD_COINBASE_4H_2021_2026_JUL.csv'])}
    result={}
    for mode in ARMS:
        account=sim.initial()
        metrics=Metrics()
        counts=Counter()
        total=worst=worst_grid=n=0
        review_time=None
        for t in range(cache.START+4*H,cache.END-8*H+1,12*H):
            episode(data,t,mode,account,metrics)
            if account['review'] and review_time is None:
                review_time=t+8*H
            fresh=sim.initial()
            probe=Metrics()
            episode(data,t,mode,fresh,probe)
            total+=fresh['cash']-1000000
            counts.update(probe.count)
            worst=max(worst,probe.dd)
            worst_grid=max(worst_grid,probe.grid_dd)
            n+=1
        result[mode]=dict(continuous=dict(net_pct=(account['cash']/1000000-1)*100,
            dd_pct=metrics.dd*100,grid_dd_pct=metrics.grid_dd*100,events=metrics.count,
            review_by_utc=cache.research.iso(review_time) if review_time else None,halt=account['halt']),
            independent=dict(episodes=n,mean_net_bp=total/n/100,worst_dd_pct=worst*100,
            worst_grid_dd_pct=worst_grid*100,events=counts))
    return result


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
