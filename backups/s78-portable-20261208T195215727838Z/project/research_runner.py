"""Run one preregistered local experiment. No downloading or execution service."""
import argparse
import hashlib
import json
import math
import re
import sys
import time
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile
from unittest.mock import patch

import development_update as data
import research_batch as base
import shared_simulation as fortress
import walk_forward_models as wf
from freshness_replay import inputs

ROOT = Path(__file__).resolve().parent
MANIFESTS = {
    's71-research-20261208T183122186985Z':'1242de67a71b9b7d4f5c0b1f4bc98ffe10a93ab2c1b9c85655379c951f39b8bd',
    's72-framework-20261208T183944984734Z':'b75ce0e5eeb2579a428bd19c8f96f9f83bd94a2cce2b6daecf517817fdacfbf5',
    's73-volatility-20261208T184634765271Z':'1c52bb83e755d3992eea2c6e2aa7ae0244752ce554db88156bdf04858d4e6e0e',
    's74-carry-20261208T190134395497Z':'d1b3b5afddca09709aafcf6f388b95645e845cf1efaffa69e7efc8e8c7a0312b',
}
FROZEN_RELEASE = 's71-research-20261208T183122186985Z'
HISTORY = tuple(base.INPUTS)
CHUNKS = {s: f'development_cache/{s}_2019-12-31_2026-08-01.csv'
          for s in (*base.ASSETS,'DGS1MO')}


def local(path):
    if path.resolve()!=path.absolute() or not path.absolute().is_relative_to(ROOT):
        raise ValueError('Expected a real path inside the research project')
    return path


def digest(path):
    return hashlib.sha256(local(path).read_bytes()).hexdigest()


def manifest_files(release):
    raw = local(ROOT/'manifests'/f'{release}.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=MANIFESTS[release]:
        raise ValueError(f'Bundled manifest checksum mismatch: {release}')
    return json.loads(raw)['files']


def read_spec(path):
    cfg = json.loads(local(path).read_text(encoding='utf-8'))
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,39}',cfg['study']) or not cfg['hypothesis'].strip():
        raise ValueError('A registered study name and hypothesis are required')
    assets = cfg['assets']
    if not 2<=len(assets)<=3 or len(set(assets))!=len(assets) or set(assets)-set(base.ASSETS):
        raise ValueError('Select a subset of the pinned three-asset ETF universe')
    if cfg['period_months'] not in (1,3):
        raise ValueError('Only monthly and quarterly decisions are supported')
    (early_start,early_end),(late_start,late_end) = cfg['blocks']
    if not 2008<=early_start<=early_end==late_start-1<=late_end<=2026 or late_start>late_end:
        raise ValueError('Use adjacent development blocks through July 2026 at latest')
    if not 6<=cfg['min_training_periods'] or not 1<=cfg['max_seconds']<=120:
        raise ValueError('Invalid training or runtime budget')
    if not 0<cfg['economic_hurdle_bp'] or cfg['costs'] != list(wf.COSTS):
        raise ValueError('Use the fixed cost pair and a positive economic hurdle')
    if not 1<=len(cfg['candidates'])<=8:
        raise ValueError('Register up to eight fixed candidates; no generated grids')
    variants = {}
    for entry in cfg['candidates']:
        name,family = entry['name'],entry['family']
        ridge,logit = entry.get('ridge_penalty',1.),entry.get('logistic_l2',.1)
        if (name in variants or family not in wf.CANDIDATES or not 0.01<=ridge<=100
                or not .001<=logit<=1 or not re.fullmatch(r'[a-z][a-z0-9_]{0,39}',name)):
            raise ValueError('Invalid candidate or fixed stability variant')
        variants[name] = family,ridge,logit
    return cfg,variants


def provenance(spec, extra=()):
    manifest = manifest_files(FROZEN_RELEASE)
    hashes = {p:digest(ROOT/p) for p in (*HISTORY,*CHUNKS.values())}
    if any(checksum!=manifest.get(name) for name,checksum in hashes.items()):
        raise ValueError('Frozen input checksum mismatch')
    code = [Path(__file__), Path(wf.__file__),Path(base.__file__),
            ROOT/'freshness_replay.py',Path(data.__file__),Path(fortress.__file__)]
    payload = dict(inputs=hashes, code={p.name:digest(p) for p in [*code,*extra]},
                   spec=digest(spec), python=sys.version.split()[0])
    return dict(key=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest(),**payload)


