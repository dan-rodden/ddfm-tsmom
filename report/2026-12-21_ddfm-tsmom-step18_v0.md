# Step 18: repository guide for final grading

21 December 2026. IEOR E4576, Daniel Rodden (dr3471) and Zoey Fan (zf3419).

Documentation and verification only. No strategy, parameter, cost, period, regression or result
table changed: every file under `results/replication/`, `results/extension/` and
`data/processed/` is byte-identical to the build of 15 December (Step 17).

## What was added

| File | What it is |
|---|---|
| `report/TSMOM_Repository_Guide.pdf` | The guide, six pages: headline results and where to start, Figures 1-2, Figures 3-4 and Table 2A, Figures 5-7, the AQR chart of slide 5, run order |
| `report/TSMOM_Repository_Guide_Appendix.pdf` | Reference, 43 pages, sections A to H: chart index, the paper's figures on 2010-2024, extension charts, the 17 slides, result tables, all 682 published values, every result of the deck traced, checks |
| `report/Time_Series_Momentum_Replication_and_Extension.pptx` | The final deck as presented, unchanged (17 slides; SHA-256 `095c4ea819527ae3f9fd236ed2b0471f863128712548cc0c495354e4329e1e6a`) |
| `report/chart_inventory.csv` | 36 charts: path, script, data, period, slide, the figure, panel and journal page of the paper, match, one sentence |
| `report/deck_number_trace.csv` | 544 numbers of the deck (slide text, tables, notes): kind, key, unrounded value, display, source file, row, column, calculation, status |
| `report/deck_chart_data.csv` | 2,382 points stored in the deck's 8 native charts (18 series) beside the result file |
| `report/slide_values.csv`, `report/dashboard.html`, `report/slides/slide-01.jpg` to `slide-17.jpg` | Copies and pictures, so a clone without `results/` has them |
| `src/tsmom/deck.py`, `guide.py`, `guide_html.py`; `scripts/10_guide.py` | Read the .pptx with the standard library; build the tables and the page source; `make guide` (part of `make reproduce`), `make guide-pdf` (Chrome) |
| `configs/chart_inventory.csv`, `configs/deck_number_map.csv`, `configs/step_runtimes.csv` | The chart registry, the map from each number of the deck to its value, the measured run times |
| `tests/test_guide.py` | 18 tests |

Changed: `README.md` (UNIs, links to the guide and the deck near the top, ordered steps with
run times, what a clone contains, the tolerance note, one corrected number), `Makefile`,
`scripts/05_verify.py` (5 checks added, 53 in all; tolerance), `scripts/07_final_manifest.py`,
`src/tsmom/presentation.py` (slide labels of the final deck; `results/guide` left out of the file
inventory), `tests/test_extension.py` (tolerance), `tests/test_presentation.py` (one test no longer
needs `results/` in a clone), `report/checkpoint1_response.md`, `report/presentation_sources.md`,
`report/extension_runlog.md`.

## Reconciliations with the instructions

- **Charts.** The build has 36 distinct PNG charts: 9 replication figures, the same 9 on
  2010-2024, 13 extension exhibits, 5 supplementary charts. 18 also exist as PDF copies and are
  counted once. `results/presentation/figure_map.csv` lists 17; the 19 it does not list (the 18
  paper figures and `fig01_return_predictability`) are in the registry. All 36 are embedded: 11
  in the guide and 25 in the appendix, which also shows the 17 slides.
- **Paper values.** The instructions give 374 entries, 362 compared and 12 unavailable. That
  was the build before the audit of 15 December. The final build lists 682 published values, 614
  compared and 68 marked not replicated (6 sentiment-change rows of Table 3C, 10 hedge-fund rows
  of Table 5C, 52 values of the four asset-class regressions on all five XSMOM factors in Table
  5A). The 374 earlier entries are among the 682 and unchanged. All 682 are printed in the appendix.
- **Deck.** The instructions mention slides 17 and 18. The final deck supplied on 21 December
  has 17 slides (the Checkpoint 1 slide of an earlier draft is not in it).

## Discrepancies found

1. **README, corrected.** The out-of-sample (12, 1) alpha t-statistic was printed as 0.67. The
   result file has 0.6649846, which rounds to 0.66. No result changed.
2. **Deck, not edited (it is submitted).** All 299 results in the deck equal their result file
   at the deck's rounding and all chart points equal the result files. Three remarks on speaker
   notes only: slide 7 ends with an unfinished reminder ("Questinos, be clear on the percentages
   for the annual costs"); slide 8's note is unfinished ("fill in the reason for this decline")
   and speaks of "gross costs" where gross Sharpe ratios are meant; slide 4's note says "six
   factors" while the alpha in the table is the four-factor alpha of Table 3A.

## Checks

- Isolated copy with the raw inputs, new environment: `uv sync --extra dev && make reproduce`
  exit 0 in 3 min 5 s; `make verify` 53 of 53; `make test` 194 passed.
- Submission copy (no licensed data, no WRDS user name): `make presentation`, `make guide` leave
  every file unchanged; `make verify` 53 of 53; `make test` 172 passed, 22 skipped.
- Simulated Git clone of the submission copy (146 tracked files, 17 MB; no `data/`, no
  `results/`): `make test` 120 passed, 74 skipped. `make verify` and `make guide` need the result files and
  stop with a message until `make reproduce` has run.
- Guide and appendix: 10 and 94 links to pages of the article, 10 and 25 internal links, none broken; 11 and 42 embedded pictures (36 charts, 17 slides); each of the guide's six sections is one page.
- `uvx ruff check src scripts tests`: no findings.
- Final manifest combined hash: `3474802bf9e19637705e411bd7af83a71701150d8e1b0d5b76caa9fb73232a32`.

## Not checked, or not available

- The rebuild was run on Linux. On Apple silicon the last binary digit of strategy A's returns
  differs from the frozen series (2.8e-17, as measured on 16 December); the check now allows
  1e-12. The changed check was not rerun on a Mac.
- The link target of the article (the author's copy at NYU Stern) was confirmed to be the JFE
  article starting on page 228; the 13 distinct page links were not opened one by one.
- The slide pictures were rendered with LibreOffice, not PowerPoint.
- No rubric for the final submission was provided beyond the project guidelines and the
  Checkpoint 1 feedback; Appendix H maps both.
- Nothing was committed, pushed, published or submitted.
