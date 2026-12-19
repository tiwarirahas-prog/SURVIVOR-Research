"""Bounded QQQ import. Retain only session bars and cash events, never current metadata."""
import csv, json, hashlib
from pathlib import Path
from datetime import date, datetime, UTC, timedelta
from development_update import fetch, stamp, BOUNDARY

end=date(2026,8,1)
start=date(2020,1,1)
path=Path('development_cache/structural_QQQ_2020_20260731.json')
def sessions():
    ROWS=('''0101 0120 0217 0410 0525 0703 0907 1126 1225
0101 0118 0215 0402 0531 0705 0906 1125 1224
0117 0221 0415 0530 0620 0704 0905 1124 1226
0102 0116 0220 0407 0529 0619 0704 0904 1123 1225
0101 0115 0219 0329 0527 0619 0704 0902 1128 1225
0101 0109 0120 0217 0418 0526 0619 0704 0901 1127 1225
0101 0119 0216 0403 0525 0619 0703'''.splitlines())
    # Independent annual grids, including the 2025 national day of mourning.
    holidays={date(y,int(v[:2]),int(v[2:])) for y,row in enumerate(ROWS,2020) for v in row.split()}
    out={}
    for i in range((end-start).days):
        d=start+timedelta(i)
        if d.weekday()>4 or d in holidays: continue
        march=date(d.year,3,8); nov=date(d.year,11,1)
        dst=march+timedelta((6-march.weekday())%7)<=d<nov+timedelta((6-nov.weekday())%7)
        early=d.isoformat() in EARLY
        out[d]=(stamp(d)+(14-dst)*3600+1800,stamp(d)+(21-dst-3*early)*3600)
    return out

EARLY='2020-11-27 2020-12-24 2021-11-26 2022-11-25 2023-07-03 2023-11-24 2024-07-03 2024-11-29 2024-12-24 2025-07-03 2025-11-28 2025-12-24'.split()
def acquire():
    assert BOUNDARY==end and not path.exists()
    url=f'https://query1.finance.yahoo.com/v8/finance/chart/QQQ?period1={stamp(start)}&period2={stamp(end)}&interval=1d&events=div%2Csplits%2CcapitalGains'
    r=json.loads(fetch(url))['chart']['result'][0]
    grid=sessions()
    assert r['timestamp']==[v[0] for v in grid.values()]
    assert set(r['events'])=={'dividends'},list(r['events'])
    div={datetime.fromtimestamp(v['date'],UTC).date():v['amount'] for v in r['events']['dividends'].values()}
    assert div.keys()<=grid.keys() and len(div)==len(r['events']['dividends']) and min(div.values())>0
    q=r['indicators']['quote'][0]
    rows=[]
    for i,(d,(op,cl)) in enumerate(grid.items()):
        o,h,l,c=[q[k][i] for k in ['open','high','low','close']]
        assert 0<l<=min(o,c)<=max(o,c)<=h<float('inf'),d
        rows.append([d.isoformat(),op,cl,o,h,l,c,div.get(d,0)])
    with path.open('x') as f: json.dump(dict(source=url,rows=rows),f)
    print(len(rows),len(div),hashlib.sha256(path.read_bytes()).hexdigest())
if __name__=='__main__': acquire()
