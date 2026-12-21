# Extension specification: trend strength and combined lookbacks

IEOR E4576, Fall 2026. Zoey Fan and Daniel Rodden.

This file fixes the method before any 2010-2024 result is computed. It is hashed with the code
and settings (`make spec`) and committed before the later sample is run. Results are not in this
file; they are in `results/extension/` and in the step notes.

## 1. Question

Does using the strength of the trend, and combining several lookbacks, improve the
risk-adjusted return of the replicated Moskowitz-Ooi-Pedersen (MOP) strategy after trading
costs, especially in 2010-2024, the period after the paper's sample?

A negative answer is a valid result.

## 2. What stays the same

Everything except the forecast is the frozen Step 11 replication:

- the 54 instruments, their roll rule and their monthly returns;
- volatility: exponentially weighted daily standard deviation, centre of mass 60 days,
  annualised with 261 days, read on the last trading day of month t;
- eligibility: a return in each of the last 12 months and 60 daily returns;
- position size 40% / sigma, equal allocation across the S_t eligible instruments, monthly
  rebalance, one month between decision and return;
- a decided position whose instrument then has no return earns zero and stays in S_t.

All four strategies hold the same instruments every month (the baseline's set), so S_t is the
same for all four. A forecast of exactly zero is a position of size zero that still counts in
S_t. The code raises an error if a decided position has no forecast.

## 3. The four strategies

Trend score for a lookback of k months, at the end of month t:

    X(k) = r(t-k, t) / (sigma_t * sqrt(k / 12))

r(t-k, t) is the compounded return over the last k months. sigma_t is annual, so
sigma_t * sqrt(k/12) is the volatility expected over k months.

| | Label | Forecast f |
|---|---|---|
| A | 12-month sign | sign of r(t-12, t) (MOP, the baseline) |
| B | 12-month strength, cap ±1 | X(12) clipped to [-1, +1] |
| C | 12-month strength, cap ±2 | X(12) clipped to [-2, +2] |
| D | five-horizon strength, cap ±2 | see below |

Strategy D, in this order: clip each of X(1), X(3), X(6), X(9), X(12) to [-2, +2]; average the
five with equal weights; multiply by 1.25; clip the result to [-2, +2].

Example: scores 3, -1, 0, 0, 0 become 2, -1, 0, 0, 0; the average is 0.2; times 1.25 is 0.25.

Position before allocation: f * 0.40 / sigma_t. Allocated weight: that divided by S_t.
Portfolio return in month t+1: the sum over instruments of allocated weight times return.

Fixed choices, none fitted to our data:

- lookbacks 1, 3, 6, 9, 12: the ones MOP Table 2 reports for a one-month holding period;
- caps 1 and 2: the proposal;
- multiplier 1.25: Carver (2023), Table 52, the approximate forecast diversification
  multiplier for five trading rules. The proposal had 1.23, from the overlap between the
  lookback windows (the formula gives 1.229). No other value was tried.

Three things to keep in mind when reading results:

- sigma enters twice. It scales the trend score and it sizes the position, so the position of
  B, C and D is proportional to r / sigma² until a cap binds.
- the strategies run at different risk. B never holds more than A. C and D can hold up to
  twice A, but hold less than A on a weak trend. Returns, volatility, drawdown and cost in
  per cent are therefore not comparable across strategies; Sharpe ratios and alpha
  t-statistics are. Mean absolute forecast, exposure and cap frequency are reported.
- D against C changes two things at once: the lookbacks and the scale (the multiplier).

## 4. Transaction costs

Model: Baltas and Kosowski, "Demystifying Time-Series Momentum Strategies", Section 6,
equations 30-33 and Table V (equation numbers of the copy hosted by CME Group).

| Asset class | Roll-over, bp per year | Rebalancing, bp |
|---|---|---|
| Currencies | 8 | 3 |
| Equity indices | 10 | 5 |
| Government bonds | 8 | 4 |
| Commodities | 20 | 6 |

Roll-over is per 100% gross exposure held for a year. Rebalancing is per 100% change in gross
exposure. With e(i,t) the allocated weight of instrument i decided at the end of month t (zero
when no position is held), the cost of that decision is

    TC(t) = sum over i of [ theta_i / 12 * |e(i,t)|  +  eta_i * |e(i,t) - e(i,t-1)| ]

with theta and eta from the table, converted to decimals (8 bp = 0.0008). It is deducted from
the gross portfolio return of month t+1. Entries, exits, resizing and sign reversals are all
changes in e. A change in S_t changes every allocated weight and is charged as a trade.

Nothing else is charged: no roll events, commissions, bid-ask spreads or tick costs. The
annual roll-over rate stands for the cost of rolling.

Scenarios: 0 (gross), 0.5, 1 and 2 times the published costs. The monthly cost series is
computed once per strategy; a scenario is gross return minus the multiple times that series.
The same rates are used in both periods.

Conventions that are ours:

- *Monthly conversion.* The paper quotes the roll-over rate per year and its equation 30
  carries no monthly factor. We charge one twelfth each month.
- *Timing.* The paper charges the trade made at the end of a month against that month's
  return. We charge the trade into a position against the month it is held. The cost of the
  December 2009 trade is therefore a January 2010 cost. The backtest is continuous, so January
  1985 pays for the December 1984 rebalance, not for building the whole portfolio.
- *Turnover.* Changes in monthly target weights, as in the paper. Drift of weights with
  returns inside the month is ignored.

Worked example, strategy A, S&P 500, decision at the end of October 2000. The 12-month return
turns negative. The position before allocation goes from +2.278 to -1.921 and S_t is 49 in both
months, so the allocated weight goes from +0.04649 to -0.03921.

    rebalancing  0.0005 * |-0.03921 - 0.04649| = 0.0005 * 0.08570 = 0.0000428
    roll-over    0.0010 / 12 * 0.03921                            = 0.0000033

Both are deducted from the November 2000 portfolio return.

### Australian 3- and 10-year bond futures

These two contracts are quoted as 100 minus yield. The build measures their return on that
quoted price. The quoted price moves much less than the value of the contract, so their
volatility is understated and their weight is several times their true notional. Gross returns
are not affected to first order, because position size and return are scaled by the same
factor. A cost per unit of notional is affected: it would be charged on an inflated notional.

Costs are therefore charged on true notional: the allocated weight divided by

    factor = (dP / dquote) * quote / P

where P is the contract value from the exchange's formula (ASX Interest Rate Derivatives Price
and Valuation Guide), for a face value of A$100,000 and a 6% coupon:

    P = 1000 * [ c * (1 - v^n) / i + 100 * v^n ]
    yield = 100 - quote,  i = yield / 200,  v = 1 / (1 + i),  c = 3,  n = 6 (3-year) or 20 (10-year)

