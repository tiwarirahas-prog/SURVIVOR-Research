# Development log

## 8 December 2026 | V6.2 offline development

Verified V6.1 archive f664d5dae6f0de20363f101f5b1244e3074eace1bde27a9d7049062d72a482db against all 49 working files. Ran snapshot.verify(..., True) and snapshot.create() before edits. Pre-change copy: v6.1-20261208T170155319385Z. Standing authorization covers routine development; the proposed risk budget is awaiting owner approval. No continuous process or financial connection is needed.

### Delivered and verified

Changed AGENTS.md, survivor.py, tests/test_recovery.py, tests/test_data.py, snapshot.py, README.md, PROJECT_STATE.md, ROADMAP.md, CHANGELOG.md, RESEARCH_LOG.md and RISK_REGISTER.md. Added DECISION_LOG.md, DEVELOPMENT_LOG.md, legacy_recovery.py, offline_ledger.py, trial_risk.py, tests/test_offline_ledger.py, cost_diagnostic.py and reports/f62_cost_diagnostic.csv. Backups are under backups/. Historical inputs and historical result files remain pinned to the baseline. No third-party software, real account, upload or continuous paper session.

Commands (verified project interpreter, -B throughout): python -m unittest discover -s tests -v; python v6_multiasset.py --test; python cost_diagnostic.py; python snapshot.py create; snapshot.verify for restored releases. Final unittest run: 25 passed in 0.840 s; 1.24 s process wall time, 36.4 MiB observed parent-process peak working set. V6 offline tests passed. Cost diagnostic reproduced all 36 original return/count pairs and produced 18 zero-cost comparisons. Two runs emitted identical CSV text. Additional expenditure zero.

V1: journal count, rounded realized P&L, cash, open cost, and final equity consistency checked on resume. JSON null and unexplained balances fail closed before fetching. Compatible open and closed checkpoints resume normally. The old journal lacks an independently signed history; coordinated changes and sub-rounding cash discrepancies remain possible. Exact timestamp parsing now rejects fractional seconds that previously rounded away.

Shared ledger: synthetic BTC/ETH fills, integer USD cents and 1e-8 asset units. BEGIN IMMEDIATE, full synchronous SQLite, chronological/idempotent event replay, cash/position reconciliation, and long-only cash constraint. Actual child process termination inside the fill transaction rolled back the uncommitted journal and balance. Ambiguous retry after successful commit was idempotent. Buy vetoes require an explicit trial budget and fresh same-event marks for every holding, and enforce concentration, gross exposure and a simultaneous downside shock including modeled exit costs. Tests use arbitrary synthetic values. No policy is approved or saved for operational use. Pending multi-order allocation, policy/schema identity binding, full risk-state recovery, hardware power failure and a measured strategy edge remain open.

Current priority at the owner boundary: decide the proposed portfolio loss tolerance before adopting any shared financial risk profile. Portfolio deployment and prospective validation remain separately gated. Future research needs a preregistered rationale beyond cost reduction.

## V6.3 | Approved shared-capital offline simulation
Created shared_simulation.py and tests/test_shared_simulation.py. Updated the risk register, decision log, README, project state, roadmap, changelog and snapshot allowlist. Verified and saved the pre-change V6.2 release. Ran python -B -m unittest discover -s tests: 30 passed in 1.670 seconds. Tested a coupled BTC/ETH reservation veto, expiration, cancellation, idempotent and conflicting retry, a failed commit, corrupted checkpoint, persisted loss streak/cooldown, daily reset, drawdown halt and trailing-30 deterioration review. Reconciliation replays from initial capital and compares the entire state plus source identity before each transaction. Source changes require reviewed migration. Replay cost grows with history. Same-disk coordinated corruption and hardware loss remain outside this test. No network, strategy promotion or continuous execution. Additional spending zero.

