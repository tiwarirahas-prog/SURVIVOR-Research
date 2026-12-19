# Changelog

## Research workspace | 18 December 2026

Added the free-data catalogue and a bounded Binance aggregate-trade data audit with UTC and holdout guards. Cached derived integrity metrics and closed-bar features for one day. This workspace change preserves the S79 release and adds no strategy, model or trading functionality.

## V6.3 | 8 December 2026

Recorded owner approval for offline shared-capital simulation. Added one-bar buy reservations, deterministic risk vetoes, atomic execution and full risk-state replay. Historical strategies and datasets were preserved.

## V6.2 | 8 December 2026

Hardened V1 checkpoint loading and candle timestamp parsing. Added the offline shared ledger, independent trial buy vetoes, a preregistered cost diagnostic, decision log, and development log. Reproduced the historical V6 return/trade baselines. The original V1 survives in the baseline and V6.1 snapshots.

## V6.1 | 8 December 2026

Created and test-restored the original 37-file baseline before writing AGENTS.md. Added project state, inventory, governance, roadmap, research protocol, risk design, usage and dependency lock. Added snapshot.py and separate risk, data and recovery test modules. Confirmed two pre-existing V1 restart vulnerabilities. Existing strategy code, historical datasets and reports retain their baseline bytes. No optimization, new market data, running monitor, or candidate promotion was part of this release.

The baseline and foundation releases are identified by UTC timestamps under backups/. Each contains project.zip and manifest.json. The archive hash and individual file hashes identify its contents. Keep earlier versions for rollback.
