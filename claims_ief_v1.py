"""One frozen, offline claims-to-IEF research evaluation."""
import argparse
from bisect import bisect_left
from collections import Counter
import csv
from datetime import date, datetime, time, timedelta
import hashlib
import io
import json
import math
from pathlib import Path
import random
import statistics as stat

ROOT = Path(__file__).resolve().parent
SPEC = "CLAIMS_IEF_PREREGISTRATION_V1.md"
SPEC_HASH = "91a978327ac5b17fa508a94e8181c5ebb388b678580e8b966b23920e07a18958"
ERRATUM = "CLAIMS_IEF_PREREGISTRATION_V1_ERRATUM.md"
ERRATUM_HASH = "ec76988ff9a3afc097d64725a7111d8ea0a96e039013a1389cf526dfd49bf296"
CLAIMS = "development_cache/dol_claims_original_print_audit_v3.csv"
CAL = "development_cache/dol_claims_archive_calendar_2019warmup_2026-07.csv"
IEF = "carry_development_2011_2026.csv"
BILLS = "development_cache/DGS1MO_2019-12-31_2026-08-01.csv"
INPUTS = {
    CLAIMS: "8e5cd403a3bd02a50b178991ec2cef5e91e120ed68f0144808aee4bda83b60fa",
    CAL: "3dd1bf707973a1b3a30597252b64c3b867e341c4293fe15be4d02f71753e5d47",
    IEF: "0a901b34b0a828f508fb87e776584aa59939562b0dc2ceda217878e32f6feea8",
    BILLS: "2b041e98449fb01aafab84f657748707267958043f6577fc82cd221244dc05c4",
}
END = date(2026, 7, 31)
BEGIN = date(2020, 1, 1)
TEST = date(2022, 1, 1)
SPLIT = date(2024, 1, 1)
ONE = timedelta(days=1)
SAFETY = ("shared_simulation.py", "trial_risk.py", "SURVIVOR_OFFLINE.cmd")
MANIFEST = ROOT / "backups/s79-stable-20261208T203354476201Z/manifest.json"
OUTPUT = ROOT / "reports/claims_ief_v1_result.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def verified(name, expected):
    raw = (ROOT / name).read_bytes()
    require(digest(raw) == expected, "Hash mismatch: " + name)
    return raw


def rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def days(start, end):
    return (start + timedelta(days=i) for i in range((end-start).days+1))


def load():
    verified(SPEC, SPEC_HASH)
    verified(ERRATUM, ERRATUM_HASH)
    baseline = json.loads(MANIFEST.read_bytes())["files"]
    for name in SAFETY:
        verified(name, baseline[name])
    source = {k: rows(verified(k, h)) for k, h in INPUTS.items()}
    for key, field in ((CLAIMS, "indexed_date"), (CAL, "indexed_date"), (IEF, "date"), (BILLS, "date")):
        require(all(date.fromisoformat(r[field]) <= END for r in source[key]), "Reserved date in " + key)
    marks = {
        date.fromisoformat(r["date"]): tuple(float(r[k]) for k in ("open", "close", "distribution"))
        for r in source[IEF] if r["symbol"] == "IEF" and r["date"] >= str(BEGIN)
    }
    require(len(marks) == 1653 and max(marks) == END, "IEF calendar mismatch")
    sessions = sorted(marks)
    rate = {date.fromisoformat(r["date"]): float(r["annual_yield_pct"])/100 for r in source[BILLS]}
    available = sorted(rate)
    daily = {}
    for day in days(BEGIN, END):
        i = bisect_left(available, day)
        require(i > 0 and (day-available[i-1]).days <= 7, "Missing bill mark")
        daily[day] = rate[available[i-1]]
    events = source[CLAIMS]
    listed = [r for r in source[CAL] if r["status"] == "archive_link_not_embargo_verified"]
    canceled = [r for r in source[CAL] if r["status"] == "DOL_confirmed_no_news_release"]
    require(len(events) == len(listed) == 341 and len(canceled) == 7, "Release count mismatch")
    previous, month, decisions = None, None, {}
    for i, (event, index) in enumerate(zip(events, listed, strict=True)):
        release = datetime.fromisoformat(event["embargo_et"])
        require(not event["error"] and bool(event["document_sha256"]) and
                event["indexed_date"] == index["indexed_date"] == str(release.date())
                and event["source"] == index["source"], "Release provenance mismatch")
        require(previous is None or previous < release, "Release order mismatch")
        previous = release
        if release.date() < BEGIN:
            continue
        cutoff = release.date() + (ONE if release.time() >= time(9, 30) else timedelta())
        j = bisect_left(sessions, cutoff)
        require(j < len(sessions) and str(sessions[j]) == event["ief_open_session"], "Open mismatch")
        lag = events[i-4]
        value = int(event["average_as_printed"]) - int(lag["average_as_printed"])
        require(str(value) == event["claims_trend"] and
                lag["indexed_date"] == event["fourth_prior_indexed_date"] and
                lag["average_as_printed"] == event["prior_4_average"], "Four-release lag mismatch")
        first = (release.year, release.month) != month
        require(first == (event["first_indexed_in_month"] == "True"), "Month flag mismatch")
        if first:
            decisions[sessions[j]] = int(value > 0)
        month = release.year, release.month
    require(len(decisions) == 78, "Monthly decision count mismatch")
    return marks, daily, decisions


