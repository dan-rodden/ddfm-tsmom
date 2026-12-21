# Step 12, Gate 1: the extension on 1985-2009

2026-12-14, version 1. Built on a copy of the frozen Step 11 repository. Nothing after December
2009 was computed. Method: `report/extension_specification.md`. Manifest:
`report/extension_manifest_through_2009-12.txt`, combined hash
`196f9db2a1fd71ed4ca550ef9a898e3d82e0fccdfce8f903498d1a8ff5d57e63`.

Version 1 adds the diagnostics of the paper's findings requested for Gate 2 (last section but
one). Strategies A-D, costs and the primary test are unchanged: every file under
`results/extension/strategies/` is byte-identical to version 0, whose manifest hash was
`ad05ed67...`. The hash changed because code and specification were added.

## Result in one paragraph

In the paper's own sample the original sign rule (A) has the highest Sharpe ratio, before and
after costs. Scaling by trend strength with a cap of 1 (B) is almost the same strategy at
lower risk. A cap of 2 (C) and the five-horizon blend (D) have lower Sharpe ratios. No
alternative has a significant alpha on A. Costs widen D's gap, because D trades more than
twice as much as A. This is an in-sample result; the test named in the specification is on
2010-2024 and has not been run.

## Baseline equivalence

Strategy A, computed through the new forecast code, against the frozen Step 11 monthly returns
(`tests/reference/step11_tsmom_returns.csv`, SHA-256 `07a85bfa...`):

| Check | Result |
|---|---|
| Months compared | 300 (January 1985-December 2009) |
| Largest absolute difference | 0 (identical at stored precision) |
| Months that differ | 0 |
| Position cells that differ from the frozen weight function | 0 |
| Annual return / volatility / Sharpe / max drawdown | 16.47% / 12.21% / 1.349 / -16.2% |
| Correlation with AQR original paper data | 0.886 |

After the full rebuild, `data/processed`, `data/interim` and `results/replication` (47 tables,
9 figures) are byte-identical to the frozen package. No file of the frozen `src/tsmom` was
changed.

## A-D, 1985-2009 (300 months)

Sharpe ratio by cost multiple:

| | Label | Gross | 0.5x | 1x | 2x |
|---|---|---|---|---|---|
| A | 12-month sign | 1.349 | 1.312 | 1.274 | 1.199 |
| B | 12-month strength, cap ±1 | 1.323 | 1.288 | 1.252 | 1.180 |
| C | 12-month strength, cap ±2 | 1.240 | 1.205 | 1.169 | 1.099 |
| D | five-horizon strength, cap ±2 | 1.185 | 1.137 | 1.089 | 0.994 |

Gross and net of 1x published costs:

| | Return, gross | Return, net | Volatility | Max drawdown, gross | Max drawdown, net | Net Sharpe minus A |
|---|---|---|---|---|---|---|
| A | 16.47% | 15.55% | 12.21% | -16.2% | -16.4% | 0 |
| B | 13.80% | 13.05% | 10.42% | -15.0% | -15.1% | -0.022 |
| C | 19.49% | 18.38% | 15.72% | -20.1% | -20.6% | -0.105 |
| D | 18.25% | 16.78% | 15.40% | -17.1% | -17.2% | -0.185 |

Returns are arithmetic (12 times the monthly mean). The strategies run at different
volatility, so only the Sharpe columns compare like with like.

## Costs at 1x, per year

| | Roll-over | Rebalancing | Total | Turnover per month | Gross exposure |
|---|---|---|---|---|---|
| A | 0.42% | 0.50% | 0.93% | 0.93x | 4.79x |
| B | 0.30% | 0.45% | 0.75% | 0.84x | 3.41x |
| C | 0.40% | 0.71% | 1.11% | 1.35x | 4.59x |
| D | 0.38% | 1.09% | 1.47% | 2.07x | 4.35x |

Turnover and exposure are multiples of portfolio value; turnover uses the cost exposures.

By asset class, strategy A: commodities 41%, bonds 39%, currencies 12%, equity indices 8% of
the cost. By instrument: US 2-year 6.5%, Australian 3-year 5.0%, Schatz 4.2%, Canadian dollar
3.6%, US 5-year 3.6%. No single instrument dominates.

Outside check: Baltas and Kosowski report 1.63% a year for their sign strategy (Table VI),
0.45% roll-over and 1.18% rebalancing, with turnover of 170% a month. Ours is 0.93%: the
roll-over part is close (0.42%), the rebalancing part is lower because our turnover is 93% a
month. Their universe (71 contracts) and volatility estimator differ from ours; which of the
two explains the turnover gap was not tested. Nothing was calibrated.

