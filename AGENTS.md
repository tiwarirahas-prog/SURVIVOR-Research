# SURVIVOR project instructions

SURVIVE FIRST. ESTABLISH AN EDGE SECOND. VALIDATE THIRD. AUTOMATE FOURTH. SCALE ONLY WHEN JUSTIFIED.

Work only in C:/Users/Lenovo/Downloads/SURVIVOR_Research. Use the existing laptop, Python standard library and subscription allowances. Zero additional expenditure or credits. Real-money orders, private financial credentials, leverage, borrowing, martingale and uncontrolled self-modification are prohibited. Continuous paper trading is disabled. Preserve the original baseline.

Before any change, verify project scope and recoverability. Use snapshot.py to make a dated local snapshot. Verify a disk restore against the manifest. Extend the source allowlist intentionally for future versions, excluding secrets, state, scratch files, bytecode and caches. Keep failed experiments, versioned configurations, decisions, and approvals. Never import v2_research as a library: it runs comparisons on import.

## ADVANCED QUANTITATIVE RESEARCH, ENGINEERING AND SURVIVAL GOVERNANCE

### 1. Research integrity and anti-overfitting

- Pre-register research hypotheses, parameter ranges, evaluation metrics and rejection criteria before executing experiments.
- Consult KNOWLEDGE_BASE.md and the linked prior decisions before proposing a study. Record external claims separately from local validation, with sources and reuse terms.
- Maintain a complete record of every tested strategy, including unsuccessful experiments.
- Account for multiple testing, selection bias, survivorship bias, data snooping and parameter sensitivity.
- Prefer economically justified strategies over brute-force parameter optimisation.
- Prefer simple, robust strategies over unnecessarily complex models.
- Never select a strategy based solely on maximum historical profit.
- Use chronological walk-forward evaluation with appropriate separation between training and evaluation periods.
- Do not use future information in signal generation, position sizing or execution.
- Test indicator and signal prefix consistency.
- Never repeatedly optimise against the final holdout.
- Treat all previously inspected market periods as research data.
- If no genuinely untouched historical dataset can be established, explicitly report this limitation.
- Establish a prospective paper-trading validation period after the final strategy and risk parameters have been frozen.

### 2. Strategy promotion and rejection framework

Every strategy must have one of the following statuses:

- Experimental
- Under validation
- Rejected
- Frozen paper-trading candidate
- Forward validation in progress
- Qualified for further independent assessment

No strategy may be promoted solely because of a profitable backtest.

Initial research qualification targets:

- Positive net expectancy after realistic transaction costs.
- Profit factor preferably above 1.5.
- Sharpe ratio preferably above 1.0, calculated appropriately.
- Maximum monitored drawdown within the approved risk budget.
- Robustness under normal and doubled transaction costs.
- Adequate trade sample size, preferably exceeding 100 completed trades.
- Positive performance across multiple independent evaluation windows.
- Acceptable parameter sensitivity.
- No detected lookahead bias or data leakage.
- At least 90 days of prospective paper testing, extended when the number of trades is insufficient.
- Meaningful performance compared with cash and appropriate exposure-adjusted benchmarks.

These are preliminary research screening criteria, not guarantees or sufficient conditions for live trading.

Report PASS, FAIL or INSUFFICIENT EVIDENCE for each criterion.

### 3. Independent survival architecture

The risk engine must remain logically independent of the strategy engine.

The risk engine must have unconditional authority to reject simulated orders.

Investigate and implement appropriate protections against:

- Extreme market volatility.
- Correlated asset crashes.
- Price gaps through stop-losses.
- Excessive aggregate portfolio exposure.
- Concentration risk.
- Prolonged losing streaks.
- Stale or corrupted market data.
- Missing and duplicate candles.
- Incorrect timestamps.
- Network interruptions.
- API rate limits.
- Application crashes.
- Laptop shutdowns and restarts.
- Corrupted account state.
- Duplicate simulated orders.
- Abnormal spread and slippage.
- Strategy performance deterioration.

When critical system integrity cannot be established, reject new trades and enter a clearly defined safe state.

Capital preservation takes precedence over continued trading.

### 4. Controlled adaptability

The system may learn through offline research, but it must never autonomously rewrite or deploy its own trading logic.

Separate the following components:

- Research environment.
- Strategy candidate registry.
- Validation environment.
- Approved paper-trading engine.
- Independent risk engine.
- Monitoring and reporting engine.

Any strategy modification must undergo testing, documentation, versioning and explicit approval before deployment.

Maintain a recoverable previous version.

### 5. Computational efficiency

Optimise the system for operation on a standard Windows laptop.

- Cache validated historical market data.
- Avoid repeated downloads.
- Avoid unnecessary API requests.
- Avoid repeated computation of identical indicators.
- Measure runtime and memory consumption.
- Prefer lightweight dependencies.
- Avoid expensive machine learning unless measurable benefits justify its use.
- Use incremental processing for continuous paper trading.
- Prevent excessive CPU, memory and storage consumption.
- Do not require continuous ChatGPT or Codex API calls for routine trading decisions.

### 6. Software quality assurance

Maintain automated unit, integration, regression and failure-recovery tests.

Every significant modification must pass relevant tests before integration.

Test:

