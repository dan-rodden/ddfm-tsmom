# Presentation sources

Where each number and figure of the presentation comes from in this repository. Every file
named here is written by `make reproduce`; `make verify` checks that each one exists.

**The final deck.** The slides as presented are `report/Time_Series_Momentum_Replication_and_Extension.pptx`
(17 slides). `report/deck_number_trace.csv` lists every number written on them and in their
notes with the value it is, its unrounded value and its source file, row and column;
`report/deck_chart_data.csv` lists every point stored in the deck's native charts beside the
result file. Both are written by `make guide`, and `make verify` fails if a number differs.
`report/TSMOM_Repository_Guide_Appendix.pdf`, Appendix G, shows the same trace.

Conventions used in all files unless a column name says otherwise:

- Returns are monthly excess returns as decimals (0.01 = 1%). Gross means before costs; a
  column or row marked `x1`, `net 1x` or `cost_multiple = 1` is net of the published costs.
- Annualised return = 12 x the mean monthly return. Annualised volatility = sqrt(12) x the
  sample standard deviation (ddof = 1). Sharpe ratio = the first divided by the second.
  All three are computed by `evaluation.performance` in `src/tsmom/evaluation.py`.
- Maximum drawdown = the largest loss from the running peak of wealth, with wealth equal to 1
  before the first return of the period (`evaluation.drawdowns`).
- Periods: `1985-2009` is January 1985 to December 2009 (300 months); `2010-2024` is January
  2010 to December 2024 (180 months).
- "MOP" is Moskowitz, Ooi and Pedersen (2012), "Time series momentum", *Journal of Financial
  Economics* 104, 228-250. Page numbers are the journal's.
- "Specification" is `report/extension_specification.md`.
- Items marked **post-Gate-2** were added after the 2010-2024 results had been seen. They are
  descriptive and are in `results/extension/supplementary/` (Specification, Section 9.3).

## 1. Original paper versus replication

| What | File | Columns |
|---|---|---|
| Every published number beside ours | `report/paper_vs_replication.csv` | `exhibit`, `panel`, `page`, `metric`, `published_value`, `replicated_value`, `absolute_difference`, `units`, `qualification` |
| The same, arranged for reading, with the partial matches explained | `report/paper_vs_replication.md` | |
| The published numbers as entered | `configs/paper_reference.csv` | `published_value`, `page` |

