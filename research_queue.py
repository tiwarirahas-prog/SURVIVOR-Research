"""Bounded offline jobs. The worker uses the existing research runner's accounting."""
import argparse
from contextlib import closing
from datetime import date, datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

import research_runner as runner
from walk_forward_models import uncertainty, holm

ROOT = runner.ROOT
BOUNDARY = date(2026, 8, 1)
DB = ROOT / 'research_queue.sqlite'
COSTS = (.005, .01)
PHASES = ('prepare', 'score')
MAX_SECONDS = 120
MAX_ATTEMPTS = 2


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(obj):
    return hashlib.sha256(encode(obj).encode()).hexdigest()


def day(value):
    parsed = date.fromisoformat(value)
    require(parsed.isoformat() == value and parsed < BOUNDARY, 'Invalid or reserved observation date')
    return parsed


def fingerprint(spec, forecasts):
    if spec['kind']=='factor_panel':
        return digest(['frozen_factor_panel',spec['years']])
    # IDs, hypothesis wording, budgets, citations and thresholds cannot create a new trial.
    if spec['kind'] in ('crypto_a','crypto_b'):
        return digest(['discovery_v2',spec['kind'],spec['years']])
    return digest([spec['kind'], spec['years'], [[r['period'], r['weights']] for r in forecasts]])


def validate(spec):
    require(set(spec) == {'id','hypothesis','kind','years','seconds','prerequisites','forecasts'},
            'Unexpected job fields or parameter search')
    require(re.fullmatch(r'[a-z][a-z0-9_]{0,39}',spec['id']) and spec['hypothesis'].strip(), 'Invalid job ID or hypothesis')
    require(spec['kind'] in ('synthetic','development','crypto_a','crypto_b','factor_panel'), 'Unsupported mode')
    lo,hi = spec['years']
    require(type(lo) is int and type(hi) is int and 2020<=lo<hi<=2025, 'Only complete development years 2020–2025')
    seconds = spec['seconds']
    require(type(seconds) is int and 2<=seconds<=MAX_SECONDS, 'Invalid total runtime budget')
    pr = spec['prerequisites']
    require(set(pr)=={'source','sha256','admission'} and pr['admission'].strip()
            and re.fullmatch(r'[0-9a-f]{64}',pr['sha256']), 'Pin source and record admission evidence')
    rows = spec['forecasts']
    if spec['kind'] in ('crypto_a','crypto_b','factor_panel'):
        require(spec['years']==[2022,2025] and rows==[],'Only frozen Discovery V2 crypto definitions are eligible')
        return spec
    require(isinstance(rows,list) and len(rows)==(hi-lo+1)*12 and digest(rows)==pr['sha256'],
            'Need a complete, checksum-pinned monthly forecast panel')
    for i,r in enumerate(rows):
        require(set(r)=={'period','known','through','weights'}, 'Unexpected forecast field')
        period=f'{lo+i//12}-{1+i%12:02}'
        require(r['period']==period and day(r['through'])<=day(r['known'])<day(period+'-01'),
                'Forecast must precede its decision month')
        weights=r['weights']
        require(len(weights)==len(runner.base.ASSETS) and all(type(w) in (int,float)
                and math.isfinite(w) and 0<=w<=.01 for w in weights), 'Invalid fixed weights')
        # Normalize negative zero and int/float zeros before hashing.
        r['weights']=[float(w) if w else 0. for w in weights]
    # Verify the hash before normalizing, then freeze normalized bytes.
    pr['sha256']=digest(rows)
    return spec


def provenance(spec):
    if spec['kind']=='factor_panel':
        import factor_review
        source=runner.local(ROOT/spec['prerequisites']['source'])
        require(source==ROOT/'FACTOR_FREEZE.md' and runner.digest(source)==spec['prerequisites']['sha256'],'Factor freeze mismatch')
        return dict(adapter=runner.digest(Path(__file__)),inputs=factor_review.pins(),python=sys.version.split()[0])
    if spec['kind'] in ('crypto_a','crypto_b'):
        import discovery_crypto as crypto
        pr=spec['prerequisites']
        path=runner.local(ROOT/pr['source'])
        require(path.parent==ROOT/'research_intake' and path.name.endswith('.md')
                and runner.digest(path)==pr['sha256'],'Frozen crypto specification differs')
        return dict(adapter=runner.digest(Path(__file__)), inputs=crypto.admission(spec['kind'][-1].upper()),
                    specification=pr['sha256'], python=sys.version.split()[0])
    if spec['kind']=='synthetic':
        return {'adapter':runner.digest(Path(__file__)), 'runner':runner.digest(Path(runner.__file__)),
                'python':sys.version.split()[0]}
    p=runner.local(ROOT/spec['prerequisites']['source'])
    # The source must be research metadata, within the project's dedicated intake.
    require(p.parent==ROOT/'research_intake' and p.suffix=='.json', 'Source must be an admitted research_intake JSON panel')
    panel=json.loads(p.read_bytes())
    copy=dict(spec,forecasts=panel)
    copy['prerequisites']=dict(spec['prerequisites'],sha256=digest(panel))
    require(validate(copy)['forecasts']==spec['forecasts'], 'Source differs from frozen forecasts')
    return runner.provenance(Path(__file__), (p,))


