# SURVIVOR market observation

**Observation only.** This Windows launcher collects public BTCUSDT and ETHUSDT spot data from Binance's data-only host using existing Python 3.11+ and SQLite. No account, credentials, order path, paper session, packages or paid data.

## Start, stop and inspect

Double-click **SURVIVOR_OBSERVE.cmd**, then choose **1** for a three-minute observation or **2** to inspect saved records offline. Press **Ctrl+C** to stop early. If Windows asks whether to end the batch, choose **Y** to close the launcher. Committed records are retained. Each run ends automatically. Close the menu with **Q**.

From PowerShell:

```powershell
Set-Location -LiteralPath 'C:\Users\Lenovo\Downloads\SURVIVOR_Research'
& '.\SURVIVOR_OBSERVE.cmd' observe --seconds 180
& '.\SURVIVOR_OBSERVE.cmd' status
$py = 'C:\Users\Lenovo\AppData\Local\Python\pythoncore-3.15-64\python.exe'
& $py -B -m unittest discover -s tests -p test_market_observation.py
```

Manual runs can last up to 600 seconds. Allow at least 450 seconds to collect six contiguous bars for a trend and volatility reading. The first eligible bar is the first full minute beginning after session activation, so seeing the first candle can take nearly two minutes. The status command reads saved rows without making a network request. Stored prices and quotes carry receipt timestamps and cannot establish current connectivity.

## Data and research ledger

| Table | Data and checks |
|---|---|
| sessions and events | Session activation and sampled venue clock, first eligible open, source, terminal and error events. Logs gaps, unavailable quotes, stale data and clock failures. |
| candles and quotes | Exchange candle timestamps, request and receipt clocks, OHLC, volume, number of trades, and bid/ask and sizes where available. The REST book ticker has no exchange event timestamp and the field stays unavailable. |
| features | Decision timestamp, version, signed base volume (twice taker-buy base volume minus total base volume), normalized imbalance, visible spread, contiguous closes, five-minute price trend and square root of summed squared one-minute log returns as realised volatility. Prices and quote volume use USDT. Missing history resets warm-up. |
| opportunities | Research-only records with context, reason, and a version. Prediction, uncertainty, model version and estimated costs stay empty until supported. Quotes are observations with no assumed fill. |
| outcomes | Separate exact next-minute close observations when captured in the same session. Missing and unmatured outcomes remain unavailable or unresolved. These close-to-close movements are descriptive and do not supply execution or multiday strategy labels. |

Records live in **prospective_research/observations.sqlite**. The observer uses public GET endpoints for time, one exact recently completed candle, and a best bid/ask snapshot. It requests only fully prospective bars, rejects stale/future/malformed data and skips old gaps. It opens no historical cache, holdout or account database. Keep prospective observations separate from development, validation and trade ledgers. Session timestamps identify intervals that must be excluded from any later untouched evaluation. Their short sessions cannot support a multiday strategy test alone.

The database stores transactional, append-only observations. End a session before file copying or use SQLite's backup API for a consistent copy. An eligible future study needs auditable source availability, independently timed episodes, causal USD fills and realistic costs on both arms. Signed spot order flow remains a research lead and no model is trained.

[Binance public data-only API](https://developers.binance.com/docs/binance-spot-api-docs/faqs/market_data_only) ? [Candle and quote fields](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints) ? [Project state](PROJECT_STATE.md)


## Offline learning dataset

Use `python -B market_learning.py report` for data quality and readiness, or append `--labels` for deterministic JSON with the derived labels. Run `python -B market_learning.py collect --seconds 450` for one separately activated public data session. The existing `SURVIVOR_OBSERVE.cmd status` still reads the original database. The learning wrapper appends via the same transactional observer, records completion and never backfills a stopped window. Its report is read-only. It retains one earliest eligible decision per consistent symbol-minute and excludes conflicting candle versions. Missing interior minutes and event logs are reported separately from the full UTC grid including periods when observation was stopped.

Labels require at least 60 seconds after the decision, the quote associated with the first eligible completed minute, then a bid quote 1, 5 or 30 minute-buckets later. The descriptive long proxy is exit bid ? entry ask ? 1. Exact quote receipt times give elapsed time. Missing minute/quote or cross-session labels are unavailable; no interpolation or invented quotes. Spread is reflected in the price proxy. Actual fees, size-dependent fills, latency and slippage remain unknown. A conservative review screen requires at least 100 pooled non-overlapping episodes, 30 represented UTC days, 30 episodes per chronological block and 75% usable mature labels. This screen cannot establish statistical independence or preregistration readiness. The report does not train models.

Verification on 10 December 2026 covered two ended sessions, 26 receipts in each of the candle and quote tables, 22 original outcomes and 14 delayed one-minute quote proxies across three non-overlapping intervals. Neither longer horizon fitted the short windows. All three horizons passed synthetic checks. The dataset remains insufficient for baseline research.


## Learning and qualification

Use the existing research catalogue for source review, the market registry for rankings, and the archive diagnostic for benchmark-relative results. The observer supplies completed-market features and separately timestamped outcomes. Its trend and volatility fields describe recent prices. Forecast coverage counts stored predictions, their metadata and matched original outcomes. This inventory does not score predictions, assume an executable fill, or confer model eligibility.

The next justified model study needs an admitted hypothesis, independently timed episodes across regimes, a causal execution and cost record, and a frozen simple baseline. Before computing forecast skill, freeze model version, feature cutoff, target, horizon, eligible decision set and benchmarks. Score each prediction only after its matching target matures. Include abstentions, realized spread and cost differences, calibration where relevant, benchmark-relative results and dependence-aware uncertainty. Repeat only for an independently motivated challenger. Evaluate feature drift separately from decay in after-cost edge.

Qualification requires independent chronological validation, both benchmarks, the unchanged 25 account bp/year hurdle, FORTRESS admission and separately approved prospective validation and operation. Any future operating system must lapse to observation and block new risk when verified data, execution, model health, or approved risk conditions fail. No promotion, sizing change, or continuous observation schedule is part of this checkpoint.
