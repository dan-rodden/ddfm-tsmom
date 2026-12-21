# Step 14: final corrections after the Checkpoint 1 feedback

15 December 2026. IEOR E4576, Daniel Rodden and Zoey Fan.

No strategy result changed. Every professor requirement is addressed in the files except the
UNIs, which are left as `[INSERT UNI]` for both members and must be entered by the team.
Nothing was committed or pushed to GitHub.

## What changed

| Area | Change | Files |
|---|---|---|
| Paper vs replication | 374 published numbers of Fig. 2 and Tables 2 to 6, each with exhibit, panel and page, set beside the replicated value and the absolute difference; partial matches explained | `configs/paper_reference.csv`, `src/tsmom/comparison.py`, `report/paper_vs_replication.md`, `.csv` |
| Failures | `_try` removed; required exhibits and lag regressions raise an error that names them; only a missing optional input file is tolerated and printed | `src/tsmom/pipeline.py`, `src/tsmom/models.py` |
| Fig. 7 numbers | three files in each period in place of one name that all three panels overwrote | `fig7_irf_futures.csv`, `fig7_irf_spot.csv`, `fig7_irf_roll.csv` |
| AQR benchmark | period table and rolling 60-month Sharpe ratio of strategy A and AQR's updated factor; supplementary figure | `src/tsmom/robustness.py`, `src/tsmom/exhibits.py`, `aqr_benchmark_by_period.csv`, `aqr_rolling_sharpe.csv`, `figS2_rolling_sharpe_aqr` |
| Verification | 33 checks on names, columns, panels and numbers | `scripts/05_verify.py`, `report/final_verification_report.txt` |
| Records | final manifest; earlier manifests unchanged | `scripts/07_final_manifest.py`, `report/final_submission_manifest.txt` |
| Documents | README, specification Section 9, walkthrough Sections 8, 10 to 12, 16, 17, 19, run log, Checkpoint 1 response | `README.md`, `report/` |
| Dashboard | all 13 figures and the AQR table | `results/extension/dashboard.html` |

## Checks run

**With the full data (working copy).**

- `make reproduce` from `data/raw`: clean, build, replicate, extend, verify, test. Exit 0 in
  3 min 13 s. `make verify`: 33 of 33 checks passed. Tests: 144 passed, 0 failed, 0 skipped.
- Compared with the Gate 2 build, byte for byte: the 12 files of `strategies/series/` (returns,
  forecasts, allocated weights, positions, eligibility, costs), the 16 strategy tables, the 8
  Gate 2 robustness tables, the 46 tables of each period other than the Fig. 7 file, the 18
  paper figures, and the 12 Gate 2 exhibit figures with their PDFs and data files. All
  identical. The new `fig7_irf_roll.csv` equals the old `fig7_irf_panel.csv` in both periods.
- Replication tables against the frozen Step 11 package: the 46 tables other than the Fig. 7
  file are identical.
- Fresh unzip of the working ZIP into an empty directory, `uv sync --extra dev`,
  `make reproduce`: exit 0 in 3 min 18 s, 33 of 33 checks, 144 tests passed. All 218 files under
  `results/` and `report/` are byte-identical to the build that was zipped, and
  `make final-manifest` gives the same combined hash.

**Without the licensed data (submission copy).**

- `make verify`: 33 of 33 checks passed. These checks read the shipped result files; they do
  not show that the results can be rebuilt.
- `make test`: 123 passed, 21 skipped, 0 failed. The skipped tests need `data/processed` or
  `data/raw`.
- `make final-manifest`: same combined hash as the working copy.
- Scan for credentials and machine paths: no WRDS username, no credentials file, no absolute
  path outside the verify script's own search strings.

**Reference values.**

| | A | B | C | D |
|---|---|---|---|---|
| Gross Sharpe, 1985-2009 | 1.349 | 1.323 | 1.240 | 1.185 |
| Gross Sharpe, 2010-2024 | 0.274 | 0.339 | 0.381 | 0.392 |

Primary test (net D on net A, 1x costs, 2010-2024, Newey-West 4 lags): alpha 1.76% a year,
t 0.785, p 0.432, 180 months. AQR comparison: 1985-2009 Sharpe 1.349 against 1.411,
correlation 0.917, 300 months; 2010-2024 0.274 against 0.346, correlation 0.972, 180 months.
All equal the approved values.

Final manifest combined hash: `6e2d028f206906b29c5243e16344af308aabcd1940769316a9d2d258681e9735`.

## Figures

The new figure S2 was inspected at full size after the rebuild; one overlap of its two
annotations was fixed before the final run. The other 12 exhibit figures and the 18 paper
figures were inspected on contact sheets after the rebuild and are byte-identical to the Gate 2
files.

## Open points

1. **UNIs.** `README.md` has `[INSERT UNI]` twice. `make verify` prints a `TO DO` line until
   both are replaced. The final manifest does not hash the README, so entering them does not
   change it.
2. **GitHub.** Commit `tests/`, `report/`, `configs/paper_reference.csv` and the changed code.
   If the five `table2_kh_*.csv` files or `fig7_irf_panel.csv` are tracked in the repository,
   remove them there.
3. **Figure 2, significance.** The comparison shows 25 of 54 Sharpe ratios significant at 5%
   against the paper's 52 of 58. Earlier documents described Fig. 2 as reproduced on the count
   of positive Sharpe ratios alone. The README and walkthrough now state the gap.
4. **Table 6 and Fig. 7 Panel B** remain partial matches (comparison file).
5. **Published values.** The 374 numbers were typed from the article's tables. Signs were
   checked against the text, and the Table 5B rows add up as printed. A second reading against
   the PDF before submission is worth the few minutes.
6. **Twelve published numbers have no replicated value:** the change-in-sentiment rows of
   Table 3C and the hedge fund rows of Table 5C.
7. **Paper figures, appearance.** The nine figures under `results/*/figures` come from the
   frozen plotting code and were left as they are; the 2010-2024 Fig. 3 has log-axis tick
   labels of the form "1.8 x 10^0". The presentation set is `results/extension/exhibits`.

No mathematical error affecting the approved Gate 2 results was found.
