# Step 17: audit of every change from the Checkpoint 1 submission to the final build

15 December 2026. IEOR E4576, Daniel Rodden and Zoey Fan.

Documentation and verification only. No strategy, parameter, cost, period, regression or result
table changed; every file under `results/replication` and `results/extension` is byte-identical
to the previous build.

## Baseline

- `midterm-code-submission.zip` (supplied on 15 December 2026) and the ZIP used so far for the
  Checkpoint 1 comparison are identical in all 302 files, data included. The Checkpoint 1 numbers
  reported earlier therefore stand.
- The submission was delivered as a ZIP and there is no Git repository, so there are no commit
  hashes. The baseline is identified by the SHA-256 of the ZIP and of each of its files
  (`configs/checkpoint1_baseline_archives.csv`, `configs/checkpoint1_baseline_files.csv`); the
  final version by `report/final_submission_manifest.txt`.

## Files

| Status | File |
|---|---|
| new | `src/tsmom/audit.py`, `scripts/09_checkpoint1_audit.py` (run by hand with the Checkpoint 1 folder; not part of `make reproduce`) |
| new | `configs/checkpoint1_baseline_archives.csv` (the two ZIP files), `configs/checkpoint1_baseline_files.csv` (302 files), `configs/checkpoint1_changes.csv` (46 changes, categories A to P), `configs/checkpoint1_intermediate_builds.csv` (5 builds) |
| new | `report/checkpoint1_file_inventory.csv` (every file outside `data/`: added, modified, unchanged, deleted) |
| regenerated | `configs/checkpoint1_reference.csv` (36 rows: basis, final value for data-level counts, explanation) |
| extended | `configs/paper_reference.csv`: 374 to 682 published values (Table 2 Panels B to E in full; the unlisted values of Table 5 Panels A and C) |
| changed | `src/tsmom/comparison.py` (prints the four added Table 2 grids; one sentence on the roll rule corrected), `src/tsmom/presentation.py` (evolution report from the files above; file inventory) |
| new | `results/presentation/tables/new_moskowitz_vs_replication.csv` (and `_unrounded.csv`): 19 published values beside the final replication, for a slide |
| changed | `tests/test_presentation.py` (5 tests added), `tests/test_comparison.py` (cells per panel), `scripts/05_verify.py` (3 checks added: 48) |
| changed | `README.md` (links to the comparison and the evolution report), `report/checkpoint1_response.md` (compliance audit, Git status), `report/extension_specification.md`, `report/extension_runlog.md`, `report/code_walkthrough.tex` and `.pdf`, `Makefile` |
| rewritten | `report/checkpoint1_evolution.md`, `report/paper_vs_replication.md` and `.csv`, `report/final_submission_manifest.txt`, `report/final_verification_report.txt`, `results/presentation/` |

## Findings

- Net code change since Checkpoint 1: 15 files modified outside `results/` (six in `src/tsmom`),
  none deleted, none renamed; `data.py`, `plotting.py`, `positions.py`, the download and build
  scripts, `pyproject.toml`, `uv.lock` and `.gitignore` are unchanged; the 182 raw data files are
  byte-identical.
- Roll diagnostics counted on both builds with one function, 1985-2009, 54 instruments: rolls
  7,166 to 6,920; rolls back to an earlier delivery month 125 to 0; one-day substitutions 95 to 0;
  rolls over 12 delivery months 29 to 1; instrument-days with a return 280,851 to 279,555.
- The Checkpoint 1 series correlates 0.878 with AQR's original paper data (final 0.886); it was
  not compared with that file at the time.
- Paper-versus-replication coverage: Table 3 (64 values), Table 4 (20) and Table 5 Panel B (35)
  were complete. Table 2 had Panel A and one cell of each other panel; Table 5 Panel A had six of
  its ten regressions; Table 5 Panel C lacked four values of the two hedge fund rows. All are now
  listed. The four Table 5 Panel A regressions of an asset-class strategy on all five XSMOM
  factors are not computed by the frozen replication and are marked "not replicated".
- "54 of 54 instruments with a positive Sharpe ratio" rests on natural gas, whose Sharpe ratio is
  0.00004 (it was -0.014 at Checkpoint 1).
- `.gitignore` lists `results/`; this does not affect a submission by ZIP, which includes the results.
- The four `results/*/.gitkeep` placeholders of the Checkpoint 1 tree are gone: `make clean`
  removes them.

## Checks

`make reproduce`: exit 0; verify 48 of 48; tests 176 passed, 0 failed, 0 skipped. `uvx ruff check
src scripts tests`: no findings. The README team line still has the two `[INSERT UNI]`
placeholders. Nothing was committed or pushed.