def synthetic_panel(lo,hi):
    bars={}
    rates={}
    for y in range(lo-2,hi+1):
        for m in range(1,13):
            i=(y-lo+2)*12+m
            rates[f'{y}{m:02}']=.001
            for d in (1,10,20):
                bars[f'{y}-{m:02}-{d:02}']={
                    a:(100+i*(j+1)/4,100+i*(j+1)/4+d/100)
                    for j,a in enumerate(runner.base.ASSETS)}
    return bars,rates


def market(spec):
    lo,hi=spec['years']
    if spec['kind']=='development':
        bars,rates=runner.pinned_inputs()
    else:
        bars,rates=synthetic_panel(lo,hi)
    require(all(day(d)<BOUNDARY for d in bars), 'Unexpected market dates')
    bounded={d:v for d,v in bars.items() if lo-2<=int(d[:4])<=hi}
    require(bool(bounded),'Empty development panel')
    return bounded,rates


def prepare(spec):
    # Predictions are committed by the supervisor before the score worker starts.
    return [dict(r,horizon=r['period']+'-end') for r in spec['forecasts']]


def score(spec, predictions, as_of):
    require(predictions==prepare(spec), 'Predictions differ from the frozen panel')
    cutoff=day(as_of)
    lo,hi=spec['years']
    require(cutoff>date(hi,12,31),'Outcome horizon has not elapsed')
    bars,rates=market(spec)
    days={}
    for d in sorted(bars):
        days.setdefault(d[:7],[]).append(d)
    assets=runner.base.ASSETS
    prev=[]
    baseline={}
    horizons={}
    for month,sessions in sorted(days.items()):
        if len(prev)>=13:
            baseline[month]=tuple(.01 if end>start else 0. for start,end in zip(prev[-13],prev[-1]))
        prev.append([bars[sessions[-1]][a][1] for a in assets])
        if int(month[:4])>=lo:
            require(day(sessions[-1])<cutoff,'Immature outcome')
            horizons[month]=sessions[-1]
    targets={r['period']:tuple(r['weights']) for r in predictions}
    require(targets.keys()==horizons.keys() and targets.keys()<=baseline.keys(),'Missing calendar coverage')
    require(any(baseline[m]!=targets[m] for m in targets),'Candidate duplicates the unchanged baseline')
    outcomes=[]
    for row in predictions:
        month=row['period']
        first,last=days[month][0],horizons[month]
        returns=[bars[last][a][1]/bars[first][a][0]-1 for a in assets]
        total=sum(row['weights'])
        picked=sum(w*r for w,r in zip(row['weights'],returns))/total if total else None
        outcomes.append(dict(period=month,entry=first,matured=last,asset_returns=returns,
                             selected_round_trip={str(f):((1+picked)*(1-f)/(1+f)-1 if total else None)
                                                  for f in COSTS}))
    periods=[(lo,hi),*((y,y) for y in range(lo,hi+1))]
    cases={}
    gaps={arm:[] for arm in ('baseline','matched','bills')}
    for a,b in periods:
        for fee in COSTS:
            arms=runner.compare(bars,rates,targets,assets,a,b,fee,1)
            arms.pop('excess_bp')
            arms['baseline']=runner.replay(bars,rates,baseline,assets,a,b,fee,'trend',1)
            excess={arm:100*(arms['trend']['cagr']-arms[arm]['cagr']) for arm in gaps}
            cases[f'{a}-{b}/{fee}']={'arms':arms,'excess_bp':excess}
            if a==b and fee==max(COSTS):
                for arm in gaps:
                    gaps[arm].append(math.log(arms['trend']['end_usd']/arms[arm]['end_usd']))
    tests={arm:uncertainty(series) for arm,series in gaps.items()}
    holm(tests)
    reasons=[]
    if any(min(x['excess_bp'].values())<=0 for x in cases.values()):
        reasons.append('Nonpositive net excess against at least one control, year or cost scenario')
    if any(x['arms']['trend']['dd']>x['arms']['matched']['dd'] for x in cases.values()):
        reasons.append('Drawdown exceeded exposure-matched passive')
    uncertainty_reasons=[]
    if hi-lo+1<4:
        uncertainty_reasons.append('Fewer than four annual observations')
    if any(x['holm_p']>=.05 or x['interval_bp'][0]<=0 for x in tests.values()):
        uncertainty_reasons.append('Paired yearly bootstrap or multiplicity gate failed')
    verdict='REJECTED' if reasons else 'INCONCLUSIVE' if uncertainty_reasons else 'RESEARCH REVIEW'
    return dict(scope=spec['kind'],verdict=verdict,reasons=reasons+uncertainty_reasons,
                cases=cases,uncertainty=tests,horizons=horizons,outcomes=outcomes,
                limit='Research only. Annual resampling is descriptive. No deployment or promotion.')


SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE NOT NULL, spec TEXT NOT NULL,
  frozen TEXT NOT NULL, provenance TEXT NOT NULL, status TEXT NOT NULL,
  spent INTEGER NOT NULL DEFAULT 0, tries INTEGER NOT NULL DEFAULT 0,
  predictions TEXT, result TEXT, detail TEXT
);
CREATE TABLE IF NOT EXISTS journal (
  seq INTEGER PRIMARY KEY, id TEXT NOT NULL, utc TEXT NOT NULL, status TEXT NOT NULL, detail TEXT
);
"""


class Queue:
    def __init__(self, db):
        self.db = db
        db.row_factory=sqlite3.Row
        db.executescript(SCHEMA)

    def event(self, ident, status, detail=None):
        self.db.execute('INSERT INTO journal(id,utc,status,detail) VALUES(?,?,?,?)',
                        (ident,datetime.now(timezone.utc).isoformat(),status,detail))

    def add(self, spec):
        spec=validate(json.loads(encode(spec)))
        frozen=digest(spec)
        source=encode(provenance(spec))
        try:
            with self.db:
                self.db.execute(
                    'INSERT INTO jobs(id,fingerprint,spec,frozen,provenance,status) VALUES(?,?,?,?,?,?)',
                    (spec['id'],fingerprint(spec,spec['forecasts']),encode(spec),frozen,source,'queued'))
                self.event(spec['id'],'queued')
        except sqlite3.IntegrityError as exc:
            raise ValueError('Duplicate experiment ID or forecast configuration') from exc
        return frozen

    def step(self, ident, as_of, worker, *, recover=False):
        require(day(as_of)<=datetime.now(timezone.utc).date(),'Future as-of date')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            row=self.db.execute('SELECT * FROM jobs WHERE id=?',(ident,)).fetchone()
            require(row is not None,'Unknown experiment')
            spec=json.loads(row['spec'])
            require(digest(spec)==row['frozen'],'Frozen specification mismatch')
            if row['status'] in ('done','failed'):
                self.db.commit()
                return row['status']
            require(encode(provenance(spec))==row['provenance'],'Frozen code or provenance mismatch')
            active=row['status'] in ('running_prepare','running_score')
            if active and not recover:
                raise ValueError('Previously claimed. Use resume after the worker has stopped.')
            phase='score' if row['predictions'] is not None else 'prepare'
            if phase=='score' and day(as_of)<=date(spec['years'][1],12,31):
                self.db.commit()
                return 'waiting for mature outcomes'
            if phase=='score':
                predicted=self.db.execute(
                    "SELECT detail FROM journal WHERE id=? AND status='predicted' ORDER BY seq DESC LIMIT 1",
                    (ident,)).fetchone()
                require(predicted is not None and predicted[0]==digest(json.loads(row['predictions'])),
                        'Prediction checkpoint hash mismatch')
            remaining=spec['seconds']-row['spent']
            # Reserve a hard limit before starting. Never refund interrupted attempts.
            allot=min(remaining,max(1,spec['seconds']//3))
            if row['tries']>=MAX_ATTEMPTS or allot<1:
                self.db.execute("UPDATE jobs SET status='failed',detail=? WHERE id=?",('Budget exhausted',ident))
                self.event(ident,'failed','Budget exhausted')
                self.db.commit()
                return 'failed'
            tries=row['tries']+1
            token=row['spent']+allot
            self.db.execute('UPDATE jobs SET status=?,spent=?,tries=? WHERE id=?',
                            ('running_'+phase,token,tries,ident))
            self.event(ident,'running_'+phase,str(allot))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        try:
            payload=worker(phase,spec,json.loads(row['predictions']) if row['predictions'] else None,as_of,allot)
            require(encode(provenance(spec))==row['provenance'],'Inputs changed during worker execution')
            if phase=='prepare' and spec['kind'] not in ('crypto_a','crypto_b','factor_panel'):
                require(payload==prepare(spec),'Invalid worker predictions')
            state='predicted' if phase=='prepare' else 'done'
            detail=None
        except Exception as exc:
            payload=None
            state='failed'
            detail=str(exc)[:500]
        with self.db:
            col='predictions' if phase=='prepare' else 'result'
            n=self.db.execute(
                f'UPDATE jobs SET status=?,{col}=?,detail=?,tries=0 WHERE id=? AND spent=? AND status=?',
                (state,encode(payload) if payload is not None else None,detail,ident,token,'running_'+phase))
            require(n.rowcount==1,'Claim was superseded. Discarded worker output.')
            self.event(ident,state,digest(payload) if state=='predicted' else detail)
        return state


def worker(phase,spec,predictions,as_of,limit):
    args=[sys.executable,'-B',str(Path(__file__)),'_worker',phase]
    result=subprocess.run(args,input=encode([spec,predictions,as_of,provenance(spec)]),text=True,
                          capture_output=True,timeout=limit,cwd=ROOT)
    require(result.returncode==0,'Worker failed: '+result.stderr[-350:])
    return json.loads(result.stdout)


def demo_spec():
    rows=[]
    for y in (2021,2022):
        for m in range(1,13):
            known=(date(y,m,1).toordinal()-1)
            d=date.fromordinal(known).isoformat()
            rows.append(dict(period=f'{y}-{m:02}',known=d,through=d,weights=[0.,.01,0.]))
    return dict(id='synthetic_demo',hypothesis='Synthetic workflow fixture, no market evidence',
                kind='synthetic',years=[2021,2022],seconds=30,forecasts=rows,
                prerequisites=dict(source='synthetic fixture',sha256=digest(rows),admission='Fabricated test prices'))


def main():
    if len(sys.argv)==3 and sys.argv[1]=='_worker':
        spec,predictions,as_of,pins=json.load(sys.stdin)
        require(sys.argv[2] in PHASES,'Invalid worker phase')
        require(provenance(spec)==pins,'Worker provenance mismatch')
        if spec['kind']=='factor_panel':
            import factor_review
            result=factor_review.prepare() if sys.argv[2]=='prepare' else factor_review.score(predictions,as_of)
        elif spec['kind'] in ('crypto_a','crypto_b'):
            import discovery_crypto as crypto
            track=spec['kind'][-1].upper()
            result=crypto.prepare(track) if sys.argv[2]=='prepare' else crypto.score(track,predictions,as_of)
        else:
            result=prepare(spec) if sys.argv[2]=='prepare' else score(spec,predictions,as_of)
        require(provenance(spec)==pins,'Worker inputs changed')
        print(encode(result))
        return
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['status','demo','register','run','resume','show'],nargs='?',default='status')
    parser.add_argument('value',nargs='?')
    parser.add_argument('--as-of',default='2026-07-31')
    args=parser.parse_args()
    require(args.action in ('status','demo') or bool(args.value),'Supply a job ID or specification path')
    # Serialize CLI workers, including recovery. A killed supervisor releases
    # this lock. Orphaned subprocesses only emit stdout and cannot publish.
    with closing(sqlite3.connect(runner.local(ROOT/'research_queue_lock.sqlite'),timeout=0)) as lock:
        lock.execute('BEGIN EXCLUSIVE')
        command(args)


def command(args):
    with closing(sqlite3.connect(runner.local(DB))) as db:
        q=Queue(db)
        if args.action=='register':
            path=runner.local(ROOT/args.value)
            require(path.parent==ROOT/'research_intake' and path.name.endswith('.job.json'),
                    'Explicitly select an admitted research_intake/*.job.json')
            print(q.add(json.loads(path.read_bytes())))
        elif args.action=='status':
            print(json.dumps([dict(r) for r in db.execute('SELECT id,status,spent,detail FROM jobs ORDER BY id')],indent=2))
        elif args.action=='show':
            row=db.execute('SELECT * FROM jobs WHERE id=?',(args.value,)).fetchone()
            require(row is not None,'Unknown experiment')
            print(json.dumps(dict(row),indent=2))
        else:
            ident='synthetic_demo' if args.action=='demo' else args.value
            if args.action=='demo' and not db.execute('SELECT 1 FROM jobs WHERE id=?',(ident,)).fetchone():
                q.add(demo_spec())
            status=q.step(ident,args.as_of,worker,recover=args.action=='resume')
            if status=='predicted':
                status=q.step(ident,args.as_of,worker)
            print(ident,status)
            if status=='done':
                print(json.loads(db.execute('SELECT result FROM jobs WHERE id=?',(ident,)).fetchone()[0])['verdict'])
            elif status=='failed':
                print(db.execute('SELECT detail FROM jobs WHERE id=?',(ident,)).fetchone()[0])
                raise SystemExit(1)


if __name__=='__main__':
    main()
