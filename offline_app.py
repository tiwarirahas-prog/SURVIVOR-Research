"""Offline research and manually driven FORTRESS paper accounts."""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import tempfile
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import research_runner
from development_update import BOUNDARY
from shared_simulation import ASSETS, ROOT, STEP, UNIT, Simulation

LIMIT = int(datetime(BOUNDARY.year,BOUNDARY.month,BOUNDARY.day,tzinfo=timezone.utc).timestamp())
DATABASE_OBJECTS = {('table','bars','bars'),('table','checkpoint','checkpoint')}
DEMO = [
    {'timestamp':0,'prices':{'BTC':10000,'ETH':10000},'intents':{'BTC':[UNIT,10000,9000]}},
    {'timestamp':STEP,'prices':{'BTC':10000,'ETH':10000}},
    {'timestamp':2*STEP,'prices':{'BTC':8900,'ETH':10000}},
]


def managed(folder, name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}',name):
        raise ValueError('Use a short name with letters, numbers, dashes or underscores')
    if re.fullmatch(r'CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]',name,re.IGNORECASE):
        raise ValueError('Choose a name Windows can use for a file')
    directory = research_runner.local(ROOT/'app_data'/folder)
    directory.mkdir(parents=True,exist_ok=True)
    return research_runner.local(directory/(name+'.sqlite'))


def read_only(path):
    path = research_runner.local(path.absolute())
    db = sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=5)
    db.execute('PRAGMA trusted_schema=OFF')
    return db


def check_database(db):
    objects = set(db.execute('SELECT type,name,tbl_name FROM sqlite_master'))
    if objects!=DATABASE_OBJECTS:
        raise ValueError('Unexpected paper database schema')
    if db.execute('PRAGMA quick_check').fetchall()!=[('ok',)]:
        raise ValueError('Paper database failed SQLite integrity check')
    if db.execute('SELECT 1 FROM bars WHERE typeof(t) != ? OR t < 0 OR t >= ? LIMIT 1',('integer',LIMIT)).fetchone():
        raise ValueError('Paper database contains an invalid or reserved timestamp')
    if db.execute('SELECT count(*) FROM checkpoint').fetchone()!=(1,):
        raise ValueError('Unexpected checkpoint count')


def diagnostic_policy(db, state):
    """Read-only inspection of the exact S79 demo or a current checkpoint."""
    import shared_simulation as engine
    policy, saved = db.execute('SELECT policy,state FROM checkpoint WHERE id=1').fetchone()
    if policy != engine.POLICY:
        if (policy != '465017ef8a63861caeeae9280b45b03b7e77f9b1515446aff55111701cc36c92'
                or engine.POLICY != '25374bafb5cb829e9443ce85bfb08961b453967389a71fcb206240d445de737d'
                or list(db.execute('SELECT t,payload FROM bars ORDER BY t LIMIT 4')) != [
                    (r['timestamp'],engine.encode([r['prices'],r.get('intents',{})])) for r in DEMO]):
            raise ValueError('Policy or recovered risk state mismatch')
    if saved != engine.encode(state):
        raise ValueError('Policy or recovered risk state mismatch')
    return policy


def verified_state(path):
    # Validate and replay in the same read transaction.
    with closing(read_only(path)) as db, db:
        db.execute('BEGIN')
        check_database(db)
        from shared_simulation import advance, initial
        state = initial()
        for t, payload in db.execute('SELECT t,payload FROM bars ORDER BY t'):
            advance(state, t, *json.loads(payload))
        diagnostic_policy(db, state)
        return state


def database_copy(source, destination, expected_sha=None):
    """Publish a self-contained, replay-verified snapshot without replacing accounts."""
    source = research_runner.local(source.absolute())
    destination = research_runner.local(destination.absolute())
    if expected_sha is not None and not re.fullmatch(r'[0-9a-fA-F]{64}',expected_sha):
        raise ValueError('Expected a 64-character SHA-256')
    if destination.exists():
        raise FileExistsError('Destination exists; choose a new name')
    if expected_sha is not None and hashlib.sha256(source.read_bytes()).hexdigest()!=expected_sha.lower():
        raise ValueError('Export SHA-256 mismatch')
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        stage = Path(folder)/'account.sqlite'
        with closing(read_only(source)) as original, closing(sqlite3.connect(stage)) as target:
            deadline = time.monotonic()+15
            def progress(status,remaining,total):
                if time.monotonic()>=deadline:
                    raise TimeoutError('Paper database was busy; try again after it becomes idle')
            original.backup(target,pages=128,progress=progress,sleep=.05)
        state = verified_state(stage)
        checksum = hashlib.sha256(stage.read_bytes()).hexdigest()
        if expected_sha is not None and hashlib.sha256(source.read_bytes()).hexdigest()!=expected_sha.lower():
            raise ValueError('Export changed during restore')
        if os.name=='nt':
            stage.rename(destination)
        else:
            destination.hardlink_to(stage)
    return dict(path=str(destination.relative_to(ROOT)),sha256=checksum,state=state)


