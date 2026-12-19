"""Frozen V2 research candidate. Public historical data only; no orders."""
import csv, datetime as dt, hashlib, pathlib, sys
import survivor as v1
import research as history
ROOT=pathlib.Path(__file__).resolve().parent
BASE=ROOT/'BTCUSD_COINBASE_4H_2021_2025.csv'
START=int(dt.datetime(2026,1,1,tzinfo=dt.timezone.utc).timestamp())
END=int(dt.datetime(2026,8,1,tzinfo=dt.timezone.utc).timestamp())

def signals(data):
    out=v1.signals(data); fast=slow=data[0][4]; previous=False
    for i,b in enumerate(data):
        c=b[4]; fast+=(c-fast)*2/21; slow+=(c-slow)*2/81
        trend=fast>slow
        out[i]['buy']=i>=v1.WARM-1 and trend and not previous and .002<=out[i]['atr']/c<=.06
        out[i]['bull']=trend; previous=trend
    return out

def engine(mult):
    source=(ROOT/'survivor.py').read_text(encoding='utf-8-sig')
    old="'target':entry+2*dist"
    if source.count(old)!=1: raise ValueError('Unexpected V1 source; no simulation')
    env={'__file__':str(ROOT/'survivor.py'),'__name__':'validation_variant'}
    exec(compile(source.replace(old,"'target':float('inf')"),'validation_variant','exec'),env)
    env.update(signals=signals,FEE=v1.FEE*mult,SLIP=v1.SLIP*mult)
    return env

def test(rows):
    assert signals(rows)[:500]==signals(rows[:500])
    e=engine(1); s=e['fresh'](0); s.update(last_close=100.,last_signal=True,last_atr=2.,last_bull=True)
    sig={'buy':False,'atr':2.,'bull':True}
    e['step'](s,(v1.STEP,100,120,99,110,1),sig)
    assert s['pos'] and s['pos']['target']==float('inf') and not s['journal']
    e['step'](s,(2*v1.STEP,110,111,90,100,1),sig)
    assert not s['pos'] and s['journal'][0]['reason']=='stop' and -s['journal'][0]['pnl']<=v1.START*v1.RISK+.01
    a=e['replay'](rows,end=500); b=e['replay'](rows[:500]); assert a==b
    assert a['cash']>=0 and all(x[1]>=0 for x in a['curve'])
    print('PASS: causal signals, unlimited target, stop still active, replay consistency, cash checks')

def run(rows,a,b,label):
    for mult in (1,1.5,2):
        e=engine(mult); s=e['replay'](rows,a,b); eq=e['equity'](s,s['last_close']); p=[x['pnl'] for x in s['journal']]; loss=-sum(x for x in p if x<0); pf=f'{sum(x for x in p if x>0)/loss:.2f}' if loss else 'N/A'
        print(f'{label} | {mult:g}x cost | return {(eq/v1.START-1)*100:+.2f}% | DD {s["ddmax"]*100:.2f}% | trades {len(p)} | PF {pf} | halted {s["halt"]} | open {bool(s["pos"])}')
        if mult==1: e['report'](s,'v2_validation_'+label,(rows[a][1],rows[b-1][4]))

def main():
    print('PAPER RESEARCH ONLY. Frozen EMA 20/80 candidate, no optimisation.')
    rows=v1.load_csv(BASE); assert rows[-1][0]+v1.STEP==START
    print('Base CSV SHA256:',hashlib.sha256(BASE.read_bytes()).hexdigest())
    test(rows)
    run(rows,v1.WARM,len(rows),'2021_2025_continuous')
    if '--offline' in sys.argv: return
    hourly={}; stride=280*history.HOUR
    for a in range(START,END,stride):
        hourly.update(history.download(a,min(a+stride,END)))
        print('Verified data through',v1.stamp(min(a+stride,END)),flush=True)
    new=history.aggregate(hourly,START,END)
    path=ROOT/'BTCUSD_COINBASE_4H_2026_JAN_JUL.csv'
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['timestamp','open','high','low','close','volume']); w.writerows(new)
    joined=v1.validate(rows+new)
    print('New CSV SHA256:',hashlib.sha256(path.read_bytes()).hexdigest())
    run(joined,len(rows),len(joined),'2026_Jan_Jul')
    print('COMPLETE. Historical research only. No orders.')
if __name__=='__main__': main()
