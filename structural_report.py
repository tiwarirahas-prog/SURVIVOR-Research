"""Verify archived data and summarize only. Never calls a strategy."""
import csv,io,json,math,sys
from pathlib import Path
import structural_lab as lab
from datetime import date
def pct(v):
    return '—' if v is None else f'{v*100:.3f}%'
def num(v):
    return '—' if v is None else f'{v:.3f}'
from structural_lab import check

FREEZE='f5aa9e4a70421ad4acb77feb823a20f3f49baa671cea3d3c10ba5c2b0a6c4a96'
RESULT='2a0695a88270bf5592c24007700a3294b68d14a9d80664b70bd726344d4684e3'
DISCOVERY='2021 passive and all discovery passive gaps are NON-CAUSAL DIAGNOSTICS. Evaluation weights use prior discovery only.'

def pinned(path, expected):
    import hashlib
    raw=Path(path).read_bytes()
    check(hashlib.sha256(raw).hexdigest()==expected, f'Archive integrity failure in {path}')
    return raw

def cached_qqq(obj, grid):
    # Only the previously pinned extract may enter the archive. No vendor fetch.
    check(set(obj)=={'rows','source'},'Unexpected metadata')
    check(obj['source']=='https://query1.finance.yahoo.com/v8/finance/chart/QQQ?period1=1577836800&period2=1785542400&interval=1d&events=div%2Csplits%2CcapitalGains','Unexpected QQQ request')
    check(len(obj['rows'])==len(grid)>0,'QQQ calendar length')
    for row,(d,times) in zip(obj['rows'],grid.items(),strict=True):
        check(len(row)==8 and row[0]==str(d) and tuple(row[1:3])==times
              and times[0]<times[1]<lab.inp.stamp(lab.END),'QQQ timestamp or fields')
        lab.bar(row[3:])

def joint_crash(assets,i):
    check(i>0 and bool(assets),'Missing prior close')
    return all(a[i][3]/a[i-1][3]-1<=-.05 for a in assets)

def elapsed(series,opens):
    # Apply archived session exposure to its open-to-next-open elapsed time.
    check(len(series)==len(opens)>=2,'Invalid sample')
    weighted=0.
    for row,t,u in zip(series[:-1],opens[:-1],opens[1:],strict=True):
        check(t<u and row[1]>0 and 0<=row[6]<=row[1],'Invalid exposure or time')
        weighted+=(u-t)*row[6]/row[1]
    return weighted/(opens[-1]-opens[0])

def time_in_market(trades, opens_by_date, legs):
    """Elapsed fraction with any open position, measured from recorded fills."""
    check(bool(opens_by_date) and legs>0,'Missing execution calendar')
    start,end=min(opens_by_date.values()),max(opens_by_date.values())
    check(start<end,'Empty exposure window')
    intervals=[]
    for trade in trades:
        entry,exit_day=trade[:2]
        leg=trade[-1]
        check(type(leg) is int and 0<=leg<legs and entry in opens_by_date and exit_day in opens_by_date,'Unknown fill')
        left,right=opens_by_date[entry],opens_by_date[exit_day]
        check(left<right,'Invalid fill interval')
        intervals.append((left,right,leg))
    previous_by_leg={}
    union=0
    through=start
    for left,right,leg in sorted(intervals):
        check(left>=previous_by_leg.get(leg,start),'Overlapping same-asset fills')
        previous_by_leg[leg]=right
        union+=max(0,right-max(left,through))
        through=max(through,right)
    return union/(end-start)

