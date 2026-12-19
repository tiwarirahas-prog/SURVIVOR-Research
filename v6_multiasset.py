"""SURVIVOR V6. Historical, isolated paper accounts. Public GET requests only."""
import csv, hashlib, json, math, sys, zipfile
from pathlib import Path
import survivor as v1
import research as history
import v3_regime_research as v3
import v5_fortress as v5

ROOT=Path(__file__).resolve().parent
ETH=ROOT/'ETHUSD_COINBASE_4H_2021_2026_JUL.csv'
REPORT=ROOT/'v6_multiasset_results.csv'
DIGESTS=('34e9671aee2dda42a5d180d78cb801034155df819dc76c2e95f8140a60821e60','fddf4d708af9ec7de6c65f5d126118d5ade763f2d09fba55a215c785cae25355')
URL='https://api.exchange.coinbase.com/products/ETH-USD/candles'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def btc_data():
    for path,digest in zip((v3.BASE,v3.NEW),DIGESTS):
        if sha(path)!=digest: raise ValueError('Unexpected BTC dataset '+path.name)
    base=v1.load_csv(v3.BASE)
    return v1.validate(base+v1.load_csv(v3.NEW)),len(base)

def aligned(rows,reference):
    rows=v1.validate(rows)
    if len(rows)!=len(reference) or any(a[0]!=b[0] for a,b in zip(rows,reference)):
        raise ValueError('Asset timestamps do not align with BTC; no synthetic gap filling')
    return rows

def ethereum(reference):
    # Use the existing verified downloader with a separate ETH URL and cache.
    a=reference[0][0]; b=reference[-1][0]+v1.STEP
    old_url,old_cache=history.URL,history.CACHE
    history.URL=URL; history.CACHE=ROOT/'cache_coinbase_eth_hourly'
    try:
        hourly={}; stride=280*history.HOUR; total=math.ceil((b-a)/stride)
        for i,t in enumerate(range(a,b,stride),1):
            hourly.update(history.download(t,min(t+stride,b)))
            if i%10==0 or i==total: print(f'ETH verified blocks {i}/{total}',flush=True)
        rows=aligned(history.aggregate(hourly,a,b),reference)
        tmp=ETH.with_suffix('.tmp')
        with tmp.open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f); w.writerow(['timestamp','open','high','low','close','volume']); w.writerows(rows)
        tmp.replace(ETH)
        return rows
    finally:
        history.URL,history.CACHE=old_url,old_cache

def evaluate(asset,rows,periods):
    result=[]
    for mode in v3.MODES:
        assert v3.signals(rows,mode)[:1800]==v3.signals(rows[:1800],mode)
        for mult in (1,2):
            f=v5.Fortress(mult)
            for label,a,z in periods:
                s=f.replay(rows,a,z,mode)
                p=[x['pnl'] for x in s['journal']]; losses=-sum(x for x in p if x<0)
                pf=sum(x for x in p if x>0)/losses if losses else None
                ret=(f.equity(s,s['last_close'])/v1.START-1)*100
                dd=s['ddmax']*100
                # Model buy-and-hold with same friction, 100% allocation.
                bh=(rows[z-1][4]*f.net/(rows[a][1]*(1+f.slip)*(1+f.fee))-1)*100
                assert s['cash']>=-1e-8 and all(x[1]>=0 for x in s['curve'])
                pf_text=f'{pf:.2f}' if pf is not None else 'N/A'
                print(f'{asset:3} | {mode:6} | {mult}x | {label:14} | return {ret:+.2f}% | DD {dd:.2f}% | trades {len(p)} | PF {pf_text} | BH {bh:+.2f}%',flush=True)
                result.append([asset,mode,mult,label,ret,dd,len(p),pf,bh,0,s['halt'],bool(s['pos'])])
    return result

def main():
    print('PAPER RESEARCH ONLY. Fixed strategies and FORTRESS. Separate virtual accounts, not a portfolio.')
    btc,n=btc_data(); split=next(i for i,b in enumerate(btc) if v1.date(b[0])=='2024-01-01')
    periods=[('2021Jul-2023',1200,split),('2024-25',split,n),('2026Jan-Jul',n,len(btc))]
    v5.tests(btc)
    print('PASS: BTC dataset hashes and FORTRESS regression tests')
    out=evaluate('BTC',btc,periods)
    if '--test' in sys.argv:
        # Verify alignment, rejection of gaps, and execution on price-scaled synthetic data.
        scaled=[(r[0],*(x/20 for x in r[1:5]),r[5]) for r in btc]
        aligned(scaled,btc)
        try: aligned(scaled[:-1],btc)
        except ValueError: pass
        else: raise AssertionError('Incomplete dataset accepted')
        f=v5.Fortress(1)
        for mode in v3.MODES:
            a=f.replay(btc,1200,1800,mode); b=f.replay(scaled,1200,1800,mode)
            assert abs(f.equity(a,a['last_close'])-f.equity(b,b['last_close']))<1e-6
        print('PASS: cross-asset alignment, gap rejection, price-scale invariance. Offline tests only.')
        return
    eth=ethereum(btc)
    print('ETH candles:',len(eth),'SHA256:',sha(ETH),flush=True)
    out+=evaluate('ETH',eth,periods)
    with REPORT.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['asset','strategy','cost_multiple','period','return_pct','monitored_dd_pct','closed_trades','profit_factor','buy_hold_pct','cash_pct','halted','open_position']); w.writerows(out)
    meta={'source':URL,'eth_sha256':sha(ETH),'btc_sha256':DIGESTS,'start_utc':v1.stamp(btc[0][0]),'end_exclusive_utc':v1.stamp(btc[-1][0]+v1.STEP),'gap_scenario':v5.GAP,'gap_budget':v5.GAP_BUDGET,'cost_multiples':[1,2],'note':'Separate fresh accounts per asset, period and strategy. Same frozen rules. BTC periods previously inspected. ETH is cross-asset research, not independent time validation. Costs illustrative; no orders.'}
    dest=ROOT/'SURVIVOR_V6_REPORTS.zip'
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
        z.write(ETH,ETH.name); z.write(REPORT,REPORT.name); z.writestr('v6_metadata.json',json.dumps(meta,indent=2))
    print('COMPLETE. Upload',dest.name,'No orders. No strategy promoted.')

if __name__=='__main__':
    try: main()
    except KeyboardInterrupt: print('Stopped. Verified cached ETH blocks retained.'); sys.exit(1)
    except Exception as e: print('V6 STOPPED:',e,'| No orders. Verified cache retained.'); sys.exit(1)
