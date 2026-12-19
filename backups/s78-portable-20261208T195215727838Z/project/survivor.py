"""SURVIVOR v1: paper-only research, Python standard library. No private APIs."""
import csv, json, math, time, urllib.request, urllib.parse, datetime as dt, pathlib, statistics, sys, random
from decimal import Decimal, InvalidOperation
ROOT=pathlib.Path(__file__).resolve().parent
STEP=14400; WARM=100; START=10000.; RISK=.0025; ALLOC=.20; FEE=.004; SLIP=.001; DD=.08; DAILY=.01
UTC=dt.timezone.utc

def date(t): return dt.datetime.fromtimestamp(t,UTC).strftime('%Y-%m-%d')
def stamp(t): return dt.datetime.fromtimestamp(t,UTC).isoformat()
def candle_timestamp(value):
    try:
        t = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError('Invalid candle timestamp') from exc
    if not t.is_finite() or not -62135596800 <= t <= 253402300799 or t != t.to_integral_value():
        raise ValueError('Expected whole UTC epoch seconds')
    return int(t)

def validate(rows):
    if len(rows)<WARM+2: raise ValueError('Need at least 102 completed 4-hour candles.')
    for i,b in enumerate(rows):
        t,o,h,l,c,v=b
        if not all(math.isfinite(x) for x in b) or min(o,h,l,c)<=0 or v<0 or l>min(o,c) or h<max(o,c) or t%STEP: raise ValueError('Invalid OHLC candle.')
        if i and t-rows[i-1][0]!=STEP: raise ValueError('Missing or duplicated 4-hour candles. Simulation stopped; do not fill missing prices.')
    return rows

def fetch():
    url='https://api.kraken.com/0/public/OHLC?'+urllib.parse.urlencode({'pair':'XBTUSD','interval':240})
    req=urllib.request.Request(url,headers={'User-Agent':'SurvivorPaperResearch/1.0'})
    with urllib.request.urlopen(req,timeout=20) as r: raw=json.load(r, parse_float=Decimal)
    if raw['error']: raise ValueError(str(raw['error']))
    data=next(v for k,v in raw['result'].items() if k!='last')
    rows=[(candle_timestamp(x[0]),float(x[1]),float(x[2]),float(x[3]),float(x[4]),float(x[6])) for x in data[:-1]]
    validate(rows)
    if not 0<=time.time()-(rows[-1][0]+STEP)<STEP+120: raise ValueError('Market data is stale or clock is incorrect.')
    return rows

def load_csv(path):
    rows=[]
    with open(path,encoding='utf-8-sig',newline='') as f:
        for i,x in enumerate(csv.reader(f)):
            if not x: continue
            if i==0 and x[0].strip().lower() in ('timestamp','time','date','unix'): continue
            t=candle_timestamp(x[0]); rows.append((t,*[float(y) for y in x[1:6]]))
    return validate(rows)

def signals(rows):
    out=[]; e20=e80=rows[0][4]; trs=[]
    for i,(t,o,h,l,c,v) in enumerate(rows):
        e20+=(c-e20)*2/21; e80+=(c-e80)*2/81
        prev=rows[i-1][4] if i else c
        trs.append(max(h-l,abs(h-prev),abs(l-prev)))
        atr=statistics.mean(trs[-14:]); breakout=i>=20 and c>max(x[2] for x in rows[i-20:i]); bull=c>e20>e80
        out.append({'buy':i>=WARM-1 and bull and breakout and .002<=atr/c<=.06,'atr':atr,'bull':bull})
    return out

def fresh(t=None):
    return dict(cash=START,pos=None,peak=START,ddmax=0.,last=t,day=None,daystart=START,dayblocked=False,halt=False,cool=0,streak=0,trade_count=0,journal=[],curve=[],last_signal=False,last_atr=0.,last_bull=False,last_close=None)

def equity(s,price):
    p=s['pos']; return s['cash']+(p['q']*price*(1-SLIP)*(1-FEE) if p else 0.)

def sell(s,price,t,reason):
    p=s['pos']; fill=price*(1-SLIP); net=p['q']*fill*(1-FEE); pnl=net-p['cost']; s['cash']+=net; s['pos']=None
    s['trade_count']+=1; s['streak']=s['streak']+1 if pnl<0 else 0
    if s['streak']>=3: s['cool']=12; s['streak']=0
    s['journal'].append({'entry':stamp(p['t']),'exit':stamp(t),'entry_price':round(p['entry'],4),'exit_price':round(fill,4),'quantity':p['q'],'pnl':round(pnl,4),'reason':reason})

