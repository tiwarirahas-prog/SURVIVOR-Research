"""S69 development-only test of portfolio-scale economic significance."""
import json
import research_batch as b
from freshness_replay import inputs


def run():
    bars, recent=inputs()
    if max(bars)!='2026-07-31':
        raise ValueError('Unexpected evaluation boundary')
    _,rf=b.load()
    rf.update(recent)
    signal=b.features(bars,b.Trend)
    targets={m:tuple(w*.03 for w in ws) for m,ws in signal.items()}
    results={}
    for lo,hi in [(2008,2019),(2020,2026),(2008,2026)]:
        years=hi-lo+1
        duration=years-(5/12 if hi==2026 else 0)
        for cost in (.005,.01):
            # At most 3% gross entry exposure; include entry and stressed exit costs.
            assert all(sum(w)*(1+cost-.70*(1-2*cost))<=.01 for w in targets.values())
            part={}
            for mode in ('trend','matched','bills'):
                metrics=b.evaluate(bars,rf,targets,lo,hi,mode,cost)
                end=(1+metrics['cagr']/100)**years
                metrics.update(cagr=100*(end**(1/duration)-1),final_usd=10000*end,
                               turnover=metrics['turnover']*years/duration)
                part[mode]=metrics
            part['excess_bp']={m:100*(part['trend']['cagr']-part[m]['cagr']) for m in ('matched','bills')}
            results[f'{lo}-{hi}/{cost}']=part
    passed=all(min(p['excess_bp'].values())>25 for k,p in results.items() if not k.startswith('2008-2026'))
    passed &= all(p['trend']['dd']<=p['matched']['dd'] for k,p in results.items() if k.startswith('2008-2026'))
    return {'decision':'advance' if passed else 'reject economic qualification','nominal_cash_final_usd':10000,'runs':results}

if __name__=='__main__': print(json.dumps(run(),indent=1))
