"""Synthetic comparative risk arithmetic using Model A execution costs."""
import json
import shared_simulation as model

MARK=10_000
EQUITY=1_000_000

def exposure_case(profile, pct, remaining):
    # Two equal simultaneous BTC/ETH exposures, integer atomic units.
    q=EQUITY*pct*model.UNIT//(200*MARK)
    cost=2*model.debit(q,MARK)
    proceeds=2*model.proceeds(q,MARK,remaining,True)
    return (cost-proceeds)/EQUITY*100

def actual_capacity():
    state=model.initial()
    state['marks']={'BTC':MARK,'ETH':MARK}
    low,high=0,20*model.UNIT
    while high-low>1:
        middle=(low+high)//2
        p=dict(q=middle,limit=MARK,stop=9900,cost=model.debit(middle,MARK))
        if model.veto(state,{'BTC':p,'ETH':p}): high=middle
        else: low=middle
    return low*2*MARK/model.UNIT/EQUITY*100

def calculate():
    return [{'profile':p,'exposure_pct':x,'entry_plus_30pct_shock':exposure_case(p,x,70),
             'entry_plus_60pct_shock':exposure_case(p,x,40),
             'peak_loss_if_already_down_4pct':100*(1-.96*(1-exposure_case(p,x,70)/100)),
             'required_sleeve_excess_pp':25/x} for p,x in
            [('Model A actual synthetic capacity',actual_capacity()),('Hypothetical 5%',5),
             ('Hypothetical 10%',10),('Hypothetical 20%',20)]]

if __name__=='__main__':
    rows=calculate()
    if not (3<rows[0]['exposure_pct']<3.3334 and
            all(a['entry_plus_30pct_shock']<b['entry_plus_30pct_shock'] for a,b in zip(rows,rows[1:]))):
        raise ValueError('Unexpected capacity or shock result')
    print(json.dumps(rows,indent=2))
