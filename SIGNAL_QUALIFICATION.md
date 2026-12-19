# Signal research and FORTRESS qualification | 10 December 2026

**Decision.** Weak or unstable incremental edge is the main observed blocker. FORTRESS-scale exposure materially amplifies the account shortfall. Existing archives do not identify the effect of actual risk vetoes. EIA/XLE remains the leading distinct spot-long lead. Its six-release source audit passed a limited data check and did not establish an executable edge. No experiment is proposed for approval yet.

## Two evaluation modes

| | A · Signal research | B · FORTRESS deployment qualification |
|---|---|---|
| Question | Does a completed, reproducible signal add value after costs at a fixed hypothetical, cash-funded allocation? | Can approved assets and orders capture that value within independent FORTRESS vetoes? |
| Measurement | Record instrument, direction, causal input cutoff, fills and holding time. Compare a separately capitalized sleeve to a gross- and risk-appropriate passive portfolio and bills. Persist dated net marks, turnover, drawdown and tails. Compute Sharpe on aligned periodic excess over bills and Information Ratio on aligned periodic active returns, if dispersion and sample support it. | Use the actual spot-long BTC/ETH policy with cash and fee reservations, next-mark fill reauthorization, stop, stressed marks, daily/drawdown halts and asset/concentration checks. Require at least 25 account bp/year net over both controls and the existing robustness and independent validation. ETF overlays stay research-only. |
| Validation | Predeclare signals, delays, windows and costs. Use chronological blocks, training-only preprocessing, warm-up and prefix checks, paired dependence-aware uncertainty and multiplicity controls. Use actual delayed bid/ask where available and stress missed fills. | Run identical causal intents with and without vetoes only in an independently approved study. Keep a common clock, price input and funding convention. Persist requested and filled exposure, veto and fill reasons, and time-varying capacity. Document time invested and concentration. |

