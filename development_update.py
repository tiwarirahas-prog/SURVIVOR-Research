"""Incremental research cache. No price requests on or after the validation boundary."""
import argparse
import csv
import io
import json
import math
import os
import tempfile
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone, timedelta
from pathlib import Path

ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'development_cache'
BOUNDARY=date(2026,8,1)
FIRST=date(2019,12,31)
ASSETS=('SPY','IEF','DBC')


def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(req,timeout=30) as response:
        return response.read()


def chunks(symbol):
    return sorted(CACHE.glob(symbol+'_*.csv'))


def stamp(day):
    return int(datetime.combine(day,datetime.min.time(),timezone.utc).timestamp())


def update(symbol,end):
    if symbol not in (*ASSETS,'DGS1MO') or not FIRST<end<=min(BOUNDARY,datetime.now(timezone.utc).date()):
        raise ValueError('Invalid symbol or incomplete/reserved date')
    CACHE.mkdir(exist_ok=True)
    files=chunks(symbol)
    start=FIRST if not files else date.fromisoformat(files[-1].stem.split('_')[-1])
    if start>=end: return
    if symbol=='DGS1MO':
        query=urllib.parse.urlencode(dict(id=symbol,cosd=start,coed=end-timedelta(days=1)))
        raw=fetch('https://fred.stlouisfed.org/graph/fredgraph.csv?'+query)
        rows=[(r[0],float(r[1])) for r in list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))))[1:] if r[1] not in ('','.')]
        header=('date','annual_yield_pct')
    else:
        # One shared session overlap anchors dividend adjustments between data vintages.
        anchor=start if not files else date.fromisoformat(list(csv.DictReader(files[-1].open()))[-1]['date'])
        url=f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1={stamp(anchor)}&period2={stamp(end)}&interval=1d&events=div%2Csplits'
        result=json.loads(fetch(url))['chart']['result'][0]
        q=result['indicators']['quote'][0]
        adj=result['indicators']['adjclose'][0]['adjclose']
        rows=[]
        for i,ts in enumerate(result['timestamp']):
            day=datetime.fromtimestamp(ts,timezone.utc).date()
            if not anchor<=day<end: raise ValueError('Unexpected session')
            o,h,l,c=(q[k][i] for k in ('open','high','low','close'))
            if not (0<l<=min(o,c)*1.00001 and max(o,c)<=h*1.00001 and adj[i]>0):
                raise ValueError('Invalid OHLC')
            rows.append((day.isoformat(),o*adj[i]/c,adj[i]))
        if files:
            if rows[0][0]!=str(anchor): raise ValueError('Missing overlap')
            with files[-1].open() as f: last=list(csv.DictReader(f))[-1]
            scale=float(last['adjclose'])/rows[0][2]
            rows=[(d,o*scale,c*scale) for d,o,c in rows if d>=str(start)]
        header=('date','adjopen','adjclose')
    days=[date.fromisoformat(r[0]) for r in rows]
    if not days or days!=sorted(set(days)) or days[0]<start or days[-1]>=end or (end-days[-1]).days>4:
        raise ValueError(f'{symbol}: incomplete requested interval')
    if any(not math.isfinite(v) for r in rows for v in r[1:]): raise ValueError('Nonfinite input')
    destination=CACHE/f'{symbol}_{start}_{end}.csv'
    with tempfile.NamedTemporaryFile('w',newline='',delete=False,dir=CACHE) as f:
        w=csv.writer(f); w.writerow(header);w.writerows(rows)
    Path(f.name).rename(destination)
    print(symbol,days[0],days[-1],len(days))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--end-exclusive',type=date.fromisoformat,default=BOUNDARY)
    args=parser.parse_args()
    for asset in (*ASSETS,'DGS1MO'): update(asset,args.end_exclusive)