def replay(bars, rates, targets, assets, start, end, fee, mode, period_months, *, schedule=None):
    days = [d for d in bars if start<=int(d[:4])<=end]
    days.sort()
    counts = Counter(d[:7] for d in days)
    fees = (fee,)*len(assets) if isinstance(fee,(int,float)) else fee
    qty = [0.]*len(assets)
    cash = peak = 1.
    dd = turnover = exposure = 0.
    previous = ''
    for day in days:
        month = day[:7]
        period = f'{day[:4]}-{1+(int(day[5:7])-1)//period_months*period_months:02}'
        if schedule is not None:
            period = schedule[day]
        opening, closing = zip(*(bars[day][asset] for asset in assets))
        if period!=previous:
            weights = targets[period]
            if mode=='matched':
                weights = [sum(weights)/len(assets)]*len(assets)
            elif mode=='bills':
                weights = [0.]*len(assets)
            old = [q*p for q,p in zip(qty,opening)]
            before = after = cash+sum(old)
            for _ in range(12):
                changes = [abs(w*after-v) for w,v in zip(weights,old)]
                after = before-sum(change*f for change,f in zip(changes,fees))
            volume = sum(changes)
            cash = after*(1-sum(weights))
            qty = [w*after/p for w,p in zip(weights,opening)]
            turnover += volume/before
        cash *= (1+rates[month.replace('-','')])**(1/counts[month])
        market = sum(q*p for q,p in zip(qty,closing))
        equity = cash+market
        exposure += market/equity
        if day==days[-1]:
            turnover += market/equity
            equity -= sum(q*p*f for q,p,f in zip(qty,closing,fees))
        peak = max(peak,equity)
        dd = max(dd,1-equity/peak)
        previous = period
    years = end-start+1-(5/12 if end==2026 else 0)
    return dict(cagr=100*(equity**(1/years)-1), dd=100*dd, exposure=100*exposure/len(days),
                turnover=turnover/years,end_usd=10000*equity)


def compare(bars, rates, targets, assets, start, end, fee, period_months):
    result = {arm:replay(bars,rates,targets,assets,start,end,fee,arm,period_months)
              for arm in ('trend','matched','bills')}
    result['excess_bp'] = {arm:100*(result['trend']['cagr']-result[arm]['cagr'])
                           for arm in ('matched','bills')}
    return result


def fortress_replay(bars, intents):
    """Replay dated BTC/ETH research intents through the actual approved four-hour rules.

    Keys are Unix UTC seconds. Marks are integer cents. Intent callbacks see
    only committed prior-bar state. No orders, state files or network calls.
    """
    import copy
    from datetime import datetime, timezone

    state = fortress.initial()
    actions = Counter()
    for timestamp, prices in bars:
        if datetime.fromtimestamp(timestamp, timezone.utc).date()>=data.BOUNDARY:
            raise ValueError('Reserved observation')
        requests = intents(timestamp,copy.deepcopy(state))
        fortress.advance(state,timestamp,prices,requests)
        actions.update(action for _,action in state['decisions'])
    return state,dict(actions)


def pinned_inputs():
    # Resolve only frozen segments, regardless of what else is in the cache.
    with patch.object(data,'chunks',lambda symbol:[ROOT/CHUNKS[symbol]]):
        bars,rates = inputs()
    _,older_rates = base.load()
    older_rates.update(rates)
    return bars,older_rates


