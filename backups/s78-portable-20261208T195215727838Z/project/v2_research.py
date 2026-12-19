import pathlib
import survivor as v1

root = pathlib.Path(v1.__file__).resolve().parent
rows = v1.load_csv(root / 'BTCUSD_COINBASE_4H_2021_2025.csv')
split = next(i for i,b in enumerate(rows) if v1.date(b[0]) == '2024-01-01')
base_source = (root / 'survivor.py').read_text(encoding='utf-8-sig')
old = "'target':entry+2*dist"
assert base_source.count(old) == 1, 'Unexpected V1 version'

def trend_signals(data):
    out = v1.signals(data)
    fast = slow = data[0][4]
    previous = False
    for i,b in enumerate(data):
        c = b[4]
        fast += (c-fast)*2/21
        slow += (c-slow)*2/81
        trend = fast > slow
        out[i]['buy'] = i >= v1.WARM-1 and trend and not previous and .002 <= out[i]['atr']/c <= .06
        out[i]['bull'] = trend
        previous = trend
    return out

print('PAPER RESEARCH ONLY')
assert trend_signals(rows)[:1000] == trend_signals(rows[:1000])

for name, crossover, no_target in [('V1',False,False),('EMA fixed target',True,False),('EMA trend exit',True,True)]:
    source = base_source.replace(old,"'target':float('inf')") if no_target else base_source
    env = {'__file__':str(root/'survivor.py'), '__name__':'research_variant'}
    exec(compile(source,'survivor_research','exec'),env)
    if crossover:
        env['signals'] = trend_signals
    for mult in (1,1.5,2):
        env['FEE'] = v1.FEE*mult
        env['SLIP'] = v1.SLIP*mult
        for period,a,z in [('2021-23',v1.WARM,split),('2024-25',split,len(rows))]:
            s = env['replay'](rows,a,z)
            ret = (env['equity'](s,s['last_close'])/v1.START-1)*100
            pnl = [x['pnl'] for x in s['journal']]
            loss = -sum(x for x in pnl if x<0)
            pf = f'{sum(x for x in pnl if x>0)/loss:.2f}' if loss else 'N/A'
            print(f'{name:17} | {mult:g}x cost | {period} | return {ret:+.2f}% | DD {s["ddmax"]*100:.2f}% | trades {len(pnl)} | PF {pf}')
