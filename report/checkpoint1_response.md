# Response to the Checkpoint 1 feedback

Group: Daniel Rodden, Zoey Fan. Repository: ddfm-tsmom. Checkpoint 1 score: 92 / 100.

Each deduction and each item under "Before the final submission" is listed with what was done,
where it is, and how it is checked. "Verified by" names a test or a `make verify` check that
fails if the item regresses. Items that need an action by the team in GitHub are marked, since
nothing was committed or pushed on the team's behalf.

## Summary

| # | Feedback | Status |
|---|---|---|
| 1 | No committed paper-vs-replication table for Tables 2-5 and Fig. 2 | Done; commit `report/` and `configs/paper_reference.csv` |
| 2 | Partial matches (Fig. 2, Table 6, Fig. 7 B/C) not yet explained | Done |
| 3 | Five stale `table2_kh_*.csv` files no longer produced by the code | Done; if they are tracked in GitHub, remove them there |
| 4 | `make test` points to a missing `tests/` | Done in the package; confirm `tests/` is committed |
| 5 | No `report/` folder | Done in the package; confirm `report/` is committed |
| 6 | Broad exception handling can skip an exhibit silently | Done |
| 7 | Make regression helpers fail loudly | Done |
| 8 | Remove stale outputs | Done |
| 9 | Add UNIs | Done: Daniel Rodden (dr3471), Zoey Fan (zf3419), `README.md`, line 5 |

## Update of 21 December 2026: repository guide and GitHub

The team publishes the repository on GitHub itself; nothing was committed or pushed on its
behalf. For that clone: `.gitignore` excludes `data/raw`, `data/interim`, `data/processed` and
everything under `results/`, so the paper-versus-replication table, the guide
(`report/TSMOM_Repository_Guide.pdf`, with its appendix), the final slides and the companion tables are kept in
`report/`, which is tracked. Both UNIs are in the README. Where the sections below say "the
project is submitted as a ZIP", read "as a ZIP and as a GitHub repository made from it".

## Compliance audit of 15 December 2026

Each item was checked against the Checkpoint 1 submission (the ZIP described in
`report/checkpoint1_evolution.md`, Section 1; its 302 files are listed in
`configs/checkpoint1_baseline_files.csv`) and against this repository. The project is submitted
as a ZIP and there is no Git repository, so "commit" in the feedback is read as "include in the
submitted repository". "Current status" says whether the files are in the final submission ZIP.

