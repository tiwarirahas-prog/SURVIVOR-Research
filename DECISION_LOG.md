# Decision log

Close spy_ratio_10_63_2020_2025 as rejected. No retune, risk change or promotion. [Archived decision](SPY_RATIO_RESULT.md).

Close factors_2022 as inconclusive. No production candidate, model stack, new strategy or change in deployment permissions. [Factor report](FACTOR_REVIEW.md).

Integrated review retains Model A. No newly admitted signal or combination warrants alternative policy replay. See INTEGRATED_REVIEW.md for all screened candidates and stress results.

Structural Alpha Discovery V2 closed without a qualifier. A rejected on economics, B failed entry-coverage admission, C deferred for provenance and overlap. No stacking stage. [Evidence](DISCOVERY_V2_REPORT.md).

## Structural Alpha V2 | 2026-12-19

Close A/B/C for duplication and D/E for failed after-cost gates. No promotion or substitution. Preserve all settings. [Report](STRUCTURAL_ALPHA_FINAL_REPORT.md). After evaluation, the crash subgroup selector was found to compare a price ratio with a negative return threshold. Corrected only the descriptive table from saved daily observations under the frozen definition. No strategy path, preregistration, benchmark, gate, decision or original output changed.

## Claims to IEF V1 disposition | 2026-12-18

The owner-approved digest-only erratum verified as `ec76988ff9a3afc097d64725a7111d8ea0a96e039013a1389cf526dfd49bf296`. The original specification hash was unchanged. One frozen offline experiment ran after all integrity gates passed. Do not advance. Positive full-period sleeve excess at base/adverse costs is offset by an adverse-cost bootstrap bound below zero, higher drawdown, both benchmark shortfalls in the later subperiod and severe bill underperformance. Realized IEF exposure was about 26 percentage points above the passive weight fixed from 2020–21, which limits causal attribution of the gross gap to timing. Keep V1 as a research record, with no account-level projection or retuning. See RESEARCH_LOG.md and reports/claims_ief_v1_result.json.

## Claims to IEF execution gate | 2026-12-18

Execution stopped before the frozen experiment. The preregistration's authorized SHA-256 and three input digests matched. The claims calendar digest in the preregistration is 68 hex characters. The actual calendar digest, `3dd1bf707973a1b3a30597252b64c3b867e341c4293fe15be4d02f71753e5d47`, matches the hash recorded when the calendar audit was created. Keep the frozen document and input intact. Obtain authorization for a separate digest-only erratum before running the one registered experiment.

## 8 December 2026 | Recovery, accounting and economic diagnosis

1. Restart integrity. Retaining the current monitor leaves two reproduced defects. A new ledger alone leaves its old entry point unsafe. Select a small V1 startup reconciliation gate plus a separate offline shared ledger. The patch is reversible from the verified V6.1 snapshot and does not change signals or fills. Require both former expected failures to pass, valid legacy checkpoints to resume, and an invalid checkpoint to stop before a market fetch or state write.
2. Shared capital. Keeping isolated accounts is inexpensive but double-counts available capital in a combined strategy. A shared JSON file needs custom transaction and concurrency handling. Select a local SQLite event journal for a synthetic-only prototype. Replay committed events for audit and serialize writes. Initial scope is offline accounting and cash/position vetoes. Test competing buys, identical and conflicting retries, sell fees, restart, and process death. Full replay has linear cost. Reconsider materialized checkpoints if measured replay costs warrant them. There is no strategy or profitability change from improved accounting.
3. Research. Cash avoids exposure. Trying more filters on inspected history adds selection bias. Select a fixed friction diagnostic to investigate why the existing candidates struggle. Continue to treat cash as the zero-return control. Consider a different family only with a preregistered economic rationale. No optimization or promotion.

## Outcomes and next decision

Retain the V1 startup gate. Both reproduced defects were blocked before the first fetch. Retain the SQLite prototype for offline development. Simultaneous BTC/ETH buys could not spend the same cash; a process exit during posting left zero partial fills and one safe retry. A synthetic combined shock veto rejected the second of two positions that passed individually. No operational limits have been adopted. Replay on every new fill is quadratic over a growing run. Profile before selecting a faster trusted-checkpoint design. Neither a failed network nor a desktop crash test measures physical disk failure.