- Position sizing.
- Stop-loss execution.
- Transaction cost calculations.
- Portfolio accounting.
- Cash reconciliation.
- Drawdown calculations.
- Emergency shutdown.
- Data integrity.
- Restart recovery.
- Duplicate prevention.
- Chronological replay.
- Signal causality.
- Parameter reproducibility.
- Cross-asset accounting.
- Network failure handling.

Use conservative, explicitly documented assumptions wherever candle data cannot establish the exact execution sequence.

Do not assume a successful software test establishes trading profitability.

### 7. Version control and reproducibility

Before modifying files:

- Verify that Git operations are confined to the authorised project directory.
- Check whether an existing repository is present.
- Preserve an untouched baseline of existing source code and essential research files.
- Exclude credentials, secrets, unnecessary caches and temporary files.
- Never push to a remote repository without explicit approval.

## Owner operating authority | 8 December 2026

Routine in-scope work has standing approval. Explicit approval is required for software installation, unrelated folders, deletion of originals or irreversible destruction, account connections, uploads, remotes/pushes, spending, system/security changes, any change to approved risk limits, expanding the operating universe, or deploying/promoting a strategy. Platform restrictions always apply. Research-only comparison of other markets is permitted.

## Autonomous development mandate | 8 December 2026

The owner delegates routine technical decisions and development phases. Continue through justified tasks until a genuine blocker, consequential financial decision, deployment/validation gate or session limit. Prioritize survival, credible after-cost risk-adjusted profitability, recoverability, statistical integrity and efficient use of this laptop. Staying in cash is valid. A quiet account supplies no evidence of a profitable edge.

Before consequential decisions compare two or three viable paths, including retaining the current system or cash where relevant. Assess after-cost economics, sample reliability, robustness, adverse scenarios, execution feasibility, capital risk, complexity, compute, maintenance, scalability, financial cost and reversibility. Consider the perspectives of research, trading, risk, engineering, architecture, finance, independent audit and the owner. Use a controlled experiment when evidence is missing. A reversible pivot must preserve its predecessor and meet measurable criteria. Revisit conclusions when evidence changes. Dashboard or machine learning work requires measurable value over simpler alternatives.

Maintain DECISION_LOG.md with the alternatives, evidence, decision, costs, uncertainties, observed outcome and conditions for reconsideration. Maintain DEVELOPMENT_LOG.md with scope, commands, touched files, test results, measurements, failures, milestones and next work. Preregister hypotheses, comparison, thresholds, resource budget and rejection criteria before experiments. Preserve negative outcomes. Keep facts, assumptions and hypotheses distinct. Assess the most consequential weakness first and continue without routine phase approvals.

## Resource-efficient research
Read this file and PROJECT_STATE.md first. Read additional files only for the next justified decision. Keep PROJECT_STATE.md short: milestone, verified result, unresolved risks, next action. Use local Python for calculations, training, validation, aggregation and reporting. Batch preregistered hypotheses; cache validated inputs, reusable features and results. Use causal fitting, simple models and early rejection. Reuse existing tests and add targeted coverage. Avoid duplicate downloads, audits, documentation, dependencies and unnecessary architecture. Use AI for design, interpretation and troubleshooting. No routine paid AI calls or purchased credits. Reject any orchestrator that can change financial limits, access reserved holdouts or deploy strategies.

Freshness: audit actual row dates per source. Maintain incremental caches and classify data before access. Preserve the common 2026-08-01 holdout boundary in DATA_COVERAGE.md. Use only completed candles/sessions, record adjusted-price vintage, source and cash conventions. No fetching reserved outcomes during development.

Use the reusable local batch runner for new bounded comparisons. Register model settings, variants, date blocks and compute budgets before execution. Retain rejected candidates and treat variants as separate tests. Prefer cache reuse and meaningful results over repeated standalone rule scripts.


## Controlled observation and research | 10 December 2026

The two master directives remain in force. The owner authorises bounded public BTC/ETH observation and at most one preregistered, fixed, development-only signed spot order-flow reproduction if the research inputs and rationale justify it. The blanket pause and 25 bp proof as an admission condition are superseded only for this authorised scope. Separate economic research eligibility, chronological strategy validation, and deployment qualification. The latter retains the 25 account bp/year net requirement over Treasury bills and exposure-matched passive, all existing FORTRESS limits, robustness and independent validation. Any live or continuous paper activity remains disabled; no model promotion, credentials, expenditure or alternate instrument approval.

Preserve the 2026-08-01 sealed holdout. Newly observed prospective research is forward-only from each bounded session's activation and belongs in its own SQLite file. Request no market candle opened before the first full minute strictly after live session activation, and never backfill the sealed period or mix observations into legacy or validation datasets. Exclude observed prospective intervals from any later assessment represented as untouched. Observation may not submit orders. Store decision-time context and subsequently observed outcomes separately. Do not train models until eligible outcomes, realistic costs and reasonably independent observations are sufficient.

Weekly catalogue findings use KNOWLEDGE, RESEARCH LEAD, RESEARCH ELIGIBLE, VALIDATION CANDIDATE, DEPLOYMENT QUALIFIED or REJECTED with citations, missing evidence and next action. The existing schedule is for knowledge upkeep only.