H63 offline execution study: verified V6.3's 59 files; created a pre-study snapshot. Added hourly_study.py and reports/h63_hourly.json, updated research/decision/development logs and snapshot allowlist. Ran python -B hourly_study.py on existing Coinbase cache blocks. The largest extra drawdown measured at hourly closes was 7.86 bp; 979 stop-level intrahour breaches recovered before the four-hour observation across the two assets. No orders, downloads, additional costs or continuous session. Next research priority is an explicitly separate hourly path replay that applies stop exits and accounts for ambiguous execution before using these candidates for evaluation.

H64: verified prior snapshot and implemented hourly_stop_replay.py, tests/test_hourly_stop_replay.py and reports/h64_stopped_replay.json. Run python -B hourly_stop_replay.py for full results. Compared exact V6.3 point marks, hourly touch plus executable stops, and a same-hour ambiguity stress. All latches persisted in continuous historical replay. Fresh-account episodes were separate diagnostics. No downloads or additional spending.

P65: verified V6.3 replay baseline, preregistered comparisons, and downloaded the free Dartmouth 10-industry CSV archive. Retained only development rows 198801-201912; subset SHA256 1db81ee78d00afec40155f788b749926b564fe65b7974e98b87e88a9660c967f. Added pivot_study.py, industry_monthly_1988_2019.csv, reports/p65_results.json and CANDIDATE_REGISTRY.md. Run python -B pivot_study.py to reproduce offline. No production execution changes or external uploads. Cost zero. Updated research, decision and roadmap records and snapshot allowlist.

E66: backed up P65, acquired and validated 5,283 sessions per ETF plus 228 monthly bill returns. Added etf_rotation_study.py, etf_attribution.py, etf_prices_1999_2019.csv, etf_bill_2001_2019.json, reports/e66_results.json, reports/e66_attribution.json and ETF_RESEARCH_E66.md. Updated registry, research, decision and development logs, roadmap, project state and snapshot allowlist. Reproduce with python -B etf_rotation_study.py and python -B etf_attribution.py. No installs, simulator changes, uploads or additional costs.

T67: local Python research_batch.py uses a predefined historical fit interface, cached prices, one feature pass, validation and content-keyed ranked results. Run with -B. Standard library only. No network or deployment interface in the runner. See PROJECT_STATE.md for results and next work.

F68: audited local source and derived datasets and matched ZIP copies. Added coverage_audit.py, development_update.py, freshness_replay.py, freshness_robustness.py, tests/test_freshness.py, DATA_COVERAGE.md, dataset_coverage.json, four development_cache files and two F68 result files. Commands: python -B development_update.py (bounded, no repeat on cache hit); freshness_replay.run(), freshness_robustness.run(), coverage_audit.audit(). Fixed a missing total-return field in the partial-year adapter before saving results. No engine changes, installs or costs.

S69: ran exposure_economics.run() locally; six development cells retained in reports/s69_economics.json. No downloads, training, simulator changes or spending. Added both files to the snapshot allowlist.

S70: verified S69 baseline, registered dispersion gate and one causal rule, ran monthly_selection.run() and cached results. Market data and operating policy unchanged. No downloads or costs.

S71 verified S70, preregistered a single monthly reversal rule, reused the research accounting and saved six cost/window results. Added monthly_reversal.py and reports/s71_reversal.json. Cached observations only, no new market access, spending or execution changes.

S72: standard-library walk-forward fit and reusable command-line batch runner. Added s72_study.json, walk_forward_models.py, research_runner.py, tests/test_walk_forward_models.py and both result reports. Framework reproduced the original S72 run, took 18.91s uncached and returned the same saved result on cache hit. 41 tests passed. Existing data and trading policy stayed intact.

S73 reused pinned inputs, bill carry, accounting, runner cache and inference. Added s73_study.json, volatility_study.py, targeted adapter tests and 6.52s batch result. Extended reusable replay for session schedules and asset-specific costs. S72 artifacts remain immutable and accessible via the prior release hashes. No model installations or new market datasets.

S74: verified the prior release and registered one distribution-yield hypothesis. Acquired only bounded free development quotes/distributions, added the immutable input, study spec, adapter, lag test and batch report. Reused existing replay, bill carry and year bootstrap. Research computation took .74s. S72/S73 outputs remain available by their release hashes. No installations or changes to execution.

