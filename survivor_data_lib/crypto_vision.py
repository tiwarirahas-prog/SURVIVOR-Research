"""One-day Binance spot archive validation and closed-window flow aggregation."""

import argparse
import csv
import hashlib
import io
import json
from dataclasses import asdict
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

from .schema import Provenance, development_window

SYMBOLS = ("BTCUSDT", "ETHUSDT")
SAMPLE_DAY = date(2024, 1, 15)
WINDOWS = (15, 60, 240)
MAX_ARCHIVE = 32 * 1024**2
MAX_CSV = 256 * 1024**2


def bounds(day):
    start = datetime.combine(day, time.min, UTC)
    return development_window(start, start + timedelta(days=1))


def trade(row):
    if len(row) != 8 or any(not x for x in row):
        raise ValueError("Missing fields or invalid column count")
    aid, first, last, ms = map(int, (row[0], row[3], row[4], row[5]))
    price, size = map(Decimal, row[1:3])
    if (min(aid, first, last, ms) < 0 or first > last
            or any(not x.is_finite() or x <= 0 for x in (price, size))
            or any(x.lower() not in ("true", "false") for x in row[6:])):
        raise ValueError("Invalid trade")
    return aid, first, last, ms, price, size, row[6].lower() == "true"


def audit(rows, day):
    start, end = bounds(day)
    lower, upper = int(start.timestamp()) * 1000, int(end.timestamp()) * 1000
    seen = set()
    stats = dict(rows=0, duplicates=0, malformed=0, missing_required_fields=0,
                 time_reversals=0, id_reversals=0, skipped_aggregate_ids=0,
                 skipped_underlying_ids=0, overlapping_underlying_ranges=0,
                 max_intertrade_ms=0)
    times, sides, volumes = [None, None], [0, 0], [Decimal(0), Decimal(0)]
    min_price = max_price = None
    previous = None
    bins = {w: [[Decimal(0), Decimal(0)] for _ in range(1440 // w)] for w in WINDOWS}
    for row in rows:
        stats["rows"] += 1
        try:
            aid, first, last, ms, price, size, buyer_maker = trade(row)
        except (ValueError, InvalidOperation):
            stats["malformed"] += 1
            stats["missing_required_fields"] += int(len(row) < 8 or any(not x for x in row[:8]))
            continue
        if not lower <= ms < upper:
            raise ValueError("Trade outside requested development day or wrong timestamp unit")
        if aid in seen:
            stats["duplicates"] += 1
            continue
        seen.add(aid)
        if previous is not None:
            pa, pl, pt = previous
            stats["time_reversals"] += int(ms < pt)
            stats["id_reversals"] += int(aid < pa)
            stats["skipped_aggregate_ids"] += max(0, aid - pa - 1)
            stats["skipped_underlying_ids"] += max(0, first - pl - 1)
            stats["overlapping_underlying_ranges"] += int(first <= pl)
            stats["max_intertrade_ms"] = max(stats["max_intertrade_ms"], ms - pt)
        previous = aid, last, ms
        times = [ms, ms] if times[0] is None else [min(times[0], ms), max(times[1], ms)]
        min_price = price if min_price is None else min(price, min_price)
        max_price = price if max_price is None else max(price, max_price)
        side = int(buyer_maker)  # False: taker buy (0), True: taker sell (1).
        sides[side] += 1
        volumes[side] += size
        for w, bars in bins.items():
            bars[(ms - lower) // (w * 60_000)][side] += size
    if not seen:
        raise ValueError("No valid trades")
    features = {}
    for w, bars in bins.items():
        if [sum(bar[side] for bar in bars) for side in (0, 1)] != volumes:
            raise ValueError("Bar volumes do not reconcile")
        features[w] = [
            dict(closed_utc=(start + timedelta(minutes=w * i)).isoformat(),
                 taker_buy=str(buy), taker_sell=str(sell), signed_volume=str(buy - sell),
                 ofi=str((buy - sell) / (buy + sell)) if buy + sell else None)
            for i, (buy, sell) in enumerate(bars, 1)
        ]
    stats.update(earliest_utc=datetime.fromtimestamp(times[0]/1000, UTC).isoformat(),
                 latest_utc=datetime.fromtimestamp(times[1]/1000, UTC).isoformat(),
                 min_price=str(min_price), max_price=str(max_price), total_quantity=str(sum(volumes)),
                 buyer_maker_count=sides[1], buyer_maker_quantity=str(volumes[1]),
                 non_buyer_maker_count=sides[0], non_buyer_maker_quantity=str(volumes[0]),
                 empty_bars={w: sum(row["ofi"] is None for row in bars)
                             for w, bars in features.items()})
    return stats, features


def read_public(url, limit):
    with urlopen(url, timeout=30) as response:
        if not response.url.startswith("https://data.binance.vision/"):
            raise ValueError("Unexpected archive host")
        body = response.read(limit + 1)
    if len(body) > limit:
        raise ValueError("Download exceeds audit budget")
    return body


def sample(symbol, day):
    bounds(day)
    if symbol not in SYMBOLS or day != SAMPLE_DAY:
        raise ValueError("Only the registered two-symbol sample day is enabled")
    name = f"{symbol}-aggTrades-{day}"
    url = f"https://data.binance.vision/data/spot/daily/aggTrades/{symbol}/{name}.zip"
    checksum = url + ".CHECKSUM"
    expected, filename = read_public(checksum, 1024).decode("ascii").split()
    raw = read_public(url, MAX_ARCHIVE)
    digest = hashlib.sha256(raw).hexdigest()
    if filename.lstrip("*") != name + ".zip" or expected.lower() != digest:
        raise ValueError("Archive checksum or filename mismatch")
    provenance = Provenance(url, datetime.now(UTC).isoformat(), checksum, digest)
    with ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        if len(entries) != 1 or entries[0].filename != name + ".csv" or entries[0].file_size > MAX_CSV:
            raise ValueError("Unexpected archive contents")
        with archive.open(entries[0]) as data:
            stats, features = audit(csv.reader(io.TextIOWrapper(data, encoding="ascii")), day)
    return dict(provenance=asdict(provenance), timestamp_unit="UTC epoch milliseconds",
                integrity=stats, bars=features)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", required=True)
    parser.parse_args()
    target = Path(__file__).resolve().parents[1] / "development_cache" / "binance_aggtrade_audit_2024-01-15.json"
    if target.exists():
        raise SystemExit(f"Already cached: {target}")
    evidence = {symbol: sample(symbol, SAMPLE_DAY) for symbol in SYMBOLS}
    payload = json.dumps(evidence, indent=2, sort_keys=False) + "\n"
    with target.open("x", encoding="utf-8") as cached:
        cached.write(payload)
    print(target)


if __name__ == "__main__":
    main()