def step(s,b,signal):
    t,o,h,l,c,v=b
    if s['last'] is not None and t!=s['last']+STEP: raise ValueError('State/data gap or duplicate; no new simulation.')
    previous_block=s['dayblocked']
    if s['day']!=date(t):
        s['day']=date(t); s['daystart']=equity(s,s['last_close'] or o); s['dayblocked']=False
    if s['cool']>0: s['cool']-=1; cooling=True
    else: cooling=False
    # Use only the preceding closed candle's signal for this open.
    forced_exit=bool(s['pos'] and (s['halt'] or previous_block or s['dayblocked'] or not s['last_bull']))
    if forced_exit: sell(s,o,t,'risk/trend exit at open')
    eq=equity(s,o)
    if eq<=s['peak']*(1-DD): s['halt']=True
    if eq<=s['daystart']*(1-DAILY): s['dayblocked']=True
    if s['pos'] and (s['halt'] or s['dayblocked']): sell(s,o,t,'loss guard at open')
    if not forced_exit and not s['pos'] and s['last_signal'] and not (s['halt'] or s['dayblocked'] or cooling or s['cool']):
        entry=o*(1+SLIP); dist=2*s['last_atr']; stop=entry-dist
        if stop>0 and dist>0:
            riskunit=entry*(1+FEE)-stop*(1-SLIP)*(1-FEE)
            q=min(eq*RISK/riskunit,eq*ALLOC/(entry*(1+FEE)),s['cash']/(entry*(1+FEE)))
            if q>0:
                cost=q*entry*(1+FEE); s['cash']-=cost; s['pos']={'q':q,'entry':entry,'cost':cost,'stop':stop,'target':entry+2*dist,'t':t}
    p=s['pos']
    if p:
        # If both barriers hit, assume stop first. Never improve target on favorable gaps.
        if o<=p['stop']: sell(s,o,t,'stop gap')
        elif l<=p['stop']: sell(s,p['stop'],t,'stop')
        elif h>=p['target']: sell(s,p['target'],t,'target')
    eq=equity(s,c); s['peak']=max(s['peak'],eq); s['ddmax']=max(s['ddmax'],1-eq/s['peak'])
    if eq<=s['peak']*(1-DD): s['halt']=True
    if eq<=s['daystart']*(1-DAILY): s['dayblocked']=True
    s['last']=t; s['last_close']=c; s['last_signal']=signal['buy']; s['last_atr']=signal['atr']; s['last_bull']=signal['bull']; s['curve'].append([t,round(eq,6)])

def seed(b,sig):
    s=fresh(b[0]); s.update(last_close=b[4],last_signal=sig['buy'],last_atr=sig['atr'],last_bull=sig['bull']); return s

def replay(rows,begin=WARM,end=None):
    sig=signals(rows); s=seed(rows[begin-1],sig[begin-1]); end=end or len(rows)
    for i in range(begin,end): step(s,rows[i],sig[i])
    return s

def report(s,name,rows=None):
    eq=equity(s,s['last_close'] or 0); pnl=[x['pnl'] for x in s['journal']]; wins=[x for x in pnl if x>0]; losses=[x for x in pnl if x<0]; pf=sum(wins)/-sum(losses) if losses else None
    print('\n'+name+' | PAPER ONLY'); print(f'Equity ${eq:,.2f} | Return {(eq/START-1)*100:+.2f}% | Max close drawdown {s["ddmax"]*100:.2f}%')
    print(f'Closed trades {len(pnl)} | Wins {len(wins)} | Profit factor {pf:.2f}' if pf is not None else f'Closed trades {len(pnl)} | Wins {len(wins)} | Profit factor N/A (no losses)')
    print('Status:', 'HALTED (manual review)' if s['halt'] else 'Daily block' if s['dayblocked'] else 'Cooldown' if s['cool'] else 'Monitoring', '| Open position:',bool(s['pos']))
    if rows:
        start,end=rows; print(f'Buy and hold benchmark (same interval, costs, 100% allocation): {(end*(1-SLIP)*(1-FEE)/(start*(1+SLIP)*(1+FEE))-1)*100:+.2f}%')
    folder=ROOT/'reports'; folder.mkdir(exist_ok=True)
    with open(folder/(name+'_trades.csv'),'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['entry','exit','entry_price','exit_price','quantity','pnl','reason']); w.writeheader(); w.writerows(s['journal'])
    with open(folder/(name+'_equity.csv'),'w',newline='') as f:
        w=csv.writer(f); w.writerow(['utc_candle_open','equity_usd']); w.writerows((stamp(t),e) for t,e in s['curve'])
    print('CSV reports saved in reports folder.')

def backtest(rows):
    split=WARM+int((len(rows)-WARM)*.7)
    if len(rows)-split<10: raise ValueError('Not enough candles for chronological split.')
    report(replay(rows,WARM,split),'historical_first_70_percent',(rows[WARM][1],rows[split-1][4]))
    report(replay(rows,split),'historical_last_30_percent',(rows[split][1],rows[-1][4]))
    print('Not proof of an edge. Last segment is chronological holdout, not independent if repeatedly inspected. Open positions marked to estimated net liquidation value.')

def save(s):
    p=ROOT/'paper_state.json'; tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(s),encoding='utf-8'); tmp.replace(p)

