# Structural Alpha Lab V2 | NO CREDIBLE ADVANCING CANDIDATE

## Archive corrections | 19 December 2026

The verifier also calculates exact elapsed time with at least one simulated position from recorded entry and exit opens, counting overlapping crypto holdings once. D was invested 1.615% of elapsed time and E 16.413%. These occupancy figures differ from the capital-weighted proxies below. The verifier reconciles the intervals with every archived daily risky-holdings flag.

Reproduce from the project directory in PowerShell. Both interpreter modes passed 87 core and 4 catalogue tests. The separate synthetic suite passed 29 checks.

~~~powershell
Set-Location 'C:/Users/Lenovo/Downloads/SURVIVOR_Research'
$p = 'C:/Users/Lenovo/AppData/Local/Python/pythoncore-3.15-64/python.exe'
& $p -B -X utf8 structural_report.py check
& $p -B -O -X utf8 structural_report.py verify
foreach ($suite in 'tests','research_catalogue') {
    & $p -B -X utf8 -m unittest discover -s $suite
    & $p -B -O -X utf8 -m unittest discover -s $suite
}
& $p -B -X utf8 -c "import structural_lab as s; print(len(s.synthetic()))"
~~~

This notice supersedes ambiguous historical labels in the immutable tables, trial ledger and raw diagnostics. The joint freeze, price extracts, original source and result files remain unchanged. [Verified supplement](reports/structural_v2_integrity.json).

1. **2021 discovery passive and every comparison against it are NON-CAUSAL DIAGNOSTICS.** That allocation used the same discovery period to estimate occupancy. Exclude it from investment and qualification claims. The 2022–July 2026 passive uses only earlier calibration.
2. Active archive verification uses explicit exceptions even under optimized Python. The hash-pinned acquisition and experiment scripts are historical evidence only. Do not execute the old importer, whose assertions can be disabled.
3. Frozen exposure numbers are unweighted session-close means. At 30 bp D averages 1.012% and E 15.168%. Applying each session's closing weight to the elapsed UTC time from its opening to the next opening, including closed hours and DST, gives proxies of 1.012% and 16.410%. The terminal open has no further weight. Intraperiod drift and exact passive elapsed weights are unavailable. Do not mix these proxies with session-only controls or reinterpret frozen mismatch gates.
4. Use the supplement's joint crash dates and conditional results. It tests every asset's close-to-close fractional change at or below −5%, excludes the terminal opening mark and verifies 47 D and 4 E sessions. Disregard the missing crash subgroup in the frozen JSON. No strategy logic was rerun.
5. The current route accepts only the exact pinned QQQ extract, request URL, dates, clocks and eight-field rows. It makes no network request and rejects extra metadata. The historical vendor response was not retained. Its discarded metadata cannot be certified absent. No claim of absolute information independence is warranted.
6. For completed archives use the read-only command below. The old lab preflight deliberately stops after results exist. The report's check and verify modes are equivalent. Never regenerate the study or supplement to resolve a discrepancy.
19 December 2026. Research-only. No qualified deployment. Keep cash policy and disabled trading.

Five proposed. A B C material duplicates, zero data-blocked spot candidates, two admitted and tested. D and E used daily data only. Two mandatory primaries plus 24 other configurations (two partial discovery, ten perturbations, two delay, two no-yield, eight other cost paths). Four controls per configuration including repeats, 104 comparison paths. 130 paths total. No historical V1 rerun. No selection from the stress results.

[Performance, annual and regime tables](STRUCTURAL_ALPHA_TABLES.md) · [Design and admission](STRUCTURAL_ALPHA_LAB_V2.md) · [Validation](STRUCTURAL_ALPHA_VALIDATION.md) · [Failures and derivatives](STRUCTURAL_ALPHA_FAILURE_MODES.md) · [Trial ledger](STRUCTURAL_ALPHA_TRIAL_LEDGER.csv) · [Raw results](reports/structural_v2.json).

## Main comparison
Evaluation spans first 2022 eligible open through 31 July 2026 open. CAGR at 30 bp per traded side. Controls include actual drift, cash yield and costs on their own turnover. Zero cash CAGR 0% throughout.

| Sleeve | Gross | 30 bp net | Bills | Causal passive | Buy/hold | Net minus bills / passive, bp per year | Gross to net drag |
|---|---:|---:|---:|---:|---:|---:|---:|
| D | 4.502% | 4.046% | 4.125% | 4.528% | −0.994% | −7.91 / −48.17 | 45.59 bp |
| E | 9.868% | −3.768% | 4.130% | 5.454% | 13.109% | −789.88 / −922.24 | 1363.63 bp |

