# SPY 10d/63d realized-volatility queue test | rejected
2020–2025 development. One monthly strategy, 72 committed forecasts and 72 matured outcomes. 43 SPY and 29 IEF target months. Estimated 1.004% average realized exposure. The 10d/63d ratio was computed locally from checksum-verified SPY closes and distributions. Ratio under one selected SPY, otherwise IEF. All ratios were marked available strictly before the decision month. No FRED/ALFRED request or implied-volatility claim. See research_intake/spy_ratio_10_63_freeze.md for execution, calendar, primary costs, and why the test differs from S73. All forecast and economic decisions frozen before scoring.

| Per-side cost | Strategy CAGR | Bills | Causal matched | Trend-only | Excess bills / matched / trend |
|---|---:|---:|---:|---:|---:|
| 50 bp | 2.8910% | 2.8334% | 2.8876% | 2.9640% | +5.76 / +0.33 / −7.30 bp/year |
| 100 bp | 2.8452% | 2.8334% | 2.8840% | 2.9390% | +1.18 / −3.88 / −9.38 bp/year |

Annual turnover 8.90%. Maximum drawdown 0.168% at 50 bp and 0.240% stressed. Failed consistency, matched drawdown and statistical gates. All Holm p-values =1.000. Stressed paired annual matched gap interval [−15.81, +7.64] bp. Six-year bootstrap descriptive, no causal claim that volatility explains all gaps. The matched control includes DBC and compares the same gross target rather than identical constituents. No independently verified fills, ETF approval or actual account qualification. No retest, threshold adjustment or stress extrapolation.

Historical commands: python -B -X utf8 spy_ratio_intake.py; SURVIVOR_QUEUE.cmd register research_intake/spy_ratio_10_63_2020_2025.job.json; SURVIVOR_QUEUE.cmd run spy_ratio_10_63_2020_2025 --as-of 2026-07-31. Read-only inspection via SURVIVOR_QUEUE.cmd show spy_ratio_10_63_2020_2025. Budget reserved 80 of 120 seconds. SQLite integrity ok and journal order queued, running_prepare, predicted, running_score, done. Job SHA-256 08302b2c7c660027e49bab40dec6ff4fbcc76e208a497e00e41610bb69670ebc. Result SHA-256 6724422285e5f6df566bd642a219d87e9036097c9689b4cc7c1704385f0511d8. Only one development evaluation, no holdout, no trading or expenditure.