def monitor():
    with open(ROOT/'monitor.lock','a+b') as lock:
        lock.seek(0,2)
        if lock.tell()==0: lock.write(b'0'); lock.flush()
        lock.seek(0)
        if sys.platform=='win32':
            import msvcrt
            try: msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            except OSError: raise ValueError('Another monitor is running.')
        else:
            import fcntl
            try: fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError: raise ValueError('Another monitor is running.')
        monitor_loop()

def monitor_loop():
    p=ROOT/'paper_state.json'; print('Forward candle simulation. No orders. Keep this window open; Ctrl+C stops. Checks every 60 seconds.')
    s = None
    if p.exists():
        from legacy_recovery import reconcile
        try:
            s = json.loads(p.read_text())
            reconcile(s, START, FEE, SLIP, STEP)
        except (ValueError, KeyError, TypeError, IndexError, OverflowError) as exc:
            raise ValueError(f"SAFE STOP: saved account failed reconciliation: {exc}") from exc
    while True:
        try:
            rows=fetch(); sig=signals(rows)
            if s is None:
                s=seed(rows[-1],sig[-1]); save(s); print('Paper account initialized at latest completed candle. No historical trades credited.')
            else:
                idx=next((i for i,b in enumerate(rows) if b[0]==s['last']),None)
                if idx is None or idx<WARM-1: raise ValueError('Insufficient overlapping history. State preserved; no new simulated fills. Review required.')
                # Commit each candle before moving on. Re-read saved state if a write fails.
                for i in range(idx+1,len(rows)):
                    candidate=json.loads(json.dumps(s)); step(candidate,rows[i],sig[i]); save(candidate); s=candidate
                if idx<len(rows)-2: print('Catch-up replay: hypothetical fills, not contemporaneous execution.')
                if idx<len(rows)-1: report(s,'forward_paper')
            print(stamp(int(time.time())), 'Data OK | last closed candle open',stamp(s['last']),'| equity',round(equity(s,s['last_close']),2),'| halt',s['halt'],flush=True)
        except (OSError,ValueError,KeyError,StopIteration,TypeError) as e: print('SAFE PAUSE:',e,flush=True)
        time.sleep(60)

def selftest():
    # Synthetic deterministic checks, not trading performance evidence.
    s=fresh(0); s.update(last_close=100.,last_signal=True,last_atr=2.,last_bull=True)
    step(s,(STEP,100,110,90,100,1),{'buy':False,'atr':2,'bull':True})
    assert s['pos'] is None and s['journal'][0]['reason']=='stop' and -s['journal'][0]['pnl']<=START*RISK+.01
    s=fresh(0); s.update(last_close=100.,last_signal=True,last_atr=2.,last_bull=True,halt=True)
    step(s,(STEP,100,101,99,100,1),{'buy':True,'atr':2,'bull':True}); assert s['pos'] is None
    try: step(s,(STEP,100,101,99,100,1),{'buy':True,'atr':2,'bull':True}); raise AssertionError('duplicate accepted')
    except ValueError: pass
    s=fresh(0); s.update(last_close=100.,last_signal=True,last_atr=2.,last_bull=True,cool=3)
    step(s,(STEP,100,101,99,100,1),{'buy':True,'atr':2,'bull':True}); assert s['pos'] is None
    rng=random.Random(7); rows=[]; c=100
    for i in range(500):
        o=c; c=o*(1+rng.uniform(-.02,.025)); rows.append((i*STEP,o,max(o,c)*1.003,min(o,c)*.997,c,1.))
    validate(rows); assert signals(rows)[:300]==signals(rows[:300]); a=replay(rows,end=300); b=replay(rows[:300]); assert a==b
    assert a['cash']>=0 and all(x[1]>=0 for x in a['curve'])
    print('PASS: stop priority, risk sizing, halt, duplicate prevention, cooldown, causal signals, replay consistency, nonnegative cash.')

def main():
    if '--test' in sys.argv: selftest(); return
    while True:
        print('\nSURVIVOR v1 | 100% PAPER ONLY | BTC/USD | 4-hour candles\n1. Download recent data and backtest\n2. Backtest historical 4-hour CSV\n3. Start/resume forward paper simulation\n4. Run built-in safety checks\n5. View saved paper account\n0. Exit')
        try:
            choice=input('Choose a number: ').strip()
            if choice=='0': return
            if choice=='1': backtest(fetch())
            elif choice=='2': backtest(load_csv(input('CSV path: ').strip().strip('"')))
            elif choice=='3': monitor()
            elif choice=='4': selftest()
            elif choice=='5': report(json.loads((ROOT/'paper_state.json').read_text()),'forward_paper')
        except KeyboardInterrupt: print('\nStopped safely. Last saved simulation state is retained.'); return
        except Exception as e: print('Stopped this operation:',e,'\nNo real trades are possible.')
if __name__=='__main__': main()
