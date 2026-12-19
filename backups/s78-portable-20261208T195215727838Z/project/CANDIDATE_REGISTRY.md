# Ranked research registry | current decision E66

Sector-ETF replication is complete. Reject monthly top-one sector rotation. Retain passive sectors, SPY and bills as controls. Rank diversified low-frequency multi-asset trend next for research and single-market tactical SPY as a secondary comparator. See ETF_RESEARCH_E66.md for comparative economics, results, evidence limits and rejection gates.

## Historical P65 ranking

Ranks prioritize the next research dollar and hour. Cash remains the operating reference. No strategy has a credible qualified edge. Institutional futures momentum evidence motivates persistence hypotheses; futures leverage, breadth, fees and return construction do not transfer directly to this long-only bot. See Moskowitz, Ooi and Pedersen, https://fairmodel.econ.yale.edu/ec439/mosk.pdf and the Dartmouth data library https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html.

## 1. Diversified equity exposure and monthly sector selection | Experimental; advance to data and execution feasibility only

Economic question: can slow adjustment to industry information pay for switching sectors, beyond the general equity premium? A fixed 12-month past-return rule selected one positive industry or cash. The extra month of signal lag reduces publication-timing bias. Each decade started fresh. Published monthly, value-weighted portfolios include dividends. The equal-weight control was rebalanced with costs on actual drift. Index-unit CAGR and month-end drawdown follow (rotation versus control). The exposure scale differs from the crypto paper account.

| Decade | CAGR at 10bp/side | CAGR at 50bp/side | Max DD at 50bp/side |
|---|---|---|---|
| 1990s | 22.44 / 16.57% | 18.18 / 16.35% | 21.47 / 16.13% |
| 2000s | 2.55 / 2.87% | 0.35 / 2.65% | 38.79 / 48.19% |
| 2010s | 15.20 / 12.73% | 12.544 / 12.537% | 25.88 / 16.68% |

The rule cleared its preregistered two-decade superiority screen. The 2010s stressed edge is 0.73 basis points/year and economically indistinguishable from modest tracking error. Most convincing relative gain occurred in the oldest period. The 2000s rotation lost to equal weight at both costs. Equity beta, implicit turnover inside the published portfolios, changing industry composition, three dependent macro periods and revised CRSP history limit inference. Monthly DD understates potential intramonth loss. These index returns cannot be earned frictionlessly by using an ETF and cannot be compared as account-scale profits against BTC/ETH.

Next experiment: pre-register a common-inception universe of investable sector funds with a broad equity ETF and equal-weight sectors as controls. First verify free auditable raw OHLC, split and dividend histories, actual availability at each decision date, calendar and delisting coverage; never backfill a fund before inception. Freeze a development cutoff before fetching outcomes. Compare lagged monthly ranking to passive exposure at identical cash weights and costs, next-session execution and overnight gap stresses. Require an excess margin larger than plausible tracking/fee uncertainty. Failure to source reliable free inputs ends the experiment. Do not add equities to the approved simulator without a separately reviewed asset/risk model. The existing low-frequency index screen is inexpensive, reproducible and suitable for selecting that investigation; ETF execution data remains unverified.

## Crypto results and registry

Development period 4 July 2021 through 31 July 2026. Continuous shared $10,000 accounts. All monetary results after friction. Both hourly variants returned identical results because zero eligible intrahour entries met the ambiguous-fill condition. Prior H64 showed that ambiguity matters for other order schedules. Current signals use original closed four-hour V2 functions; portfolio construction uses a 1% equity sleeve per signal, 0.5% pullback limit, fixed stop two ATR below limit and execution on subsequent hours. This intentionally tests a new execution wrapper for the old signals. Both markets share the crash budget; no diversification credit. Monthly rotation makes decisions only at UTC month boundaries. Simulated cross-asset lows are synchronized along a linear path, and highs are omitted. Synthetic monitored DD is not a tick-level bound.

| Rank / candidate | Base return / DD | Double-cost return / DD | Base PF / daily Sharpe | Closed trades BTC + ETH | BTC / ETH net P&L USD | Decision and rationale |
|---|---|---|---|---|---|---|
| 2 V2 EMA crossover | +0.520 / 0.724% | +0.463 / 0.814% | 1.40 / 0.25 | see raw attribution, 43 total | -11.13 / +63.15 | Retain Experimental as frozen reference. Positive net expectancy $1.21/close, weak risk-adjusted result, deterioration pause and fails latest window. No EMA tuning. |
| 3 Monthly cross-asset rotation | +0.108 / 1.103% | -0.052 / 1.147% | 1.11 / 0.05 | 16 total | -7.14 / +17.94 | Reject for advancement. Lower turnover gave few independent bets; downside and costs outweighed the small gain. No new ranking lookbacks. |
| 4 MOM90 filter | -0.051 / 0.585% | -0.350 / 0.727% | 0.95 / -0.04 | 30 total | +9.35 / -14.42 | Reject for advancement. Confirming the crossover with positive 90-day momentum removed trades and did not beat cash. |
| 5 SMA200 filter | -0.201 / 0.880% | -0.499 / 1.084% | 0.78 / -0.16 | 30 total | +5.92 / -25.99 | Reject for advancement. Bull-regime restriction cannot counter costs or sparse signals. |
| Cash control | 0 / 0% | 0 / 0% | undefined | 0 | 0 / 0 | Preserve as no-trade choice. Zero nominal yield is the registered USD assumption; no positive active expectancy is demonstrated. |