def trade(cash, shares, receivable, price, weight, cost):
    """Solve the post-fee target and cap buy notional by settled cash."""
    current = shares * price
    delta = weight * (cash + current + receivable) - current
    if delta >= 0:
        change = min(delta / (1 + weight*cost), cash / (1 + cost))
    else:
        change = max(delta / (1 - weight*cost), -current)
    fee = abs(change)*cost
    return cash-change-fee, shares+change/price, abs(change), fee


def simulate(marks, daily, decisions, initial, weight, cost, delay):
    cash, shares, nav, last_mark, receivables = 1., 0., 1., 0., {}
    equity, exposure, turnover, fees = {}, {}, {}, {}
    idx = {d: i for i,d in enumerate(sorted(marks))}
    first = min(d for d in marks if d >= TEST)
    for day in days(TEST, END):
        turnover[day], fees[day] = 0., 0.
        if day in marks:
            op, close, div = marks[day]
            if div and shares:
                receivables[idx[day]+delay] = shares * div
            target = weight if weight is not None else decisions.get(day, initial)
            if day == first or day in decisions:
                cash, shares, notional, fee = trade(cash, shares, sum(receivables.values()), op, target, cost)
                turnover[day], fees[day] = notional/nav, fee
            last_mark = close
        cash *= 1 + daily[day]/365
        if day in marks:
            cash += receivables.pop(idx[day], 0)
        stock = shares*last_mark
        nav = cash + stock + sum(receivables.values())
        exposure[day] = stock/nav
        if day == END:
            turnover[day] += stock/nav
            fees[day] += stock*cost
            nav -= stock*cost
        equity[day] = nav
    return equity, exposure, turnover, fees


def monthly(equity):
    ends = {}
    for d, nav in equity.items():
        ends[d.year, d.month] = nav
    navs = [1., *ends.values()]
    return [b/a-1 for a,b in zip(navs, navs[1:])]


def summary(run, begin=TEST, end=END):
    equity, exposure, turnover, fees = run
    base = equity.get(begin-ONE, 1.)
    years = ((end-begin).days+1)/365
    high, trough = base, 0.
    for day in days(begin,end):
        high = max(high, equity[day])
        trough = max(trough, 1-equity[day]/high)
    return dict(cagr=(equity[end]/base)**(1/years)-1, max_drawdown=trough,
                annual_turnover=sum(turnover[d] for d in days(begin,end))/years,
                average_weight=stat.mean(exposure[d] for d in days(begin,end)),
                fees_on_initial_nav=sum(fees[d] for d in days(begin,end))/base)


def inference(series):
    rng = random.Random(20261218)
    n = len(series[0])
    values = []
    power = 365/((END-TEST).days+1)
    logged = [[math.log1p(x) for x in s] for s in series]
    for _ in range(10000):
        sample = []
        while len(sample) < n:
            start = rng.randrange(n)
            sample.extend((start+offset)%n for offset in range(3))
        s,b,p = [math.expm1(sum(logs[i] for i in sample[:n])*power) for logs in logged]
        values.append(min(s-b,s-p))
    values.sort()
    return dict(lower_one_sided_95=values[499], blocks_in_months=3, seed=20261218, draws=10000)


def synthetic_check():
    cash, shares, _, fee = trade(1,0,0,100,1,.0025)
    require(abs(cash) < 1e-12 and abs(shares*100 + fee - 1) < 1e-12, "Buy balance")
    cash, shares, _, fee = trade(cash,shares,.1,100,0,.0025)
    require(shares == 0 and cash < 1, "Sell or receivable settlement")
    require(inference([[0]*6]*3)["lower_one_sided_95"] == 0, "Paired null bootstrap")


