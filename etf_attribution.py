"""E66 sequential research diagnostics. No changes to the operating simulator."""
import json
from etf_rotation_study import inputs, panel, shadow


def run():
    bars,picks=inputs()
    ends={}
    for day in sorted(bars):
        ends[day[:7]]=day
    months=sorted(ends)
    tactical={}
    for i in range(14,len(months)):
        a,b=(bars[ends[months[i-j]]]['SPY'][3] for j in (14,2))
        tactical[months[i]]='SPY' if b>a else None
    results={}
    for lo,hi in ((2001,2009),(2010,2019),(2001,2019)):
        days=sorted(d for d in bars if lo<=int(d[:4])<=hi)
        results[f'{lo}-{hi}']={'shadow_without_review':shadow(bars,picks,days,enforce_review=False),
            'tactical':{str(f):panel(bars,tactical,days,'rotation',f,1) for f in (0,.001,.005)}}
    return results


if __name__=='__main__': print(json.dumps(run(),indent=2))