The factor is the bond's modified duration times quote / 100. Worked at a quote of 94.00
(yield 6%, where the contract is worth its face value):

    10-year: modified duration = (1 - 1.03^-20) / 0.06 = 7.44;  factor = 7.44 * 0.94 = 6.99
    3-year:  modified duration = (1 - 1.03^-6)  / 0.06 = 2.71;  factor = 2.71 * 0.94 = 2.55

Checks against the exchange: the formula gives A$104,180.09 for the 3-year at 95.505 (the
guide: 104,180.10) and A$111,972.78 for the 10-year at 95.500 (the guide: 111,972.78). The
guide's 0.01 tick examples are reproduced (A$27.77 and A$76.87).

The factor is computed each month from that month's last settlement of the held contract. It
is applied to roll-over and rebalancing alike, and only to costs. Forecasts, volatilities,
weights and gross returns are the frozen ones.

The formula-based factor was approved on 14 December 2026 as the main treatment. The
constants first proposed for this adjustment, 2.9 and 8.5, were too high: they combined
tick values from a low-yield period with a contract value of A$100,000. The formula gives 2.2
to 2.7 for the 3-year and 5.3 to 7.4 for the 10-year over the yields of 1985-2009. Results are
reported three ways: with the formula (main), with no adjustment, and with 2.9 and 8.5.

## 5. Evaluation

Periods, by the month the return is realised: January 1985-December 2009 (300 months) and
January 2010-December 2024 (180 months). Described as "the paper's sample" and "beyond the
paper's sample". The second period is not out of sample in a strict sense: the caps, lookbacks
and multiplier come from a 2023 book.

