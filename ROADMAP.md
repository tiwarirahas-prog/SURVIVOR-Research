# Development roadmap

| Stage | Work | Exit condition |
|---|---|---|
| V6.1 foundation | Preserve and restore originals, register experimental candidates, measure tests, define metrics, design portfolio architecture | Owner reviews this package and separately accepts or revises proposed limits |
| V6.2 offline prototype implemented; version binding remains open | Build an offline shared ledger and restart reconciler against deterministic synthetic fixtures | Replay after interrupted commits exactly matches uninterrupted replay; duplicate IDs are idempotent; unexplained balances or version mismatches block all new simulated entries; both existing expected failures have corresponding passing coverage on the approved replacement path |
| Portfolio risk implementation | Connect deterministic strategy intents to independent FORTRESS veto and one shared account. Simulate simultaneous gaps, concentrated signals, stale feeds, forced exits and doubled costs | Independent accounting, cost and portfolio invariant tests pass, including cash reservations across simultaneous orders. Risk budget signed by owner |
| Historical V6.2 decision (approved for offline simulation at V6.3) | Approve or revise the shared risk budget in RISK_REGISTER.md before adopting limits. Offline experiments use synthetic inputs only. Future work includes deterministic same-bar allocation, pending reservations, persistent halt/stop budgets, and reconciliation of schema and configuration hashes. | Owner-approved risk profile and independently verified replay and vetoes |
| Validation readiness | Add incremental ingestion, durable monitoring, reconciliation alerts and a reproducible offline walk-forward report | Correctness, prefix tests, restart, backup restoration, fault injection, measured resources and independent review pass; dated configuration freeze and explicit owner approval |
| Prospective paper evaluation | Start only on separate authorization, collect future observed events and all failed periods under frozen rules | At least 90 days and 100 closed portfolio trades, qualified metrics and manual review under RESEARCH_LOG.md |
| Further independent assessment | Review raw logs, sample dependence, benchmark controls and recovery evidence | Separate owner decision. This roadmap grants no deployment or live-trading authority |

V6.3 implemented whole-fill reservations and risk-state recovery for the offline API. Next research gate: independently assess fill assumptions and intrabar stress before interpreting strategy results from this simulator. Continuous paper trading is disabled.

## Research priority after P65
Pause discretionary infrastructure expansion. First verify investable sector ETF and broad passive data quality and freeze a bounded low-turnover test against matched passive exposure. Treat the industry research screen solely as motivation. Preserve all existing paper-only gates, protections, funding restrictions and version history.

E66 complete. Next research gate: freeze a common-inception multi-asset trend vs passive/bill study with identical carry and risk exposure. No sector-retuning or execution deployment. See ETF_RESEARCH_E66.md.