At 1x, fold returns (2021-23 / 2024-25 / Jan-Jul 2026) were V2 +0.722/+0.354/-0.310%, SMA200 +0.148/-0.348/0%, MOM90 +0.123/-0.048/0%, monthly -0.378/+0.537/-0.056%. Latest zero-return filter windows had zero trades. V2 lagged its preceding-fold exposure-matched passive reference in both later windows (+0.395% and -0.139% for the reference). Continuous V2 annualized to about +0.10% on total capital. Reset folds are diagnostic, not permission to restart after deterioration. The raw report records both costs, both fills, continuous and fold results, observed DD, net expectancy, counts and asset attribution. The passive monthly rebalanced comparator uses only prior-fold average allocations and approximate linear friction; it is analytical. No prior-fold weights exist for fold one.

Qualification: FAIL trade-count, PF, Sharpe and latest-window cash superiority screens for all four continuous candidates. Monthly also FAILS continuous stressed return. Owner risk budget retained; modeled continuous DD stayed below 5%. Prospective evidence, parameter robustness and selection-adjusted statistical superiority: INSUFFICIENT EVIDENCE. There are four correlated crypto hypotheses on two correlated assets. Cost settings, time slices and matched fills are not independent replications. No correction can create an independent historical holdout from repeatedly seen data. No backtest warrants deployment.

## Deferred families

| Priority | Hypothesis and economic rationale | Net economics, risks and next evidence gate |
|---|---|---|
| 6 Daily volatility breakout | Extended moves following a range break might pay for infrequent failed entries | Cached inputs and simple computation; correlated with existing trend family. High risk of gap/slippage on the very bars that trigger entry. Untested net return/DD; require an independent rationale and realistic stop-entry cost evidence before one frozen test. |
| 7 Short-horizon mean reversion | Temporary liquidity imbalances may reverse | Cheap to compute and potentially diversifying; spreads, adverse selection, unobserved queue and crash tails can consume the entire move. OHLC is insufficient to distinguish a passive fill from trading against informed flow. Untested; defer until suitable bid/ask evidence is freely available. |
| 8 Individual stocks or ML | Cross-sectional dispersion or nonlinear relationships might help | Survivorship, corporate actions, delistings, trial count and data maintenance dominate current sample. Untested; prioritize diversified controls and reliable data before any feature/model search. |

Fixed research budget exhausted for this screen. Preserve losing cells, keep cash as the operational default, and spend the next research effort on identifying investable, low-turnover excess over passive beta, not engineering new trading features.

T67 current priority: advance three-sleeve absolute trend to research review only. At 50bp/side the full-window advantage over matched passive was 1.395pp per year, with 2.683pp less daily-close DD. It trailed fully invested passive by 0.104pp per year. Fixed monthly allocation avoids relative-strength winner concentration; matched baseline shares the timing of the total risk allocation but spreads it equally across the three funds. The measured advantage concerns asset selection conditional on that timing. See reports/t67_batch.json.

F68 recent development: simple trend 8.50% CAGR, 11.47% DD at 50bp/side vs matched 7.50%/13.91% and fully invested 9.26%/19.14%. Both complete recent blocks pass the registered excess-return threshold. Hybrid ridge made zero allocation changes; reject additional model complexity. No new candidate freeze; bootstrap uncertainty spans zero. See DATA_COVERAGE.md and reports/f68_results.json.

S69 decision: reject simple trend for economic qualification at current portfolio scale. Retain as an offline reference; neither extra model complexity nor holdout consumption is justified by the measured margin. See reports/s69_economics.json.

S70 concentrated cross-asset relative strength: reject. Recent excess did not persist in earlier years; full-period risk exceeded the matched passive control. Cash remains the operating reference. Prefer a distinct, economically motivated return source over more momentum lookbacks.

S71 monthly reversal after a greater-than-5% loss: Rejected for advancement. Negative excess over both controls across blocks and costs, with greater drawdown than matched passive. Low activation (44 months) limits inference. See reports/s71_reversal.json.

S72 walk-forward screen (2010?July 2026): rank by stressed excess to matched. Hybrid +6.05bp/year, trend +2.83, ridge +0.65, logistic -0.36. Reject all for advancement. Hybrid lost to bills at 100bp/side and had higher DD than matched. Trend had lower DD but fell far short of the economic gate. No candidate survived Holm adjustment. Keep simple trend as a reference. See reports/s72_batch.json.

S73 volatility-based selection and fixed linear/boosted variants all rejected for advancement. Expanding linear was strongest at adverse costs (+0.92bp/year vs matched, +13.09bp vs bills), but both DD and economic gates failed and adjusted p=1. See reports/s73_volatility.json.

S74 distribution-yield carry, rejected. New economic hypothesis and eight ETF instruments improved breadth but produced only +2.70bp annualized vs matched at adverse costs, higher DD and a severe-cost loss vs matched. An economically meaningful gain remains unestablished. Keep trend as an offline comparator and no trading as the operating decision.