def evaluate_batch(cfg, variants):
    deadline = time.monotonic()+cfg['max_seconds']
    assets, period = cfg['assets'],cfg['period_months']
    bars,older_rates = pinned_inputs()
    (a,b),(c,d) = cfg['blocks']
    bars = {k:v for k,v in bars.items() if int(k[:4])<=d}
    targets,raw = wf.forecast(wf.observations(bars,assets,period),f'{a}-01',variants=variants,
                              deadline=deadline,min_training=cfg['min_training_periods'])
    results,tests = {},{}
    for name,weights in targets.items():
        if time.monotonic()>=deadline:
            raise TimeoutError('Registered research runtime budget exhausted')
        fee = max(cfg['costs'])
        if any(sum(w)*(1+fee-0.70*(1-2*fee))>0.01 for w in weights.values()):
            raise ValueError('Target exceeds joint crash budget')
        cases = {f'{lo}-{hi}/{cost}':compare(bars,older_rates,weights,assets,lo,hi,cost,period)
                 for lo,hi in ((a,b),(c,d),(a,d)) for cost in cfg['costs']}
        gaps = []
        for year in range(a,min(d+1,2026)):
            if time.monotonic()>=deadline:
                raise TimeoutError('Registered research runtime budget exhausted')
            pair = compare(bars,older_rates,weights,assets,year,year,fee,period)
            gaps.append(math.log(pair['trend']['end_usd']/pair['matched']['end_usd']))
        tests[name] = wf.uncertainty(gaps)
        results[name] = dict(cases=cases, prediction=wf.summary(raw[name]),
            passes_economic=all(min(case['excess_bp'].values())>cfg['economic_hurdle_bp']
                                for key,case in cases.items() if not key.startswith(f'{a}-{d}/')),
            passes_drawdown=all(case['trend']['dd']<=case['matched']['dd']
                                for key,case in cases.items() if key.startswith(f'{a}-{d}/')))
    wf.holm(tests)
    for name, result in results.items():
        result['uncertainty'] = tests[name]
        result['decision'] = ('advance for research review' if result['passes_economic']
                              and result['passes_drawdown'] and tests[name]['holm_p']<0.05
                              else 'reject advancement')
    key = f'{a}-{d}/{max(cfg["costs"])}'
    ranked = sorted(results,key=lambda n:-results[n]['cases'][key]['excess_bp']['matched'])
    stability = {}
    for family in wf.CANDIDATES:
        names = [name for name, variant in variants.items() if variant[0]==family]
        if len(names)>1:
            edges = [results[name]['cases'][key]['excess_bp']['matched'] for name in names]
            stability[family] = dict(variants=names,matched_excess_range_bp=[min(edges),max(edges)],
                                     all_pass=all(results[n]['decision']=='advance for research review' for n in names))
    if time.monotonic()>=deadline:
        raise TimeoutError('Registered research runtime budget exhausted')
    return dict(ranked=ranked,candidates=results,stability=stability)


def run(spec):
    requested = json.loads(local(spec).read_text(encoding='utf-8'))
    if requested.get('study') in ('s72_batch','s73_volatility','s74_carry'):
        # Serve the immutable registered result by release checksum after runner upgrades.
        archived_name, spec_name, release = {
            's72_batch':('s72_batch','s72_study','s72-framework-20261208T183944984734Z'),
            's73_volatility':('s73_volatility','s73_study','s73-volatility-20261208T184634765271Z'),
            's74_carry':('s74_carry','s74_study','s74-carry-20261208T190134395497Z'),
        }[requested['study']]
        archived = local(ROOT/'reports'/f'{archived_name}.json')
        frozen = manifest_files(release)
        if digest(spec)!=frozen[f'{spec_name}.json'] or digest(archived)!=frozen[f'reports/{archived_name}.json']:
            raise ValueError('Archived result checksum mismatch')
        provenance(spec)  # Verify the frozen inputs for every cache read.
        return json.loads(archived.read_text())
    if requested.get('study')=='s77_basis':
        import basis_study as basis
        cfg = basis.validate(requested)
        source = provenance(spec,(Path(basis.__file__),))
        paths = ('BTCUSD_COINBASE_4H_2021_2025.csv','BTCUSD_COINBASE_4H_2026_JAN_JUL.csv',
                 'ETHUSD_COINBASE_4H_2021_2026_JUL.csv')
        frozen = manifest_files(FROZEN_RELEASE)
        source['spot_inputs'] = {name:digest(ROOT/name) for name in paths}
        if any(checksum!=frozen[name] for name,checksum in source['spot_inputs'].items()):
            raise ValueError('Frozen spot history differs')
        if not basis.CACHE.is_file():
            raise ValueError('Registered S77 basis cache unavailable; see the integrity decision in RESEARCH_LOG.md')
        source['basis_input'] = digest(basis.CACHE)
        evaluate = lambda: basis.evaluate(cfg)
    else:
        cfg, variants = read_spec(spec)
        source = provenance(spec)
        evaluate = lambda: evaluate_batch(cfg,variants)
    output = local(ROOT/'reports'/f'{cfg["study"]}.json')
    if output.exists():
        result = json.loads(output.read_text())
        if result['provenance']!=source:
            raise ValueError('Cache differs from registered inputs or code; register a new study ID')
        return result
    start = time.monotonic()
    result = dict(provenance=source, **evaluate(), seconds=time.monotonic()-start)
    with NamedTemporaryFile(mode='w',encoding='utf-8',dir=output.parent,delete=False) as tmp:
        json.dump(result,tmp,indent=2,allow_nan=False)
    # On Windows rename refuses to overwrite a completed result from another process.
    staged = Path(tmp.name)
    try:
        staged.rename(output)
    finally:
        staged.unlink(missing_ok=True)
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('spec',type=Path)
    args = parser.parse_args()
    result = run(args.spec)
    print(json.dumps({n:result['candidates'][n]['decision'] for n in result['ranked']},indent=2))
