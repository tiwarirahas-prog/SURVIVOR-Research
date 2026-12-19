"""One registered, development-only crypto basis study. Fetch and replay are separate."""
import csv
import hashlib
import io
import math
import time
import zipfile
from calendar import monthrange
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import mean
from tempfile import NamedTemporaryFile

import development_update as feed
import research_runner as runner
import survivor

ROOT = runner.ROOT
ASSETS = ('BTC','ETH')
CACHE = ROOT/'basis_development_2021_2026.csv'
WINDOWS = ((2022,2023),(2024,2026),(2022,2026))
COSTS = (0.,.005,.01)
BASE = 'https://data.binance.vision/data/futures/cm/monthly/klines/'
RECOVERED_DAILY = {
    ('BTC',date(2023,8,31)): 'e5e75ab9f54dcace435928936e2f9668c26cb2ee784f38d9001d5a4682570d14',
    ('ETH',date(2023,8,31)): '4a2ae139267f3995b15b95c2c343d44a40430a292b4405696f8f6d6699db7341',
}


def validate(cfg):
    if cfg!={'study':'s77_basis','hypothesis':'S77 dated basis long-or-bills','max_seconds':60}:
        raise ValueError('S77 specification is fixed')
    return cfg


def prior_month_ends():
    return [date(y,m,monthrange(y,m)[1]) for y in range(2021,2027)
            for m in range(1,13) if y<2026 or m<=6]


def contract_expiry(day):
    for year in (day.year,day.year+1):
        for month in (3,6,9,12):
            last = date(year,month,monthrange(year,month)[1])
            friday = last-timedelta(days=(last.weekday()-4)%7)
            if (friday-day).days>=30:
                return friday
    raise ValueError('Could not determine registered contract expiry')


def get_close(request):
    asset,day = request
    expiry = contract_expiry(day)
    contract = asset+'USD_'+expiry.strftime('%y%m%d')
    daily_hash = RECOVERED_DAILY.get(request)
    period = day.isoformat() if daily_hash else day.strftime('%Y-%m')
    name = f'{contract}-1d-{period}.zip'
    base = BASE.replace('/monthly/','/daily/') if daily_hash else BASE
    url = f'{base}{contract}/1d/{name}'
    expected = feed.fetch(url+'.CHECKSUM').decode('ascii').split()[0]
    if daily_hash and expected!=daily_hash:
        raise ValueError(f'Recovered daily archive checksum changed: {name}')
    raw = feed.fetch(url)
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f'Checksum mismatch for {name}')
    stamp = feed.stamp(day)*1000
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        rows = list(csv.reader(io.StringIO(archive.read(name.replace('.zip','.csv')).decode('utf-8-sig'))))
    matches = [r for r in rows if r and r[0].isdigit() and int(r[0])==stamp]
    if len(matches)!=1 or int(matches[0][6])!=stamp+86_400_000-1:
        raise ValueError(f'Expected one complete UTC bar for {contract} on {day}')
    close=float(matches[0][4])
    if not math.isfinite(close) or close<=0:
        raise ValueError('Invalid futures close')
    return day.isoformat(),asset,expiry.isoformat(),close,expected


def fetch_registered():
    if CACHE.exists():
        print('Using existing development cache')
        return
    requests = [(a,d) for d in prior_month_ends() for a in ASSETS]
    if len(requests)!=132 or feed.BOUNDARY!=date(2026,8,1):
        raise ValueError('Unexpected download scope')
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(get_close,requests))
    with NamedTemporaryFile(mode='w',newline='',encoding='utf-8',dir=ROOT,delete=False) as tmp:
        writer=csv.writer(tmp)
        writer.writerow(('date','asset','expiry','close','archive_sha256'))
        writer.writerows(rows)
    stage=Path(tmp.name)
    try:
        stage.rename(CACHE)
    finally:
        stage.unlink(missing_ok=True)
    print('Verified dated contract closes:',len(rows))


def utc_day(timestamp):
    return datetime.fromtimestamp(timestamp,timezone.utc).date().isoformat()