| Item | Original problem (Checkpoint 1 submission) | Corrective action | Current status | Repository location | Verification performed | Remaining action |
|---|---|---|---|---|---|---|
| Commit a paper-vs-replication table (Tables 2-5, Fig. 2) | No file held published values. The README marked each exhibit "yes" with a few numbers. | Published values entered with exhibit, panel and page; comparison written on every `make replicate`. This audit added the cells of Table 2 Panels B to E and of Table 5 Panels A and C that the first version left out. | Done: 682 published values, 614 with a replicated value, 68 marked "not replicated" with the reason. In the submission ZIP. | `configs/paper_reference.csv`; `src/tsmom/comparison.py`; `report/paper_vs_replication.md`; `report/paper_vs_replication.csv` | `tests/test_comparison.py`; `make verify`, checks "paper vs replication: ..." (cells per panel equal the article's; saved files equal a fresh build). The parser of the added cells was checked against the 87 values already verified. | None. |
| Partial matches not explained (Fig. 2, Table 6, Fig. 7 B/C) | README: Fig. 2 "yes (54/55 positive; paper 58/58)"; Table 6 "yes in the vol-scaled version; raw version does not"; Fig. 7 "panel A yes; B, C qualitative". No explanation. | A note for each that separates what was verified from what is plausible but untested. | Done. In the submission ZIP. | `report/paper_vs_replication.md`, section "Partial matches" | Read against the result tables in this audit: each "verified" statement names a number in a result file; each "untested" statement is labelled as such. One sentence that described our roll rule as holding the most liquid contract was corrected. | None. |
| Five stale `table2_kh_*.csv` files | Present in `results/replication/tables` and written by no code. | Deleted; `make clean` empties `results/` before a rebuild; `make verify` compares the file list exactly. | Done: none of the five is in the working, submission or results ZIP. | `scripts/05_verify.py`; `report/checkpoint1_file_inventory.csv` (status "deleted") | `make verify`, checks "replication: exact file lists" and "audit: ... file inventory"; `tests/test_fail_loudly.py::test_figure_7_exports_are_complete_and_stale_files_are_gone`. | None. |
| Missing `tests/` directory | No `tests/` folder in the submission; `make test` ran pytest on nothing. Six test files existed on an author's machine and were not part of it. | Tests written and extended at every step. | Done: 17 test files, in the submission ZIP. | `tests/` | `make test`; `make verify`, check "repository: tests/, report/ and the documents the feedback asked for". | None. |
| Missing `report/` directory | No `report/` folder. | Created. | Done. In the submission ZIP. | `report/` | The same `make verify` check. | None. |
| Broad exception handling can skip an exhibit silently | `pipeline._try` caught `Exception`, printed `[skip]` and continued, for inputs and for Tables 5 and 6 and Figs. 2 and 7. | `_required` stops the run and names the exhibit; `_optional_input` tolerates only a missing input file and prints it. | Done. | `src/tsmom/pipeline.py` | `tests/test_fail_loudly.py`, including a scan of the module for a silent skip. | None. |
| Make regression helpers fail loudly | The Fig. 1 lag regression skipped a failed lag (`except (ValueError, LinAlgError): continue`). | A failed lag regression raises with panel, specification and lag. | Done. | `src/tsmom/models.py` | `tests/test_fail_loudly.py::test_a_failed_lag_regression_says_panel_specification_and_lag`. | None. |
| Remove stale outputs | The five files above; and all three Fig. 7 panels written to `fig7_irf_panel.csv`, so two were overwritten. | One file per Fig. 7 panel; the old name is gone. | Done. | `src/tsmom/pipeline.py`; `results/replication/tables/fig7_irf_futures.csv` | `tests/test_fail_loudly.py::test_figure_7_writes_one_file_per_panel`; `make verify`. | None. |
| Add UNIs | None in the README. | Team line added; both UNIs entered on 21 December 2026. | Done: "Daniel Rodden (dr3471) and Zoey Fan (zf3419)". | `README.md`, line 5 | `make verify`, check "repository: tests/, report/ and the documents the feedback asked for", requires both names with their UNIs. | None. |

The "Team action" lines in the sections below were written before it was confirmed that the
project is submitted as a ZIP without a Git repository. Where they say "commit" or refer to
GitHub, read "include in the submission ZIP"; every file they name is in it.

## Replication fidelity (46 / 50)

### 1. "No committed paper-vs-replication table for Tables 2-5 and Fig. 2"

- **Action.** Every published number of Figure 2 (both panels), Table 2 (all 64 cells of each of Panels A
  to E), Table 3 (Panels A, B, C), Table 4 (Panels A, B) and
  Table 5 (Panels A, B, C) was read from the JFE article and entered in
  `configs/paper_reference.csv` with its exhibit, panel, page and units. `src/tsmom/comparison.py`
  reads the replicated numbers from `results/replication/tables` and writes the comparison.
  Table 6 is included as well because it is one of the partial matches.
- **Files.** `report/paper_vs_replication.md`, `report/paper_vs_replication.csv` (682 rows: exhibit,
  panel, page, metric, published value, replicated value, absolute difference, units,
  qualification). 614 rows have a replicated value. 68 do not: the six "change in sentiment"
  numbers of Table 3C (the data's authors say the level series must not be differenced), the
  ten hedge fund numbers of Table 5C (indexes not available) and the 52 numbers of the four
  Table 5A regressions of an asset-class strategy on all five XSMOM factors, which the frozen
  replication does not compute. The first version of 15 December 2026 had 374 rows; the audit of
  the same day added the 252 remaining cells of Table 2 Panels B to E and the 56 unlisted values
  of Table 5.
- **How it is kept current.** `make replicate` rewrites both files. Published values are never
  computed: numbers the paper shows only in graphs are not read off the graphs, and statistics
  computed from AQR's files are in a separate section labelled as not from the paper.
- **Verified by.** `tests/test_comparison.py` (7 tests); `make verify`, check "paper vs
  replication: files in report/ match the reference file and the result tables".
- **Team action.** `report/` is not in `.gitignore`. Commit `report/paper_vs_replication.md`,
  `report/paper_vs_replication.csv`, `configs/paper_reference.csv` and `src/tsmom/comparison.py`.

### 2. "Partial matches (Fig. 2, Table 6, Fig. 7 B/C) not yet explained"

- **Action.** `report/paper_vs_replication.md`, section "Partial matches", has a note for each,
  separating what was verified in this repository from explanations that are plausible but
  were not tested. A short version is in the README under "Why the partial matches differ".
- **Figure 2.** 54 of 54 Sharpe ratios are positive (paper 58 of 58) but 25 are significant
  (paper 52), and the illiquidity correlation is 0.04 (paper -0.16). Verified: 58 against 54
  instruments; forwards and 12 currency pairs against 8 currency futures; 41 of the 55 series
  in the paper's Table 1 start by January 1985 against 28 of our 54; a different volume source,
  with three LME metals missing. Not tested: how much of the gap each accounts for.
- **Table 6.** The published regression uses raw returns; on raw returns ours has the right
  signs but one significant predictor of five. The volatility-scaled version is closer but is
  our variant, and the documents no longer present it as a replication of Table 6.
- **Figure 7 B and C.** The construction of spot and roll returns, the VAR and the impulse
  response are described, with what the paper states and what it leaves open. Panel C has the
  paper's shape; Panel B shows the later decline but not the first-year rise.
- **Not done.** The model was not changed to move any of these closer to the paper.
- **Verified by.** `tests/test_comparison.py::test_written_files_match_the_tables_and_keep_aqr_apart`
  (the three notes exist and carry both "Verified" and "Plausible, not tested").

### Positive note: "Table 3A alpha 1.24% (t=6.3) vs 1.58%; UMD 0.26 vs 0.28; R^2 13 vs 14%"

The current values are 1.22% (t 6.20), 0.26 and 13.5%. The small change since the checkpoint
comes from the roll-rule corrections made afterwards (README, "Universe and roll rule").

## Reproducibility (10 / 10)

### 3. "Five stale `table2_kh_*.csv` files no longer produced by the code"

- **Action.** No `table2_kh_*.csv` file exists in `results/replication` or `results/extension`
  in the working, submission or results packages. `make clean` empties `results/` before a
  rebuild, so a file the code no longer writes cannot survive `make reproduce`.
- **Also found.** `fig7_irf_panel.csv` was a second obsolete name (item 8).
- **Verified by.** `make verify`: the file list of each period must equal the expected 49 tables
  exactly, so an extra file fails as well as a missing one; and
  `tests/test_fail_loudly.py::test_figure_7_exports_are_complete_and_stale_files_are_gone`.
- **Team action.** `.gitignore` excludes `results/`. If the five files are tracked in the GitHub
  repository from an earlier commit, remove them there (`git rm`).

## Repository structure (14 / 15)

### 4. "`make test` points to missing `tests/`"

- **Action.** `tests/` holds 17 test files and `tests/reference/` (the frozen series), and is in
  every package. `make test` runs `uv run pytest -q` after `uv sync --extra dev`.
- **Verified by.** `make verify`, check "repository: tests/, report/ and the documents the
  feedback asked for".
- **Team action.** Confirm with `git status` that `tests/` is committed; it is not excluded by
  `.gitignore`.

### 5. "No `report/` folder"

- **Action.** `report/` holds this file, the paper-vs-replication files, the specification, the
  run log, the manifests, the verification report and the code walkthrough (PDF and LaTeX).
- **Verified by.** The same `make verify` check, which also fails if `.gitignore` excludes
  `report/` or `tests/`.
- **Team action.** Confirm `report/` is committed.

## Code quality and tests (22 / 25)

### 6. "Broad exception handling can skip an exhibit silently"

- **Action.** `pipeline._try`, which caught any exception, printed `[skip]` and went on, is
  removed. Its two uses are now separate:
  - `_required(name, fn, ...)` for every table, figure and regression: any failure raises
    `ExhibitError` naming the exhibit and the period, and the run exits non-zero.
  - `_optional_input(name, fn, ...)` for input files that may be absent (benchmarks, CFTC
    files): only `FileNotFoundError` and `StopIteration` are caught, and the missing input is
    printed. A file that is present but cannot be read is an error.
- **Checked.** Fig. 1 has all 600 regressions in both periods and no run to date printed a
  skip, so no reported result had been affected.
- **Verified by.** `tests/test_fail_loudly.py` (7 tests).

### 7. "Make regression helpers fail loudly"

- **Action.** `models.lag_regression_table` no longer continues past a failed regression; it
  raises with the panel, the specification (size or sign) and the lag. Short benchmark
  histories are still handled as before: a regression uses the months its regressors cover.
- **Verified by.**
  `tests/test_fail_loudly.py::test_a_failed_lag_regression_says_panel_specification_and_lag`.

## Before the final submission

### 8. "Remove stale outputs"

- **Action.** Items 3 above, and: the three Figure 7 impulse responses were written to one file
  name, so two were overwritten and only `fig7_irf_panel.csv` (the roll panel) remained. They
  are now `fig7_irf_futures.csv`, `fig7_irf_spot.csv` and `fig7_irf_roll.csv` in both periods,
  and `fig7_irf_panel.csv` is gone. The figure was always drawn from all three and is unchanged.
  The other output functions were checked for name collisions; none was found.
- **Verified by.** `make verify`, checks "Fig. 7 has three separate, complete exports" and "no
  obsolete output", for both periods.

### 9. "Add UNIs"

- **Action.** The README opens with the team line: Daniel Rodden (dr3471) and Zoey Fan (zf3419).
  The team supplied both UNIs on 21 December 2026; until then the line held placeholders.
- **Status.** Done. `make verify` requires both names with their UNIs in the README.

## Other changes made in the same pass

None of these changes a strategy result. Strategy A still equals the frozen replication in
every month, and the Gate 2 return, forecast, position and cost series are byte-identical.

- `scripts/05_verify.py` now runs 53 checks (33 at the time of this response, 7 added with the
  supplementary diagnostics, 5 with the presentation values, 3 with the Checkpoint 1 audit, 5 with the repository guide) on names, columns, panels and numbers and writes
  `report/final_verification_report.txt`. It previously counted files and printed five numbers.
- A supplementary comparison with AQR's updated TSMOM factor was added, specified after the
  Gate 2 results had been seen and documented as descriptive (specification, Section 9.1).
- The dashboard shows all 13 figures.
- `report/final_submission_manifest.txt` records the submitted state. The Gate 1 and Gate 2
  manifests are unchanged.
