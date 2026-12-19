"""Approved offline simulation. Advance explicitly by one synchronized four-hour mark."""
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent
POLICY = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
STEP = 14400
UNIT = 100_000_000
ASSETS = {'BTC', 'ETH'}


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def initial():
    return dict(last=None, cash=1000000, equity=1000000, peak=1000000, daystart=1000000,
                daily=False, halt=False, review=False, streak=0, cooldown=0, pnl=[],
                positions={}, pending={}, marks={}, decisions=[], tail_loss_cents=0)


def debit(q, price):
    # Adverse 10 bp slippage and 40 bp fee, round debit up to the cent.
    den = UNIT*10000**2
    return (q*price*10010*10040+den-1)//den


def proceeds(q, price, remaining_pct=100, stress=False):
    slip, fee = (9980, 9920) if stress else (9990, 9960)
    return q*price*remaining_pct*slip*fee//(100*UNIT*10000**2)


def mark(s):
    s['equity'] = s['cash'] + sum(proceeds(p['q'], s['marks'][a]) for a,p in s['positions'].items())
    s['peak'] = max(s['peak'], s['equity'])
    s['daily'] |= 100*s['equity'] <= 99*s['daystart']
    s['halt'] |= 100*s['equity'] <= 95*s['peak']


def shock_proceeds(order, mark_price, proposed):
    # A discounted buy cannot earn the gap back to the old mark on entry.
    # Filled positions always use their current mark, even after appreciation.
    reference = min(mark_price, order['limit']) if proposed else mark_price
    return proceeds(order['q'], reference, 70, True)


def veto(s, orders):
    eq = s['equity']
    available = s['cash'] - sum(p['cost'] for p in orders.values())
    if available < 0:
        return 'cash'
    total = stop_loss = 0
    crashed = available
    for asset,p in (s['positions'] | orders).items():
        price = s['marks'][asset]
        value = (p['q']*price+UNIT-1)//UNIT
        loss = max(0,p['cost']-proceeds(p['q'],p['stop']))
        if loss*400 > eq or value*20 > eq:
            return 'position limit'
        stop_loss += loss
        total += value
        crashed += shock_proceeds(p, price, asset in orders)
    if stop_loss*200 > eq or total*10 > eq or (eq-crashed)*100 > eq:
        return 'portfolio limit'
    return ''


def advance(s, t, prices, intents):
    if type(t) is not int or t < 0 or t%STEP or (s['last'] is not None and t != s['last']+STEP):
        raise ValueError('Missing or misaligned bar')
    if set(prices)!=ASSETS or any(type(p) is not int or p<=0 for p in prices.values()):
        raise ValueError('Both synchronized positive cent prices required')
    if not isinstance(intents,dict) or set(intents)-ASSETS:
        raise ValueError('Invalid order batch')
    if s['last'] is None or t//86400 != s['last']//86400:
        s.update(daystart=s['equity'], daily=False)
    s.update(last=t, marks=prices, decisions=[])
    mark(s)
    blocked=lambda: s['daily'] or s['halt'] or s['review'] or t<s['cooldown']
    for a,p in list(s['positions'].items()):
        if prices[a] <= p['stop'] or s['daily'] or s['halt'] or s['review'] or intents.get(a)=='exit':
            received=proceeds(p['q'],prices[a])
            profit=received-p['cost']
            s['cash']+=received
            del s['positions'][a]
            s['pnl']=(s['pnl']+[profit])[-30:]
            s['review'] |= len(s['pnl'])==30 and sum(s['pnl'])<0
            s['streak']=s['streak']+1 if profit<0 else 0
            if s['streak']==3:
                s.update(streak=0,cooldown=t+13*STEP)
            s['decisions'].append([a,'exit'])
            mark(s)
    # Reservations expire at the next mark. Release old holds, then reauthorize
    # each eligible fill atomically in stable symbol order.
    pending=s['pending']
    s['pending']={}
    for a,p in sorted(pending.items()):
        if blocked() or intents.get(a) in ('cancel','exit') or not p['stop']<prices[a]<=p['limit']:
            s['decisions'].append([a,'cancel'])
            continue
        p=dict(p,cost=debit(p['q'],prices[a]))
        reason=veto(s,{a:p})
        if reason:
            s['decisions'].append([a,reason])
        else:
            s['cash']-=p['cost']
            s['positions'][a]=p
            mark(s)
            s['decisions'].append([a,'fill'])
    for a,request in sorted(intents.items()):
        if request in ('cancel','exit'):
            continue
        if not isinstance(request,list) or len(request)!=3 or any(type(x) is not int or x<=0 for x in request):
            raise ValueError('Expected [quantity in atomic units, limit cents, stop cents]')
        q,limit,stop=request
        if not stop<min(limit,prices[a]):
            raise ValueError('Invalid stop')
        if blocked() or a in s['positions']:
            s['decisions'].append([a,'blocked'])
            continue
        order=dict(q=q,limit=limit,stop=stop,cost=debit(q,limit))
        reason=veto(s,s['pending'] | {a:order})
        if not reason:
            s['pending'][a]=order
        s['decisions'].append([a,reason or 'reserve'])
    s['tail_loss_cents']=max(0,s['equity']-s['cash']-sum(
        proceeds(p['q'],prices[a],40,True) for a,p in s['positions'].items()))
    return s


class Simulation:
    def __init__(self,path,*,create=False):
        self.path=Path(path).absolute()
        if self.path.resolve()!=self.path or not self.path.is_relative_to(ROOT):
            raise ValueError('Project-local database required')
        if create:
            self.path.touch(exist_ok=False)
            with closing(self.connect()) as db, db:
                db.execute('BEGIN IMMEDIATE')
                db.execute('CREATE TABLE bars(t INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
                db.execute('CREATE TABLE checkpoint(id INTEGER PRIMARY KEY CHECK(id=1), policy TEXT, state TEXT)')
                db.execute('INSERT INTO checkpoint VALUES(1,?,?)',(POLICY,encode(initial())))
        self.state()

    def connect(self):
        db=sqlite3.connect(self.path.as_uri()+'?mode=rw', uri=True)
        db.execute('PRAGMA synchronous=FULL')
        return db

    def replay(self,db):
        s=initial()
        for t,payload in db.execute('SELECT t,payload FROM bars ORDER BY t'):
            advance(s,t,*json.loads(payload))
        if db.execute('SELECT policy,state FROM checkpoint WHERE id=1').fetchone()!=(POLICY,encode(s)):
            raise ValueError('Policy or recovered risk state mismatch')
        return s

    def state(self):
        with closing(self.connect()) as db,db:
            db.execute('BEGIN')
            return self.replay(db)

    def bar(self,t,prices,intents=None):
        payload=encode([prices,{} if intents is None else intents])
        with closing(self.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            s=self.replay(db)
            prior=db.execute('SELECT payload FROM bars WHERE t=?',(t,)).fetchone()
            if prior:
                if prior!=(payload,):
                    raise ValueError('Conflicting retry')
                return s
            advance(s,t,*json.loads(payload))
            db.execute('INSERT INTO bars VALUES(?,?)',(t,payload))
            db.execute('UPDATE checkpoint SET state=? WHERE id=1',(encode(s),))
            return s