def verify():
    pins=json.loads(pinned(lab.CFG,FREEZE))
    check(lab.freeze()==pins,'Frozen inputs or code changed')
    data=json.loads(pinned(lab.OUT,RESULT))
    check(data['freeze']==FREEZE,'Wrong experiment')
    grid=lab.inp.sessions()
    cached_qqq(json.loads(pinned(lab.Q,pins[lab.Q])),grid)
    print(DISCOVERY)
    audit={'freeze':FREEZE,'result':RESULT,'benchmark_warning':DISCOVERY,
           'passive_elapsed':None,'source_metadata':'Historical raw response unavailable. Pinned rows only.',
           'exposure_basis':'Primary close weight applied from each session open to next open, including closed hours. Proxy only.'}
    markets,_=lab.read()
    stream=io.StringIO(newline='')
    w=csv.writer(stream,lineterminator='\n')
    w.writerow(['id','scenario','arm','status','start','end','bp_side','lag','params','cagr','vol','sharpe','sortino','calmar','information','dd','exposure','turnover','trades','gap_bills','gap_passive'])
    for k in 'ABC':w.writerow([k,'screen','none','MATERIAL DUPLICATE']+['']*16)
    lines=['# Structural V2 | verified performance tables','', 'USD research sleeves. All percent gaps in this report are percentage points when subtracted. Annualization of the partial discovery window is unreliable. All other scenarios refer to the common evaluation within each candidate. Full precision paths and block tests are in reports/structural_v2.json. No promotion.']
    for k,r in data['results'].items():
        days,assets=markets[k]
        base=r['scenarios']['30'];s=base['signal']
        series=r['daily']
        check(len(r['trades'])==s['count'],'Trade count')
        check(math.isclose(series[-1][1]-1,sum(t[4] for t in r['trades'])+sum(x[-1] for x in series),abs_tol=1e-10),'Cash reconciliation')
        for i,n in enumerate(['signal','passive','buy_hold','bills','zero'],1):
            check(math.isclose(series[-1][i],math.prod(1+x for x in base[n]['annual'].values()),abs_tol=1e-10),'Annual reconciliation')
        # Correct the descriptive crash selector per original validation plan.
        dates=[date.fromisoformat(row[0]) for row in series]
        lab.valid(dates,[d for d in days if lab.EV<=d<=lab.STOP])
        opens=[grid[d][0] if k=='E' else lab.inp.stamp(d) for d in dates]
        indices={d:i for i,d in enumerate(days)}
        crash=[j for j,d in enumerate(dates[:-1]) if joint_crash(assets,indices[d])]
        check(len(crash)=={'D':47,'E':4}[k],'Crash count')
        g=[math.prod(series[j][i]/(series[j-1][i] if j else 1.) for j in crash)-1 for i in (1,2,4)]
        lines+=['',f'## {k} | {base["start"]} through {base["end"]}', '',
            'Scenario | Signal CAGR | Bills | Passive | Buy/hold | Exposure | DD | Sharpe | Round trips | Turnover ×/yr',
            '---|---:|---:|---:|---:|---:|---:|---:|---:|---:']
        for name,v in [('discovery',r['discovery']),*r['scenarios'].items()]:
            m=v['signal']
            lines.append(' | '.join([name,*[pct(v[n]['cagr']) for n in ('signal','bills','passive','buy_hold')],pct(m['exposure']),pct(m['dd']),num(m['sharpe']),str(m['count']),num(m['turnover'])]))
            for arm in ('signal','bills','zero','buy_hold','passive'):
                a=v[arm]
                w.writerow([k,name,arm,'evaluated' if arm=='signal' else 'control',v['start'],v['end'],v['bp'] if arm not in ('zero','bills') else 0,v['delay'] if arm=='signal' else '',str(v['args']) if arm=='signal' else '',*[a[t] for t in ('cagr','vol','sharpe','sortino','calmar','information','dd','exposure','turnover')],a.get('count',''),a['cagr']-v['bills']['cagr'],a['cagr']-v['passive']['cagr']])
        lines+=['','30 bp risk and controls','', 'Arm | Vol | Sharpe | Sortino | Calmar | IR | DD | Exposure | Turnover ×/yr','---|---:|---:|---:|---:|---:|---:|---:|---:']
        for n in ('signal','passive','buy_hold','bills','zero'):
            a=base[n]
            lines.append(' | '.join([n,pct(a['vol']),*[num(a[t]) for t in ('sharpe','sortino','calmar','information')],pct(a['dd']),pct(a['exposure']),num(a['turnover'])]))
        lines+=['','Window at 30 bp | Signal | Bills | Passive | Buy/hold','---|---:|---:|---:|---:']
        for y in ['2021',*s['annual']]:
            b=r['discovery'] if y=='2021' else base
            lines.append(y+' | '+' | '.join(pct(b[n]['annual'][y]) for n in ('signal','bills','passive','buy_hold')))
        for name,x in r['segments'].items():
            lines.append(name+' | '+' | '.join(pct(x[n]) for n in ('signal','bills','passive','buy_hold')))
        lines+=['','Trade statistics at 30 bp (calendar days, net fractions).', '',
                ' · '.join(t+' '+(num if t in ('days','pf','loss_streak') else pct)(s[t]) for t in ('days','win_rate','avg_win','avg_loss','pf','expectancy','largest3_share','loss_streak')),
                '', 'Tail metrics at 30 bp. '+', '.join(t+' '+pct(s[t]) for t in ('worst_day','worst_week','worst_month','es5'))+f'. Underwater {s["underwater_days"]} days. Worst held gap {pct(r["gap"])}.',
                '',f'Crash-day correction from stored marks, {len(crash)} sessions. Signal / passive / bills compounded on those dates '+ ' / '.join(map(pct,g))+'. These are conditional diagnostics only.',
                '', 'Regime | Sessions | Signal | Bills | Passive','---|---:|---:|---:|---:']
        for tag,x in r['diagnostics'].items():
            if tag in ('rolling','omit_year'):continue
            lines.append(f'{tag} | {x["n"]} | '+ ' | '.join(pct(x[n]) for n in ('signal','bills','passive')))
        rolling=r['diagnostics']['rolling']
        lines+=['',f'Worst 63-session DD {pct(max(x[1] for x in rolling))}. Worst rolling gap against passive {pct(min(x[2] for x in rolling))}, bills {pct(min(x[3] for x in rolling))}.',
                '', 'Failed gates — '+', '.join(r['failed'])+'.']
        proxy=elapsed(series,opens)
        occupied=time_in_market(r['trades'],dict(zip((str(d) for d in dates),opens)),len(assets))
        check(all((row[6]>0)==any(t[0]<=row[0]<t[1] for t in r['trades']) for row in series),'Trade intervals differ from stored risky holdings')
        print(k,'elapsed time with any position',pct(occupied))
        audit[k]=dict(session_mean=s['exposure'],elapsed_proxy=proxy,
                      crash_dates=[str(dates[j]) for j in crash],
                      crash_compounded=dict(zip(('signal','passive','bills'),g)))
        print(k,'session mean',pct(s['exposure']),'elapsed proxy',pct(proxy),'crash sessions',len(crash))
    files={'STRUCTURAL_ALPHA_TRIAL_LEDGER.csv':stream.getvalue(),'STRUCTURAL_ALPHA_TABLES.md':'\n'.join(lines)+'\n'}
    for name,body in files.items():
        check(Path(name).read_text(encoding='utf-8')==body,'Archive mismatch '+name)
    check(len(list(csv.reader(io.StringIO(stream.getvalue()))))==134,'Ledger length')
    print('Verified 130 paths and 3 exclusions')
    return audit

def main(args):
    check(args in (['verify'],['check'],['supplement']),'Use verify, check or supplement')
    result=verify()
    path=Path('reports/structural_v2_integrity.json')
    if args==['supplement']:
        with path.open('x',encoding='utf-8') as f:
            json.dump(result,f,indent=2,allow_nan=False)
    check(json.loads(path.read_bytes())==result,'Integrity supplement mismatch')
    print('Verified integrity supplement. Elapsed passive exposure unavailable.')

if __name__=='__main__':main(sys.argv[1:])