def validate_bars(rows):
    if not rows or len(rows)>256:
        raise ValueError('Supply 1 to 256 bars per manual replay')
    previous = None
    for row in rows:
        if not isinstance(row,dict) or not {'timestamp','prices'}<=set(row) or set(row)-{'timestamp','prices','intents'}:
            raise ValueError('Each row needs timestamp and prices, plus optional intents')
        t,p,intents = row['timestamp'],row['prices'],row.get('intents',{})
        if type(t) is not int or t%STEP or not 0<=t<LIMIT or (previous is not None and t-previous!=STEP):
            raise ValueError('Bar timestamps must align to the four-hour grid before the reserved period')
        if not isinstance(p,dict) or set(p)!=ASSETS or any(type(v) is not int or v<=0 for v in p.values()):
            raise ValueError('Supply synchronized positive BTC and ETH prices in integer cents')
        if not isinstance(intents,dict) or set(intents)-ASSETS:
            raise ValueError('Unknown intent asset or format')
        for asset,order in intents.items():
            if order in ('cancel','exit'):
                continue
            if (not isinstance(order,list) or len(order)!=3
                    or any(type(v) is not int or v<=0 for v in order)
                    or order[2]>=min(order[1],p[asset])):
                raise ValueError('Invalid paper order quantity, limit or stop')
        previous=t


def replay(name, rows):
    validate_bars(rows)
    path = managed('accounts',name)
    exists = path.exists()
    if exists:
        state = verified_state(path)
        if state['last'] is not None and rows[0]['timestamp']>state['last']+STEP:
            raise ValueError('Input would skip bars since the last paper checkpoint')
    sim = Simulation(path,create=not exists)
    for row in rows:
        state = sim.bar(row['timestamp'],row['prices'],row.get('intents'))
    return state


def import_rows(path):
    secure = research_runner.local(path.absolute())
    if secure.stat().st_size>1_000_000:
        raise ValueError('Import is limited to 1 MB and 256 bars')
    with secure.open(encoding='utf-8-sig') as f:
        return [json.loads(line) for line in f if line.strip()]


def knowledge(query=''):
    text = (ROOT/'KNOWLEDGE_BASE.md').read_text(encoding='utf-8')
    if not query:
        return text
    match = [section for section in text.split('\n## ')[1:] if query.casefold() in section.casefold()]
    return '\n\n'.join(match) or 'No matching knowledge records.'


def research(choice):
    # Read the release-pinned results directly. Viewing a report must never run a study.
    layouts = {
        '1': ('s72_batch', 'trend', '2010-2026/0.005', '0.005'),
        '2': ('s73_volatility', 'trend', '2008-2026/adverse', 'adverse'),
        '3': ('s74_carry', 'carry', '2013-2026/adverse', 'adverse'),
        '4': ('s77_basis', 'basis', '2022-2026/0.005', '0.01'),
    }
    if choice not in layouts:
        raise ValueError('Choose a listed archived study')
    study, metric, summary, gate_cost = layouts[choice]
    manifest = ROOT/'manifests/s78-portable-20261208T195215727838Z.json'
    expected = 'b41b677c6f850e1323f0da7b0b5887c9589e0b7db826423b59289f5447fbc63c'
    if research_runner.digest(manifest)!=expected:
        raise ValueError('Archived release manifest checksum mismatch')
    report = f'reports/{study}.json'
    raw = research_runner.local(ROOT/report).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=json.loads(manifest.read_bytes())['files'][report]:
        raise ValueError('Archived report checksum mismatch')
    result = json.loads(raw)
    period, cost = summary.split('/')
    label = cost if cost=='adverse' else '50 bp per side'
    lines = [f'{study} | {period} development data | {label}',
             'Return is annualized. Drawdown is the largest peak-to-trough loss.',
             'Annual excess is shown in basis points (bp).']
    for name in result['ranked']:
        candidate = result['candidates'][name]
        cases = candidate['cases']
        case = cases[summary]
        lines.append(f"\n{name.replace('_',' ')} | {candidate['decision']}")
        for key, title in [(metric,'Strategy'),('matched','Exposure-matched passive'),
                           ('bills','Treasury bills'),('causal','Causal passive')]:
            if key in case:
                row = case[key]
                excess = case['excess_bp'].get(key)
                relative = '' if excess is None else f'; strategy excess {excess:+.2f} bp/year'
                lines.append(f"  {title}: {row['cagr']:.3f}% return, {row['dd']:.3f}% drawdown{relative}")
        reasons = []
        windows = [row for key,row in cases.items()
                   if not key.startswith(period+'/') and key.endswith('/'+gate_cost)]
        if not candidate.get('passes_economic',all(min(row['excess_bp'].values())>25 for row in windows)):
            reasons.append('25 bp excess-return gate missed in at least one required comparison')
        gate_row = cases[period+'/'+gate_cost]
        if not candidate.get('passes_drawdown',gate_row[metric]['dd']<=gate_row['matched']['dd']):
            reasons.append('drawdown exceeded exposure-matched passive under the registered gate')
        uncertainty = candidate.get('uncertainty',{})
        p_value = uncertainty.get('holm_p',uncertainty.get('p'))
        if p_value is not None and p_value>=.05:
            reasons.append(f'statistical gate missed (p={p_value:.3f}, requires p < 0.05)')
        if reasons:
            lines.append('  Rejection reasons: '+'; '.join(reasons)+'.')
    lines.append(f'\nAll periods and cost cases: {report}')
    return '\n'.join(lines)