F62 rejected the friction-only explanation for the latest losses on both assets. Retain cash as control and the Experimental statuses. A cheaper venue or more parameter searches on the same inspected sample cannot by themselves establish an edge. Before freezing a shared risk profile, the owner must choose acceptable combined loss and halt thresholds. Reconsider strategy promotion only with predeclared economic evidence and sufficient prospective observations.

## V6.3 | Offline reservations and restart
Owner approved the full proposed paper budget. Keep V6.2 immediate synthetic fills as a regression reference. A separate deterministic bar journal makes reservation, cancellation, mark, fill and safety transitions replayable together; extending the fills-only journal would omit non-fill risk events. Use SQLite atomic commits and bind recovery to the simulator source hash. Continuous execution remains disabled. One-bar, whole-fill buy limits and full-position exits keep the first implementation auditable. Compare restarted state with journal replay, force transaction failure, and test correlated pending orders and persistent loss controls. No historical strategy selection or optimization in this change.

H63: retain V6.3 as the point-mark baseline. Use synchronized hourly closes for an observable sensitivity comparison and hourly lows as a separate adverse-price scenario. Tick fills would need unobserved queue, timing and spread information. The measured discrepancies preclude using a four-hour-only simulation to certify stop coverage. No change to approved risk settings or runtime.

Retain the four-hour arm as a baseline only. Both hourly variants lost more in the continuous replay and the choice of ambiguous-fill convention changed P&L. Keep the evidence as execution-model sensitivity; price candles cannot identify queue priority, timing or liquidity. No risk change or promotion.

P65 pivot: maintaining cash avoids unqualified risk; tuning the existing crossover family offers little independent evidence; broader low-turnover equity research offers more years and an explicit passive alternative at low computational cost. Select a data/implementation feasibility test of monthly equity sector allocation. At stressed costs one winning decade added under one basis point/year over equal weighting. Stop the equity direction if free auditable tradable data cannot be established or tracking costs absorb the advantage. No financial budget or execution change.

E66: Compared actual sector rotation with equal-weight sectors, SPY, bills and cash. Reject the rule: even gross CAGR trailed both after-cost equity controls; matched-exposure comparisons confirm the shortfall. Keeping the deterioration pause lowered the shadow loss. Retain the approved policy. Favor one bounded cross-asset low-turnover study over retuning sectors or expanding infrastructure. Conditions and uncertainty are in ETF_RESEARCH_E66.md.

F68: retain the simple 12-month trend for research; reject the pooled ridge filter for advancement because it changed no recent decisions. Prefer bounded incremental active-asset updates over refreshing rejected sector/crypto screens. Reserve August 2026 onward across assets; this protects a later time block despite cross-market overlap. A 1.35% average annual relative gain has a year-bootstrap interval crossing zero; evidence remains insufficient for qualification.

S71 selected monthly reversal over another winner-following variation to test whether sharp selloffs offered a different return source on cached instruments. Compared with holding bills and an equal-weight portfolio with the same monthly target exposure, it failed both the return and drawdown gates. No further threshold search on this result.

S72: prioritize the reusable, bounded local workflow over sequential rule experiments. Use simple trend as a reference, defer more complex models because the fixed linear and hybrid models failed the economic and statistical gates. Reserve sealed validation until a distinct hypothesis clears development admission.

S73: retain the runner and reject volatility-only selection. More frequent decisions and cheaper assumed execution did not rescue deterministic selection. Longer training mattered in one comparison, but the fitted gain is immaterial and uncertain. A nonlinear fit was feasible and failed after costs. Next evidence gate is a distinct, auditable return driver and richer independent coverage, not finer volatility thresholds or larger approved allocations.

S74 compared distribution carry with valuation and futures-curve carry for the next distinct driver. Distribution events were verifiable against dated vendor fields and could use existing replay. Point-in-time country valuation and historical futures chains are not present in the pinned data. The carry result failed both economic blocks and the drawdown gate. Do not keep searching small variants of the distribution proxy. The current bounded program supports no active candidate.

## S75 | Strategic feasibility, 9 December 2026

No additional strategy test admitted. At 3% target exposure, 25 account bp/year implies about 8.33 percentage points of annual net excess on invested capital under a first-order sizing approximation. At 2% exposure it implies about 12.50 points. The theoretical joint crash ceiling before friction is 3.33% gross, still requiring roughly 7.50 points. This is a hurdle calculation, not a bound on attainable returns. Actual turnover, carry, composition, volatility and drift affect the relationship.

