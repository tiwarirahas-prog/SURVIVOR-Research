"""Extract original claims prints and audit calendar joins without market outcomes."""
import csv
import hashlib
import io
import re
import subprocess
from bisect import bisect_left
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "development_cache"
INDEX = CACHE / "dol_claims_archive_calendar_2019warmup_2026-07.csv"
STOP = date(2026, 8, 1)
MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
HEADER = re.compile(
    rf"embargoed\s+until\s+(\d{{1,2}}):(\d{{2}})\s*([AP])\.?M\.?\s*\(Eastern\)\s*,?\s*"
    rf"(?:Monday|Tuesday|Wednesday|Thursday|Friday),?\s+({MONTH}\s+\d{{1,2}},\s+\d{{4}})",
    re.I,
)
INITIAL = re.compile(r"4(?:\s*-\s*|\s+)week moving av\s*erage was\s+([\d,]+)", re.I)
REVISED = re.compile(
    r"previous week.s average was revised (?:up|down) by [\d,]+ from ([\d,]+) to ([\d,]+)", re.I
)


def number(s):
    return int(s.replace(",", ""))


def extract(row):
    day = date.fromisoformat(row["indexed_date"])
    url = row["source"]
    if not day < STOP or url != f"https://oui.doleta.gov/press/{day:%Y}/{day:%m%d%y}.pdf":
        raise ValueError("Unapproved release URL or reserved date")
    try:
        response = subprocess.run(
            ["curl.exe", "--fail", "--silent", "--show-error", "--max-time", "30",
             "--max-filesize", "3000000", url], capture_output=True, check=False
        )
        if response.returncode:
            raise ValueError(response.stderr.decode(errors="replace").strip())
        raw = response.stdout
        if len(raw) > 3_000_000 or not raw.startswith(b"%PDF"):
            raise ValueError("Unexpected PDF payload")
        pdf = PdfReader(io.BytesIO(raw))
        page = " ".join(pdf.pages[0].extract_text().split())
        header = HEADER.search(page)
        if not header:
            raise ValueError("Embargo header missing or unrecognized: " + page[:250])
        hour, minute, ap, stated_date = header.groups()
        if datetime.strptime(stated_date, "%B %d, %Y").date() != day:
            raise ValueError("Index date disagrees with source header: " + stated_date)
        clock = time(int(hour) % 12 + 12 * (ap.upper() == "P"), int(minute))
        text = page + " " + " ".join(pdf.pages[1].extract_text().split()) if len(pdf.pages) > 1 else page
        paragraph = re.split(r"the advance (?:seasonally adjusted )?insured unemployment", text, maxsplit=1, flags=re.I)[0]
        average = INITIAL.findall(paragraph)
        if len(average) != 1 or "seasonally adjusted initial claims" not in paragraph.lower():
            raise ValueError("Initial-claims average not unambiguous")
        revised = REVISED.search(paragraph)
        return dict(embargo_et=f"{day}T{clock.isoformat()}", average_as_printed=number(average[0]),
                    prior_average_original_stated=number(revised[1]) if revised else "",
                    prior_average_revised=number(revised[2]) if revised else "",
                    document_sha256=hashlib.sha256(raw).hexdigest(), error="")
    except (OSError, ValueError, IndexError) as exc:
        return dict(error=str(exc))


def main():
    with INDEX.open(newline="", encoding="utf8") as f:
        source = [r for r in csv.DictReader(f) if r["status"] == "archive_link_not_embargo_verified"]
    target = CACHE / "dol_claims_original_print_audit_v3.csv"
    previous = CACHE / "dol_claims_original_print_audit_v2.csv"
    prior_rows = {}
    if previous.exists():
        with previous.open(newline="", encoding="utf8") as f:
            prior_rows = {r["indexed_date"]: r for r in csv.DictReader(f) if not r["error"]}
    print_fields = ("embargo_et", "average_as_printed", "prior_average_original_stated",
                    "prior_average_revised", "document_sha256", "error")

    def obtain(row):
        prior = prior_rows.get(row["indexed_date"])
        if not prior or prior["source"] != row["source"]:
            return extract(row)
        reused = {key: prior[key] for key in print_fields}
        reused["average_as_printed"] = int(reused["average_as_printed"])
        return reused

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(obtain, source))
    with (ROOT / "carry_development_2011_2026.csv").open(newline="", encoding="utf8") as f:
        ief = {r["date"]: r for r in csv.DictReader(f) if r["symbol"] == "IEF" and r["date"] < STOP.isoformat()}
    sessions = sorted(ief)
    fields = ("embargo_et", "average_as_printed", "prior_average_original_stated",
              "prior_average_revised", "document_sha256", "error", "prior_4_average",
              "claims_trend", "ief_open_session", "ief_ex_distribution")
    rows = []
    for i, (index, result) in enumerate(zip(source, results)):
        row = {**index, **dict.fromkeys(fields, ""), **result}
        current = result.get("average_as_printed")
        prior = results[i-4].get("average_as_printed") if i >= 4 else None
        if current is not None:
            embargo = datetime.fromisoformat(result["embargo_et"])
            start = embargo.date().isoformat() if embargo.time() < time(9, 30) else embargo.date().isoformat() + "Z"
            j = bisect_left(sessions, start)
            if j < len(sessions):
                session = sessions[j]
                if float(ief[session]["open"]) > 0:
                    row.update(ief_open_session=session, ief_ex_distribution=ief[session]["distribution"])
            if prior is not None:
                row.update(prior_4_average=prior, claims_trend=current-prior)
        rows.append(row)
    with target.open("x", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    study = [r for r in rows if r["indexed_date"] >= "2020-01-01"]
    print("Study", len(study), "originals", sum(not r["error"] for r in study),
          "complete signal/open", sum(r["claims_trend"] != "" and bool(r["ief_open_session"]) for r in study),
          "errors", Counter(str(r["error"]).split(":")[0] for r in rows if r["error"]))
    for row in rows:
        if row["error"]:
            print(row["indexed_date"], row["error"])


if __name__ == "__main__":
    main()