## Australian bonds

The factors 2.9 and 8.5 did not survive the check against the ASX pricing formula. Over
1985-2009 the formula gives 2.17 to 2.68 for the 3-year (mean 2.51) and 5.27 to 7.40 for the
10-year (mean 6.57). The main results use the formula at each month's quote. The calculation is
in the specification, Section 4.

| Treatment | A: total cost | A: of which the two bonds | D: net Sharpe minus A | D: alpha on A (t) |
|---|---|---|---|---|
| ASX formula (main) | 0.93% | 0.07% | -0.185 | 0.58% (0.29) |
| No adjustment | 1.11% | 0.25% | -0.189 | 0.46% (0.23) |
| Fixed 2.9 and 8.5 | 0.91% | 0.06% | -0.184 | 0.59% (0.30) |

Without the adjustment the two contracts would pay more than a fifth of A's cost. The
adjustment lowers the level of cost by about 0.2% a year. It changes no ranking and no
conclusion.

## Regressions, Newey-West with 4 lags

| Dependent on regressor | Gross: alpha per year (t) | Net 1x: alpha per year (t) | Beta | R² |
|---|---|---|---|---|
| B on A | 0.19% (0.32) | 0.20% (0.34) | 0.83 | 0.94 |
| C on A | -0.06% (-0.05) | -0.09% (-0.07) | 1.19 | 0.85 |
| D on A | 1.10% (0.55) | 0.58% (0.29) | 1.04 | 0.68 |
| C on B | -0.87% (-1.23) | -0.88% (-1.27) | 1.48 | 0.96 |
| D on C | 0.98% (0.62) | 0.49% (0.31) | 0.89 | 0.82 |

300 months each. No alpha is distinguishable from zero.

## Diagnostics

| | Mean absolute forecast | At upper cap | At lower cap | Correlation with A | Max drawdown at A's volatility |
|---|---|---|---|---|---|
| A | 1.00 | | | 1.00 | -16.2% |
| B | 0.69 | 26.9% | 12.2% | 0.97 | -17.4% |
| C | 0.90 | 8.5% | 0.5% | 0.92 | -15.8% |
| D | 0.86 | 5.2% | 0.9% | 0.83 | -13.5% |

- C and D hold less than A on average (0.90 and 0.86 against 1.00) but have higher
  volatility: their positions are concentrated where the trend score is large. "Betting bigger
  on strong trends" moves risk toward strong trends; it does not add exposure on average.
- The caps bind mostly on the long side: X(12) has a positive mean (0.31).
- D's largest drawdown is the smallest once rescaled to A's volatility (-13.5% against
  -16.2%). This is descriptive only.
- Trend scores over 1985-2009 (12,976 instrument-months): standard deviation 0.98, 1.03, 1.07,
  1.11, 1.17 and mean 0.10, 0.17, 0.23, 0.28, 0.31 for lookbacks 1, 3, 6, 9, 12. The "standard
  deviation about one" assumption holds roughly; nothing was rescaled.
- All four strategies hold the same positions every month: 43.3 on average, 12,976
  instrument-months, 30 entries, 1 exit (Brent, 1998), 1 month held without a return (Brent,
  June 1998). No forecast is exactly zero.

Sharpe by asset class, gross:

| | All | Commodities | Equity indices | Bonds | Currencies |
|---|---|---|---|---|---|
| A | 1.35 | 0.98 | 0.64 | 0.68 | 0.72 |
| B | 1.32 | 0.97 | 0.63 | 0.62 | 0.77 |
| C | 1.24 | 0.91 | 0.47 | 0.60 | 0.75 |
| D | 1.19 | 0.84 | 0.49 | 0.60 | 0.71 |

## Equity stress

Cutoff: a global equity excess return of -5.11% or lower, the 10th percentile of 1985-2009.
Thirty months by construction; equities averaged -8.6% in them.

| Mean monthly return, net 1x | A | B | C | D |
|---|---|---|---|---|
| 30 stress months | 3.03% | 2.10% | 2.12% | 2.80% |
| 270 other months | 1.10% | 0.97% | 1.47% | 1.24% |

All four made money in equity stress months in this sample. Thirty months is a small sample.

## The Brent exit, as a check of the accounting

