# Step 13, Gate 2: replication and extension on 1985-2009 and 2010-2024

2026-12-14. Technical summary of changes, results and validation. Numbers only; no
interpretation. Method: `report/extension_specification.md`. Final manifest:
`report/extension_manifest_through_2024-12.txt`, combined hash
`df68f6fdaf7c20e72fdbccfa56ead0b7cc00658a62dd773f4a3f56c2f328be8d`.

## 1. Sequence

| Step | Gate | Manifest (combined hash) |
|---|---|---|
| Gate 1 v1, as verified by you | 2009-12 | `extension_manifest_through_2009-12.txt` (`196f9db2...`), kept unchanged |
| Corrections A-D, new tables and figure code | 2009-12 | `extension_manifest_through_2009-12_pre-gate2.txt` (`e86e4563...`) |
| Gate opened: one setting changed | 2024-12 | |
| Figure layout fixes, documentation | 2024-12 | `extension_manifest_through_2024-12.txt` (`df68f6fd...`) |

Between the pre-gate manifest and the first 2010-2024 run, the only file changed under `src/`,
`scripts/`, `tests/` and `configs/` was `configs/config.defaults.yaml` (the gate value).

## 2. Corrections made before the gate was opened

- **A. Look-ahead wording.** README, specification (Section 6) and walkthrough (Sections 8-9)
  now state that the replication driver builds on the full history and then selects the
  window, relying on causal code, while the extension cuts the data at the gate first.
- **B. Sharpe figure.** One axis range computed across all periods and cost multiples,
  including negative values; value labels placed beyond the scenario marks.
- **C. Maximum drawdown.** `evaluation.drawdowns` measures from initial wealth of 1 and is used
  by the performance statistics and the cumulative figures. Test: -10%, +4%, +5% gives -10%.
  No reported 1985-2009 number changed.
- **D. Exhibits.** `paper_findings.csv` reports Figure 4 (S&P 500) and Table 3 Panel C (global
  equity market) separately, each with its squared-market coefficient and t-statistic.
  `table1_by_period.csv` keeps full-history coverage apart from per-period statistics.
  `market_conditions.csv` gives Panel C by period without the differenced sentiment row.
- Also added before the gate: monthly and annualized alpha, p-value and interval in
  `regressions.csv`; `forecast_distribution.csv`; `strategy_correlations.csv`; the figure
  module `src/tsmom/exhibits.py`.

Checks after these corrections, gate still closed: 125 tests passed and 2 skipped (the two
Gate 2 tests); `results/replication` byte-identical to frozen Step 11; all twelve files under
`results/extension/strategies/series/` (returns, costs, weights, forecasts of A-D)
byte-identical to Gate 1 v1.

## 3. Strategies A-D

Sharpe ratio by cost multiple:

| | 1985-2009: gross | 0.5x | 1x | 2x | 2010-2024: gross | 0.5x | 1x | 2x |
|---|---|---|---|---|---|---|---|---|
| A | 1.349 | 1.312 | 1.274 | 1.199 | 0.274 | 0.216 | 0.158 | 0.041 |
| B | 1.323 | 1.288 | 1.252 | 1.180 | 0.339 | 0.285 | 0.232 | 0.125 |
| C | 1.240 | 1.205 | 1.169 | 1.099 | 0.381 | 0.329 | 0.276 | 0.172 |
| D | 1.185 | 1.137 | 1.089 | 0.994 | 0.392 | 0.318 | 0.244 | 0.095 |

2010-2024 (180 months), gross and net of 1x costs:

| | Return, gross | Return, net | Volatility | Max drawdown, gross | Max drawdown, net | Max drawdown at A's volatility, gross | Net Sharpe minus A |
|---|---|---|---|---|---|---|---|
| A | 3.69% | 2.12% | 13.44% | -25.8% | -33.8% | -25.8% | 0 |
| B | 3.71% | 2.54% | 10.95% | -17.9% | -22.0% | -21.7% | 0.074 |
| C | 5.83% | 4.23% | 15.31% | -20.3% | -26.8% | -17.8% | 0.119 |
| D | 5.90% | 3.67% | 15.05% | -26.4% | -35.4% | -23.6% | 0.086 |

