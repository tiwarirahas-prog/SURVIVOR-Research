"""Offline paper baseline research. Public Coinbase candles only; no private API."""
import csv, datetime as dt, json, math, pathlib, time, urllib.request, urllib.parse, urllib.error, zipfile, hashlib, sys
import survivor as bot
ROOT=pathlib.Path(__file__).resolve().parent
UTC=dt.timezone.utc
HOUR=3600
START=int(dt.datetime(2021,1,1,tzinfo=UTC).timestamp())
END=int(dt.datetime(2026,1,1,tzinfo=UTC).timestamp())
CACHE=ROOT/'cache_coinbase_hourly'
URL='https://api.exchange.coinbase.com/products/BTC-USD/candles'
def iso(t): return dt.datetime.fromtimestamp(t,UTC).isoformat()
def parse(data,a,b):
    if not isinstance(data,list): raise ValueError('Unexpected API response')
    out={}
    for row in data:
        if not isinstance(row,list) or len(row)!=6: raise ValueError('Unexpected candle format')
        t,l,h,o,c,v=row
        if not isinstance(t,(int,float)) or not math.isfinite(t) or t!=int(t): raise ValueError('Invalid timestamp')
        t=int(t)
        if not a<=t<b: continue
        vals=tuple(map(float,(o,h,l,c,v)))
        if t%HOUR or not all(map(math.isfinite,vals)) or min(vals[:4])<=0 or v<0 or l>min(o,c) or h<max(o,c): raise ValueError('Invalid candle')
        if t in out and out[t]!=vals: raise ValueError('Conflicting duplicate candle')
        out[t]=vals
    expected=set(range(a,b,HOUR))
    if set(out)!=expected: raise ValueError(f'Missing {len(expected-set(out))} hourly candles in {iso(a)} to {iso(b)}; no gap filling.')
    return out
def download(a,b):
    CACHE.mkdir(exist_ok=True); p=CACHE/f'{a}_{b}.json'
    if p.exists(): return parse(json.loads(p.read_text()),a,b)
    url=URL+'?'+urllib.parse.urlencode(dict(start=iso(a),end=iso(b),granularity=3600))
    for i in range(4):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'SurvivorPaperResearch/1.1','Accept':'application/json'})
            with urllib.request.urlopen(req,timeout=30) as r: data=json.load(r)
            rows=parse(data,a,b)
            tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(data)); tmp.replace(p)
            time.sleep(.5); return rows
        except (OSError,ValueError) as e:
            print(f'Attempt {i+1}/4: {e}',flush=True)
            if i==3: raise
            time.sleep(2**(i+1))
def aggregate(hourly,a,b):
    if a%bot.STEP or b%bot.STEP: raise ValueError('Unaligned 4h range')
    rows=[]
    for t in range(a,b,bot.STEP):
        group=[hourly[t+j*HOUR] for j in range(4)]
        rows.append((t,group[0][0],max(x[1] for x in group),min(x[2] for x in group),group[-1][3],sum(x[4] for x in group)))
    return rows
def run():
    # Include 100 warmup candles before 2021 to allow complete annual periods.
    a=START-bot.WARM*bot.STEP; b=END; stride=280*HOUR
    total=math.ceil((b-a)/stride); hourly={}
    for i,x in enumerate(range(a,b,stride),1):
        hourly.update(download(x,min(x+stride,b)))
        print(f'Data block {i}/{total} verified',flush=True)
    rows=bot.validate(aggregate(hourly,a,b))
    data=ROOT/'BTCUSD_COINBASE_4H_2021_2025.csv'
    with data.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['timestamp','open','high','low','close','volume']); w.writerows(rows)
    print('Dataset:',len(rows),'candles including warmup; SHA256:',hashlib.sha256(data.read_bytes()).hexdigest())
    bot.selftest()
    for year in range(2021,2026):
        lo=int(dt.datetime(year,1,1,tzinfo=UTC).timestamp()); hi=int(dt.datetime(year+1,1,1,tzinfo=UTC).timestamp())
        i=(lo-a)//bot.STEP; j=(hi-a)//bot.STEP
        bot.report(bot.replay(rows,i,j),f'coinbase_baseline_{year}',(rows[i][1],rows[j-1][4]))
    i=bot.WARM
    bot.report(bot.replay(rows,i,len(rows)),'coinbase_baseline_continuous',(rows[i][1],rows[-1][4]))
    meta=dict(source=URL,market='Coinbase BTC-USD',from_utc=iso(START),to_utc_exclusive=iso(END),warmup=bot.WARM,fee_per_side=bot.FEE,slippage_per_side=bot.SLIP,sha256=hashlib.sha256(data.read_bytes()).hexdigest(),note='Unchanged V1 strategy; annual accounts reset; continuous account does not reset. No holdout claimed. Coinbase prices, original model costs, not Coinbase fee quote.')
    dest=ROOT/'SURVIVOR_5YEAR_REPORTS.zip'
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
        z.write(data,data.name)
        for p in sorted((ROOT/'reports').glob('coinbase_baseline_*.csv')): z.write(p,p.name)
        z.writestr('research_metadata.json',json.dumps(meta,indent=2))
    print('\nCOMPLETE. Upload this file to ChatGPT:',dest,flush=True)
def test():
    raw=[[i*HOUR,98,103,100+i,101+i,2] for i in range(4)]
    # Last close is 104 so adjust high for that hour.
    raw[-1][2]=105
    h=parse(list(reversed(raw))+[[-HOUR,1,1,1,1,1]],0,4*HOUR)
    assert aggregate(h,0,4*HOUR)==[(0,100.,105.,98.,104.,8.)]
    try: parse(raw[:-1],0,4*HOUR); raise AssertionError('gap accepted')
    except ValueError: pass
    try: parse(raw+[[0,98,103,100,102,2]],0,4*HOUR); raise AssertionError('conflict accepted')
    except ValueError: pass
    bot.selftest(); print('PASS: historical response parsing, time filtering, four-hour aggregation, missing data rejection, conflicting duplicates rejection')
if __name__=='__main__':
    try:
        if '--test' in sys.argv: test()
        else: run()
    except KeyboardInterrupt: print('Stopped. Verified cached blocks retained.'); sys.exit(1)
    except Exception as e: print('RESEARCH STOPPED:',e,'\nVerified cached blocks retained. No real trades.'); sys.exit(1)
