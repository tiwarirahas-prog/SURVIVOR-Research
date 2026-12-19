# Portfolio risk and system design | owner-approved for shared-capital offline paper simulation only

## Proposed USD paper account budget

One shared $10,000 virtual starting balance, spot long only, no margin, borrowing or shorting. Apply all limits to current net liquidation equity before accepting any intent. Include existing positions, reserved buys and fees. Each cap can veto a buy independently.

| Proposed threshold | Operation and reason |
|---|---|
| 0.25% stop risk per new position, 0.50% across open positions | Calculate entry debit less executable net stop proceeds, including fees and slippage. Stops are conditional fills. |
| 5% single asset and 10% gross portfolio exposure | Include reserved orders in gross notional. Prevent a second strategy on the same asset from bypassing its cap. |
| 1% portfolio loss in a simultaneous 30% downside gap scenario | Reprice every holding and proposed buy together from its current mark (use the lower of mark and limit for proposed buys) at a further 30% loss plus stressed exit friction. Refuse entries above budget. Ignoring friction this binds total exposure near 3.33%; the 10% cap is an outer ceiling. Report a separate 60% tail scenario without claiming its loss is capped. |
| BTC and ETH in one correlated group | Treat both as falling together; allow no diversification credit. Aggregate repeated strategy intents. No additional assets until review. |
| 1% daily loss, 5% peak-to-trough drawdown | Mark equity net of liquidation costs. On daily breach cancel pending buys and block entries until the following UTC day and valid reconciliation; on portfolio breach latch a halt until owner review. Process risk-reducing simulated exits at the next valid executable price. |
| Three consecutive losing closes | Suspend new entries for 12 complete four-hour bars. Do not reset on restart. After a net-negative trailing 30 closed trades, pause for manual deterioration review; record both rules in the freeze. |

These are experimental design thresholds. The owner approved these thresholds for shared-capital paper simulation only; continuous execution is disabled. They have no live deployment approval and cannot guarantee a realized loss ceiling. Gaps beyond the modeled shock, missing quotes, liquidity loss and delayed execution can exceed them. The 5% proposed portfolio halt is separate from the historical 8% single-account threshold. Limits remain versioned and require explicit owner approval to change.

## Implemented BTC/ETH admission checks

The 3% sleeve in ETF studies and S77 is a research sizing assumption. The approved BTC/ETH policy applies the caps above to net liquidation equity. The veto values open and proposed units at current marks. Pending orders reserve entry debit at the limit (10 bp slippage and 40 bp fee). Stops use entry debit less ordinary net stop proceeds (10 bp slippage and 40 bp fee), and can bind before the crash guard. The joint crash scenario deducts pending debits from cash and applies a simultaneous 30% reduction from current marks for holdings and the lower of mark and limit for pending buys plus stressed exit friction (20 bp slippage and 80 bp fee) to positions and proposed fills. The next eligible four-hour mark releases old holds and rechecks each fill at its actual simulated debit against updated state. Stops execute at the eligible mark and may gap through the trigger.

A synthetic flat USD 10,000 account with entry at the mark and a close stop admitted about 3.205% gross before the joint scenario blocked the next size increment. This verifies one configuration. Actual usable exposure depends on prices, cents rounding, stop distance, existing holdings and other gates.

## Components and execution sequence

1. Research runs offline on recorded inputs. The candidate registry stores code, parameters, data lineage, status, approvals and previous recoverable version. Only the exact approved hash can enter a separately configured paper process.
2. Ingestion validates a completed UTC candle grid, finite OHLCV and price bounds, clock, freshness, duplicate identity and asset alignment. Retain validated cached bars. Reject conflicting duplicates. Mark out-of-order or incomplete cross-asset batches pending. Back off with jitter on transport failures or rate limits; honor Retry-After. Stop new risk until integrity is restored.
3. Strategies consume past closed bars and propose intents without balance mutation or access to the executor. For a given timestamp, assemble all assets before sizing. Process exits first. Apply a frozen deterministic order or proportional allocation to simultaneous buys. A stable event ID includes candidate version, asset, intent and bar timestamp.
4. Independent FORTRESS alone authorizes entries using conservative fills, observed quote age, spread/depth and volatility gates, shared cash, aggregate stop exposure, crash scenario, halt state and losing streaks. Missing credible quotes, shock inputs or configuration blocks entries. Freeze instrument-specific spread, slippage and volatility bounds from development evidence before prospective approval.
5. A local paper executor accepts only approved intents tied to a ledger version. No exchange order adapter. Use adverse slippage, two-sided fees, next eligible execution after the decision, gap exits at first tradable price, and adverse ordering where OHLC cannot resolve competing barriers. Record missed or stale events. Never turn delayed historical catch-up fills into contemporaneous validation trades.
6. A single writer owns a local SQLite ledger (Python standard library, proposed), shared cash, reserved funds, positions, fees and equity. Use explicit currency/quantity rounding, immutable event records, unique event and fill IDs and foreign keys. Commit fill, cash postings, inventory, risk state and input watermark in one transaction. Record per-asset marks for the same valuation instant. Portfolio equity is cash plus aggregate net liquidation values; pending cash reservations cannot be spent twice.
7. At startup lock writer ownership, verify schema and candidate hashes, database integrity and chronological continuity. Replay journal from a trusted checkpoint. Reconcile total cash, quantities, fees, counts, watermarks, peaks, daily reference, cooldowns and latched stops. Retry committed IDs idempotently. Block entries on discrepancy and preserve evidence for manual repair. Never initialize new capital as an automatic recovery.
8. Monitoring reads committed events and reports heartbeat, feed lag, spread/slippage, equity and drawdowns, risk vetoes, restart outcomes, CPU/memory/storage and data gaps. Rotate diagnostics while preserving experiment and execution history. Validate disk headroom before writes. Process each completed event once; retain rolling indicator state with replay cross-checks. No model API or continuous assistant session required.

## Open risk register

| Risk / evidence | Current status and release gate |
|---|---|
| Unexplained cash and inconsistent counts accepted on V1 restart | Both regression cases now pass at V1 startup. V6.2 also rolled back an interrupted synthetic SQLite fill. Coordinated tampering, persistent risk state and hardware loss still require separate controls. |
| Isolated BTC and ETH accounts can understate simultaneous losses | Synthetic ledger serializes immediate fills and applies single, gross and joint crash vetoes within each buy transaction. Pending orders, fair allocation and approved policy binding remain open. |
| Historical 4h stops can skip prices within a bar; peaks are sampled | Stress gaps, adverse intrabar ordering and delayed execution; report observed versus hypothetical marks. |
| Missing data, duplicate inputs and invalid values | Existing batch checks work on tested inputs. V6.2 rejects fractional raw timestamps before integer conversion. Duplicate fill retries after forced process exit and restart passed on synthetic data. |
| Stale quotes, abnormal spreads, outages, rate limits, shutdown and full disk | Existing monitor has a stale-data check and retries after poll failures. Reconciled multi-asset safe restart, quote gating, disk-full/power-loss drills and durable emergency stop still lack validation. |
| Inflated research confidence | All inspected history is development data; historical trial selection and unavailable failed-run records limit inference. See research protocol. |
| Source rewriting during historical engine construction | V2 builds a variant by replacing a source string at runtime. Preserve it as historical evidence. Future approved candidate must use explicit immutable configuration with a verified code hash. |
| Local-only backups and growing history | Same-device backup cannot cover physical disk loss. Measure growth, reserve restore space and test recoverability at every release. |
