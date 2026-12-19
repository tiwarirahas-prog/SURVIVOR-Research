"""Offline shared-capital experiment. No feed, broker, strategy or monitor integration."""
import json
import sqlite3

from trial_risk import check_buy
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UNITS = 100_000_000


def positive(value, allow_zero=False):
    if type(value) is not int or not (int(not allow_zero) <= value <= 2**63-1):
        raise ValueError("Expected bounded integer units")


@dataclass(frozen=True)
class Fill:
    event_id: str
    timestamp: int
    asset: str
    side: str
    units: int
    price_cents: int
    fee_cents: int

    def values(self):
        if not isinstance(self.event_id, str) or not self.event_id.strip():
            raise ValueError("Missing event ID")
        if self.asset not in ('BTC', 'ETH') or self.side not in ('buy', 'sell'):
            raise ValueError("Unknown asset or side")
        positive(self.timestamp, True)
        positive(self.units)
        positive(self.price_cents)
        positive(self.fee_cents, True)
        return (self.event_id, self.timestamp, self.asset, self.side, self.units,
                self.price_cents, self.fee_cents)


def post(cash, holdings, fill):
    fill.values()
    value = fill.price_cents * fill.units
    sign = 1 if fill.side == 'buy' else -1
    cents = (value + UNITS-1)//UNITS if sign == 1 else value//UNITS
    if not cents:
        raise ValueError("Fill below quote currency precision")
    cash -= sign*cents + fill.fee_cents
    qty = holdings.get(fill.asset, 0) + sign*fill.units
    if min(cash, qty) < 0:
        raise ValueError("Insufficient shared cash or asset quantity")
    positive(cash, True)
    positive(qty, True)
    if qty:
        holdings[fill.asset] = qty
    else:
        holdings.pop(fill.asset, None)
    return cash


class OfflineLedger:
    def __init__(self, path, starting_cents, *, create=False):
        positive(starting_cents)
        self.path = Path(path).absolute()
        if self.path.resolve() != self.path or not self.path.is_relative_to(ROOT):
            raise ValueError("Ledger must reside inside the project")
        self.start = starting_cents
        if create:
            self.path.touch(exist_ok=False)
            with closing(self.connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE fills(id TEXT PRIMARY KEY, t INTEGER, asset TEXT, side TEXT, qty INTEGER, price INTEGER, fee INTEGER)")
                db.execute("CREATE TABLE checkpoint(singleton INTEGER PRIMARY KEY CHECK(singleton=1), start INTEGER, cash INTEGER, positions TEXT, events INTEGER)")
                db.execute("INSERT INTO checkpoint VALUES(1,?,?,?,0)", (self.start, self.start, '{}'))
        self.balances()

    def connect(self):
        db = sqlite3.connect(self.path.as_uri()+'?mode=rw', uri=True, timeout=5)
        db.execute("PRAGMA synchronous=FULL")
        return db

    def reconcile(self, db):
        cash, holdings, count, last = self.start, {}, 0, -1
        for row in db.execute("SELECT id,t,asset,side,qty,price,fee FROM fills ORDER BY rowid"):
            fill = Fill(*row)
            if fill.timestamp < last:
                raise ValueError("Out-of-order ledger")
            cash = post(cash, holdings, fill)
            count += 1
            last = fill.timestamp
        row = db.execute("SELECT start,cash,positions,events FROM checkpoint WHERE singleton=1").fetchone()
        if row != (self.start, cash, json.dumps(holdings, sort_keys=True), count):
            raise ValueError("Checkpoint and replay disagree")
        return cash, holdings, count, last

    def balances(self):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN")
            cash, holdings, count, _ = self.reconcile(db)
            return cash, holdings, count

    def record(self, fill, *, budget=None, marks=None):
        values = fill.values()
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            cash, holdings, count, last = self.reconcile(db)
            previous = db.execute("SELECT id,t,asset,side,qty,price,fee FROM fills WHERE id=?", (fill.event_id,)).fetchone()
            if previous is not None:
                if previous != values:
                    raise ValueError("Conflicting retry")
                return False
            if fill.timestamp < last:
                raise ValueError("Out-of-order fill")
            before = holdings.copy()
            new_cash = post(cash, holdings, fill)
            if fill.side == 'buy':
                check_buy(budget, fill.timestamp, marks, cash, before, new_cash, holdings)
            cash = new_cash
            db.execute("INSERT INTO fills VALUES(?,?,?,?,?,?,?)", values)
            db.execute("UPDATE checkpoint SET cash=?, positions=?, events=? WHERE singleton=1",
                       (cash, json.dumps(holdings, sort_keys=True), count+1))
            return True