def print_result(result):
    print(result if isinstance(result,str) else json.dumps(result,indent=2))


def menu():
    print('SURVIVOR | Offline research and manual paper simulation')
    while True:
        print('\n1  View research results     2  Run synthetic paper demo\n'
              '3  Inspect a paper account   4  Replay local paper bars\n'
              '5  Export a paper account    6  Restore as a new account\n'
              '7  Search research knowledge 0  Exit')
        try:
            choice=input('Choose: ').strip()
            if choice=='0':
                return
            if choice=='1':
                print('1 Walk-forward models | 2 Volatility | 3 Distribution carry')
                if (ROOT/'reports/s77_basis.json').is_file():
                    print('4 Crypto basis')
                result=research(input('Study: ').strip())
            elif choice=='2':
                result=replay(input('Demo account name: ').strip(),DEMO)
            elif choice=='3':
                result=verified_state(managed('accounts',input('Account name: ').strip()))
            elif choice=='4':
                result=replay(input('Account name: ').strip(),import_rows(Path(input('Project-local JSONL path: ').strip().strip('"'))))
            elif choice=='5':
                result=database_copy(managed('accounts',input('Account name: ').strip()),
                                     managed('exports',input('New export name: ').strip()))
            elif choice=='6':
                print('Place the exported .sqlite file inside app_data/exports first.')
                source=managed('exports',input('Export name: ').strip())
                result=database_copy(source,managed('accounts',input('New account name: ').strip()),
                                     input('Export SHA-256 (optional): ').strip() or None)
            elif choice=='7':
                result=knowledge(input('Search word (blank for all): ').strip())
            else:
                print('Choose a listed number.')
                continue
            print_result(result)
        except (EOFError,KeyboardInterrupt):
            return
        except (OSError,ValueError,TypeError,sqlite3.Error) as error:
            print(f'Could not complete: {error}')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command')
    for command,arg in [('research','study'),('demo','account'),('status','account')]:
        sub.add_parser(command).add_argument(arg)
    for command,args in [('replay',('account','bars')),('export',('account','export')),
                         ('restore',('export','account'))]:
        p=sub.add_parser(command)
        for arg in args:
            p.add_argument(arg)
        if command=='restore':
            p.add_argument('--sha256')
    sub.add_parser('knowledge').add_argument('query',nargs='?',default='')
    args=parser.parse_args()
    try:
        command=args.command
        if command is None:
            menu()
            return
        if command=='research':
            result=research(args.study)
        elif command=='demo':
            result=replay(args.account,DEMO)
        elif command=='replay':
            result=replay(args.account,import_rows(Path(args.bars)))
        elif command=='status':
            result=verified_state(managed('accounts',args.account))
        elif command=='export':
            result=database_copy(managed('accounts',args.account),managed('exports',args.export))
        elif command=='restore':
            result=database_copy(managed('exports',args.export),managed('accounts',args.account),args.sha256)
        else:
            result=knowledge(args.query)
        print_result(result)
    except (OSError,ValueError,TypeError,sqlite3.Error) as error:
        parser.exit(1,f'Could not complete: {error}\n')


if __name__=='__main__':
    main()