S77: checked 12 pre-holdout archive headers, registered one basis study, added offline spec and loader. The downloader correctly stopped on incomplete checksum-verified history before saving data or running a comparison. Clean-extracted S74 for a portability smoke test, which isolated the missing historical manifest and confirmed simulator portability. No package installation, operating state, trading or costs.

 
## Online research catalogue starter

Built as a separate local working folder using Python and SQLite. Windows live retrieval stored five Crossref and five Freqtrade metadata records. BIS RDF was parsed and excluded at the research publication cutoff. Subsequent collection added zero versions. FTS5, independent offline restart and a copied folder with spaces verified. Four isolated catalogue tests passed, covering duplicate handling, rate backoff, network failure, limits and cutoff. The licensed framework integrations remain source references only. Checked 41 protected S79 source, cache and report members against the original manifest. Existing bounded market updater was a no-op across all four symbols. No trade workflow, release migration, holdout access or spending.


## Prospective observation verification | 2026-12-10

Added market_observation.py, SURVIVOR_OBSERVE.cmd, MARKET_OBSERVATION.md and focused synthetic tests. The 450-second launch ended on schedule and the forward-created SQLite file passed integrity, availability and timestamp checks. 14 candles, 14 quotes and 12 separate next-minute records captured. Hardened clock and request guards were covered by focused offline tests, and the launcher read the saved database successfully. Existing S79 archive, risk/execution source and launch path hashes match the release manifest. Eleven observation plus sixteen existing regression tests passed. Existing weekly task updated in place with six classification levels. Signed order flow is a research lead, with no preregistration, experiment, model training, trading or spending.

    
## Learning dataset and broader market comparison | 2026-12-10

Verified local recovery of 126 allowlisted files before edits. Added market_universe.json and the read-only market_universe.py report. Verified plain, detailed and deterministic JSON outputs, and confirmed the report reads only its local registry. Archived S69 and S77 figures reconcile with the existing attribution. The original observer SHA-256 is unchanged.

The separate market_learning.py wrapper restarted the existing public observer for a single 450-second session. It ended on schedule with 12 new candles, 12 quotes and 10 original forward outcomes, without data-quality events. Across both sessions the read-only SQLite report reconciled 26 candles and quotes, 22 original outcomes and 14 delayed one-minute quote proxies in three disjoint intervals. The five- and thirty-minute paths were verified synthetically and neither had full live-session coverage. Fourteen focused tests passed using python -B -m unittest discover -s tests -p "test_market*.py". The test harness requires write access to project-local temporary storage. The planning report and learning audit did not run strategy tests or fit models. No new release, schedule or order activity.


## Strategy intelligence registry | 2026-12-10

Extended market_universe.json and its existing offline report. Reviewed original research and archived results and recorded overlap. Verified a 126-file local recovery checkpoint before edits. No research-runner, data, S79, policy or trading changes.


## Portfolio optimisation | 2026-12-10

Added PORTFOLIO_OPTIMISATION.md. Verified the 126-file recovery checkpoint, reproduced archive aggregates, and checked a single synthetic joint shock collision in memory. No engine, model, policy, holdout or execution changes.


## Adaptive learning checkpoint | 2026-12-10

Added a read-only forecast coverage view to market_learning.py and one focused synthetic join test. Verified the existing observation corpus, catalogue integrity and pinned archive evidence. No collection schedule, forecast model, strategy test or operating change.
# Free-data audit | 2026-12-18

Ran `python -B -X utf8 -m survivor_data_lib.crypto_vision --download` for two checksum-verified archives on one UTC day. Added the data catalogue, audit package and focused tests with a derived cache at `development_cache/binance_aggtrade_audit_2024-01-15.json` (SHA-256 `22d5fd70a90f0bf81abb817199a0591102b552486ebbcf6f600ba99d069b55e1`). Ran `python -B -X utf8 -m unittest tests.test_free_data tests.test_freshness tests.test_market_observation tests.test_decision_ledger`. All 22 tests passed. The pre-change checkpoint `s79-stable-20261218T135921232963Z` passed a 126-file disk restore. No Git repository at the project root. No simulator or policy changes.

