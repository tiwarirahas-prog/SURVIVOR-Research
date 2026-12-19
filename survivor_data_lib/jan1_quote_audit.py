"""One-day data-quality audit; no signal-outcome joins or strategy simulation."""
import csv
import gzip
import hashlib
import io
import json
import math
from array import array
from bisect import bisect_right
from collections import Counter
from datetime import UTC, date, datetime
from heapq import nlargest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from zipfile import ZipFile

from .crypto_vision import audit, bounds, read_public

DAY = date(2024, 1, 1)
BEGIN, END = (int(t.timestamp()) * 1_000_000 for t in bounds(DAY))
CUTOFFS = range(BEGIN + 900_000_000, END, 900_000_000)
DELAYS = (250_000, 1_000_000, 5_000_000)
FIELDS = ["exchange", "symbol", "timestamp", "local_timestamp", "ask_amount",
          "ask_price", "bid_price", "bid_amount"]


def quantiles(values):
    values = sorted(values)
    return {str(q): round(values[round((len(values) - 1) * q)], 8)
            for q in (0, .05, .5, .95, .99, 1)} if values else {}


def iso(us):
    return datetime.fromtimestamp(us / 1_000_000, UTC).isoformat()


def quotes(symbol):
    url = f"https://datasets.tardis.dev/v1/coinbase/quotes/2024/01/01/{symbol}.csv.gz"
    headers = {"Accept-Encoding": "identity", "Range": "bytes=0-99999999"}
    with urlopen(Request(url + "?audit=full", headers=headers), timeout=75) as response:
        location = urlsplit(response.url)
        size = int(response.headers["Content-Length"])
        full_range = response.headers.get("Content-Range") == f"bytes 0-{size-1}/{size}"
        if (location.scheme != "https" or location.hostname not in
                ("datasets.tardis.dev", "s3.us-east-1.wasabisys.com")
                or not location.path.endswith(urlsplit(url).path)
                or not (response.status == 200 or response.status == 206 and full_range)):
            raise ValueError("Expected the exact complete daily archive")
        raw = response.read(100 * 1024**2 + 1)
    if len(raw) != size or len(raw) > 100 * 1024**2:
        raise ValueError("Quote archive exceeds audit budget")
    received, events, valid = array("q"), array("q"), bytearray()
    spreads, bids, asks, receipt_delta = (array("d") for _ in range(4))
    stats, missing = Counter(), Counter()
    previous = None
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        reader = csv.reader(io.TextIOWrapper(stream, encoding="ascii"))
        if next(reader) != FIELDS:
            raise ValueError("Unexpected quote schema")
        for row in reader:
            stats["rows"] += 1
            if len(row) != len(FIELDS) or row[:2] != ["coinbase", symbol]:
                raise ValueError("Wrong venue, symbol or row width")
            if not all(row[2:4]):
                raise ValueError("Missing quote timestamp")
            event, receipt = map(int, row[2:4])
            if not BEGIN <= receipt < END:
                raise ValueError("Quote outside requested UTC capture day")
            if previous is not None:
                stats["adjacent_exact_duplicates"] += row == previous
                stats["receipt_reversals"] += receipt < received[-1]
                stats["event_reversals"] += event < events[-1]
                stats["receipt_ties"] += receipt == received[-1]
                stats["event_ties"] += event == events[-1]
            if previous is None or receipt != received[-1]:
                same_receipt = set()
            key = tuple(row[2:])
            stats["exact_duplicates"] += key in same_receipt
            same_receipt.add(key)
            previous = row
            received.append(receipt)
            events.append(event)
            receipt_delta.append((receipt - event) / 1000)
            stats["event_equals_receipt"] += receipt == event
            missing.update(field for field, value in zip(FIELDS[4:], row[4:]) if not value)
            a_qty, ask, bid, b_qty = (float(x) if x else 0 for x in row[4:])
            stats["locked"] += bid == ask and bid > 0
            stats["crossed"] += bid > ask > 0
            good = all(math.isfinite(x) and x > 0 for x in (a_qty, ask, bid, b_qty)) and bid < ask
            valid.append(good)
            spreads.append(20000 * (ask - bid) / (ask + bid) if good else 0)
            bids.append(bid * b_qty if good else 0)
            asks.append(ask * a_qty if good else 0)
    stats["nonadjacent_exact_duplicates"] = stats["exact_duplicates"] - stats["adjacent_exact_duplicates"]
    if stats["receipt_reversals"]:
        raise ValueError("Capture order is not monotonic")
    gaps = nlargest(3, ((received[i] - received[i-1], i) for i in range(1, len(received))))
    alignment = {}
    for delay in DELAYS:
        matches = []
        for cutoff in CUTOFFS:
            target = cutoff + delay
            i = bisect_right(received, target)
            if i < len(received):
                matches.append(dict(cutoff_utc=iso(cutoff), receipt_utc=iso(received[i]),
                                    event_utc=iso(events[i]), wait_ms=(received[i]-target)/1000,
                                    prior_quote_age_ms=(target-received[i-1])/1000 if i else None,
                                    spread_bp=spreads[i] if valid[i] else None,
                                    bid_usd=bids[i] if valid[i] else None,
                                    ask_usd=asks[i] if valid[i] else None))
        alignment[str(delay // 1000)] = matches
    return dict(url=url, sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw),
                stats=dict(stats), missing_fields=dict(missing),
                first_receipt=iso(received[0]), last_receipt=iso(received[-1]),
                min_event=iso(min(events)), max_event=iso(max(events)),
                updates_per_second=len(received)/86400, valid_rows=sum(valid),
                spread_bp=quantiles(x for x, ok in zip(spreads, valid) if ok),
                bid_usd=quantiles(x for x, ok in zip(bids, valid) if ok),
                ask_usd=quantiles(x for x, ok in zip(asks, valid) if ok),
                receipt_minus_event_ms=quantiles(receipt_delta),
                max_update_gaps=[(gap/1000, iso(received[i-1]), iso(received[i])) for gap, i in gaps],
                alignment=alignment)


def flow(asset):
    symbol = asset + "USDT"
    name = f"{symbol}-aggTrades-{DAY}"
    url = f"https://data.binance.vision/data/spot/daily/aggTrades/{symbol}/{name}.zip"
    expected, filename = read_public(url + ".CHECKSUM", 1024).decode("ascii").split()
    raw = read_public(url, 32 * 1024**2)
    if hashlib.sha256(raw).hexdigest() != expected or filename.lstrip("*") != name + ".zip":
        raise ValueError("Flow checksum mismatch")
    with ZipFile(io.BytesIO(raw)) as archive:
        with archive.open(name + ".csv") as data:
            integrity, features = audit(csv.reader(io.TextIOWrapper(data, encoding="ascii")), DAY)
    return dict(url=url, sha256=expected, integrity=integrity,
                completed_bar_counts={w: len(rows) for w, rows in features.items()})


if __name__ == "__main__":
    import sys
    asset, = sys.argv[1:]
    if asset not in ("BTC", "ETH"):
        raise ValueError("Unexpected asset")
    target = Path(__file__).resolve().parents[1] / "development_cache" / f"jan1_2024_quote_{asset.lower()}.json"
    if target.exists():
        raise SystemExit("Audit already cached")
    evidence = dict(flow=flow(asset), quotes=quotes(asset + "-USD"),
                    audited_utc=datetime.now(UTC).isoformat())
    with target.open("x", encoding="utf8") as stream:
        json.dump(evidence, stream, indent=2)
    print(target)
