# SURVIVOR | Stable offline release

Offline research and engineering foundation for a USD-denominated, long-only simulated trading account. As of 8 December 2026 all V6 strategies are Experimental. No prospective session has begun.

Read PROJECT_STATE.md for the inventory and known failures, RISK_REGISTER.md for the proposed portfolio design and budget, RESEARCH_LOG.md for the evaluation protocol, and ROADMAP.md for approval gates. AGENTS.md contains the permanent owner instructions.

## Start SURVIVOR on Windows

1. Extract the complete release ZIP to an empty folder in your authorized SURVIVOR directory. Keep the extracted files together. With an existing local Python 3.10 or newer (with SQLite), double-click **SURVIVOR_OFFLINE.cmd**. The launcher checks the project owner?s standard local install and Python on PATH. If it cannot find yours, set SURVIVOR_PYTHON to the full path of your existing python.exe. No packages, downloads or Codex session are required.
2. Choose **View research results** for the annualized returns, drawdowns, benchmark comparisons and rejection reasons from four archived studies. The menu reads saved results without running a backtest. Choose **Search research knowledge** for earlier results and sources. Choose **Run synthetic paper demo** and enter a new account name to see FORTRESS process a reservation, fill and stop. The app advances only when you choose a finite manual replay. It has no broker connection or background scheduler.
3. To move an account, choose **Export a paper account**, save the displayed SHA-256 and copy the exported .sqlite file from `app_data/exports` to the same folder in the destination release. Choose **Restore as a new account**, supply the export name, a new account name and the saved hash. Inspect it after reopening the launcher. Restore verifies SQLite integrity, the build's risk policy and the full replayed checkpoint. Keep the original export. Use a build with the same paper policy to restore.

For a manual replay, place a JSONL file inside the extracted directory. Each line has a UTC Unix timestamp in seconds, synchronized BTC and ETH prices in integer USD cents and optional FORTRESS intents. Submit 1?256 consecutive, completed four-hour marks strictly before 2026-08-01 UTC. Example synthetic row:

```json
{"timestamp":0,"prices":{"BTC":10000,"ETH":10000},"intents":{"BTC":[100000000,10000,9000]}}
```

Active strategy discovery is paused. See PROJECT_STATE.md for the conditions required to reopen it. Command-line users can run the same launcher with `--help`. Cached research, source citations and constraints travel with the bundle. Account databases travel separately through verified export.

## Reproduce the offline checks

In PowerShell from the project directory:

```powershell
$python = 'C:\Users\Lenovo\AppData\Local\Python\pythoncore-3.15-64\python.exe'
& $python -B -m unittest discover -s tests -v
& $python -B v6_multiasset.py --test
& $python -B snapshot.py verify baseline-20261208T165034462028Z
& $python -B cost_diagnostic.py
```

The V6.2 suite exercised 25 offline tests, including both V1 reconciliation defects. Ledger tests use temporary project-local databases and a deliberately interrupted subprocess. The cost diagnostic prints all 54 registered outcomes. The V6 test switch selects the offline path. Running research launchers without their test switches can download public candles and regenerate existing reports.

## Recovery

Each folder inside backups contains project.zip plus manifest.json. The verify command extracts every file into a fresh directory inside backups, hashes the restored bytes, and cleans up the temporary copy. With --compare it also checks the current project against that snapshot. Without --compare it can verify a backup after legitimate source changes. After authorized changes run `snapshot.py create` with the same interpreter for a new dated V6.3 snapshot. Scope comes from an explicit allowlist, so backups cannot include other backups, account files or caches. Review and extend it for later releases.

For manual recovery, verify the selected snapshot, extract its project.zip into a new empty directory under the authorized project root, and check the restored files against manifest.json before switching to that copy. Keep the original baseline intact. The archive and its manifest share one disk. They support rollback and detection of accidental changes, but loss of the disk or coordinated tampering can defeat them.

## Shared-capital simulator
shared_simulation.Simulation is an offline, manually stepped research API. Create a fresh project-local SQLite path with create=True; reopen that path without the flag to reconcile. Call bar(unix_time, prices, intents) only with a synchronized four-hour UTC grid. Prices and limit/stop prices are integer USD cents per coin. A buy intent is an asset mapped to [quantity in 1e-8 coins, limit cents, stop cents]. Commands 'cancel' and 'exit' release a pending buy or close the asset as appropriate. state() returns the reconciled snapshot. See tests/test_shared_simulation.py for runnable examples. Continuous paper trading remains disabled for this engine.

Cash stays in the account until fill. Available buying power is cash less all pending worst-case debits. Both assets share every risk budget. BTC then ETH is the deterministic priority on ties. Each buy is eligible once at the following supplied mark; it expires on a missed limit, invalid stop, risk veto or cancellation. Exits use the observed mark with adverse friction. The loss controls see only supplied marks. Four-hour point samples can miss intrabar drawdowns and gaps. Fees of 40 bp and slippage of 10 bp per side are modeling assumptions; stressed exits double both. The 60% crash loss statistic describes filled positions. No automatic unlock exists for a portfolio halt or deterioration review.

## Local research batches

Run `python -B research_runner.py s72_study.json` from this project with its existing interpreter. The runner verifies exact frozen input hashes, fits only on earlier labeled periods with a gap, and caches the full result with input, code and Python fingerprints. A repeated run reads the cache. Register a new study ID for changed hypotheses or code. The existing development_update.py manages dated input caches separately.

A preregistered specification declares the named model families, up to eight fixed candidates, monthly or quarterly decision intervals, a subset of SPY/IEF/DBC, two chronological blocks, cost scenarios and a runtime budget. Optional explicit ridge or logistic penalty variants receive a stability range and each counts toward Holm adjustment. These variants require their own research registration. The default batch uses the four registered defaults. Larger universes require a separately validated data adapter.

The ETF evaluator allocates up to 3% at rebalance and uses adjusted next opens, symmetric costs and identical bill carry. It reports predictive ranking separately from realized simulated economics. It does not run the operating risk engine on unapproved ETFs. For approved BTC/ETH point-mark research, research_runner.fortress_replay accepts UTC four-hour marks and an intent callback and invokes the unchanged shared-simulation logic for reservations, vetoes, stops and halts. It has no trading connection. Synthetic tests cover this adapter; S72 uses the ETF path.

For the registered daily/weekly/monthly volatility screen, run `python -B research_runner.py s73_study.json`. Per-asset costs and explicit rebalance schedules use the same offline accounting. The S72 command returns the checksum-verified historical result.