The 1985-2009 table is unchanged from the Gate 1 note.

Costs at 1x per year, turnover and exposure (multiples of portfolio value):

| | Period | Roll-over | Rebalancing | Total | Turnover per month | Gross exposure | Mean absolute forecast | At upper / lower cap |
|---|---|---|---|---|---|---|---|---|
| A | 1985-2009 | 0.42% | 0.50% | 0.93% | 0.93 | 4.79 | 1.00 | |
| B | | 0.30% | 0.45% | 0.75% | 0.84 | 3.41 | 0.69 | 26.9% / 12.2% |
| C | | 0.40% | 0.71% | 1.11% | 1.35 | 4.59 | 0.90 | 8.5% / 0.5% |
| D | | 0.38% | 1.09% | 1.47% | 2.07 | 4.35 | 0.86 | 5.2% / 0.9% |
| A | 2010-2024 | 0.59% | 0.98% | 1.57% | 1.94 | 7.62 | 1.00 | |
| B | | 0.39% | 0.78% | 1.17% | 1.55 | 5.04 | 0.65 | 23.7% / 9.5% |
| C | | 0.51% | 1.10% | 1.61% | 2.18 | 6.56 | 0.82 | 6.9% / 0.3% |
| D | | 0.48% | 1.75% | 2.23% | 3.47 | 6.21 | 0.79 | 3.0% / 0.8% |

Share of strategy A's cost by asset class, 1985-2009 then 2010-2024: commodities 41% and 21%,
bonds 39% and 63%, currencies 12% and 8%, equity indices 8% and 7%.

Australian bond treatment, 2010-2024, strategy A total cost: ASX formula 1.57%, no adjustment
1.94%, fixed divisors 1.56%. D's net Sharpe minus A's: 0.086, 0.083, 0.086.

Sharpe by asset class, gross:

| | Period | All | Commodities | Equity indices | Bonds | Currencies |
|---|---|---|---|---|---|---|
| A | 1985-2009 | 1.35 | 0.98 | 0.64 | 0.68 | 0.72 |
| B | | 1.32 | 0.97 | 0.63 | 0.62 | 0.77 |
| C | | 1.24 | 0.91 | 0.47 | 0.60 | 0.75 |
| D | | 1.19 | 0.84 | 0.49 | 0.60 | 0.71 |
| A | 2010-2024 | 0.27 | 0.10 | 0.03 | 0.47 | -0.11 |
| B | | 0.34 | 0.15 | 0.15 | 0.44 | -0.07 |
| C | | 0.38 | 0.22 | 0.18 | 0.42 | -0.04 |
| D | | 0.39 | 0.26 | 0.20 | 0.42 | -0.06 |

Equity stress (global equity excess return at or below -5.11%, the 10th percentile of
1985-2009), mean monthly return net of 1x costs:

| | Months | Equity | A | B | C | D |
|---|---|---|---|---|---|---|
| 1985-2009 stress | 30 | -8.57% | 3.03% | 2.10% | 2.12% | 2.80% |
| 1985-2009 other | 270 | 1.51% | 1.10% | 0.97% | 1.47% | 1.24% |
| 2010-2024 stress | 15 | -8.28% | 1.84% | 1.04% | 0.94% | 2.77% |
| 2010-2024 other | 165 | 1.56% | 0.03% | 0.14% | 0.30% | 0.08% |

Positions, 2010-2024: 53.2 instruments a month on average, 9,579 instrument-months, 2 entries,
3 exits, 3 months held without a return (SPI 200 January 2010 and January 2017, NZD August
2015), the same for all four strategies. Correlation with A (gross): B 0.98, C 0.95, D 0.80.

## 4. Statistical tests

**Primary test.** Net D on net A, 1x costs, January 2010-December 2024, OLS with Newey-West
standard errors, 4 lags:

| Alpha per month | Alpha annualized | 95% interval, annualized | t | p | Beta | R² | Months |
|---|---|---|---|---|---|---|---|
| 0.15% | 1.76% | -2.63% to 6.14% | 0.79 | 0.43 | 0.90 | 0.65 | 180 |

