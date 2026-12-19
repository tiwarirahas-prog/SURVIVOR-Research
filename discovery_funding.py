"""One bounded download of settled funding for spot research."""
import json
import math
import time
from datetime import datetime, UTC
from urllib.request import Request, urlopen
from pathlib import Path
import concurrent.futures

START=1609459200000
END=1767225600000
ASSETS=('BTCUSDT','ETHUSDT')
DEST=Path('development_cache/discovery_funding_2021_2025.json')
URL='https://fapi.binance.com/fapi/v1/fundingRate'
def collect(symbol):
    rows=[]
    sources=[]
    cursor=START
    while cursor<END and len(sources)<8:
        url=f'{URL}?symbol={symbol}&startTime={cursor}&endTime={END-1}&limit=1000'
        for attempt in range(2):
            try:
                with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=12) as response:
                    payload=response.read(512000)
                break
            except OSError:
                if attempt:raise
                time.sleep(.3)
        part=json.loads(payload)
        if not isinstance(part,list) or len(part)>1000:
            raise ValueError('Unexpected funding response')
        sources.append(url)
        for r in part:
            t=r['fundingTime']
            rate=float(r['fundingRate'])
            if (r['symbol']!=symbol or not cursor<=t<END or (rows and rows[-1][0]>=t)
                    or not math.isfinite(rate) or abs(rate)>.1 or r.get('rateType','Regular')!='Regular'):
                raise ValueError('Invalid funded settlement')
            rows.append((t,r['fundingRate']))
        if len(part)<1000:return {'urls':sources,'rows':rows}
        cursor=rows[-1][0]+1
    raise ValueError('Funding call cap exceeded')
def main():
    if DEST.exists():
        raise ValueError('Frozen funding cache exists')
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        series=dict(zip(ASSETS,pool.map(collect,ASSETS),strict=True))
    with DEST.open('x') as f:
        json.dump(dict(retrieved=datetime.now(UTC).isoformat(),series=series),f)
    print({k:len(v['rows']) for k,v in series.items()})
if __name__=='__main__':main()
