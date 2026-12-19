"""Freeze one monthly realized-volatility rotation job from the pinned SPY cache."""
from bisect import bisect_left
from collections import Counter
from datetime import date
import json
from pathlib import Path

from research_queue import ROOT, digest, runner
from survivor_data_lib.vix3m import spy_realized_vol_ratio, SPY_SHA256

INTAKE = ROOT / "research_intake"
PANEL = INTAKE / "spy_ratio_10_63_2020_2025.panel.json"
JOB = INTAKE / "spy_ratio_10_63_2020_2025.job.json"
FREEZE = INTAKE / "spy_ratio_10_63_freeze.md"


def build():
    if PANEL.exists() or JOB.exists():
        raise ValueError("Leave the existing intake artifacts frozen")
    observations = spy_realized_vol_ratio(date(2019, 12, 1), date(2025, 12, 1))
    availability = [row.available_on for row in observations]
    rows = []
    regimes = Counter()
    for year in range(2020, 2026):
        for month in range(1, 13):
            first = date(year, month, 1)
            idx = bisect_left(availability, first) - 1
            if idx < 0 or (first - availability[idx]).days > 7:
                raise ValueError(f"Missing or stale feature before {first}")
            row = observations[idx]
            if not row.through < row.available_on < first:
                raise ValueError("Noncausal availability")
            calm = row.value < 1
            regimes["SPY" if calm else "IEF"] += 1
            rows.append(dict(period=first.isoformat()[:7], known=str(row.available_on), through=str(row.through),
                             weights=[.01, 0., 0.] if calm else [0., .01, 0.]))
    if min(regimes.get("SPY", 0), regimes.get("IEF", 0)) < 12:
        raise ValueError("Insufficient coverage of both states")
    refs = [FREEZE, Path(__file__), ROOT / "survivor_data_lib" / "vix3m.py"]
    evidence = {p.name: runner.digest(p) for p in refs}
    job = dict(id="spy_ratio_10_63_2020_2025", hypothesis="SPY short-to-long realized volatility selects between equity and Treasury exposure.",
               kind="development", years=[2020, 2025], seconds=120, forecasts=rows,
               prerequisites=dict(source=PANEL.relative_to(ROOT).as_posix(), sha256=digest(rows),
                                  admission=f"Pinned SPY {SPY_SHA256}; freeze and builder hashes {json.dumps(evidence, sort_keys=True)}"))
    for path, obj in ((PANEL, rows), (JOB, job)):
        with path.open("x", encoding="utf-8") as file:
            json.dump(obj, file, indent=2, allow_nan=False)
    print(dict(regimes), job["prerequisites"]["sha256"])


if __name__ == "__main__":
    build()