| Return month | Brent return | Allocated weight held | Contribution to portfolio return | Cost charged |
|---|---|---|---|---|
| May 1998 | +1.52% | -0.0208 | -0.032% | roll-over 0.0000035 |
| June 1998 | none | -0.0212 | 0 | roll-over 0.0000035 |
| July 1998 | none | none | none | exit trade 0.0000127 |

The position decided at the end of May is held in June, when Brent has no return: it earns
zero and stays in S_t. No position is decided at the end of June. The exit trade
(0.0212 x 0.0006) is charged in July, the first inactive month.

## Diagnostics of the paper's findings, 1985-2009 (added in version 1)

Secondary analyses, separate from the primary test. Specification, Section 5a. Outputs in
`results/extension/robustness/`. The 1985-2009 column reproduces the frozen replication tables
(tests compare them); the 2010-2024 column appears when the gate is opened.

Original strategy (A), gross unless stated:

| | 1985-2009 |
|---|---|
| Sharpe, gross / net of 1x costs | 1.349 / 1.274 |
| Transaction costs at 1x, per year | 0.93% |
| Instruments with a positive Sharpe | 54 of 54 |
| (12,1) alpha on the paper's six factors: per year / per month (t) | 13.3% / 1.11% (5.81) |
| Alpha after market, SMB, HML, UMD: per year / per month (OLS t; Newey-West t) | 14.6% / 1.22% (6.20; 6.61) |
| Alpha after market, value and momentum everywhere | 8.8% / 0.73% (3.98; 4.05) |
| Alpha after cross-sectional momentum | 8.2% / 0.68% (5.69; 5.57) |
| Passive long Sharpe | 0.89 |
| XSMOM Sharpe | 0.83 |
| Correlation of TSMOM with XSMOM | 0.82 |

TSMOM against XSMOM, gross: return 16.5% against 22.1%, volatility 12.2% against 26.7%, Sharpe
1.35 against 0.83, maximum drawdown -16.2% against -45.6%. Reverse regression (Table 5C): XSMOM
on TSMOM has an alpha of -7.5% a year (t -2.29); UMD on TSMOM -1.0% (t -0.30).

B, C and D on the same three factor sets (annual alpha, OLS t):

| | Market, SMB, HML, UMD | Market, value and momentum everywhere | XSMOM | Loading on UMD | Beta on XSMOM | R² on XSMOM |
|---|---|---|---|---|---|---|
| A | 14.6% (6.20) | 8.8% (3.98) | 8.2% (5.69) | 0.26 | 0.38 | 0.68 |
| B | 11.9% (5.93) | 7.1% (3.76) | 6.5% (5.64) | 0.23 | 0.33 | 0.71 |
| C | 16.5% (5.37) | 9.7% (3.29) | 8.7% (4.79) | 0.31 | 0.49 | 0.69 |
| D | 16.1% (5.26) | 10.3% (3.39) | 9.2% (4.11) | 0.26 | 0.41 | 0.51 |

In the paper's sample all four keep a significant alpha after every factor set. D is the
least explained by cross-sectional momentum. The alphas are not comparable in size across
strategies, which run at different volatility; the t-statistics are.

Paper exhibits, 1985-2009 headline numbers (`paper_findings.csv`): Figure 1, sign regression,
12 of 12 lags from 1 to 12 months positive (mean t 1.93), mean t for lags 13-60 of -0.26;
Figure 2, 25 of 54 instruments with t above 1.96; Figure 4, coefficient on the squared market
return 1.40 (t 2.84, 100 quarters); Table 2, 24 of the 25 cells with lookback and holding
period up to 12 months have t above 1.96; Table 4, mean within-class correlation 0.33 for
TSMOM against 0.50 for the passive long.

Cross-sectional momentum conventions, checked on the built data: ranking on the compounded
volatility-scaled return of the 12 months ending one month before the decision (the latest
month is skipped); weight = rank minus average rank, scaled to one dollar long and one short;
instruments that pass the TSMOM eligibility rule, entering 13 months after they enter TSMOM
(42.0 instruments on average against 43.3).

Data limits, checked on the files:

- TED spread: 2 January 1986 to 21 January 2022. 145 of the 180 months of 2010-2024.
- Baker-Wurgler sentiment: July 1965 to December 2018. 108 of 180 months.
- VIX: from January 1990. All other factors cover both periods in full; the CRSP bond series
  ends exactly in December 2024.
- Nothing is forward-filled. Each regression uses the months its own regressors cover, so
  these two series shorten only their own rows of Table 3 Panel C. The first quarter of 2022
  enters the TED row as an average of three weeks.
