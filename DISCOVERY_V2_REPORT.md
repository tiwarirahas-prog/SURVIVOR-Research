# Structural Alpha Discovery V2 | completed
This is a separate programme from the frozen Structural Alpha Lab V2. No advancing candidate. Model A, S79, the 25 account bp hurdle, the sealed 2026-08-01 boundary and disabled trading remain in force.

| Track | Admission | Outcome |
|---|---|---|
| A Negative settled funding, BTC/ETH long-only | Admitted for modeled delayed fills. Distinct from S77 dated basis. | REJECTED economics, INCONCLUSIVE predictive merit, NOT QUALIFIED |
| B Taker-flow-confirmed compression breakout | Signal and delayed prices usable. Six distinct entry dates under the fixed rule, below the 12-date/three-year preflight screen. | No scoring. No redefinition or replacement. |
| C Independent conditional driver | Stablecoin issuance still lacks historical as-known circulating supply. Downside-volatility rotation overlaps S73 and adds no independently sourced information. Prior VIX slope lead still lacks paired vintages. | Deferred without a new experiment. |

B used the previous five-day range width versus the median of its preceding 20 windows, close above the previous five highs, and Binance taker-buy quote/total quote volume at least .55. Proposed five-day holding, D+2 04:00 UTC execution. Preflight only. Prior direct spot-flow study's executable quote coverage remains inadequate. Daily candle proxies are explicit approximations. No bulk tick downloads. A sourced 5,478 settled records per asset via 12 scoped API requests before January 2026. The timestamps checked against three settlement slots daily. Original delivery latency is unmeasured. Cash accrues at strictly prior DGS1MO. No holding or hedge in a derivative.

## A | 2022–2025 sleeve results
| Per-side cost or case | Signal CAGR | Trend only | Matched | Bills | Buy/hold |
|---|---:|---:|---:|---:|---:|
| 0 bp | 2.970% | 16.022% | 3.442% | 4.174% | 7.641% |
| 15 bp | 2.354% | 7.092% | 2.785% | 4.174% | 7.560% |
| 30 bp | 1.744% | −1.149% | 2.132% | 4.174% | 7.480% |
| 50 bp | 0.938% | −11.160% | 1.268% | 4.174% | 7.372% |
| 100 bp | −1.039% | −31.970% | −0.859% | 4.174% | 7.104% |
| Additional day, 50 bp | −0.490% | −14.880% | 0.002% | 4.174% | 7.372% |

At 50 bp, excess was −323.64 bp versus bills, −33.07 bp versus matched, +1209.74 bp versus the much higher-turnover trend rule. Gross excess was already negative across controls. No break-even cost versus bills and matched in the registered grid. Drawdown 13.84%, Sharpe −0.410, Sortino −0.535, mean capital exposure 2.08%, turnover 4.23 times/year, net trade expectancy −1.53%. 17 trades, 16 entry dates and 16 nonoverlapping calendar clusters. A cluster count does not establish statistical independence.

The one-sided 95% annual paired log-excess bounds were −15.68 pp versus trend, −8.92 pp versus bills and −1.52 pp versus matched. All programme-adjusted p-values 1. Neither purged subperiod cleared the combined controls. Both prespecified threshold perturbations missed bills and matched. The filter cut exposure and churn relative to trend, and its positive net comparison against trend does not isolate timing alpha. No candidate qualifies for a FORTRESS replay or independent validation. Stacking and a turnover buffer are conditional on two independently supported signals and were not triggered.

## Commands and verification
From the project directory in PowerShell, the gated acquisition and run were:
```powershell
python -B -X utf8 discovery_funding.py
.\SURVIVOR_QUEUE.cmd register research_intake\discovery_a.job.json
.\SURVIVOR_QUEUE.cmd run discovery_v2_funding_a --as-of 2026-07-31
.\SURVIVOR_QUEUE.cmd show discovery_v2_funding_a
```
Acquisition and registration are historical commands. Use show for read-only inspection. A second run command returned the completed status without scoring. The five journal transitions confirm predictions were committed before evaluation. Eight configurations, five arms each, one primary. 80 seconds reserved out of 120. Prediction result and provenance checks passed. Job SHA-256 6044295fb772e300f5c9749c020a968be49edc1fe6d91def97609f68d034c66e. Result SHA-256 ac8cc9fce83cb02c81f48d4090442ba8fd034e448f765c35b4093e3a1faf541c. Verified catalogue plus core suites 102 tests. Structural Alpha archived verifier and SQLite integrity passed. No automatic promotion, new derivatives simulation, leverage, trading or spend.

Created funding acquisition and crypto research adapters, a bounded funding cache, frozen job and registration, four targeted regressions and this report. Updated the queue for the two explicitly registered adapters, persistently hashed prediction checkpoints and kept finished jobs immutable. Updated logs, knowledge base and project state. No prior market research result was rewritten.