def experiment(marks, daily, decisions):
    choice = 0
    calibration = Counter()
    for day in days(BEGIN, TEST-ONE):
        choice = decisions.get(day, choice)
        calibration[day.year] += choice
    weight = sum(calibration.values()) / (TEST-BEGIN).days
    initial = choice
    active = {d: w for d,w in decisions.items() if d >= TEST}
    changes = sum(a != b for a,b in zip([initial, *active.values()],active.values()))
    entry, durations, exposed = (min(d for d in marks if d >= TEST) if initial else None), [], 0
    choice = initial
    for day in days(TEST, END):
        target = active.get(day, choice)
        if target and not choice:
            entry = day
        if choice and not target:
            durations.append((day-entry).days)
            entry = None
        choice = target
        exposed += choice
    if entry is not None:
        durations.append((END-entry).days)

    bills = simulate(marks,daily,active,0,0,0,5)
    cases, adverse_series, adverse = {}, None, None
    for bp, delay in [(0,5),(10,5),(25,5),(50,5),(25,10)]:
        strategy = simulate(marks,daily,active,initial,None,bp/10000,delay)
        passive = simulate(marks,daily,active,0,weight,bp/10000,delay)
        # Exactly the registered subperiods and payout-delay sensitivity.
        s,b,p = (summary(x) for x in (strategy,bills,passive))
        item = dict(strategy=s,bills=b,passive=p,bills_excess=s["cagr"]-b["cagr"],
                    passive_excess=s["cagr"]-p["cagr"])
        if (bp,delay)==(25,5):
            adverse_series = [monthly(x[0]) for x in (strategy,bills,passive)]
            adverse = item
            parts = {}
            for a,z in [(TEST,SPLIT-ONE),(SPLIT,END)]:
                arms = [summary(x,a,z) for x in (strategy,bills,passive)]
                parts[f"{a}/{z}"] = dict(strategy=arms[0],bills=arms[1],passive=arms[2],
                    bills_excess=arms[0]["cagr"]-arms[1]["cagr"],
                    passive_excess=arms[0]["cagr"]-arms[2]["cagr"])
            item["subperiods"] = parts
            item["risk"] = {}
            for k,series in zip(("strategy","bills","passive"),adverse_series,strict=True):
                excess = [r-bill for r,bill in zip(series,adverse_series[1],strict=True)]
                sd = stat.stdev(excess)
                item["risk"][k] = dict(annualized_monthly_volatility=stat.stdev(series)*math.sqrt(12),
                                       monthly_sharpe_vs_bills=stat.mean(excess)/sd*math.sqrt(12) if sd else None)
        cases[f"{bp}bp_{delay}sessions"] = item
    gross=cases["0bp_5sessions"]
    for c in cases.values():
        c["strategy_cost_drag"] = gross["strategy"]["cagr"]-c["strategy"]["cagr"]
        c["passive_cost_drag"] = gross["passive"]["cagr"]-c["passive"]["cagr"]
    uncertainty = inference(adverse_series)
    primary=min(adverse["bills_excess"], adverse["passive_excess"])
    robust = [cases["50bp_5sessions"], *adverse["subperiods"].values()]
    advancement = primary>0 and uncertainty["lower_one_sided_95"]>0 and all(
        min(x["bills_excess"],x["passive_excess"])>0 for x in robust)
    return dict(spec_sha256=SPEC_HASH, erratum_sha256=ERRATUM_HASH, code_sha256=digest(Path(__file__).read_bytes()),
                input_sha256=INPUTS, evaluation=[str(TEST),str(END)], indexed_study_releases=337,
                development_decisions=len(decisions), evaluation_decisions=len(active),
                target_changes=changes, initial_ief_target=initial,
                completed_ief_round_trips=len(durations), mean_holding_days=stat.mean(durations) if durations else None,
                time_targeted_ief=exposed/((END-TEST).days+1),
                calibration_ief_days=dict(calibration), fixed_passive_weight=weight,
                primary=primary, uncertainty=uncertainty, research_advancement=advancement,cases=cases)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["preflight", "run"])
    mode=parser.parse_args().mode
    synthetic_check()
    inputs=load()
    print("Frozen specification, four inputs, causal chronology, S79 safety hashes and synthetic checks verified.")
    if mode == "run":
        with OUTPUT.open("x",encoding="utf8") as f:
            result=experiment(*inputs)
            json.dump(result,f,indent=2, allow_nan=False)
        print(OUTPUT)
