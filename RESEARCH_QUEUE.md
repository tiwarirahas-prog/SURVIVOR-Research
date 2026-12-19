# SURVIVOR offline research queue

SURVIVOR_QUEUE.cmd starts the bounded offline queue. Use it interactively or as the command for an existing local scheduling workflow with a specific registered job ID. The launcher defaults to status. Queue state lives in research_queue.sqlite. A separate research_queue_lock.sqlite serializes CLI workers. Stop the launcher before copying the database for backup. Use the same pinned working files when restoring it.

## Existing components and integration

- The catalogue and its optional weekly scheduler update literature metadata. They neither register nor run hypotheses. The market observer collects bounded prospective data and market_learning.py audits labels. Neither feeds this pre-holdout queue.
- decision_ledger.py exports manual simulator decisions and outcomes. The queue keeps research predictions separate from outcome JSON in SQLite. It never opens a simulator account or calls the observer.
- research_runner.py supplies checksum-verified development inputs, holdings, fees, bills and matched comparisons. The unchanged reference is the same fixed trailing-12-month positive-trend allocation at 1% per ETF. The matched passive splits the candidate's already-known target exposure equally over the same SPY/IEF/DBC universe. Target exposure matches at rebalance, while realized weights may drift. Both buy and sell notional incur 50 and 100 bp per side in separate scenarios. The queue uses the existing seeded yearly bootstrap and Holm correction across its three controls.

## Exact Windows commands

Run from the SURVIVOR project directory.

```powershell
.\SURVIVOR_QUEUE.cmd status
.\SURVIVOR_QUEUE.cmd demo
.\SURVIVOR_QUEUE.cmd show synthetic_demo
# After a distinct, admitted causal panel and its job file have been supplied:
.\SURVIVOR_QUEUE.cmd register research_intake\my_study.job.json
.\SURVIVOR_QUEUE.cmd run my_study --as-of 2026-07-31
# After an interrupted launcher has stopped:
.\SURVIVOR_QUEUE.cmd resume my_study --as-of 2026-07-31
```

Each invocation processes only the named job. Routine runs use local Python and SQLite. No service or auto-promotion is involved.

## Intake contract and stopping rules

One admitted hypothesis per job. The job has exactly id, hypothesis, kind, years, seconds, prerequisites and forecasts. For development jobs use kind development, an inclusive pair of complete years within 2020–2025, and a total worker budget of 2–120 seconds. Choose an exact admitted research_intake JSON file as prerequisites.source, record human-reviewed timing and data admission in prerequisites.admission and supply prerequisites.sha256 over the forecast list using research_queue.digest. The source JSON contains only that same list. Job files end in .job.json. The built-in demo_spec() is a concrete example with a synthetic source description. Each forecast has period YYYY-MM, known and through ISO dates, and three fixed weights in SPY, IEF, DBC order. Weights are between 0% and 1% each. Require all months, data-through <= known < start of signal month. Prior completed information only. Freeze one specification and source before evaluation. The software can verify schema, chronology and hashes. Independent provenance and novelty of the original forecasts remain admission responsibilities.

SQLite rejects duplicate IDs and the same normalized allocation panel over the same window, including renamed copies. It also rejects a development candidate identical to the baseline. It cannot identify every reformulation or previously tried hypothesis outside its own queue. There is no grid, generator, parameter sweep or automatic challenger creation. The runner only opens the pinned development cache. As-of dates must precede the holdout and the current day or equal the current day. Scoring waits for the complete registered outcome window to mature. The prediction payload commits before the scoring worker starts. Stored horizons are month-end and outcomes record the actual latest session. Fixed code and input hashes prevent silent change. Runtime is charged before each phase, with a hard subprocess timeout and at most two interrupted attempts per phase within the total budget. A nonrecoverable worker error becomes a terminal failure. The journal records claims, predictions, failures and completion. Finished jobs return existing results.

Require positive net excess against trend, bills and causal matched passive in every year and both cost scenarios, plus drawdown no higher than matched. A failing economic or risk gate rejects. Insufficient annual observations or inconclusive inference can yield INCONCLUSIVE. The best output is RESEARCH REVIEW. A cash or portfolio research verdict grants no operating allocation. Existing 25 account bp/year deployment governance is separate. Annual bootstrap intervals are descriptive with few years, and Holm here does not correct across jobs. Archived market candles and adjusted opens model fills. All-in costs are fixed conservative sensitivities, not broker execution evidence.

## Verified run

Synthetic demo completed once. SQLite journal shows queued → running_prepare → predicted → running_score → done. It stored 24 predictions, then 24 outcomes, and evaluated six portfolio comparisons (two annual windows and the combined window, each at two costs). Synthetic verdict REJECTED. It failed at least one economic comparison and had insufficient annual statistical evidence. Reserved 20 of 30 seconds. A second launch reads the completed job. Synthetic values are not profitability evidence.

94 core tests including seven new queue regressions and four catalogue tests passed. Regression coverage includes sealed and future dates, maturity deferral, interruption and resume, identical jobs, tampered specifications, hard timeouts, finite budgets and deterministic results. The Structural Alpha archive verified after the demonstration. A recovery snapshot was verified before edits.

Created research_queue.py, SURVIVOR_QUEUE.cmd, tests/test_research_queue.py, this guide and the two local SQLite files. No real development experiment ran. No approved allocation, trading path, automatic scheduling or experimental model promotion was introduced.
