# Step 15: supplementary diagnostics for the presentation

15 December 2026. IEOR E4576, Daniel Rodden and Zoey Fan.

Added after Gate 2 and after all results had been seen. Descriptive and post hoc. Nothing that
existed before this step changed: all 194 result files of the previous final build (tables,
series, figures, PDFs, dashboard) are byte-identical after a clean rebuild.

## Files

| Status | File |
|---|---|
| new | `src/tsmom/supplementary.py` |
| new | `tests/test_supplementary.py` (13 tests) |
| new | `report/presentation_sources.md` |
| new | `results/extension/supplementary/` (10 CSV files, `figS3_asset_class_contributions.png` and `.pdf`) |
| changed | `scripts/04_extend.py` (one call added, last) |
| changed | `scripts/05_verify.py` (7 checks added: 40 in all) |
| changed | `scripts/07_final_manifest.py` (hashes `report/presentation_sources.md`) |
| changed | `README.md`, `report/extension_specification.md` (Section 9.3), `report/extension_runlog.md`, `report/code_walkthrough.tex` and `.pdf`, `report/checkpoint1_response.md` (check count), `Makefile` (comment) |
| rewritten | `report/final_submission_manifest.txt`, `report/final_verification_report.txt` |
| unchanged | every other source file; `report/extension_manifest_through_*.txt` (Gate 1 and Gate 2); `report/paper_vs_replication.*` |

## Results

All from `results/extension/supplementary/`.

**Asset-class contributions, strategy A, gross** (`asset_class_contributions.csv`; per cent a year)

| | 1985-2009 | 2010-2024 | Change (pp) | Share of the decline | Share of return 1985-2009 | Share of return 2010-2024 |
|---|---|---|---|---|---|---|
| Commodities | 7.05 | 0.68 | -6.37 | 49.84% | 42.82% | 18.48% |
| Equity indices | 2.88 | 0.07 | -2.81 | 22.01% | 17.50% | 1.88% |
| Government bonds | 3.99 | 3.34 | -0.64 | 5.03% | 24.19% | 90.58% |
| Currencies | 2.55 | -0.40 | -2.95 | 23.11% | 15.49% | -10.93% |
| Total portfolio | 16.47 | 3.69 | -12.78 | 100.00% | 100.00% | 100.00% |

Reconciliation: largest monthly difference between the sum of the four classes and the
portfolio return 1.4e-17 (2.8e-17 against the saved `A_x0` series); annualised difference
below 3e-17.

**Mean net return against zero, 1x costs, Newey-West 4 lags** (`mean_return_tests.csv`)

| Period | Strategy | Return / year | Volatility | Sharpe | Max drawdown | Mean / month | NW s.e. | t | p | 95% interval, annualised | n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1985-2009 | A | 15.55% | 12.20% | 1.274 | -16.37% | 1.296% | 0.194% | 6.67 | 0.000 | 10.98% to 20.12% | 300 |
| 1985-2009 | B | 13.05% | 10.42% | 1.252 | -15.12% | 1.087% | 0.168% | 6.48 | 0.000 | 9.10% to 16.99% | 300 |
| 1985-2009 | C | 18.38% | 15.72% | 1.169 | -20.61% | 1.532% | 0.240% | 6.39 | 0.000 | 12.75% to 24.02% | 300 |
| 1985-2009 | D | 16.78% | 15.40% | 1.089 | -17.17% | 1.398% | 0.224% | 6.25 | 0.000 | 11.51% to 22.04% | 300 |
| 2010-2024 | A | 2.12% | 13.43% | 0.158 | -33.82% | 0.177% | 0.269% | 0.66 | 0.511 | -4.21% to 8.45% | 180 |
| 2010-2024 | B | 2.54% | 10.95% | 0.232 | -21.96% | 0.211% | 0.209% | 1.01 | 0.312 | -2.38% to 7.45% | 180 |
| 2010-2024 | C | 4.23% | 15.29% | 0.276 | -26.80% | 0.352% | 0.284% | 1.24 | 0.214 | -2.44% to 10.90% | 180 |
| 2010-2024 | D | 3.67% | 15.05% | 0.244 | -35.38% | 0.306% | 0.302% | 1.01 | 0.312 | -3.44% to 10.77% | 180 |

Null hypothesis: zero expected monthly net excess return, two-sided. Bartlett kernel, no
small-sample correction, normal critical values, as in the primary regression. Eight tests,
no adjustment for their number. The primary test is unchanged: net D on net A, 2010-2024,
alpha 1.76% a year, t 0.785, p 0.432, n 180.