Secondary strategy regressions, 2010-2024 (annualized alpha, Newey-West t, p):

| | Gross | Net 1x | Beta (net) | R² (net) |
|---|---|---|---|---|
| B on A | 0.77% (1.42, 0.16) | 0.85% (1.56, 0.12) | 0.80 | 0.95 |
| C on A | 1.85% (1.52, 0.13) | 1.94% (1.59, 0.11) | 1.08 | 0.90 |
| D on A | 2.58% (1.16, 0.24) | 1.76% (0.79, 0.43) | 0.90 | 0.65 |
| C on B | 0.71% (1.11, 0.26) | 0.73% (1.13, 0.26) | 1.38 | 0.98 |
| D on C | 1.17% (0.55, 0.58) | 0.24% (0.11, 0.91) | 0.81 | 0.68 |

`regressions.csv` has both periods with monthly alpha and the intervals.

Factor regressions of gross returns, annualized alpha (OLS t; Newey-West t), 300 and 180
months:

| | Period | 3A: market, SMB, HML, UMD | 3B: market, value and momentum everywhere | 5A: XSMOM |
|---|---|---|---|---|
| A | 1985-2009 | 14.6% (6.20; 6.61) | 8.8% (3.98; 4.05) | 8.2% (5.69; 5.57) |
| B | | 11.9% (5.93; 6.08) | 7.1% (3.76; 3.74) | 6.5% (5.64; 5.57) |
| C | | 16.5% (5.37; 5.72) | 9.7% (3.29; 3.41) | 8.7% (4.79; 4.97) |
| D | | 16.1% (5.26; 5.65) | 10.3% (3.39; 3.63) | 9.2% (4.11; 4.13) |
| A | 2010-2024 | 2.1% (0.67; 0.72) | 1.5% (0.57; 0.62) | 0.0% (0.01; 0.01) |
| B | | 2.0% (0.76; 0.81) | 1.4% (0.66; 0.74) | 0.7% (0.40; 0.41) |
| C | | 3.1% (0.84; 0.91) | 2.2% (0.73; 0.82) | 1.6% (0.69; 0.70) |
| D | | 6.1% (1.60; 1.58) | 5.4% (1.50; 1.48) | 3.0% (0.92; 0.89) |

Reverse regressions on TSMOM (Table 5C), annualized alpha (OLS t): XSMOM -7.5% (-2.29) and
4.0% (0.79); UMD -1.0% (-0.30) and 1.4% (0.49); HML 4.6% (2.03) and -1.3% (-0.46); SMB 1.0%
(0.43) and -0.2% (-0.07), for 1985-2009 and 2010-2024.

## 5. The paper's exhibits by period

Every exhibit of `results/replication/` (47 tables, 9 figures) is recomputed on 2010-2024 in
`results/extension/tables` and `figures` by the unchanged `pipeline.run_sample`, including
Table 5 (decomposition and reverse regressions), Figures 5-7 and Table 6 from the CFTC data.
Lookbacks, volatilities and positions are initialised from pre-2010 data.

| | 1985-2009 | 2010-2024 |
|---|---|---|
| Fig. 1, sign: positive lags of 1-12; with t above 1.96; mean t | 12; 3; 1.93 | 10; 0; 0.52 |
| Fig. 1, return: positive lags of 1-12; with t above 1.96; mean t | 10; 3; 1.58 | 8; 1; 0.40 |
| Fig. 1, mean t of lags 13-60: sign; return | -0.26; -0.43 | 0.29; 0.22 |
| Fig. 2, instruments with positive Sharpe; with t above 1.96; median Sharpe | 54 of 54; 25; 0.41 | 30 of 54; 5; 0.06 |
| Fig. 2, share with positive alpha against the passive long | 96% | 46% |
| Fig. 3, Sharpe: TSMOM; passive long; their correlation | 1.35; 0.89; 0.18 | 0.27; 0.39; -0.14 |
| Fig. 4, S&P 500: coefficient on the squared return (t), quarters | 1.57 (2.72), 100 | -0.16 (-0.17), 60 |
| Table 3C, global equity market: coefficient on the squared return (t) | 1.40 (2.84), 100 | -0.37 (-0.44), 60 |
| Table 2, (12,1): annualized alpha (t) | 13.3% (5.81) | 2.1% (0.67) |
| Table 2, cells with t above 1.96: of 25 with k, h up to 12; of all 64 | 24; 26 | 0; 1 |
| Table 4, mean within-class correlation: TSMOM; passive long | 0.33; 0.50 | 0.29; 0.53 |
| Table 4, mean correlation across classes: TSMOM; passive long | 0.12; 0.09 | 0.17; 0.15 |
| XSMOM: Sharpe; correlation with TSMOM; maximum drawdown | 0.83; 0.82; -45.6% | 0.34; 0.80; -58.4% |