Reported for A-D in each period, gross and net: arithmetic annual excess return (12 times the
monthly mean), volatility, Sharpe ratio, maximum drawdown, and net Sharpe minus A's. Drawdown is
the loss from the running peak of wealth, where wealth is 1 before the first month of the
period, so a loss in the first month counts.

**Primary test.** Monthly regression of net D on net A with an intercept, at 1x published
costs, January 2010 to December 2024. Null hypothesis: zero alpha, two-sided. Newey-West
standard errors with 4 monthly lags. Reported: alpha per month and annualised (12 times), its
95% interval, t-statistic and two-sided p-value (normal critical values), beta, R² and the number
of months. A significant alpha says A does not span D. It does not say the
Sharpe ratios differ; Sharpe differences are reported descriptively.

**Secondary, descriptive.** The same regression for B on A, C on A, C on B and D on C, gross and
net, both periods. Realised volatility, mean absolute forecast, long and short cap frequencies,
gross exposure, turnover, correlation with A, drawdown, and drawdown rescaled to A's volatility.
Sharpe by asset class. Mean and standard deviation of X(k) by lookback over 1985-2009 (a check
of the scale the caps assume; nothing is rescaled).

**Equity stress.** A month is a stress month if the global equity excess return (AQR global
market, the stand-in for MSCI World used in the replication) is at or below its 10th
percentile over 1985-2009. The same cutoff is applied to 2010-2024. Reported: the cutoff, the
number of months, and mean monthly returns of A-D in and out of stress. Evaluation only.

**Cost reporting.** Roll-over and rebalancing cost per year by strategy and scenario;
contributions by instrument and by asset class; the Australian bond sensitivity.
Baltas and Kosowski report 1.63% a year for their sign strategy (Table VI). This is an outside
check of the order of magnitude. Nothing is calibrated to it.

**Proposal reruns.** The paper's predictive and factor regressions are rerun on 2010-2024 with
the unchanged replication code when the gate is opened (Section 5a).

## 5a. Addendum: do the paper's findings persist? (diagnostic)

Added on 14 December 2026, after Gate 1 and before any 2010-2024 result was computed. It adds
no strategy and chooses no parameter. Strategies A-D, the cost model and the primary test are
unchanged, and the Gate 1 result files are byte-identical before and after. Everything in this
section is secondary and is reported separately from the primary test, in
`results/extension/robustness/`.

**The paper's exhibits.** `pipeline.run_sample`, the unchanged replication code, is run on
January 2010-December 2024: Figure 1 (predictability by lag, size and sign), Figure 2 (Sharpe
and significance by instrument), Figure 3 (TSMOM against the passive long), Figure 4 and
Table 3 Panel C (the smile), Table 2 (all lookbacks and holding periods), Table 4 (correlations).
`paper_findings.csv` puts one headline number per exhibit side by side for the two periods.
The (12,1) strategy was fixed in advance; the rest of the Table 2 grid is shown for comparison
only and no parameter is selected from it.

**Factor regressions, monthly, gross returns.** For A, and as diagnostics for B, C and D:

- 3A: global equity market excess return (AQR global market, the replication's stand-in for
  MSCI World), SMB, HML, UMD (Ken French);
- 3B: the same market, AQR value everywhere and momentum everywhere;
- 5A: cross-sectional momentum on the same instruments (below);
- 5C, for A only: XSMOM, UMD, HML and SMB each regressed on TSMOM.