def spot():
    files = {'BTC':('BTCUSD_COINBASE_4H_2021_2025.csv','BTCUSD_COINBASE_4H_2026_JAN_JUL.csv'),
             'ETH':('ETHUSD_COINBASE_4H_2021_2026_JUL.csv',)}
    bars = {}
    for asset,paths in files.items():
        rows = survivor.validate([bar for p in paths for bar in survivor.load_csv(ROOT/p)])
        for i,bar in enumerate(rows):
            t,opening,_,_,_,_ = bar
            if t%86400!=14400 or not '2021-01-01'<=utc_day(t)<'2026-08-01':
                continue
            if i+4>=len(rows) or rows[i+4][0]!=t+57600:
                raise ValueError('Missing spot bars')
            bars.setdefault(utc_day(t),{})[asset]=(opening,rows[i+4][4])
    days = sorted(bars)
    expected = (date(2026,8,1)-date(2021,1,1)).days
    if len(days)!=expected or any(set(v)!=set(ASSETS) for v in bars.values()):
        raise ValueError('Missing aligned spot days')
    return bars


def allocations(bars):
    basis = {}
    with CACHE.open(newline='',encoding='utf-8') as f:
        for row in csv.DictReader(f):
            day,asset = row['date'],row['asset']
            d = date.fromisoformat(day)
            expiry = contract_expiry(d)
            window = basis.setdefault(day,{})
            if d not in prior_month_ends() or row['expiry']!=expiry.isoformat() or asset not in ASSETS or asset in window:
                raise ValueError('Unexpected basis observation')
            close = float(row['close'])
            if not math.isfinite(close) or close<=0:
                raise ValueError('Invalid futures price')
            window[asset] = (close/bars[day][asset][1]-1)*365/((expiry-d).days-1+8/24)
    if len(basis)!=66 or any(set(v)!=set(ASSETS) for v in basis.values()):
        raise ValueError('Incomplete basis coverage')
    targets = {}
    causal = {}
    history = []
    for day,values in sorted(basis.items()):
        month = (date.fromisoformat(day)+timedelta(days=1)).isoformat()[:7]
        weights = tuple(.015 if values[a]<=.15 else 0. for a in ASSETS)
        targets[month] = weights
        if len(history)>=11:
            causal[month] = tuple(mean(vs) for vs in zip(*history[-11:]))
        history.append(weights)
    return targets,causal


def evaluate(cfg):
    start=time.monotonic()
    _,rates=runner.pinned_inputs()
    bars=spot()
    targets,causal=allocations(bars)
    max_shock = .03*(1+.01-.70*(1-.02))
    if max_shock>.01:
        raise ValueError('Exposure target exceeds FORTRESS joint stress')
    results={}
    for lo,hi in WINDOWS:
        # Weight by eligible trading days to match the average *target* exposure.
        exposure = tuple(mean(vs) for vs in zip(*(targets[d[:7]] for d in bars if lo<=int(d[:4])<=hi)))
        equal_average = {m:exposure for m in targets}
        for cost in COSTS:
            entry = {name:runner.replay(bars,rates,book,ASSETS,lo,hi,cost,arm,1)
                     for name,book,arm in (('basis',targets,'trend'),('matched',equal_average,'trend'),
                                           ('causal',causal,'trend'),('bills',targets,'bills'))}
            entry['excess_bp'] = {n:100*(entry['basis']['cagr']-entry[n]['cagr'])
                                  for n in ('matched','causal','bills')}
            results[f'{lo}-{hi}/{cost}'] = entry
    full = results['2022-2026/0.01']
    yearly = {}
    if time.monotonic()-start>cfg['max_seconds']:
        raise TimeoutError('Registered research budget exhausted')
    passes = (all(min(results[k]['excess_bp'].values())>25
                  for k in ('2022-2023/0.01','2024-2026/0.01'))
              and full['basis']['dd']<=full['matched']['dd'])
    if passes:
        for year in range(2022,2026):
            y=runner.replay(bars,rates,targets,ASSETS,year,year,.01,'trend',1)
            p=runner.replay(bars,rates,causal,ASSETS,year,year,.01,'trend',1)
            yearly[year]=100*(y['cagr']-p['cagr'])
    return dict(ranked=['dated_basis'], candidates={'dated_basis':dict(
                decision='advance for research review' if passes else 'reject advancement',
                cases=results,annual_consistency_bp=yearly)},
                active_months={a:sum(bool(w[i]) for m,w in targets.items() if m>='2022') for i,a in enumerate(ASSETS)},
                decision_months=sum(m>='2022' for m in targets),max_joint_stress_pct=100*max_shock)


if __name__=='__main__':
    fetch_registered()
