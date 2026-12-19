# SURVIVOR knowledge base

Search this portable, UTF-8 record from the offline launcher or read it directly. Before registering a study, check the related decisions in PROJECT_STATE.md and DECISION_LOG.md. Research inputs and limits are catalogued in DATA_COVERAGE.md and dataset_coverage.json. Reported local findings use development data unless stated otherwise. Holdout starts 2026-08-01 and remains sealed.

## Verified locally | prior experiments

- S69 diversified trend added 3.66 account bp/year over exposure-matched passive at 50 bp per side on a 3% sleeve. S70 concentrated relative strength changed sign across periods. S71 monthly reversal trailed bills and matched passive with greater drawdown than matched passive.
- S72 walk-forward trend, ridge, logistic and hybrid failed qualification. Hybrid led at stressed costs (+6.05 account bp/year vs matched, ?2.52 vs bills, worse drawdown, Holm p=.770). Trend remains a simple research comparator.
- S73 low-volatility allocation trailed matched passive before costs on all three schedules. Expanding linear added 0.92 bp/year at adverse costs with worse drawdown and Holm p=1. S74 distribution carry added 2.70 bp/year against matched passive at adverse costs with worse drawdown and no severe-cost advantage.
- S76 SEC timestamps were available. Free source checks did not establish point-in-time prices, security identity, dated membership, corporate actions and terminal outcomes together. S77 screened six groups and admitted cross-market dated crypto basis for spot timing. After exact Binance daily archive recovery, S77 added 6.82 account bp/year vs matched passive at adverse costs and 9.00 bp before costs. Drawdown exceeded matched passive; rejected. See RESEARCH_LOG.md for checksummed provenance.

## QuantConnect LEAN | execution engineering

LEAN implements a time frontier using bar EndTime and separates fill, slippage and fee models. Borrow the concepts of completed-bar prefix checks and stale, gap and order-timing fixtures when execution parity matters. Existing FORTRESS recovery and ledger already cover current requirements. Apache-2.0 upstream. No code imported. [Time model](https://www.quantconnect.com/docs/v2/writing-algorithms/key-concepts/time-modeling/timeslices) ? [Fill model](https://github.com/QuantConnect/Lean/blob/master/Common/Orders/Fills/FillModel.cs) ? [License](https://github.com/QuantConnect/Lean/blob/master/LICENSE)

## Freqtrade and FreqAI | leakage and model validation

Sliced backtest comparisons detect some lookahead errors. Varying historical warm-up lengths helps detect instability from recursive indicators. FreqAI documents rolling model training. Apply the ideas independently when new features merit it, alongside explicit temporal gaps, train-only transforms, fixed input hashes and intentionally lagged features. Static survivor universes and candle-only fills still require separate controls. GPL-3.0-only upstream. No code imported. [Lookahead diagnostics](https://www.freqtrade.io/en/stable/lookahead-analysis/) ? [Recursive diagnostics](https://www.freqtrade.io/en/stable/recursive-analysis/) ? [FreqAI](https://www.freqtrade.io/en/stable/freqai-running/) ? [License metadata](https://github.com/freqtrade/freqtrade/blob/develop/pyproject.toml)

## Hummingbot | order lifecycle

Strategy V2 separates controller intent from bounded executor lifecycles. Useful concepts are stable order IDs, explicit terminal states and restart reconciliation. Market-making results require queue position, adverse selection and inventory evidence that candles cannot provide. Apache-2.0 upstream. No connectors or code imported. [Controllers](https://hummingbot.org/strategies/v2-strategies/controllers/) ? [Executors](https://hummingbot.org/strategies/v2-strategies/executors/) ? [License](https://github.com/hummingbot/hummingbot/blob/master/LICENSE)

## Published evidence and opportunity gates

- Crypto carry. BIS researchers report high futures carry forecasting crash risk. Direct carry needs a short futures leg. Long-only spot timing is a separate hypothesis with its own after-cost burden. Exact listed contract trade prices matter; perpetual funding, index and settlement prices measure different quantities. [BIS working paper](https://www.bis.org/publ/work1087.htm)
- Treasury auction supply pressure. Published note price responses and dated Treasury releases suggest a distinct information source. Even fully capturing the published 22.54 bp five-year estimate on 12 turns at 3% exposure translates to roughly 8.1 account bp/year gross. No independently verified ETF equivalent. Defer. [Published study](https://academic.oup.com/rfs/article-abstract/26/8/1891/1589893) ? [Study figures](https://depot.som.yale.edu/icf/papers/fileuploads/2675/original/ICF_WPS_11-10_Hongjun_Shocks_Paper.pdf#page=4) ? [Auction records](https://www.treasurydirect.gov/auctions/announcements-data-results/announcement-results-press-releases/)
- Selection bias. The Deflated Sharpe Ratio literature motivates recording every trial and accounting for non-normality and repeated selection. The registered runner retains its own Holm and block-uncertainty checks. [Methodology](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf)
- Admission. At a 3% sleeve, 25 account bp/year requires approximately 8.33 percentage points of annual net excess on the sleeve. Compare expected edge, data feasibility and realistic execution before coding. Prefer fresh, timestamped information to additional model searches on previously rejected inputs.
