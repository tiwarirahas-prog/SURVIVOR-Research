# Factor discovery decision | no strategy advanced
Frozen job factors_2022. Two assets, five features, three horizons and two execution lags. 30 comparisons. 2021 warm-up. Each 2022–25 fold calibrated on already matured earlier-year observations. Decision panels committed before scoring. Predictive diagnostics only. No backtest.

| Factor, ranked by largest primary incremental contrast | Horizon | Rank IC | Primary / delayed contrast | Adjusted p | 60-day clusters |
|---|---:|---:|---:|---:|---:|
| Compression | 20d | .110 | +7.99 / +6.61 pp | .345 | 23 |
| Downside asymmetry | 20d | −.131 | +6.51 / +7.73 pp | 1 | 19 |
| Negative funding | 5d | −.009 | +1.26 / +2.01 pp | 1 | 14 |
| Signed taker flow | 1d | −.004 | +.020 / +.060 pp | 1 | 27 |
| Relative strength | 1d | .005 | −.042 / −.038 pp | 1 | 24 |

Rows summarize the largest primary contrast descriptively. They do not select an executable horizon. Contrast is high-minus-low after the prior-year asset, momentum and volatility cell forecast, paired within 60-day time blocks. Unadjusted intervals stored in SQLite are exploratory. Compression was positive in all four years at 20d, with interval +1.56 to +14.30 pp before multiplicity correction. Only 72 nonoverlap dates, 23 qualifying clusters. The lowest family-adjusted p was .135 (funding, 1d). Its high-bin gross mean was only 5.56 bp, with no paired 2022 cells. Downside at 20d had negative raw association and a negative high-bin payoff. Flow and relative strength at 1d had high-bin raw means of about 6.28 and 9.33 bp, far below the modeled 100 bp round trip. Compression's high-bin gross mean was 4.54%, which clears the arithmetic cost screen but is exposed to market direction and statistical uncertainty. Prices are delayed candle proxies and do not validate fills.

Funding and downside overlap (absolute rank correlation .396), as do downside and relative strength (.280). Other absolute pair associations were <=.131. Low correlation alone cannot establish complementary alpha or downside protection. No standalone factor qualified for an additive ML comparison, portfolio downside-dependence analysis or a strategy. The conditional analysis is a coarse cell control, and matched asset and bar windows share market regimes. Block randomization inference requires approximate sign exchangeability across blocks. Historical selection beyond this 30-test family is unquantified.

Reproduce archive inspection with `SURVIVOR_QUEUE.cmd show factors_2022`. Historical commands were register research_intake/factors_2022.job.json and run factors_2022 --as-of 2026-07-31. Freeze job SHA 57023b92a7ba0491f9f4003d172ed2bc0c023fea9569d6afde2282e65f1a854b. Result SHA dccb547cddd0253b4e36f7dc5de06e37e06fff49ca4810d67121b7ea013fca03. 80 worker seconds reserved. Existing suite 102 passed. No holdout, deployment, models, spending or FORTRESS edits.