Table 3 Panel C, other rows (quarterly, coefficient on the top-20% dummy, t, quarters): TED
-0.022 (-0.76), 96 and 0.056 (1.50), 49; VIX -0.026 (-0.95), 80 and 0.048 (1.23), 60;
sentiment level, top 20% -0.024 (-1.00), 100 and -0.026 (-0.91), 36.

## 6. Data limitations

- TED spread ends 21 January 2022: 145 of 180 months; 49 quarters, the last from three weeks
  of data. Sentiment ends December 2018: 108 months, 36 quarters. No forward-filling; each
  regression uses its own available sample.
- The differenced sentiment row is not a valid measure (the workbook says its levels must not
  be differenced). `run_sample` still writes it in `table3_factor_regressions.csv`; it is
  excluded from `market_conditions.csv`, `paper_findings.csv` and this note.
- Proxies: AQR global market for MSCI World; CRSP 10-year Treasury less bill for the bond
  index; S&P 500 index series for Figure 4.
- SPI 200 has no position in 29 of the 180 later months; NZD ends July 2015.
- Orange juice, feeder cattle and lumber: no data; not done.

## 7. Figures

`results/extension/exhibits/`: fig01 to fig10 and figS1, twelve files each as PNG (200 dpi) and
PDF, with the plotted numbers in `data/`. Every rendered figure was inspected. Four layout
changes were made after the gate was opened (run log): legend headroom in fig02, a legend
entry for the 0.5x and 2x marks in fig05, plain tick labels on the log axis of fig06, wider
panels in fig10. No table or series changed: every CSV under `strategies/` and `robustness/`
is byte-identical before and after. The dashboard (`results/extension/dashboard.html`) covers
both periods.

## 8. Validation

| Check | Result |
|---|---|
| 300 baseline monthly returns identical to frozen Step 11 | yes, largest difference 0 |
| Replication Sharpe | 1.349 |
| `results/replication`, `data/processed`, `data/interim` against frozen Step 11 | byte-identical |
| Monthly portfolio observations | 300 and 180 for every strategy and cost multiple |
| Same eligibility and positions for A-D | yes, every month (test) |
| Future data cannot change earlier forecasts, weights, returns, costs | yes: synthetic tests, and the real build cut at December 2004 and at December 2009 |
| December 2009 decision carried into January 2010 | yes: return and cost of January 2010 equal those implied by a build that ends in December 2009; more than 50 positions carried |
| Costs reconcile with gross minus net | yes, by month and in the tables |
| Figures reconcile with tables | yes: each figure's saved data equal its source table (test) |
| Test suite | 128 passed |
| Clean rebuild from a fresh unzip | identical manifest and results (see the delivery message) |

No implementation error was found after the gate was opened. No strategy parameter, cost
rate or test specification was changed.

## 9. Files

New since Gate 1 v1: `src/tsmom/exhibits.py`, `tests/test_evaluation.py`,
`tests/test_exhibits.py`, two manifests, this note. Changed: `src/tsmom/evaluation.py`
(`drawdowns`), `src/tsmom/extension.py`, `src/tsmom/robustness.py`, `scripts/04_extend.py`,
`scripts/06_spec_hash.py`, `Makefile`, `configs/config.defaults.yaml` (gate), tests, README,
specification, run log, `report/code_walkthrough.tex` and `.pdf` (27 pages).

Rebuild: `uv sync --extra dev && make reproduce && make spec`.
