"""S70. Isolate hindsight dispersion from a causal monthly research candidate."""
import json
import research_batch as base
from freshness_replay import inputs

WINDOWS=((2008,2019),(2020,2026),(2008,2026))


class RelativeStrength:
    def fit(self,completed):
        gains=[b/a-1 for a,b in zip(completed[-13],completed[-1])]
        winner=gains.index(max(gains))
        self.weights=[.03 if i==winner and gains[i]>0 else 0. for i in range(3)]


def diagnostic_only(bars):
    months={}
    for day in sorted(bars):
        months.setdefault(day[:7],[]).append(day)
    groups=list(months.values())
    weights={}
    for i,days in enumerate(groups):
        start=bars[days[0]]
        if i+1<len(groups):
            finish=bars[groups[i+1][0]]; field=0
        else:
            finish=bars[days[-1]]; field=1
        gains=[finish[a][field]/start[a][0] for a in base.ASSETS]
        weights[days[0][:7]]=tuple(.03 if j==gains.index(max(gains)) else 0. for j in range(3))
    return weights


def compare(bars,rf,weights,a,b,cost):
    part={}
    for mode in ('trend','matched','bills'):
        r=base.evaluate(bars,rf,weights,a,b,mode,cost)
        growth=(1+r['cagr']/100)**(b-a+1)
        r['cagr']=100*(growth**(1/(b-a+1-(5/12 if b==2026 else 0)))-1)
        r['end_usd']=10000*growth
        part[mode]=r
    part['excess_bp']={mode:100*(part['trend']['cagr']-part[mode]['cagr']) for mode in ('matched','bills')}
    return part


def run():
    bars,recent=inputs()
    assert max(bars)=='2026-07-31'
    _,rf=base.load();rf.update(recent)
    oracle={}
    for a,b in WINDOWS[:2]:
        # No next-block open used to pick the last month's hindsight winner.
        block={d:r for d,r in bars.items() if a<=int(d[:4])<=b}
        oracle[str(a)]=compare(block,rf,diagnostic_only(block),a,b,0.)
    if any(p['excess_bp']['matched']<=25 for p in oracle.values()):
        return dict(dispersion=oracle,decision='stop at dispersion screen')
    weights=base.features(bars,RelativeStrength)
    result={f'{a}-{b}/{fee}':compare(bars,rf,weights,a,b,fee)
            for a,b in WINDOWS for fee in (.005,.01)}
    passes=all(min(p['excess_bp'].values())>25 for k,p in result.items() if not k.startswith('2008-2026'))
    passes &= all(p['trend']['dd']<=p['matched']['dd'] for k,p in result.items() if k.startswith('2008-2026'))
    return dict(dispersion=oracle,causal=result,decision='advance for review' if passes else 'reject economic qualification')


if __name__=='__main__': print(json.dumps(run(),indent=1))
