"""Bounded DOL release-index audit. Indexed dates are not verified embargo timestamps."""
import csv
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

START, END = date(2020, 1, 1), date(2026, 7, 31)
ARCHIVE = "https://oui.doleta.gov/unemploy/archive.asp"
ROOT = Path(__file__).resolve().parents[1]


def index(year):
    request = Request(ARCHIVE, data=urlencode(dict(report="press", year=year, submit="Submit")).encode())
    with urlopen(request, timeout=20) as response:
        raw = response.read(512 * 1024)
    links = re.findall(rb'href="(/press/(\d{4})/(\d{6})\.pdf)"', raw, re.I)
    return {
        day: "https://oui.doleta.gov" + href.decode()
        for href, folder, stamp in links
        if int(folder) == year
        and (day := date(year, int(stamp[:2]), int(stamp[2:4]))) <= END
        and int(stamp[4:]) == year % 100
    }


def main():
    with ThreadPoolExecutor(max_workers=3) as pool:
        indexes = list(pool.map(index, range(2019, 2027)))
    if any(not rows for rows in indexes):
        raise ValueError("Failed to read one or more annual indexes")
    warmup = {day: url for day, url in indexes[0].items() if day >= date(2019, 12, 1)}
    known = dict(warmup)
    for rows in indexes[1:]:
        known.update(rows)
    dates = sorted(known)
    months = set()
    rows = []
    for i, day in enumerate(dates):
        month = day.strftime("%Y-%m")
        first = month not in months
        months.add(month)
        rows.append(dict(indexed_date=day, status="archive_link_not_embargo_verified",
                         source=known[day], first_indexed_in_month=first,
                         wont_substitute_value="",
                         fourth_prior_indexed_date=dates[i-4] if i>=4 else ""))
    cancelled = [date(2025, 10, 2) + timedelta(weeks=i) for i in range(7)]
    for day in cancelled:
        if day in known:
            raise ValueError("An indexed source contradicts the cancellation list")
        rows.append(dict(indexed_date=day, status="DOL_confirmed_no_news_release",
                         source="https://www.dol.gov/newsroom/releases/eta/eta20251120",
                         first_indexed_in_month="", wont_substitute_value="", fourth_prior_indexed_date=""))
    target = ROOT / "development_cache" / "dol_claims_archive_calendar_2019warmup_2026-07.csv"
    with target.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda row: row["indexed_date"]))
    study = [day for day in dates if START <= day <= END]
    print("per year", sorted(Counter(d.year for d in study).items()), "indexed total", len(study))
    print("indexed first of month", len({(d.year, d.month) for d in study}))
    print("non-Thursday", [d.isoformat() for d in study if d.weekday() != 3])
    print("gaps over eight days", [(a.isoformat(), b.isoformat(), (b-a).days)
                                  for a, b in zip(study, study[1:]) if (b-a).days > 8])
    print("warmup", len(warmup), [d.isoformat() for d in sorted(warmup)])


if __name__ == "__main__":
    main()