**Cumulative wealth, 1985-2009** (`replication_cumulative_wealth.csv`, 300 rows). End of
December 2009: TSMOM 49.85, passive long 18.81 (40%/sigma sizing). Volatility-matched file:
25.33 and 8.12.

**Maximum drawdowns, net of 1x costs** (`drawdown_summary.csv`; monthly series in
`drawdowns_net_<period>.csv`)

| Period | Strategy | Peak | Trough | Max drawdown | Recovered |
|---|---|---|---|---|---|
| 1985-2009 | A | Feb 2009 | Jul 2009 | -16.37% | not by Dec 2009 |
| 1985-2009 | B | Feb 2009 | Jul 2009 | -15.12% | not by Dec 2009 |
| 1985-2009 | C | Jan 1994 | Aug 1994 | -20.61% | Jun 1996 |
| 1985-2009 | D | Feb 1985 | Mar 1985 | -17.17% | Oct 1985 |
| 2010-2024 | A | Jan 2016 | Nov 2021 | -33.82% | not by Dec 2024 |
| 2010-2024 | B | Jan 2016 | Nov 2021 | -21.96% | Aug 2022 |
| 2010-2024 | C | Mar 2015 | Mar 2021 | -26.80% | Apr 2022 |
| 2010-2024 | D | Jan 2015 | Jan 2020 | -35.38% | Apr 2022 |

The minimum of each series equals `max_drawdown` in `comparison.csv` exactly (difference 0).

**Speculator positions** (`speculator_positions_summary.csv`)

| | 1985-2009 | 2010-2024 |
|---|---|---|
| Instruments with both groups | 29 | 29 |
| Higher after positive 12-month returns | 28 | 29 |
| Higher after negative | 1 | 0 |
| Ties | 0 | 0 |
| Share higher after positive | 96.6% | 100.0% |
| Exceptions | S&P 500 | none |
| CFTC months covered | Jan 1986 to Dec 2009 (288) | Jan 2010 to Dec 2024 (180) |

Fig. 6 Panel B is exported in both periods (`fig6b_event_positions.csv`, event months -12 to
+36). Net speculator position is (non-commercial long - short) / open interest throughout.
Fig. 5 subtracts each instrument's average over the period; Fig. 6B is in levels.

## Checks

**With the full data.** `make reproduce` from `data/raw`: exit 0 in 3 min 16 s; `make verify`
40 of 40; tests 157 passed, 0 failed, 0 skipped. Fresh unzip of the working ZIP, `uv sync
--extra dev`, `make reproduce`: exit 0, 40 of 40, 157 passed; all 232 files under `results/`
and `report/` byte-identical to the build that was zipped; same final manifest hash.

**Without the licensed data (submission copy).** `make verify` 40 of 40 (reads the shipped
results only); tests 136 passed, 21 skipped, 0 failed; same final manifest hash. No username,
credentials file or machine path.

Final manifest combined hash: `0e011ca66d60c5e1aace52fac45e73946b70ed6068ed10e654fc570596d56a65`
(the previous one, `6e2d028f...`, covered the build before these additions).

## Points to note

1. **CFTC coverage.** The position data start in January 1986, so the "1985-2009" position
   results cover 1986-2009.
2. **NZD in Fig. 5, 2010-2024.** CFTC positions exist for all 180 months, but our NZD futures
   series ends in July 2015, so its two averages use the months to mid-2015 only.
3. **Natural gas, 2010-2024.** Both averages are positive (0.018 and 0.003); it counts as
   higher after positive returns because the comparison is between the two averages.
4. **Shares of the 2010-2024 return** have a small denominator (3.69% a year), so they are
   large in absolute value (bonds 90.6%, currencies -10.9%).
5. **Drawdown recovery** is judged within each period, each starting from wealth 1. Strategy A
   had not recovered its maximum drawdown by the end of either period.
6. **Strategy D, 1985-2009.** Its maximum drawdown is one month, March 1985 (-17.2%), when 25
   positions were held.
7. **Contributions are not standalone returns.** `by_asset_class.csv` (each class traded
   alone) gives different numbers by construction.
8. **Presentation file read for the source map (not modified).** Its embedded chart data for
   cumulative wealth, drawdowns, the rolling Sharpe ratio and Fig. 6B equal the repository
   files to machine precision, and its mean-return t-statistics and p-values equal
   `mean_return_tests.csv`. Two citations differ from what the repository records:
   Section 2.4 and Eq. (1) of the paper are on p. 233 (the notes of slide 3 say p. 234); and
   the "original study" Sharpe ratio of 1.385 is our calculation from AQR's original paper data
   (`aqr_comparison.csv`), not a number printed in the paper.
9. **UNIs** are still `[INSERT UNI]` in the README. Nothing was committed or pushed to GitHub.
