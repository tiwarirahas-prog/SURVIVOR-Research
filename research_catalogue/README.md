# SURVIVOR Research Catalogue

Double-click **SURVIVOR_RESEARCH.cmd**. It uses an existing Windows Python 3.10+ with SQLite. For a custom Python installation, set the launcher process's `SURVIVOR_PYTHON` variable to the full path of the existing executable. No packages, accounts, API keys, cloud AI or Codex are needed.

| Menu | Use |
|---|---|
| Update public research | Check enabled public sources and retain new metadata. |
| Search saved research | Search the local catalogue and the existing project knowledge base offline. |
| View research review queue | See recent external research references that still require assessment. |
| Check source errors and integrity | See source status, retry times and stored metadata hash checks. |
| Update bounded development data | Use SURVIVOR's existing incremental updater for SPY, IEF, DBC and DGS1MO. Its end date is fixed at the exclusive 2026-08-01 boundary. With the current frozen caches it does nothing. |

From this folder, the equivalent Windows commands are:

```bat
SURVIVOR_RESEARCH.cmd update
SURVIVOR_RESEARCH.cmd update --source crossref-crypto
SURVIVOR_RESEARCH.cmd search "crypto returns"
SURVIVOR_RESEARCH.cmd review
SURVIVOR_RESEARCH.cmd status
SURVIVOR_RESEARCH.cmd market
```

Only `update` and `market` can request network data. The catalogue stores publication and release metadata, links and available licensing references. It leaves research articles, repository code and release assets at their original sources. It skips research records dated on or after the holdout boundary and skips arXiv revisions on or after that boundary. Software release metadata is collected separately. Catalogue results carry their evidence type and missing fields. A review item is an external reference awaiting assessment. Independent replications, research rejections and SURVIVOR-verified results remain in the existing knowledge base and decision log.

## Source registry and storage

Enable a subset of the fixed registry by editing `sources.json`. The defaults are the BIS working-paper feed, a dated Crossref research query and official Freqtrade release metadata. Optional entries are `arxiv-quant`, `lean` and `hummingbot`. Change network endpoints only after reviewing the provider's terms and provenance. The collector makes at most one request per enabled source per run, keeps at most eight records per response, rejects redirects and applies a response-size limit. Older entries outside the source's lookback may be missed between runs. Source errors keep the previous catalogue available. Retry deadlines are respected on future runs.

`catalogue.sqlite` preserves metadata versions, source response hashes, retrieval times and conditional-request headers. Identical records are deduplicated. To carry the catalogue to another machine, close the launcher and scheduled jobs, then copy this folder and its SQLite file. For federated knowledge search and the optional market updater, keep the folder under the SURVIVOR project root. Neither routine collection nor offline search changes S79, FORTRESS or any strategy.

## Optional scheduling

In Windows Task Scheduler, create a basic task and choose a daily or weekly trigger. Set the program to `cmd.exe`, arguments to `/d /c ""FULL_PATH\SURVIVOR_RESEARCH.cmd" update"`, and the start directory to this folder. Reuse the launcher manually first to check Python discovery. Select **Do not start a new instance** if the task is already running. A scheduled update can write only the local catalogue and contacts the enabled public research feeds. No schedule was installed.

## Framework and AI scope

Freqtrade/FreqAI supply ideas such as sliced lookahead checks, recursive warm-up checks and rolling training. LEAN documents completed-bar time frontiers and independent fill and fee models. Hummingbot documents bounded order lifecycles. SURVIVOR already has a verified SQLite ledger, independent risk veto and reproducible offline runner. Keeping these in place avoids changing fill semantics or introducing dependencies. The collector indexes release records and references; it imports no framework code. See the project knowledge base for licences and reuse notes.

Retrieval, indexing, search, deduplication and integrity checking work without AI. The first release does not install or call a local model. Optional future local AI could draft citation-backed summaries or proposed classifications. A person would still verify the sources and economics, research and deployment gates would remain separate, and no model could execute a strategy or change policy.

## Offline regression check

```bat
python -B -m unittest discover -s . -p test_collector.py
```

Tests use scripted HTTP responses and temporary catalogues. They cover versioning, deduplication, restart, local search, network failure, rate limits, source limits and the publication cutoff.