Rows used most often: Figure 2 top ("instruments with a positive Sharpe ratio", "instruments
with a Sharpe ratio significant at 5%"); Table 2 Panel A ("alpha t-statistic, lookback 12,
holding 1"); Table 3 Panel A ("monthly: intercept (alpha)").
Source of the published values: MOP, Fig. 2 (pp. 236-237), Table 2 (p. 235), Table 3 (p. 238),
Table 4 (p. 240), Table 5 (pp. 242-243).

The paper does not print a Sharpe ratio for the diversified portfolio. A value of 1.385 for
"the original factor" is our calculation from AQR's original paper data file (item 4), not a
published number, and is not in `report/paper_vs_replication.csv`.

## 2. Original TSMOM versus passive long, cumulative returns, 1985-2009

| What | File | Columns |
|---|---|---|
| Cumulative wealth, both at the 40%/sigma position size (**post-Gate-2** export) | `results/extension/supplementary/replication_cumulative_wealth.csv` | `month`, `tsmom_wealth`, `passive_long_wealth` |
| The same, each rescaled to 10% ex-post volatility (**post-Gate-2** export) | `results/extension/supplementary/replication_cumulative_wealth_vol_matched.csv` | same |
| Monthly gross returns behind both | `results/replication/tables/tsmom_returns.csv` | `TSMOM_ALL`, `LONG_ALL` |
| Existing figures | `results/replication/figures/fig3_cumulative.png`, `results/replication/figures/fig3_cumulative_10pct.png` | |

Wealth = cumulative product of (1 + monthly return); it is 1 before January 1985, so the first
row is 1 + the January 1985 return. The first file is the unscaled comparison: both portfolios
size every position at 40%/sigma, and their realised volatilities differ (12.2% and 14.4%).
The second file is the separately volatility-matched comparison.
Equations: MOP Eq. (5) and the unnumbered diversified-portfolio equation that follows it
(Section 4.1, p. 236); the passive long replaces the sign with +1 (MOP, Section 4.1, p. 236,
and Fig. 3, p. 239). Ex ante volatility: MOP Eq. (1), Section 2.4, p. 233.

## 3. Replication: annual return, volatility, Sharpe ratio and drawdown

| What | File | Columns |
|---|---|---|
| TSMOM and passive long, 1985-2009, gross | `results/replication/tables/performance_summary.csv` | rows `TSMOM_ALL`, `LONG_ALL`; `ann_return`, `ann_vol`, `sharpe`, `max_drawdown`, `n` |
| Both periods side by side | `results/extension/robustness/tsmom_vs_xsmom.csv` | rows `TSMOM (strategy A)`, `passive long`; `ann_return`, `ann_vol`, `sharpe`, `max_drawdown`, `months` |
| Period summary of the original strategy | `results/extension/robustness/summary_by_period.csv` | |

## 4. Correlation with AQR's original paper data

| What | File | Columns |
|---|---|---|
| Monthly correlation, 1985-2009, and each series' Sharpe ratio | `results/replication/tables/aqr_comparison.csv` | row `dataset = original paper data`, `series = ALL`; `corr`, `n_months`, `ours_sharpe`, `aqr_sharpe` |

These are our calculations from AQR's file `Time-Series-Momentum-Original-Paper-Data.xlsx`.
They are not values printed in the paper.

## 5. AQR updated factor: rolling 60-month Sharpe ratio

| What | File | Columns |
|---|---|---|
| Rolling series, windows ending December 1989 to December 2024 | `results/extension/robustness/aqr_rolling_sharpe.csv` | `window_end_month`, `window_months`, `strategy_A_gross`, `aqr_updated_tsmom` |
| Full-period statistics and correlation | `results/extension/robustness/aqr_benchmark_by_period.csv` | `period`, `series`, `ann_return`, `ann_vol`, `sharpe`, `monthly_correlation`, `matched_months` |
| Figure | `results/extension/exhibits/figS2_rolling_sharpe_aqr.png` | |

Method: Specification, Section 9.1 (ours; specified after the Gate 2 results). Both series
are gross. Consecutive windows share 59 months; the first window wholly after 2009 ends in
December 2014.

## 6. Asset-class return contributions (post-Gate-2)

| What | File | Columns |
|---|---|---|
| Summary table | `results/extension/supplementary/asset_class_contributions.csv` | `asset_class`, `contribution_1985-2009_pct`, `contribution_2010-2024_pct`, `change_pp`, `share_of_decline_pct`, `share_of_return_1985-2009_pct`, `share_of_return_2010-2024_pct` |
| Monthly contributions | `results/extension/supplementary/asset_class_contributions_monthly.csv` | `month`, `commodity`, `equity`, `bond`, `currency`, `total`, `portfolio_gross_return`, `reconciliation_error` |
| Reconciliation with the portfolio return | `results/extension/supplementary/asset_class_contributions_reconciliation.csv` | `max_abs_monthly_error`, `annualized_error` |
| Chart | `results/extension/supplementary/figS3_asset_class_contributions.png` | |
| Weights used | `results/extension/strategies/series/allocated_weight_A.csv` | one column per instrument |

Strategy A, gross. Contribution of instrument s in month t+1 = allocated weight at the end of
month t x return in t+1, where the allocated weight is sign x 40%/sigma divided by S_t, the
number of positions decided at t. These are the terms of the sum in MOP's diversified
portfolio equation (unnumbered, after Eq. (5), Section 4.1, p. 236), grouped by asset class
instead of added together; the grouping is ours (Specification, Section 9.3). The summary
columns ending `_pct` are in per cent and `change_pp` is in percentage points; the monthly file
is in decimals. `share_of_decline_pct` = (contribution in 1985-2009 - contribution in
2010-2024) / (the same difference for the total portfolio). Shares are not normalised: a
negative contribution gives a negative share and the others then sum to more than 100%.

Not to be confused with `results/extension/strategies/tables/by_asset_class.csv`, which is the
performance of each asset class traded on its own (divided by the number of instruments in
that class).

## 7. Strategies A to D, gross and net performance

| What | File | Columns |
|---|---|---|
| Return, volatility, Sharpe, drawdown at each cost multiple | `results/extension/strategies/tables/comparison.csv` | `period`, `strategy`, `cost_multiple` (0 = gross, 1 = net of published costs), `ann_return`, `ann_vol`, `sharpe`, `max_drawdown`, `months` |
| Monthly returns | `results/extension/strategies/series/returns.csv` | `A_x0` ... `D_x2` (strategy, cost multiple) |
| Figures | `results/extension/exhibits/fig05_sharpe_gross_net.png`, `results/extension/exhibits/fig08_cost_sensitivity.png` | |

Strategy A is MOP Eq. (5) (p. 236). The trend score, the caps of B and C and the five-horizon
blend of D are ours: Specification, Section 3. The multiplier 1.25 is from Carver (2023),
*Advanced Futures Trading Strategies*, Table 52, as cited there.

## 8. Is each strategy's mean net return different from zero? (post-Gate-2)

| What | File | Columns |
|---|---|---|
| Intercept-only tests, A to D, both periods, net of 1x costs | `results/extension/supplementary/mean_return_tests.csv` | `period`, `strategy`, `ann_return`, `ann_vol`, `sharpe`, `max_drawdown`, `mean_monthly`, `nw_se_monthly`, `t_nw`, `p_value`, `ci_low_annualized`, `ci_high_annualized`, `n`, `nw_lags` |

Null hypothesis: the expected monthly net excess return is zero (two-sided). Regression of the
monthly net return on a constant with Newey-West (1987) standard errors: Bartlett kernel, 4
monthly lags, no small-sample correction, normal critical values. These are the conventions of
the primary regression (`extension.alpha_regression` in `src/tsmom/extension.py`).
`ci_*_annualized` = 12 x (mean +/- 1.96 x standard error). Ours: Specification, Section 9.3.
These tests are supplementary and post hoc. They are not the pre-specified test (item 12).

## 9. Transaction cost decomposition

| What | File | Columns |
|---|---|---|
| Roll-over and rebalancing cost per year | `results/extension/strategies/tables/costs.csv` | `period`, `strategy`, `cost_multiple`, `rollover_ann`, `rebalancing_ann`, `total_ann` |
| Monthly costs | `results/extension/strategies/series/costs_monthly.csv` | `A_rollover`, `A_rebalancing`, ... |
| By asset class and instrument | `results/extension/strategies/tables/cost_by_class.csv`, `results/extension/strategies/tables/cost_by_instrument.csv` | |
| Figures | `results/extension/exhibits/fig07_cost_decomposition.png`, `results/extension/exhibits/figS1_cost_by_asset_class.png` | |

Cost model: Baltas and Kosowski, "Demystifying Time-Series Momentum Strategies", Section 6,
equations 30-33 and Table V, with the equation numbers of the copy hosted by CME Group, as
recorded in Specification, Section 4. Our additions (the monthly conversion, charging the cost
to the following month, and the Australian bond adjustment) are in the same section.

## 10. Trading turnover and position reversals

| What | File | Columns |
|---|---|---|
| Turnover and exposure | `results/extension/strategies/tables/diagnostics.csv` | `period`, `strategy`, `monthly_turnover` (sum of absolute changes in cost exposure per month, as a multiple of portfolio value), `mean_gross_exposure`, `mean_positions` |
| Entries, exits, reversals | `results/extension/strategies/tables/position_events.csv` | `period`, `strategy`, `positions_held`, `entries`, `exits`, `sign_reversals` |

Ours: Specification, Section 5.

## 11. Equity stress results

| What | File | Columns |
|---|---|---|
| Mean monthly return in stress and other months | `results/extension/strategies/tables/stress.csv` | `period`, `state`, `threshold`, `months`, `equity_mean_monthly`, `A_net_mean_monthly` ... `D_net_mean_monthly`, `A_gross_mean_monthly` ... |

Stress month: global equity excess return at or below the 10th percentile of 1985-2009
(`threshold`), held fixed for 2010-2024. The values are monthly means, not annualised. Ours:
Specification, Section 5.

## 12. Primary test: net D on net A

| What | File | Columns |
|---|---|---|
| The pre-specified regression | `results/extension/strategies/tables/regressions.csv` | the one row with `primary_test = True` (`period = 2010-2024`, `returns = net 1x`, `dependent = D`, `regressor = A`); `alpha_monthly`, `alpha_annualized`, `alpha_ci_low_annualized`, `alpha_ci_high_annualized`, `t_alpha_nw`, `p_alpha`, `beta`, `r2`, `n` |

OLS of D's monthly net return on A's, Newey-West standard errors with 4 lags; null hypothesis
of zero alpha, two-sided. Ours: Specification, Section 5. The other rows of the file are
secondary.

## 13. Look-back and holding-period t-statistics

| What | File | Columns |
|---|---|---|
| Both periods, all assets | `results/extension/exhibits/data/fig03_lookback_holding_tstats.csv` | `period`, `k` (look-back), `h` (holding), `t_alpha`, `alpha_ann`, `n` |
| 1985-2009, by asset class | `results/replication/tables/table2_ALL_long.csv` | `k`, `h`, `t_alpha` |
| Figure | `results/extension/exhibits/fig03_lookback_holding_tstats.png` | |

MOP Table 2 (p. 235): t-statistic of the intercept of MOP Eq. (4) (Section 3.2, pp. 234-235).
`t_alpha` is the ordinary least squares t-statistic (the paper does not say which standard
error its table uses). Our regressors use two stand-ins (README, "Why the partial matches differ").

## 14. Cross-sectional momentum comparison

| What | File | Columns |
|---|---|---|
| TSMOM, XSMOM and passive long, both periods | `results/extension/robustness/tsmom_vs_xsmom.csv` | `period`, `series`, `ann_return`, `ann_vol`, `sharpe`, `max_drawdown`, `corr_with_tsmom`, `months` |
| TSMOM regressed on XSMOM, 1985-2009 | `results/replication/tables/table5a_tsmom_on_xsmom.csv` | `dependent`, `regressors`, `alpha`, `t_alpha`, `r2` |
| Figure | `results/extension/exhibits/fig04_tsmom_xsmom_passive.png` | |

MOP Section 5.1 and Table 5 Panel A (pp. 240-242). Our XSMOM is rank-weighted on our 54
instruments, one dollar long and one dollar short, so its scale differs from the paper's.

## 15. Conventional factor regressions

| What | File | Columns |
|---|---|---|
| A to D on each factor set, both periods, gross | `results/extension/robustness/factor_exposures.csv` | `period`, `strategy`, `model` (3A, 3B, 5A), `alpha_annualized`, `t_alpha_nw`, `p_alpha_nw`, `alpha_ci_low_annualized`, `alpha_ci_high_annualized`, `r2`, `n`, loadings `b_*` |
| The paper's own Table 3, 1985-2009 | `results/replication/tables/table3_factor_regressions.csv` | `panel`, `freq`, `alpha`, `t_alpha`, `r2` |
| Figure | `results/extension/exhibits/fig09_factor_alphas.png` | |

3A: market, SMB, HML, UMD (MOP Table 3 Panel A, p. 238). 3B: market, value and momentum
everywhere (Panel B). 5A: cross-sectional momentum of the same instruments (MOP Table 5 Panel
A, p. 242). `t_alpha_nw` uses Newey-West standard errors with 4 lags (ours: Specification,
Section 5a); `t_alpha` is the ordinary t-statistic, the one set against the paper's tables in item 1.

## 16. Monthly drawdown series (post-Gate-2 export)

| What | File | Columns |
|---|---|---|
| Drawdown of A to D, net of 1x costs, 1985-2009 | `results/extension/supplementary/drawdowns_net_1985-2009.csv` | `month`, `A`, `B`, `C`, `D` |
| The same, 2010-2024 | `results/extension/supplementary/drawdowns_net_2010-2024.csv` | same |
| Peak, trough, depth, recovery | `results/extension/supplementary/drawdown_summary.csv` | `period`, `strategy`, `peak_month`, `trough_month`, `max_drawdown`, `recovery_month`, `recovered_by_period_end` |
| Existing figures (lower panel) | `results/extension/exhibits/fig06_cumulative_net_1985-2009.png`, `results/extension/exhibits/fig06_cumulative_net_2010-2024.png` | |
| Net returns behind them | `results/extension/exhibits/data/fig06_cumulative_net_2010-2024.csv` | `month`, `A`, `B`, `C`, `D` |

Each period starts from wealth 1, so a drawdown is measured within its period. A peak dated
one month before the period is that starting wealth. `recovery_month` is the first month at
or above the earlier peak; it is empty when wealth had not recovered by the end of the period.
The minimum of each column equals `max_drawdown` at `cost_multiple = 1` in
`results/extension/strategies/tables/comparison.csv`. The figure also draws a zero at the
month-end before the period; the files hold the months of the period only.

## 17. Speculator positioning

| What | File | Columns |
|---|---|---|
| Count of Fig. 5 (**post-Gate-2** summary) | `results/extension/supplementary/speculator_positions_summary.csv` | `period`, `instruments_with_both_groups`, `higher_after_positive`, `higher_after_negative`, `ties`, `pct_higher_after_positive`, `exceptions`, `cftc_first_month`, `cftc_last_month`, `cftc_months` |
| Fig. 5 by instrument | `results/replication/tables/fig5_positions_by_sign.csv`, `results/extension/tables/fig5_positions_by_sign.csv` | `positive`, `negative`, `n_months` |
| Fig. 6 Panel B, event time -12 to +36 | `results/replication/tables/fig6b_event_positions.csv`, `results/extension/tables/fig6b_event_positions.csv` | `positive`, `negative` |
| Figures | `results/replication/figures/fig5_positions.png`, `results/replication/figures/fig6_event_study.png`, `results/extension/figures/fig5_positions.png`, `results/extension/figures/fig6_event_study.png` | |

Net speculator position = (speculator long - speculator short) / open interest: MOP, Section
2.2, p. 231 (the equation is not numbered). Positions are from the CFTC legacy futures-only
report, non-commercial traders, dated by release, last report of each month
(`src/tsmom/positions.py`). Values are fractions of open interest (0.05 = 5%).

- Fig. 5 (MOP, Section 6, p. 245): for each instrument, the average position after a positive
  and after a negative past 12-month return, each less that instrument's average position over
  the months of the period. 29 instruments have CFTC positions.
- Fig. 6 Panel B (MOP, Section 6.1, p. 246): the average position in event time, pooled over
  instrument-months, in levels. It is not de-meaned, as in the paper.
- Coverage: the first sample has CFTC data from January 1986, so its position results cover
  January 1986 to December 2009 (288 months); the second covers January 2010 to December 2024.
