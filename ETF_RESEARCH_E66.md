# E66 | Actual ETF implementation screen

**Reject the registered sector rotation for advancement.** Selection and trading costs are the bottlenecks. The nine funds held at equal weights earned more than the frictionless rotation, even after charging the passive portfolio 50bp per side. Increasing exposure would amplify a weak relative result.

## Data and execution

52,830 ETF-session observations (5,283 identical session dates per ticker). Original common-inception sector set XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, plus SPY. The cache contains 1999-2019 only. No later funds were backfilled; the fixed universe does not include the later real-estate and communications ETFs. Classification changes and fund tracking make these funds different from the P65 industry proxies. Current-vintage provider data may contain historical revisions. This is development evidence, not an independent holdout.

Yahoo Finance public chart data provided daily quoted OHLC and adjusted close. Applied each day's adjusted-close/close factor to its OHLC for a dividend-reinvested equivalent-unit series. Splits and distributions are reflected in returns; no second dividend credit. Verified finite prices, OHLC bounds, unique dates and identical calendars. SPY's 2019 close-to-close total return was 31.224%, near the trust's filed 31.25% under its own reinvestment convention. This cross-check covers SPY for one year; no independent full-universe corporate-action audit. Source: https://help.yahoo.com/kb/SLN28256.html and https://www.sec.gov/Archives/edgar/data/884394/000119312520008820/d854601d485bpos.htm . One-month bill returns are RF from the Kenneth French US factors file: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html .

Signal takes the strongest positive return over 12 months ending one whole month before the decision month. First tradable open, identical fractional-share accounting, observed drift, all purchases and sales charged, terminal liquidation. Idle trading cash earns zero. Bills are a separately compounded opportunity-cost control. Fund expenses already affect observed prices. Taxes, market impact, auction queueing and integer-share constraints are excluded. Monthly RF observations cannot measure daily bill drawdown.

## Full-window results

| Portfolio | Gross CAGR | 10bp CAGR | 50bp CAGR | 50bp close DD |
|---|---:|---:|---:|---:|
| Rotation | 4.86% | 3.98% | 0.54% | 55.26% |
| Equal-weight sectors | See JSON | 7.74% | 7.57% | 53.63% |
| Buy-and-hold SPY | See JSON | 6.82% | 6.78% | 55.19% |
| Zero-interest cash | 0% | 0% | 0% | 0% |
| One-month bills, index return | 1.41% | No ETF friction applied | Same | Monthly DD 0% |

At 10bp, annualized returns for rotation / equal-weight / SPY were 1.88 / 2.58 / -0.08% in 2001-09 and 5.80 / 12.48 / 13.32% in 2010-19. At 50bp they were -0.98 / 2.35 / -0.17% and 1.73 / 12.28 / 13.23%. Rotation failed the registered excess-return hurdle. Rotation traded about 8.4 times account value per year versus 0.39 for equal weighting (buys plus sales). Zero to stressed friction removed over four annual percentage points from rotation. No additional parameter search.

## Does FORTRESS suppress a profitable ETF edge?

The actual approved simulator admits BTC and ETH only. It has zero ETF exposure. The following analytical equity translation uses research-only synthetic fills; it grants no operating authority. At 50bp/side, with a common 3% monthly target and zero yield on idle cash, rotation earned 0.061% annualized with 2.064% DD. SPY held only when the rotation signal was active earned 0.163% with 1.947% DD. Mean exposures were 2.750% and 2.753%. This comparison removes most of the advantage passive equities get from staying fully invested.

The separate numeric risk shadow started each position at 3%, with a 5% stop and fee-aware stop and joint-crash checks; one holding satisfies aggregate/concentration constraints at entry. At gaps it used the open, within a session the adverse low and the first modeled stop/daily/portfolio barrier. Sales for a monthly signal used the open. It held through unchanged signals, checked a 1% daily guard and 5% portfolio halt, and conservatively translated the three-loss cooldown into three calendar days; it cannot reproduce a four-hour exchange clock, hourly reservation fills or actual ETF liquidity. Daily closing equity is the reported DD convention. It charged stressed costs and observed the 30-close review pause on 4 September 2008. With review: CAGR -0.034%, DD 1.956%, average market exposure 1.094%, 41 closes. In the attribution-only counterfactual without enforcing review: CAGR -0.137%, DD 4.764%, average exposure 2.506%, 110 closes. The pause reduced realized losses here. Size limits do suppress account-scale returns, but weakening them cannot explain rotation's pre-constraint underperformance against passive sectors.

## Comparative allocation of research effort

1. Cash and bills: reference allocation; exposure, maintenance and turnover minimal. Cash index yield is time-dependent. Rates earned by an actual account may differ.
2. Broad equity plus a simple long/cash rule: lower implementation burden and turnover. Sequential preregistered 12-month SPY screen at 50bp achieved 7.90% CAGR / 20.85% DD against 6.78% / 55.19% passive. The crisis-era benefit dominated; 2010-19 DD was effectively identical (19.35%) and tactical return trailed. It did not establish the required reproducible DD improvement. Research comparator only; selection was motivated by the earlier screen and history overlaps.
3. Diversified low-frequency trend across genuinely different equity, Treasury and commodity exposures: next research priority, Experimental. Economic rationale is persistence across different macro cycles with less dependence on one equity-sector winner. Free ETF inputs and a monthly schedule are feasible; common fund history is shorter, adjusted bond distributions and commodity roll costs matter. Pre-register a small fixed universe, common tradable start, a passive same-universe benchmark, matched exposure and bill carry on both sides. Reject if excess is confined to one crisis or disappears at stressed cost. No financial limit change.
4. Equity sector momentum: Rejected for this rule. Concentrated exposure and high switching costs; no case for further lookback tuning. Passive equal weight is a strong control, not an established persistent timing edge.
5. Spot crypto candidates remain rejected for advancement. Breakouts retain gap and false-signal risk; mean reversion requires executable spreads/queues; individual-stock and ML research add survivorship/selection and maintenance cost without enough independent evidence. Defer these and dashboard work.

These screens cover one US market and overlapping regimes with no claim of statistical significance. The data support rejecting the rotating rule with a wide performance deficit. They do not establish that cash or any particular ETF will outperform in the future.