Reported: the monthly intercept, 12 times it (labelled annualized), the OLS t-statistic (the
replication's convention), the Newey-West t-statistic with 4 lags, loadings, R² and the number
of months. Gross on gross: the factors and XSMOM carry no trading costs.

**Cross-sectional momentum, as the replication builds it** (`features.xsmom_weights`; checked
on the built data):

- returns are first scaled to 40% volatility, r x 0.40 / sigma of the month before, the same
  scaling as TSMOM, for instruments that pass the TSMOM eligibility rule;
- at the end of month t instruments are ranked on the compounded scaled return of the 12
  months ending at t-1; the most recent month, t, is skipped;
- the weight is the rank minus the average rank, scaled so the long side sums to +1 and the
  short side to -1; the return in t+1 is the weighted sum of scaled returns;
- an instrument needs those 12 scaled returns, so it enters XSMOM 13 months after it enters
  TSMOM (42.0 instruments on average in 1985-2009 against 43.3).

XSMOM is one dollar long and one dollar short of 40%-volatility positions, a different scale
from TSMOM's equal-weighted average. Sharpe ratios and t-statistics compare; alphas are in the
units of the dependent variable.

**Summary.** `summary_by_period.csv`: for the original strategy, by period: gross and net
Sharpe, annual cost, share of instruments with a positive Sharpe, the (12,1) alpha on the
paper's six factors, the alphas after 3A, 3B and 5A (monthly and annualized, labelled), and the
Sharpe of the passive long and of XSMOM.

**Benchmark coverage** (`benchmark_coverage.csv`, dates checked on the files):

| Series | First | Last | Months of 2010-2024 |
|---|---|---|---|
| Ken French factors | 1926 | September 2026 | 180 of 180 |
| AQR global market | January 1984 | August 2026 | 180 |
| AQR value and momentum everywhere | January 1972 | August 2026 | 180 |
| CRSP 10-year bond less bill (Table 2 factor) | May 1941 | December 2024 | 180 |
| VIX | January 1990 | October 2026 | 180 (240 of 300 in 1985-2009) |
| TED spread | January 1986 | 21 January 2022 | 145 (288 of 300 in 1985-2009) |
| Baker-Wurgler sentiment | July 1965 | December 2018 | 108 |

Each regression uses the months in which all of its own regressors exist. Nothing is
forward-filled, and a short series shortens only the regression it is in. The TED row of
Table 3 Panel C therefore ends in the first quarter of 2022, whose value is the average of
three weeks, and the sentiment rows end in the fourth quarter of 2018.

**Sentiment changes.** The Baker-Wurgler workbook states that its series must not be used to
measure changes in sentiment (differences of the level) because of their lag structure; they
are low-frequency level indicators, and a separate changes index is discussed in the authors'
2007 paper. The replication's "change in sentiment" row of Table 3 Panel C is the difference
of quarter-end levels of that series. That row is therefore not a valid measure of sentiment
changes in either period. It is kept as built, flagged, and not interpreted. The level row is
unaffected.

**Out of scope.** The CFTC, speculator and hedger, and sentiment analyses are rerun as they
stand by `run_sample` and are not extended.

## 5b. Exhibits

`src/tsmom/exhibits.py` draws ten comparison figures from the tables above and from the paper
reruns, with the two periods side by side on common axes, and saves each as PNG, PDF and CSV
in `results/extension/exhibits/`. The figures compute nothing new. They were written before
Gate 2; later changes to layout only are logged in the run log.

## 6. The gate

`extension.evaluate_through` in `configs/config.defaults.yaml`.

- Gate 1: `2009-12-31`. The extension cuts the data at that date before anything is computed.
  No forecast, weight, return or cost after December 2009 exists in memory or on disk, and the
  2010-2024 rerun of the paper's exhibits is skipped. A test checks every output file.
- The replication driver works differently: `pipeline.build_strategies` builds its series on
  the full history and then selects the reporting window. Its 1985-2009 results do not depend
  on later data because the roll, signal and weight code is causal (tested by changing future
  prices and returns), not because later data are absent. The extension and its diagnostics
  never pass it data after the gate.
- Before Gate 2: `make spec` writes `report/extension_manifest_through_2009-12.txt` (Gate 1;
  kept unchanged) and `make spec LABEL=pre-gate2` writes
  `report/extension_manifest_through_2009-12_pre-gate2.txt` after the last corrections, with the
  SHA-256 of every source, test and settings file, of this specification and of the Gate 1
  result tables. That file and the code are committed and pushed.
- Gate 2: the one setting is changed to `2024-12-31` and `make extend` is run. Nothing else
  changes. Any later correction or rerun is logged in `report/extension_runlog.md`.
- Gate 2 was opened on 14 December 2026. `report/extension_manifest_through_2024-12.txt`
  records the final state. Between the pre-gate manifest and the final one, the settings file
  differs by the gate value and the code by figure layout only (run log).

## 7. Differences from the proposal

1. **Costs.** The proposal estimated a cost per instrument from tick size, multiplier, typical
   price and commission, and charged each roll. This is replaced by a published asset-class
   cost model (Baltas and Kosowski, Table V). No tick, commission or point-value research was
   done.
2. **Multiplier.** 1.25 (Carver 2023, Table 52) in place of 1.23 (overlap formula).
3. **End date.** December 2024 in place of 2026. The US 5- and 10-year series stop in April
   2025 and the CME feeds in April 2026.
4. **Australian bonds.** A costing-only adjustment that the proposal did not foresee.
5. **Less liquid commodities.** Orange juice, feeder cattle and lumber are not in the data.
   That robustness check is outstanding.
6. **Primary test named in advance.** The proposal listed the regressions without ranking
   them.

Checkpoint 1 feedback was received after Gate 2. It concerns the replication and the repository,
not the method above; what was done is in Section 9 and in `report/checkpoint1_response.md`.

## 8. Limitations

- One cost rate per asset class. Lean hogs cost the same as crude oil, a 2-year note the same
  as a 30-year bond per unit of notional. Low-volatility bond futures carry large notional
  positions and so pay a large share of the cost.
- The cost levels come from discussions with market participants around 2013, not from data,
  and are applied unchanged to 1985-2024. They are likely too low for the 1980s and 1990s.
- The roll-over cost is spread evenly over the year instead of falling on roll dates.
- Trades are sized from target weights at settlement prices. Drift within the month, market
  impact and capacity are ignored.
- The frozen replication's own limitations carry over (README).

## 9. Amendments after Gate 2 (15 December 2026)

Sections 1 to 8 stand as they were when the gate was opened, except for the sentence on the
Checkpoint 1 feedback at the end of Section 7. Nothing in this section changes a strategy,
a parameter, a cost, a period, the primary test or any result reported under Sections 3 to 5a.
The check for that is `make verify` (strategy A against the frozen replication, the approved
Sharpe ratios, the primary test) and the comparison of every series file with the Gate 2 build
recorded in the run log.

### 9.1 Supplementary external benchmark: AQR's updated TSMOM factor

This additional diagnostic was specified after viewing the initial Gate 2 results. It is a
descriptive check of our return series against an outside build of the same kind of strategy.
It is not a pre-specified hypothesis test and not evidence of an economic cause, and it does
not alter the primary test, any parameter or any other result. Nothing is calibrated to AQR's
series.

- Series: strategy A, gross (`A_x0`), and the TSMOM column of AQR's monthly-updated file
  `Time-Series-Momentum-Factors-Monthly.xlsx`. AQR uses a closely related method on overlapping
  markets. Both are excess returns.
- Alignment: by calendar month; a month missing from either series is not filled.
- Period table: annualized return (12 x mean), volatility (sqrt(12) x sample standard
  deviation), Sharpe ratio, monthly correlation and the number of matched months, for
  1985-2009 and 2010-2024 (`robustness/aqr_benchmark_by_period.csv`).
- Rolling Sharpe ratio: sqrt(12) x mean / sample standard deviation (ddof = 1) of the trailing
  60 monthly returns, complete windows only, on the continuous series from January 1985 to
  December 2024. The calculation is not restarted in 2010 and nothing is smoothed. The first
  value is for the window ending December 1989 (`robustness/aqr_rolling_sharpe.csv`).
- Reading it: consecutive windows share 59 of 60 months, so the rolling values are not
  independent observations. The first window that contains no month before 2010 ends in
  December 2014.
- Figure `figS2_rolling_sharpe_aqr` (PNG, PDF, CSV): both series, a zero line, a vertical
  marker at December 2009 and one at December 2014. It is a supplementary figure.

### 9.2 Corrections that change no strategy result

- Figure 7 numbers. `pipeline.run_sample` wrote the three impulse responses to one file name,
  so only the last (roll returns) survived as `fig7_irf_panel.csv`. They are now written to
  `fig7_irf_futures.csv`, `fig7_irf_spot.csv` and `fig7_irf_roll.csv` in both periods. The
  calculation and the figure are unchanged.
- Failures. A required table, figure or regression that cannot be computed now stops the run
  with an error that names it (README, "Checks, failures and records"). Before, such a failure
  would have been printed and skipped; no run to date had skipped one.
- Paper against replication. `report/paper_vs_replication.md` and `.csv` are written by
  `make replicate` from `configs/paper_reference.csv` (published numbers with exhibit, panel and
  page) and the 1985-2009 result tables.
- Verification. `scripts/05_verify.py` checks file names, columns, panels and numbers and
  writes `report/final_verification_report.txt`.
- Dashboard. It now shows all 13 figures and the AQR table.

### 9.3 Supplementary diagnostics added while preparing the presentation

Added on 15 December 2026, after Section 9.1 and after all results had been seen. They are
descriptive and post hoc. None is a pre-specified test, none replaces or qualifies the primary
test of Section 5, and none changes a strategy, forecast, position, cost or period. They are
computed by `src/tsmom/supplementary.py` from objects the extension already builds and are
written only to `results/extension/supplementary/`; no earlier output file changes.
`report/presentation_sources.md` maps each to its file and columns.

- **Asset-class contributions (strategy A, gross).** The contribution of instrument s to the
  portfolio return of month t+1 is its allocated weight at the end of month t times its return
  in t+1. The allocated weight is the position (sign x 40% / sigma) divided by S_t, the number
  of positions decided at t, exactly as in Section 2; a position whose return is missing in t+1
  contributes zero and stays in S_t. An asset class's contribution is the sum over its
  instruments, so the four classes add up to the portfolio return every month. Annualised
  contribution = 12 x the mean monthly contribution. Reported: the contribution in each period,
  the change in percentage points, each class's share of the change in the portfolio's
  annualised return, and its share of each period's return. Shares are plain ratios and are not
  rescaled when a contribution is negative. This is different from `by_asset_class.csv`, which
  reports each class traded on its own.
- **Mean-return tests (A to D, net of 1x costs, each period).** Null hypothesis: the expected
  monthly net excess return is zero; two-sided. Estimated as a regression of the monthly net
  return on a constant with the Newey-West conventions of the primary regression: Bartlett
  kernel, 4 monthly lags, no small-sample correction, normal critical values. The 95% interval
  for the annualised mean is 12 x (mean +/- 1.96 x standard error). Eight tests are reported
  with no adjustment for their number.
- **Exports of series behind existing figures.** The cumulative wealth of the original TSMOM
  strategy and the passive long for 1985-2009 (the two Fig. 3 files: 40%/sigma sizing, and both
  rescaled to 10% ex-post volatility), and the monthly drawdowns of A to D net of 1x costs for
  each period, with the peak, trough and recovery month of each maximum drawdown. Wealth starts
  at 1 before the first return of the period. No existing figure is redrawn; three charts of
  these files were added for the slides on 15 December 2026 (`figS4` drawdowns per period,
  `figS5` growth of 1, `figS6` the two Fig. 6 Panel B event studies side by side).
- **Speculator positions.** A count of the existing Fig. 5 table in each period: instruments
  whose average de-meaned net speculator position is higher after a positive than after a
  negative past 12-month return, with the CFTC date coverage. No new CFTC data were used.

- **Presentation values (15 December 2026).** `src/tsmom/presentation.py` (`make presentation`)
  computes nothing from market data. It reads one cell of one result file for each number
  shown on a slide, or takes a difference or a count of such cells, and writes the unrounded
  value, the rounded text and the source to `results/presentation/slide_values.csv`, with the
  tables built from those values, the list of figures, and the equations with their sources
  (`report/presentation_equations.tex`). It also writes `report/checkpoint1_evolution.md`,
  which compares this build with the Checkpoint 1 submission; the Checkpoint 1 statistics in
  `configs/checkpoint1_reference.csv` are read from that submission's own result files; a few,
  marked in the file, are computed from its saved series and built data with this build's
  definitions (`scripts/09_checkpoint1_audit.py`). The change table and the intermediate
  builds are documentation written by hand and checked by tests. `configs/presentation_deck_values.csv` records what the presentation
  file of 15 December 2026 displayed, for comparison only; no result depends on it.

### 9.4 Not done

Additional currency data, the original hedge fund indexes, the Norwegian krone, more currency
pairs, orange juice, feeder cattle and lumber, replacement of the benchmark stand-ins, new
strategies, other cost methods, parameter searches and further data corrections were not
undertaken at this stage.
