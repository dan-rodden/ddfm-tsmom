# Step 16: presentation values, Checkpoint 1 comparison and equations

15 December 2026. IEOR E4576, Daniel Rodden and Zoey Fan.

Added after Gate 2 and after all results had been seen. No strategy, parameter, cost, period,
regression or existing result file changed. Of the 233 files under `results/` and `report/` in
the previous build, 226 are byte-identical after a clean rebuild, including every file under
`results/`; the other seven are the documents listed below as changed or rewritten.

## Files

| Status | File |
|---|---|
| new | `src/tsmom/presentation.py`, `scripts/08_presentation.py` (`make presentation`, part of `make reproduce`) |
| new | `tests/test_presentation.py` (14 tests) |
| new | `configs/checkpoint1_reference.csv` (17 statistics read from the Checkpoint 1 submission's result files) |
| new | `configs/presentation_deck_values.csv` (227 values displayed in the presentation file of 15 December 2026) |
| new | `results/presentation/` (`slide_values.csv`, 29 tables as display text and unrounded, `figure_map.csv`, `equations.csv`, `checkpoint1_before_after.csv`, `table_index.csv`) |
| new | `report/checkpoint1_evolution.md`, `report/presentation_equations.tex` and `.pdf` |
| new | `results/extension/supplementary/figS4_drawdowns_net_<period>`, `figS5_growth_of_1_1985-2009`, `figS6_speculator_positions` (`.png`, `.pdf`): charts of files that existed |
| changed | `src/tsmom/supplementary.py` (three chart functions), `tests/test_supplementary.py` (file list) |
| changed | `scripts/05_verify.py` (5 checks added: 45 in all), `scripts/07_final_manifest.py` (two documents added), `Makefile` |
| changed | `README.md`, `report/extension_specification.md` (Section 9.3), `report/extension_runlog.md`, `report/checkpoint1_response.md`, `report/code_walkthrough.tex` and `.pdf` |
| rewritten | `report/final_submission_manifest.txt`, `report/final_verification_report.txt` |
| unchanged | every other source file; `report/extension_manifest_through_*.txt` (Gate 1 and Gate 2); `report/paper_vs_replication.*`; every earlier result file |

## What the step produces

- `results/presentation/slide_values.csv`: 542 values. Each has the unrounded value as it
  stands in a result file, the value in display units, the rounded text with its unit sign,
  and the file, row and column (or the calculation, for differences and counts). 227 of them
  are displayed in the presentation file; all 227 agree with the repository at the displayed
  rounding.
- 29 tables built only from those values, each as display text and as unrounded numbers.
- `figure_map.csv`: 17 figures by slide, with PNG, PDF and data file.
- 18 equations with origin (8 published, 3 adapted, 7 ours), source, page and equation number.
- `report/checkpoint1_evolution.md`: three bullets, a before-and-after table and a
  twelve-row table (ten corrections to the replication, two rows of extension research).

## Checkpoint 1 and final, 1985-2009

From `results/presentation/checkpoint1_before_after.csv`. Checkpoint 1 values are read from the
result files of that submission; changes in rows shown in per cent are in percentage points.

| Statistic | Checkpoint 1 | Final | Final minus Checkpoint 1 |
|---|---:|---:|---:|
| Instruments in the universe | 55 | 54 | −1 |
| TSMOM gross Sharpe ratio, 1985-2009 | 1.365 | 1.349 | −0.016 |
| TSMOM gross annualised return | 16.71% | 16.47% | −0.24 |
| TSMOM annualised volatility | 12.24% | 12.21% | −0.03 |
| TSMOM maximum drawdown | −15.4% | −16.2% | −0.8 |
| Passive long gross Sharpe ratio | 0.908 | 0.890 | −0.018 |
| Monthly correlation with AQR's updated TSMOM factor | 0.911 | 0.917 | 0.006 |
| Table 2 Panel A, (12,1) alpha t-statistic | 5.89 | 5.81 | −0.08 |
| Table 3 Panel A, monthly alpha | 1.24% | 1.22% | −0.02 |
| Table 3 Panel A, alpha t-statistic | 6.28 | 6.20 | −0.07 |
| Table 3 Panel A, UMD loading | 0.256 | 0.258 | 0.002 |
| Table 3 Panel A, R-squared | 13.2% | 13.5% | 0.3 |
| Instruments with a positive Sharpe ratio | 54 | 54 | 0 |
| Instruments with a Sharpe ratio significant at 5% | 27 | 25 | −2 |
| CSV files in results/replication/tables | 52 | 49 | −3 |
| table2_kh_*.csv files no longer written by the code | 5 | 0 | −5 |
| Test files (tests/test_*.py) | 0 | 17 | 17 |

## Checks

`make reproduce` (clean, build, replicate, extend, presentation, verify, test): exit 0; verify
45 of 45; tests 171 passed, 0 failed, 0 skipped. `uvx ruff check src scripts tests`: no
findings. The README team line still has the two `[INSERT UNI]` placeholders; `make verify`
prints a TO DO line for them. Nothing was committed or pushed.