D is closer to break-even. Gross passive 4.547% already beats gross D. Disabling idle interest yields −0.034%. Its low DD is largely consistent with low average deployment. E has more gross promise (+438 bp over gross passive) but 44.12 times annual turnover. Base costs alone reduce CAGR by 7.04 percentage points. Disabling idle interest at 30 bp yields −6.998%. No beta regression, volatility scaling or relative selection. Matched gaps combine timing, drift, residual beta and turnover. Discovery target occupancies D 4.082% BTC / 2.041% ETH in separate half-sleeves, E 12.353%. Actual mean exposure minus passive −2.07 and +2.78 pp. E delay (+7.30 pp) and E upper exit perturbation (+5.13 pp) exceed tolerance.

## Statistical and economic findings
One-sided lower bounds below are annual paired log differences, distinct from CAGR gaps. Seed 42, 10,000 draws each. All four Holm p-values 1.000. Only 55 / 54 complete block lengths, no assumption of independent trades. Earlier exposure and the reused development history impair inference.

| Candidate | 95% lower vs bills / passive | Family lower vs bills / passive | Signal | Economics | Deployment |
|---|---|---|---|---|---|
| D | −2.52 / −3.14% | −3.44 / −4.13% | INCONCLUSIVE | REJECTED | NOT QUALIFIED |
| E | −13.80 / −14.41% | −16.08 / −16.53% | INCONCLUSIVE | REJECTED | NOT QUALIFIED |

Both missed Sharpe >1. D passed DD below half buy/hold (4.65 vs 34.46% ceiling), E failed (19.36 vs 17.39%). Both failed leave-year robustness. D passed validation point gaps narrowly, missed both during internal confirmation and reversed sign across perturbations. E missed both in each segment and all perturbations. E was consistently negative relative to controls at 30 bp. Full gates retained in JSON. The internal segment is consumed.

## Operations
Model A remains BTC/ETH-only. 5% per asset, 10% gross, 0.25% stop risk each and 0.50% combined, 1% loss under joint 30% shock with stressed exit costs, daily 1%, peak 5%, three-loss cooldown, trailing 30 review. Pending costs, stop losses and shock veto precede fills. Daily open sleeves have no approved account mapping. D has no corresponding four-hour reserved limit order or mandatory protective stop. E has zero authorized ETF allocation. Neither passed sleeve economics. No operational requests, constrained replay, simulated acceptances, risk utilization or account excess measured. No basis to attribute failure to risk caps. The +25 account bp/year over each benchmark remains binding. No independent validation, challenger, champion or prospective deployment warranted.

## Reproduction and verification

Created STRUCTURAL_ALPHA_{LAB_V2,DATA_ADMISSION,VALIDATION,D,E,FAILURE_MODES,TABLES,FINAL_REPORT}.md, STRUCTURAL_ALPHA_FREEZE.json, STRUCTURAL_ALPHA_TRIAL_LEDGER.csv, structural_{inputs,lab,report}.py, development_cache/structural_QQQ_2020_20260731.json, reports/structural_v2.json and the recovery snapshot under backups/s79-stable-20261218T190350486784Z. Updated PROJECT_STATE.md, KNOWLEDGE_BASE.md (searchable catalogue notes), RESEARCH_LOG.md and DECISION_LOG.md. No existing research code changed.
From the project folder in PowerShell, use only the uncommented commands for archive verification. Commented lines are historical provenance.

~~~powershell
$labPython = 'C:/Users/Lenovo/AppData/Local/Python/pythoncore-3.15-64/python.exe'
# snapshot.py create
# snapshot.py verify s79-stable-20261208T203354476201Z
# Original bounded acquisition via structural_inputs.acquire(), cached
# structural_lab.py test
# -m unittest discover -s tests
# -m unittest discover -s research_catalogue
# Completed once, do not repeat
# structural_lab.py freeze
# structural_lab.py check f5aa9e4a70421ad4acb77feb823a20f3f49baa671cea3d3c10ba5c2b0a6c4a96
# structural_lab.py run f5aa9e4a70421ad4acb77feb823a20f3f49baa671cea3d3c10ba5c2b0a6c4a96
# structural_report.py publish
& $labPython -B -X utf8 structural_report.py verify
~~~

Freeze SHA-256 f5aa9e4a70421ad4acb77feb823a20f3f49baa671cea3d3c10ba5c2b0a6c4a96. Results SHA-256 2a0695a88270bf5592c24007700a3294b68d14a9d80664b70bd726344d4684e3. 18 pins, 29 synthetic checks plus two synthetic flat end-to-end runs, 78 core and 4 catalogue tests passed. Local primary batch including diagnostics 17.36 s. Whole programme below two hours, aggregate CPU time unmetered. Zero spend. One reporting erratum described separately. No sealed market inputs, no S79 or risk changes.

**Next action** — Keep both closed and require independently verified all-in QQQ opening costs at the intended size before considering further equity closing-pressure work. The current base assumption consumed more than the full gross margin.