- The sentiment workbook says its series must not be used to measure changes in sentiment
  ("DO NOT USE THESE SERIES FOR MEASURING CHANGES IN SENTIMENT ... DUE TO LAG STRUCTURES").
  The replication's "change in sentiment" row differences the level of that series, so that
  row is not valid in either period. It is flagged and left as built; the frozen replication
  code was not changed.

## The three questions asked before editing

1. *Reused functions and independent verification.* Volatility, eligibility, 12-month sign,
   per-instrument returns and the equal-weighted average are the frozen functions in
   `features.py`, unchanged. Strategy A goes through the new forecast and weight functions and
   is then compared with a stored copy of the frozen returns. Strategy D's gross and net
   returns were also recomputed from the raw monthly and daily returns in a separate script
   that imports none of the new modules; the largest difference is 1.3e-16. That script was
   run once for this note and is not in the repository.
2. *Why volatility enters twice, and whether higher returns are just larger positions.* See
   the specification, Section 3. The check is the diagnostics table: mean absolute forecast,
   gross exposure and volatility by strategy, and Sharpe and alpha in place of raw return. C's
   higher return (19.5% against 16.5%) comes with higher volatility and a lower Sharpe ratio.
3. *Held contract, roll against rebalance, cost inputs.* Superseded by the asset-class cost
   model. Individual rolls are no longer charged; costs need only the allocated weights.

## Tests

105 pass (70 frozen, 35 new), `ruff` clean. New: `tests/test_forecasts.py` (9),
`tests/test_costs.py` (11), `tests/test_extension.py` (8), `tests/test_robustness.py` (7).

- Forecasts: horizon scaling; clipping order (3, -1, 0, 0, 0 gives 0.25); the four forecasts on
  a known trend; common membership; zero forecast stays in S_t; allocated weights times returns
  equal the portfolio return; no look-ahead in forecasts, weights, returns and costs; a missing
  return earns zero.
- Costs: basis-point conversion; annual to monthly; unchanged exposure pays roll-over only;
  entries, resizing, reversals, exits; a change in the number of instruments; no second division
  by the count; a hand-calculated example with the December 2009 / January 2010 boundary; zero
  cost equals gross and exact scaling; the ASX formula against the exchange's worked examples;
  the Australian adjustment.
- Built results: A equals the frozen baseline for all 300 months; nothing after the gate in any
  output file; the gate logic; scenario scaling; gross minus net equals the cost tables; class
  and instrument contributions add up; the real build rebuilt with data cut at December 2004
  gives the same results to that date.
- Diagnostics: strategy A's alphas equal the frozen Table 3 and Table 5 values; the reverse
  regressions equal the frozen Table 5C; TSMOM, XSMOM and passive long are the frozen series;
  a short factor shortens only its own regression and nothing is filled; every alpha is
  labelled monthly or annualized; benchmark end dates; no diagnostic table reports a period
  after the gate.

## Commands

    uv sync --extra dev
    make reproduce      # clean, build, replicate, extend, verify, test: about 2.5 minutes
    make spec           # writes the manifest

## Files changed against the frozen package

New: `src/tsmom/forecasts.py`, `src/tsmom/costs.py`, `src/tsmom/extension.py`,
`src/tsmom/robustness.py`, `scripts/06_spec_hash.py`, four test files, `tests/reference/step11_tsmom_returns.csv`,
`report/extension_specification.md`, `report/extension_runlog.md`, the manifest, this note.

Changed: `scripts/04_extend.py` (runs A-D; the paper's reruns only once the gate is open),
`scripts/05_verify.py` (one added check for the extension; the replication checks are
untouched), `configs/config.defaults.yaml` (`extension:` and `costs:` blocks), `Makefile`
(`extend`, `spec`, `reproduce`), `README.md`.

## Outstanding

- Gate 2: set `extension.evaluate_through` to `2024-12-31`, run `make extend`. That also
  produces the 2010-2024 panels of the Sharpe figure, the net cumulative chart for 2010-2024,
  the primary test, the paper's reruns and the 2010-2024 column of every diagnostic table.
  The economic interpretation (which conclusions hold, weaken or cannot be established) can
  only be written then.
- Orange juice, feeder cattle and lumber: no data; the robustness check is not done.
- Checkpoint 1 feedback: not seen.
- `report/code_walkthrough.pdf` describes the replication only; it has no extension chapter.
- Before submission: `data/raw` holds licensed WRDS data and `configs/config.yaml` holds a
  WRDS username.
