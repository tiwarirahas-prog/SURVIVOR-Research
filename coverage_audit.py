"""Date-only inventory of primary market data, local cache blocks and derived reports."""
import csv
import hashlib
import json
import zipfile
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def utc(t):
    return datetime.fromtimestamp(int(t),timezone.utc).strftime('%Y-%m-%d %H:%M')


def bounds(values):
    return dict(first=min(values),last=max(values),rows=len(values)) if values else dict(rows=0)


def audit():
    data={}; archives={}; reports={}
    for p in sorted([*ROOT.glob('*.csv'),*ROOT.glob('development_cache/*.csv'),*ROOT.glob('reports/*.csv')]):
        with p.open(encoding='utf-8-sig') as f:
            reader=csv.DictReader(f);cols=reader.fieldnames;groups=defaultdict(list)
            for r in reader:
                if 'timestamp' in r: d=utc(r['timestamp'])
                elif 'date' in r: d=r['date']
                elif '' in r: d=r[''].strip()
                elif 'utc_candle_open' in r: d=r['utc_candle_open']
                elif 'entry' in r:
                    groups['exits'].append(r['exit']);d=r['entry']
                elif 'period' in r or 'sample' in r: d=r.get('period',r.get('sample'))
                else: d='synthetic scenario; no market timestamp'
                groups[r.get('symbol','series')].append(d)
        target=reports if p.parent.name=='reports' or '_results.' in p.name else data
        report={g:bounds(v) for g,v in groups.items()}
        if 'period' in cols or 'sample' in cols: report={'windows':sorted(set(groups['series']))}
        target[str(p.relative_to(ROOT))]=report
    rf=json.loads((ROOT/'etf_bill_2001_2019.json').read_text());data['etf_bill_2001_2019.json']=bounds(list(rf))
    for folder in ROOT.glob('cache_coinbase*'):
        blocks={}; stamps=set()
        for p in sorted(folder.glob('*.json')):
            a,b=map(int,p.stem.split('_'))
            raw={int(row[0]) for row in json.loads(p.read_bytes())}
            valid={t for t in raw if a<=t<b}
            if valid!=set(range(a,b,3600)): raise ValueError(p)
            stamps.update(valid)
            blocks[p.name]=dict(accepted=bounds([utc(t) for t in valid]),raw_timestamp_range=bounds([utc(t) for t in raw]))
        data[folder.name]=dict(**bounds([utc(t) for t in stamps]),blocks=blocks)
    for p in ROOT.glob('SURVIVOR*.zip'):
        members={}
        with zipfile.ZipFile(p) as z:
            for name in z.namelist():
                paths=[ROOT/name,ROOT/'reports'/name]
                match=next((f for f in paths if f.is_file() and f.read_bytes()==z.read(name)),None)
                members[name]=str(match.relative_to(ROOT)) if match else 'archive metadata or distinct content'
        archives[p.name]=members
    windows={'h63_hourly.json':'2021-01 to 2026-07 hourly diagnostics','h64_stopped_replay.json':'2021-01 to 2026-07 fixed-intent diagnostics','p65_results.json':'crypto 2021-07 to 2026-07; industries 1990-2019','e66_results.json':'2001-2019 incl. two fixed blocks','e66_attribution.json':'2001-2019 incl. two fixed blocks','t67_batch.json':'2008-2019, two six-year blocks','f68_robustness.json':'2008-2025 complete calendar years','f68_results.json':'2020-01 to 2026-07, two 3-year blocks plus partial 2026'}
    for p in (ROOT/'reports').glob('*.json'):
        reports[p.name]=windows.get(p.name,'check producing experiment')
    return dict(primary=data,derived=reports,archive_member_links=archives)
