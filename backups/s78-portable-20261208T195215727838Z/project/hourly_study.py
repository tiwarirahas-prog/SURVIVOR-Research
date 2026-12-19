"""Offline H63 fixed-probe study. Run with python -B hourly_study.py."""
import csv
import json
import math
from collections import Counter
from pathlib import Path

import research
import shared_simulation as sim

ROOT = Path(__file__).resolve().parent
START, END = 1609459200, 1785542400


def load(folder, files):
    hours = {}
    for path in sorted((ROOT/folder).glob('*.json')):
        a,b = map(int,path.stem.split('_'))
        block = research.parse(json.loads(path.read_bytes()),a,b)
        if hours.keys() & block.keys():
            raise ValueError('Overlapping cache blocks')
        hours.update(block)
    expected = {}
    for name in files:
        with (ROOT/name).open() as f:
            for row in csv.DictReader(f):
                expected[int(row['timestamp'])] = tuple(float(row[k]) for k in ('open','high','low','close','volume'))
    for t, *bar in research.aggregate(hours,START,END):
        if not all(math.isclose(x,y,rel_tol=1e-10,abs_tol=1e-8) for x,y in zip(bar,expected[t])):
            raise ValueError(f'Cache mismatch at {t}')
    return {t:tuple(round(x*100) for x in hours[t][:4]) for t in range(START,END,3600)}


def run():
    data = {'BTC':load('cache_coinbase_hourly',['BTCUSD_COINBASE_4H_2021_2025.csv','BTCUSD_COINBASE_4H_2026_JAN_JUL.csv']),
            'ETH':load('cache_coinbase_eth_hourly',['ETHUSD_COINBASE_4H_2021_2026_JUL.csv'])}
    stats = {a:Counter() for a in data}
    portfolio = Counter()
    for t in range(START+sim.STEP, END-2*sim.STEP+1,sim.STEP):
        prices = {a:h[t-3600][3] for a,h in data.items()}
        orders = {a:[10000*sim.UNIT//p,p*995//1000,p*995*98//100000] for a,p in prices.items()}
        state = sim.initial()
        sim.advance(state,t,prices,orders)
        reserved = set(state['pending'])
        end_prices = {a:h[t+10800][3] for a,h in data.items()}
        sim.advance(state,t+sim.STEP,end_prices,{})
        for a in reserved:
            c = stats[a]
            c['reserved']+=1
            q,limit,stop=orders[a]
            bars=[data[a][t+i*3600] for i in range(4)]
            fill=a in state['positions']
            touch=any(b[2]<=limit for b in bars)
            hourly=any(stop<b[3]<=limit for b in bars)
            c['four_hour_fills']+=fill
            c['touch_without_fill']+=touch and not fill
            c['hour_close_eligible_without_fill']+=hourly and not fill
            c['limit_and_stop_in_same_hour']+=any(b[2]<=stop and b[1]>=limit for b in bars)
            if fill:
                nextbars=[data[a][t+sim.STEP+i*3600] for i in range(4)]
                endpoint=nextbars[-1][3]<=stop
                c['endpoint_stop']+=endpoint
                c['hour_close_stop_missed']+=not endpoint and any(b[3]<=stop for b in nextbars)
                c['low_stop_missed']+=not endpoint and min(b[2] for b in nextbars)<=stop
        if not state['positions']:
            continue
        portfolio['invested_windows']+=1
        peak=state['peak']
        worst=bound=0
        daystart=state['daystart']
        prev=state['equity']
        daily=False
        for i in range(4):
            hour=t+sim.STEP+i*3600
            bars={a:data[a][hour] for a in state['positions']}
            def equity(column):
                return state['cash']+sum(sim.proceeds(p['q'],bars[a][column]) for a,p in state['positions'].items())
            close,low=equity(3),equity(2)
            if (hour+3600)%86400==0:
                daystart=prev
            daily |= close*100<=99*daystart
            peak=max(peak,close)
            worst=max(worst,1-close/peak)
            bound=max(bound,1-low/peak)
            prev=close
        endpoint=max(0,1-prev/max(prev,state['peak']))
        portfolio['hourly_dd_exceeds_endpoint']+=worst>endpoint+1e-12
        portfolio['max_hidden_dd_bp']=max(portfolio['max_hidden_dd_bp'],round((worst-endpoint)*10000,3))
        portfolio['max_hour_close_dd_bp']=max(portfolio['max_hour_close_dd_bp'],round(worst*10000,3))
        portfolio['max_joint_low_stress_dd_bp']=max(portfolio['max_joint_low_stress_dd_bp'],round(bound*10000,3))
        portfolio['hourly_daily_trigger']+=daily
        portfolio['hourly_peak_trigger']+=worst>=.05
    print(json.dumps(dict(assets=stats,portfolio=portfolio),indent=2))


if __name__=='__main__':
    run()