Existing thresholds are 0.25% modeled stop risk per position, 0.50% aggregate, 5% per BTC/ETH asset, 10% gross, and 1% modeled equity loss under a simultaneous 30% decline plus stressed friction. A separate 60% downside diagnostic has no loss cap. The engine accepts caller-supplied sizes and vetoes them. It does not optimize allocation. [Risk register](RISK_REGISTER.md) · [Veto and stress](shared_simulation.py#L43)

| Capability | Existing code and remaining gap |
|---|---|
| Signal timing and sizing | [S69 trend features](research_batch.py#L15) use completed month data and target 1% per positive fund. [S77 allocations](basis_study.py#L124) target 1.5% per eligible BTC or ETH when the annualized dated basis is at most 15%. The next monthly open is a modeled price. Original availability and executable quotes are incomplete. |
| Benchmark, bill carry, costs and fills | [Research replay](research_runner.py#L91) implements first-session execution, proportional turnover costs, bill carry on idle cash, net marks and summary output. [Basis benchmarks](basis_study.py#L153) build both controls. [FORTRESS execution](shared_simulation.py#L64) reserves cash and checks the following four-hour mark using modeled costs, with neither depth nor intrabar execution. The research and FORTRESS evaluators differ in idle yield. |
| Attribution and decision records | [Archive diagnostic](profitability_attribution.py#L54) checks hashes. [Capacity audit](capacity_attribution.py#L55) reconciles recorded intents, simulated friction and vetoes. [Decision and outcome export](decision_ledger.py#L54) distinguishes contemporaneous input fields from later outcomes. These records do not exist for archived S69/S77 fills and vetoes. |
| Statistical validation and limitations | [Walk-forward](walk_forward_models.py#L85) uses chronological training and lagged outcome labels. [Uncertainty and Holm](walk_forward_models.py#L130) and [F68 paired yearly bootstrap](freshness_robustness.py#L9) exist. S77 annual consistency is only computed after its initial gates pass, so the archive contains no annual test for S77. Generalizing replay requires exact dated-year annualization, since [the archived helper](research_runner.py#L131) assumes calendar-year windows with a fixed partial 2026. Neither this scope limitation nor the unavailable diagnostics establishes an error in the pinned results. |

## Reproduced archive economics and attribution

Run `python -B profitability_attribution.py`. It recomputes comparisons from pinned CAGR values. No historical orders or strategy returns were regenerated.

| At 50 bp per traded side | Mean marked exposure | Annual turnover | Net vs bills | Net vs matched | Net vs causal passive | Account max DD vs matched |
|---|---:|---:|---:|---:|---:|---:|
| S69, 2008–July 2026 | 2.00% | 3.98% | +11.11 bp | +3.66 bp | Separate arm unavailable | 0.26% / 0.52% |
| S77, 2022–July 2026 | 2.76% | 9.80% | +35.22 bp | +6.82 bp | +3.28 bp | 2.55% / 2.34% |
| F68 unscaled ETF research, 2020–July 2026 | 65.48% | 148.07% | +558.13 bp | +99.35 bp | Separate arm unavailable | 11.47% / 13.91% |

**Benchmarks.** S69 splits each rebalance's actual risky target equally, which controls for aggregate exposure timing and assesses allocation among assets. S77 matched passive uses the full evaluation window's day-weighted average per-asset targets. This descriptive comparator uses information unavailable at the outset. Its separate causal comparator uses the previous 11 months of target weights. At 50 bp per side the causal control earned 3.53 bp/year more than the descriptive control. Under 100 bp/side, S77 excess was +4.64 bp against matched and +1.12 bp against causal passive. Causal excess switched from −12.62 to +14.36 bp across the registered subperiods.

**Identifiable effects.** S77 earned +9.00 bp over matched before transaction costs. At 50 bp/side, 16.00 bp of the 18.18 bp matched-passive hurdle gap remained even at zero friction. The other 2.18 bp was differential modeled cost drag. S69 missed matched and bills by 21.34 and 13.89 bp. From 50 to 100 bp/side S69 lost 0.25 bp of matched excess. Its zero-cost case is unavailable. Over the exact 2020–July 2026 interval, F68 and S69 matched excess were +99.35 and +2.83 bp. That 96.51 bp observed difference is not an isolated effect of sizing or FORTRESS vetoes. F68’s earlier paired 2008–2025 annual block interval was −0.33 to +3.17 percentage points, positive in ten of 18 years. Removing DBC reduced its point estimate to +0.32 points. That sensitivity does not separately identify concentration contribution.

**Unidentified effects.** Neither archive provides exact sleeve CAGR, sleeve drawdown or risk ratios, clock-time activity, realized holding times, quotes, order delay costs, missed fills, or synchronized risk vetoes and viable alternatives. The bands and implementation scenarios do not separate gross predictive power from timing/selection or opportunity loss. S77's 55 monthly decision points include only seven distinct target changes and do not constitute 55 independent experiments. Historical after-cost net excess is development evidence only.

## Hypothetical allocation sensitivity

The slopes use each study's 50 bp/side matched excess divided by observed mean exposure. These are linear sensitivities, with neither a rerun nor a forecast. Required sleeve excess = 25 account bp divided by hypothetical exposure. Shock uses a conservative par-entry BTC/ETH comparator with coefficient 0.3119928 of new notional, before rounding. The ETF rows carry no trading approval. Capacity falls with cash, stops, held positions and reservations. Larger weights would also require measured fill costs, liquidity and drawdown evidence.

| Exposure | Approximate S69 / S77 matched excess, bp/year | Required net sleeve excess, percentage points/year | Modeled account shock | Policy screen only |
|---|---:|---:|---:|---|
| S69 observed 2.00% | 3.66 / 4.92 | 12.53 | 0.62% | Within modeled shock only |
| S77 observed 2.76% | 5.07 / 6.82 | 9.05 | 0.86% | Within modeled shock only |
| 3.205% favorable par-entry case | 5.88 / 7.91 | 7.80 | 1.00% | Shock binds. Other vetoes may bind earlier |
| 5% | 9.17 / 12.34 | 5.00 | 1.56% | Fails shock |
| 10% | 18.34 / 24.67 | 2.50 | 3.12% | Fails shock, at gross ceiling |
| 20% | 36.68 / 49.34 | 1.25 | 6.24% | Fails shock and gross |
| 30% | 55.02 / 74.01 | 0.83 | 9.36% | Fails shock and gross |

## Research scorecard

Execution means realistic feasibility of the specified signal under scope. Qualification FAIL can follow from a failed necessary economic or robustness gate even without a complete policy replay. All rows have prospective strategy validation NOT STARTED. Offline observation of prices and quotes does not start strategy validation.

| Signal | Signal merit | Execution | FORTRESS qualification | Key evidence and limits |
|---|---|---|---|---|
| S69/F68 diversified trend | INCONCLUSIVE | UNKNOWN | FAIL | Persistent trends offer a rationale and reproducible bars. F68 shows positive development economics but broad uncertainty and commodity concentration. S69 shows tighter drawdown and small net effect. No approved ETF route. |
| S77 dated basis | INCONCLUSIVE | UNKNOWN | FAIL | Pinned dated inputs and verified net archive. Weak gross benchmark-relative edge, comparator sensitivity, regime reversal and worse drawdown. Neither parameter stability nor adequate independent validation established. |
| S70 relative strength, S71 reversal, S73 low-volatility, S74 distribution carry | NEGATIVE for the registered variants | UNKNOWN | FAIL | Relative strength loses its advantage at severe costs. Reversal and low-volatility failed core controls. Carry loses severe-cost advantage. No inference about untested rules. |
| S72 pooled models and S73 predictive variants | INCONCLUSIVE | UNKNOWN | FAIL | Causal walk-forward machinery exists. Small unstable benchmark effects, risk gates or multiple-testing tests failed. |
| EIA/XLE, BTC/ETH delayed order flow | INCONCLUSIVE | UNKNOWN | NOT YET TESTABLE | Distinct mechanisms and free samples. Original issue join for XLE and signed-flow archive coverage exist, with no verified net delayed payoff, signal stability, or quote-based cost evidence. |
| SPY/IEF/GLD stress diversification | INCONCLUSIVE for downside merit | UNKNOWN | NOT YET TESTABLE | Matched history exists. Independent causal stress episodes remain unverified. |
| BTC spot/perpetual carry | INCONCLUSIVE | UNKNOWN | NOT YET TESTABLE | Funding history sample verified. The two-leg data and margin rules required to reproduce net carry are incomplete. Derivatives simulation remains outside authorization. |

## Bounded EIA/XLE audit

Six dated original archive issues, Table 1, commercial crude stocks excluding SPR, in millions of barrels. The release clock is the schedule or reported time, with neither a first-receipt log nor proof the historical archive has never been corrected. July 2018 and June 2024 holiday times are corroborated by contemporary calendar entries. XLE marks are sampled vendor open and close, on the vendor's current split basis. No returns were computed.

| EIA release | Time ET | Inventory | Weekly change | Next core session | XLE open / close USD |
|---|---:|---:|---:|---|---:|
| [2018-07-05](https://www.eia.gov/petroleum/supply/weekly/archive/2018/2018_07_05/csv/table1.csv) | 11:00 | 417.881 | 1.245 | 2018-07-06 | 37.490 / 37.835 |
| [2019-11-27](https://www.eia.gov/petroleum/supply/weekly/archive/2019/2019_11_27/csv/table1.csv) | 10:30 | 451.952 | 1.572 | 2019-11-29 | 29.500 / 29.445 |
| [2020-04-22](https://www.eia.gov/petroleum/supply/weekly/archive/2020/2020_04_22/csv/table1.csv) | 10:30 | 518.640 | 15.022 | 2020-04-23 | 17.240 / 17.270 |
| [2022-03-09](https://www.eia.gov/petroleum/supply/weekly/archive/2022/2022_03_09/csv/table1.csv) | 10:30 | 411.562 | -1.863 | 2022-03-10 | 38.030 / 38.735 |
| [2024-06-20](https://www.eia.gov/petroleum/supply/weekly/archive/2024/2024_06_20/csv/table1.csv) | 11:00 | 457.105 | -2.547 | 2024-06-21 | 45.255 / 44.875 |
| [2026-07-29](https://www.eia.gov/petroleum/supply/weekly/archive/2026/2026_07_29/csv/table1.csv) | 10:30 | 404.508 | -7.167 | 2026-07-30 | 58.080 / 58.960 |

The November 2019 join correctly skips Thanksgiving. The July 2018 and November 2019 raw quote fields matched the frozen local XLE cache. Yahoo reported a June 24, 2024 distribution of $0.3575 on its current split basis, after the sampled entry. There were no split events inside the sampled windows. The issuer documents a December 2025 2-for-1 split, so a full panel needs consistent units and dated actions. A genuine fill requires timestamped spread and auction or later quote evidence. Use 10/25/50 bp per side as research sensitivities only and apply costs and calendar rules to all arms. July 30 is a valid next-session price check. A five-session outcome from there would cross the sealed boundary and is excluded. [EIA release schedule](https://www.eia.gov/petroleum/supply/weekly/schedule.php) · [2018 release clock](https://forex.tradingcharts.com/economic_calendar/2018-07-05.html) · [2024 release clock](https://forex.tradingcharts.com/economic_calendar/2024-06-20.html?code=USD) · [XLE split notice](https://www.ssga.com/library-content/products/fund-docs/etfs/us/information-schedules/ap-notice/notice-to-aps-stock-splits-11-21-25.pdf)

A precise seasonal feature is possible in principle. Take the Table 1 weekly change and subtract the median of the same week-ending ISO week over five prior years using earlier first prints. Set a missing-week rule before looking at outcomes and trade only at the next core session or later. A market surprise instead subtracts a documented forecast observed before release. Prior EIA issues, available price information and the earlier API report can already inform the market. The July 29, 2026 vendors quote conflicting forecasts of −2.5 and −1.272 million barrels. The audit did not reconstruct a reliable contemporaneous consensus or full seasonal history. Published estimates concentrate on preannouncement or intraday reactions. Missing evidence includes first-public vintages and eligible subsequent execution data across regimes, and independent next-session XLE excess. Later controls would be trailing-calibrated static XLE-plus-bills, unconditional rebalance-calendar XLE and all bills, with matching costs and SPY as a broad-equity diagnostic. [FX Blue calendar](https://api.fxblue.com/calendar/item/EIA_Crude_Oil_Stocks_Change_US) · [InvestingLive release coverage](https://investinglive.com/commodities/crude-oil-inventories-fall-7-167m-versus-1-272m-estimate-crude-oil-futures-move-to-new-highs/) · [Alturki and Kurov](https://onlinelibrary.wiley.com/doi/10.1002/fut.22264) · [Futures response horizon](https://ideas.repec.org/a/rsk/journ2/5728636.html)

## Portfolio methods and decision

Volatility targeting and risk budgeting can redistribute exposure to an existing edge. Asset-specific shock budgets would change the risk mandate and require separate evidence and approval. Diversifying genuinely independent, validated signals can reduce portfolio risk. Reduced turnover and execution improvements can preserve gross edge, but savings must include the opportunity cost of missed or delayed orders. Cost-aware entry is a selection hypothesis until causal edge and fill-quality records show incremental economics. Higher exposure alone multiplies uncertainty and downside.

**One next action:** Before requesting experiment approval, obtain credible independent evidence of net XLE performance from the next core session following equivalent first-public inventory information. A credible result would justify pinning a continuous release and quote/corporate-action panel, then seeking separate approval for one fixed development-only test. Without it, retain the source audit and stop. No strategy test, policy change, holdout access, trading or expenditure.

Method references for a future approved study include [rolling-origin validation](https://otexts.com/fpp3/tscv.html), [lookahead checks](https://www.freqtrade.io/en/stable/lookahead-analysis/), [warm-up checks](https://www.freqtrade.io/en/stable/recursive-analysis/), [trading costs](https://www.aqr.com/Insights/Research/Working-Paper/Trading-Costs), and [benchmark-relative risk](https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/analysis-active-portfolio-management).