The primary observed cause is weak or unstable signal before costs, amplified by limited deployable exposure. S73 low-volatility selection trailed matched passive even at zero costs across all horizons. S74 broadened to eight ETFs yet produced only 3.45bp gross and 2.70bp adverse excess at account scale. F68 had a more interesting unscaled trend differential with lower DD, but the yearly interval crossed zero, commodities mattered, and S69 retained only 3.66bp/year at scale. Data quality and sample dependence limit confidence, particularly a narrow universe, common macro regimes, revisable adjusted histories and unobserved fill prices. S72/S73 do not show a stable model-class improvement. H64 shows execution fidelity matters, while S73/S74 imply cheaper fills alone cannot close this gap. The 25bp hurdle is a preregistered business standard, not a law of markets. Relaxing it would admit immaterial results without fixing instability. The methodology protects against obvious leakage but repeated use of one development environment cannot provide independence. ETFs have no approved operating path, and these scale tests do not measure every FORTRESS guard.

Rank paths by expected evidence per effort:
1. Information first. Screen timestamped disclosures for reconstructable as-of information and market data with historical membership and delisted names. EDGAR provides free filing metadata and extracted facts (https://www.sec.gov/search-filings/edgar-application-programming-interfaces). That confirms the input source only. Missing realistic market data or weak ex ante economics closes the path before an experiment.
2. Alternative markets. Suitable if a particular institutional mechanism supplies a distinct edge and free executable history. Futures-curve carry requires contract-level history, execution and roll accounting plus a separate operating approval. More ETF tickers alone supply little independent evidence.
3. Diagnostic risk attribution. Use the existing no-cost/cost/exposure comparisons and BTC/ETH execution adapters when a material raw signal warrants it. Do not infer exact guard impact for the ETF studies or tune safety to rescue them.
4. Advanced statistics, ML and hybrids. Treat as conditional second-stage tools only when a simple test on distinct information leaves an identifiable residual opportunity and enough independent observations. Fitting more price features now has poor expected value.
5. Standalone research and paper app. Keep the existing runner and safety core as an offline lab. Packaging may have usability value as a separate goal. It cannot resolve the research constraint, so defer added app infrastructure.

Decision: retain a no-trade operating mode. Before a new batch, require timestamped source and auditable point-in-time coverage, an economic edge budget above 25bp net at the approved exposure after realistic adverse fills, comparison against bills and matched passive, and independent development blocks. Reject at feasibility when these conditions lack support. Keep August 2026 onward sealed. No new observations fetched or results fitted. Existing runner, limits and simulator stay intact.

## S76 | SEC filing join feasibility, 9 December 2026

Two pre-holdout availability checks only. Apple 8-K CIK 320193 accession 0000320193-20-000060 accepted 2020-07-30 at 18:55:04. Yahoo chart returned 26 daily opens, the 2020-08-07 dividend date and 4:1 split on 2020-08-31. Twitter 8-K CIK 1418091 accession 0001193125-22-272772 accepted 2022-10-28 at 20:22:36, after the 2022-10-27 transaction date. The filing describes the $54.20 cash conversion. Yahoo chart for TWTR 2022-10-24 through 2022-11-01 returned HTTP 404. The checks establish a case-level success and failure, not population coverage. No prices or returns retained, no backtest. https://www.sec.gov/Archives/edgar/data/320193/0000320193-20-000060-index.htm ; https://www.sec.gov/Archives/edgar/data/1418091/000119312522272772/0001193125-22-272772-index.html ; https://www.sec.gov/Archives/edgar/data/1418091/000119312522272772/d411753d8k.htm .

Use acceptance and a conservative availability delay to identify the first eligible future session, alongside public release timing where the hypothesis depends on first disclosure. The fiscal period, report date, filing date and acceptance time can differ. CIK identifies the filer, so the price join needs an effective-dated security/share-class mapping that survives ticker reuse. A delisting notice alone cannot supply the last tradable price, acquirer conversion, OTC continuation or final cash. Do not fill missing outcomes with the last quote. SEC Form 25 specifies formal listing removal separately from the last trading session. https://www.sec.gov/about/webmaster-frequently-asked-questions ; https://www.sec.gov/files/form25.pdf .

Provider check: Massive Basic lists reference/ corporate actions and a rolling two-year price allowance, roughly twenty months before the holdout boundary today, with no access or full terminal-return panel verified. Sharadar documents active/delisted prices and actions, but the documented free sample is limited. QuantConnect describes free cloud equity access, while the local CLI data route requires paid membership and data access. Published academic portfolios are a low-cost way to screen mechanisms, but their returns cannot reconstruct daily security entry and exit. No adequate free, local, multi-regime join was verified. Do not build a survivor-only universe to bypass the gap. https://massive.com/pricing?product=stocks ; https://massive.com/knowledge-base/article/how-much-historical-stock-data-does-massive-have ; https://data.nasdaq.com/databases/SEP/documentation?anchor=sample-data ; https://www.quantconnect.com/docs/v2/cloud-platform/datasets/quantconnect/us-equities ; https://www.quantconnect.com/docs/v2/lean-cli/datasets/quantconnect/us-equity ; https://www.federalreserve.gov/econres/feds/open-source-cross-sectional-asset-pricing.htm .

Research decision: missing market data is the blocker for filing events, while weak or unstable predictive information is the leading explanation for the existing ETF and crypto results. Costs and the exposure ceiling reduce the payoff. At 3% invested capital, the 25bp threshold implies about 8.33pp/year net excess on the risky sleeve as a first-order approximation. Literature on post-earnings drift is mixed and includes evidence of meaningful trading frictions. That is insufficient to infer a long-only edge after conservative execution under these limits. No strategy preregistered. Prioritize admission checks from published evidence and independent information sources before collecting any price panel. New markets only if a source and economically plausible mechanism pass this gate. Advanced models and hybrids are conditional second-stage work. Risk attribution follows a material raw edge. Keep the standalone runner and simulator available offline. https://www.tandfonline.com/doi/abs/10.2469/faj.v65.n4.3 ; https://anderson-review.ucla.edu/is-post-earnings-announcement-drift-a-thing-again/ .

## S77 | Bounded alternative-market screen and portability, 9 December 2026

Budget: six opportunity groups, at most one registered test, at most 132 matched archive/checksum pairs, 60 seconds batch evaluation, zero cost, no grids and no holdout access. Stop on missing data, failed economics or completion. All six screened before selection. End state: no candidate advanced. One test admitted, halted on missing dated basis observation before any return evaluation.

| Opportunity | Evidence and decision |
|---|---|
| Crypto funding and basis | The best distinct candidate. BIS WP1087 reports large spot-downside associations for dated basis. Spot-only timing can use basis as information, but cannot collect derivatives carry. Free archive presence confirmed for both assets at three historical dates. Dated basis preregistered. Aug 31 2023 BTC close missing in a checksum-verified file. Settled funding measures a different quantity and cannot fill the missing leg. |
| Cross-asset lead-lag | Evidence of crypto price discovery at very short horizons. Free trades and bars can show timing patterns, but synchronized executable quotes, fees, latency and spread matter. No supported net edge after realistic delay at the permitted simulation cadence. |
| Curve/macro | FRED/ALFRED vintages and pinned Treasury ETF bars make this the cleanest runner-up for information timing. Published bond premia motivate research, but no specific long-only liquid-ETF rule has a convincing path to 25 account bp after costs at this exposure. Same publication vintage and plausible tradable medium required for admission. |
| Broader momentum | Public factor data and more market exposures exist, but published long/short factors cannot supply executable long-only fills. Incremental breadth alone does not resolve earlier weak account economics. |
| Compression breakouts and trend pullbacks | Free OHLC can screen triggers. The two variants share price persistence as an input. Fill assumptions at gaps or intrabar crossings matter, and earlier execution sensitivity is large relative to estimated edge. No fresh enough economic case to admit. |
| Alternative data and model complexity | SEC filing time join failed on the free price/delisting side. Require incremental, auditable information before nonlinear/hybrid work. Deep learning and reinforcement learning have no identified evidence or sample advantage for this program. |

At 3% exposure the 25bp account hurdle implies about 8.33 percentage points of net sleeve excess under simple scaling. It constrains every choice above. Keep no-trade as the current operating decision. Reopen research for verified, complete development data and a defensible new mechanism. Do not substitute more price-only rule variants. Sources: https://www.bis.org/publications/working-paper-1087-crypto-carry ; https://github.com/binance/binance-public-data ; https://arxiv.org/abs/2108.09750 ; https://fred.stlouisfed.org/docs/api/fred/fred_vs_alfred.html ; https://www.nber.org/papers/w9178 ; https://jkpfactors.com/data ; https://www.sciencedirect.com/science/article/pii/S0304405X1200116X .

Portable Windows application minimum: (1) zip/copyable release with frozen research inputs, specs, approved policy and required manifest references treated as explicit verified assets instead of reliance on nested backup folders; resolve supported Python without personal absolute paths; (2) one offline launcher for cached research, finite BTC/ETH replay against local development inputs and read-only status/export. Exclude updater and legacy network launches from the offline commands. Keep order simulation manual and finite, with the existing approved policy and friction; (3) separate writable SQLite state and add consistent export/import with policy fingerprint and restart reconciliation; (4) clean-folder no-network acceptance test covering launch, report reproducibility, holdout rejection, interrupted replay and restored state. Dashboard/installer/broker work has no bearing on those gates. A hash-verified extraction of S74 into a fresh folder passed all five shared simulator tests. Running the S74 research command failed because its S71 manifest is outside the release ZIP. This is a concrete packaging issue, not a defect in risk logic.

## 2026-12-09 | Scheduled FOMC equity drift

Screened out on payoff and event frequency, even assuming full capture of the original published effect at no friction. A daily SPY proxy is available. The exact intraday return requires a separate timestamped price source. See KNOWLEDGE_BASE.md for the estimates and sources. No experiment or software change. Prioritize timestamped information with more independent opportunities and credible after-cost payoff.

## 2026-12-09 | Edge discovery priority and overnight screening

Existing studies show small or regime-dependent gross excess, with exposure scaling and turnover reducing deployable economics. S76 exposed separate point-in-time coverage limitations in individual equities. The model comparison gives no evidence that added complexity solves either problem. Screened out unconditional daily SPY overnight exposure. See KNOWLEDGE_BASE.md for the payoff screen, sources and execution gate. Prioritize new timestamped information in liquid instruments with multiday holding periods and plausible net excess. No backtest, holdout access, spending or software change.

## 2026-12-09 | Multiday information screens

Deferred CFTC positioning and post-FOMC Treasury drift. See KNOWLEDGE_BASE.md for sources, economics and evidence gates. No preregistration or holdout access.

## 2026-12-09 | Research feasibility decision

Pause candidate screening, model work and backtests. Reopen only when an independently documented long-only return driver and free point-in-time development data jointly support a credible path to 25 net account bp/year against bills and matched passive. Existing evidence supports neither qualification nor an impossibility claim.

The 3% target is a conservative research sleeve used for ETFs and also S77 crypto. Approved shared-paper caps are 5% per asset and 10% gross, alongside a binding 1% budget under a simultaneous 30% fall, stop budgets and entry restrictions. The shock implies a 3.33% frictionless entry ceiling for the approved BTC/ETH group. The engine uses fees, stressed proceeds and pending reservations. ETFs remain offline proxies and have no approved operating allocation. At actual mean exposures of 3% and 2%, the hurdle is about 8.33 and 12.50 percentage points of net sleeve excess. More strategies share the same crash budget.

Trend and carry showed small or unstable incremental results. Direct crypto carry needs a short leg. Event signals face frequency and payoff limits; security-level filings face point-in-time universe and terminal-price gaps. Complementary sleeves could lower volatility or turnover but their expected excess returns must earn their share of one budget. Holdout and approved policy preserved. No strategy experiment or software change.

## Bounded on-chain and cross-venue feasibility programme

Owner authorized renewed feasibility screening. Budget: two distinct mechanisms (stablecoin supply shocks as deployable crypto liquidity and cross-venue price discovery as delayed information), at most one preregistered local test, no new models or infrastructure, and no holdout access or spending. Check public availability, as-known data, independent evidence of net payoff at approved BTC/ETH exposure, both benchmarks and effective sample. Stop when both fail admission or the one admitted test finishes. At minimum require plausible account excess above 25 bp after adverse fills and data sufficient for chronological validation. No outcome series will be examined before admission.

Scope correction before outcome review: Existing S77 records already screened the cross-venue latency mechanism. Exclude it as duplicate and use the second slot for delayed transmission of spot Bitcoin ETF creations/redemptions. Keep the same programme budget and admission gates.

Programme stopped after two admission failures. Spot ETF flow timestamps and stablecoin circulation semantics are material blockers, alongside missing evidence of after-cost excess at approved sizing. No preregistration, data panel, experiment or software change. Preserve the holdout and S79.

## Two-gate qualification review

Retain inconclusive leads separately from deployment decisions. Keep the 25 bp account excess-return hurdle, existing adverse-cost qualification, FORTRESS and holdout. One screen budget completed: BTC/ETH weekend allocation lacked a credible directional net edge, so no test was admitted. See PROJECT_STATE.md and KNOWLEDGE_BASE.md.

## Cost audit and one-screen research cycle

Budget: one distinct directional spot screen based on BTC option-implied volatility (DVOL). One experiment slot conditional on admission, two dated source probes at most, zero fits, holdout access or expenditure. Prior slots are closed. Stop if either research merit or the 25 bp after-cost plausibility gate lacks independent support.

Cycle closed. One screen and two pre-holdout source probes used. No hypothesis slots remain. Conditional test slot closed unused. Keep the approved simulator costs and qualification gates. Use venue fee references, explicit adverse taker sensitivities and separate severe stress. DVOL retained only as a risk lead. See KNOWLEDGE_BASE.md.

## BTC block-space demand screen

One authorized screen completed. Free on-chain inputs spot-checked, but a point-in-time joined panel and independent after-fill advantage are unverified. Both gates block admission. No test. See KNOWLEDGE_BASE.md.

## Meta-labeling feasibility

S77 lacks usable event journals and an established effective sample; H64 fixed intents are not an alternative labeled signal sample. Stop after feasibility. Added synthetic decision-ledger regressions for a sealed timestamp, a future timestamp and a completed-data boundary after the decision. Triple barriers, purged validation and shift diagnostics remain conditional research methods. Probability sizing inactive. See KNOWLEDGE_BASE.md.


## Crossref catalogue review | 2026-12-09

Flagged U.S. equity-to-crypto lead-lag for monitoring and deferred admission. Calendar-aligned free inputs are plausible; published fills, friction and comparators do not establish either gate. No new dataset, preregistration, backtest or spending. See KNOWLEDGE_BASE.md.


## Forced long-liquidation rebound screen | 2026-12-09

One catalogue-led feasibility screen completed. A free continuous as-received history was unverified. Published BTC outcomes weaken the rebound hypothesis, with no executable after-cost comparison or ETH confirmation. No preregistration. See KNOWLEDGE_BASE.md for source checks and hurdle arithmetic.


## CME Bitcoin options positioning | 2026-12-09

One distinct catalogue-led screen completed. Verified matched free CFTC rows on one 2025 date. Publication vintages and delayed spot alpha remain unverified, and published out-of-sample futures gains are weak. No preregistration. See KNOWLEDGE_BASE.md.


## Spot aggressive order flow | 2026-12-09

One catalogue-led screen completed. Verified two dated archive headers. Published global cross-sectional evidence merits retention, but no verified single-venue BTC/ETH post-fill economics justify preregistration. See KNOWLEDGE_BASE.md.


## SEC exchange enforcement risk-off | 2026-12-09

One distinct catalogue-led screen completed. Two dates and public-by times verified. No complete as-published event panel or durable delayed BTC/ETH downside evidence. No preregistration. See KNOWLEDGE_BASE.md.


## Treasury cash drawdowns | 2026-12-09

One catalogue-led screen. Verified two free dated closes against source statements and documented the API field and timing. Independent delayed BTC/ETH economics missing. No preregistration. See KNOWLEDGE_BASE.md.


## Economic feasibility and intelligence checkpoint | 2026-12-10

Retain existing FORTRESS. Capital capacity is tight, but the strongest archived candidates lack robust net incremental return. Idle carry is already modeled. Candidate-specific binding-capacity and execution attribution lack joined decisions and fill journals. Compare conservative and multi-strategy alternatives only after qualifying independent evidence. Continue evidence intake and stop before any new test. See ECONOMIC_FEASIBILITY.md and the knowledge base.


## Multi-market research suitability | 2026-12-10

Prioritize the IEF/TLT vintage and delayed-price feasibility check. Treasury duration offers a distinct economic mechanism and better access to multiregime daily inputs at low turnover. SPY/IEF/GLD is a complementary portfolio question. XLE/EIA is conditional on the delayed payoff surviving beyond the published intraday futures effect. Retain BTC/ETH as the observation reference while steering incremental discovery away from its weak verified incremental edges and higher fee hurdle. See market_universe.json. No experiment admitted or traded.

    
## CPI and Treasury ETF duration | 2026-12-10

Deferred. Four archived 08:30 ET releases across 2022, 2023, 2024 and 2026 joined to eight next-core-session opens and closes. IEF matched frozen local marks. The July 1, 2026 issuer distributions reconcile at Yahoo's three-decimal precision. The June 2024 release was reissued to correct unrelated CPI-W text. No eligible-entry date shares a distribution ex-date. No adjusted vendor series was used as fill prices. The Fed study measures cumulative yield changes from before the release and uses a pre-release consensus; that evidence does not isolate after-entry IEF/TLT return. Keep a duration-aware passive mix and bills as controls for any later research. A 3% hypothetical research sleeve needs about 8.33 percentage points/year of net sleeve excess to contribute 25 account bp/year. Full switches consume two sides of friction, or 20/50/100 sleeve bp under the registry's 10/25/50 bp side scenarios. ETF risk approval remains separate. No new strategy test. See development_cache/cpi_ief_tlt_source_audit.json for provider URLs and response hashes.

    
## Gold and inflation-stress diversification | 2026-12-10

Defer the inflation-stress test. The synchronized SPY/IEF/GLD inputs passed provenance and internal corporate-action checks, but no adequately separated set of causally identifiable inflation-stress episodes was established. Published gold safe-haven evidence is conditional. Rising real yields can impair stock, duration and gold diversification simultaneously. Keep the data for later risk diagnostics. A defensible study needs predeclared stress labels, a fixed gross-matched SPY/IEF comparison, Treasury bills and a static gold-inclusive control for any timing claim. Downside protection and deployment alpha are separate objectives. No strategy was preregistered or backtested.


## Multi-market strategy intelligence | 2026-12-10

Advance only the EIA/XLE input-feasibility review. It adds timestamped physical-market information to a cash-long sector instrument. Existing work already covers core trend and relative-strength variants, price-based volatility, monthly reversal, basis timing and execution. Gold is retained as a conditional risk comparison, and the archived trend as a control. No candidate was preregistered or tested.


## Portfolio optimisation | 2026-12-10

Retain Model A. A verified synthetic joint shock veto exposes symbol-order prioritisation, but archived research cannot identify the value of changing allocation. Keep the EIA/XLE evidence gate first. See PORTFOLIO_OPTIMISATION.md.

## Free signed-flow inputs | 2026-12-18

Binance aggregate trades give checksum-backed event-time reconstruction and ID continuity for one day, at higher download and processing cost than Binance taker-volume klines. Klines are the lightest free equivalent for a fixed closed-bar feature and retain the same historical feed-availability question. Coinbase USD paginated trades would align the quote currency and remove the Binance-to-Coinbase venue mismatch if used throughout, but historical trade coverage is unverified and prints still omit executable quotes. Treasury-bill cash is the lowest-effort control and avoids signal lookahead and execution risk while the execution evidence is incomplete. No financial cost was incurred. EIA/XLE remains data blocked. Verify an execution-grade quote and clock sample before further work.
## V1 archive and next-candidate gate | 2026-12-18

Owner disposition: Claims→IEF V1 is permanently **COMPLETED — NON-ADVANCING**. Preserve the immutable specification, digest-only erratum, inputs, result and hashes. Verdicts: signal merit INCONCLUSIVE; economic merit REJECTED; deployment NOT QUALIFIED. Do not rerun or access its holdout.

Catalogue review excluded all named blocked, paid-data, holdout-dependent and duplicative candidates. A daily volatility-breakout spot-long ETF study is the strongest remaining independent lead by economic plausibility and data breadth, but admission is **PARTIAL** until point-in-time tradability, trigger-to-next-session execution and cost evidence are established. No performance test or preregistration was run. Next action is data-feasibility only.
## Daily volatility-breakout ETF gate | 2026-12-19

Admission decision: **MATERIAL DUPLICATE**. The proposed 20-session breakout plus true-range filter is a parameterized trend/volatility variant already covered in substance by S69/F68 and S73, with E66 as an additional tactical trend reference. Stop at the independence gate. No OHLC outcome inspection, turnover estimate, preregistration, backtest or holdout access was performed.
