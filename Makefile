# One command rebuilds everything: `make all`.  Each step is a thin script in
# scripts/ that calls functions in src/tsmom/.  Run from the repo root.
PY = uv run python

.PHONY: all reproduce resolve inspect inspect-cftc data check-data diagnose build replicate extend presentation guide guide-pdf spec final-manifest verify test clean

all: data build replicate extend presentation guide

reproduce: check-data clean build replicate extend presentation guide verify test   ## offline: rebuild everything from data/raw and check it

resolve:            ## look up WRDS contrcodes for the universe (review the output by hand)
	$(PY) scripts/00_resolve_universe.py

inspect:            ## pull every column of one contract per picked contrcode (exchange, currency) for review
	$(PY) scripts/00b_inspect_contrcodes.py

inspect-cftc:       ## offline: check configs/cftc_codes.csv against the downloaded CFTC files
	$(PY) scripts/00d_inspect_cftc.py

data:               ## download raw contracts + benchmarks + CFTC into data/raw (skips files already present);
                    ## one WRDS login for the whole download: ~/.pgpass if it has a WRDS entry, else it asks once
	$(PY) scripts/01_get_data.py

check-data:         ## stop with a message, before anything is deleted, if the raw contract tables are not in data/raw
	$(PY) scripts/02_build_dataset.py --check

diagnose:           ## offline: what the settlement / open-interest filters remove per instrument
	$(PY) scripts/02a_diagnose_bars.py

build:              ## roll contracts into continuous returns -> data/processed
	$(PY) scripts/02_build_dataset.py

replicate:          ## reproduce the paper's tables/figures, 1985-2009 -> results/replication,
                    ## and report/paper_vs_replication.md, .csv
	$(PY) scripts/03_replicate.py

extend:             ## strategies A-D with costs -> results/extension (up to extension.evaluate_through;
                    ## 2010-2024 and the paper's reruns only once that gate is opened)
	$(PY) scripts/04_extend.py

presentation:       ## every number, table and figure of the presentation traced to a result file -> results/presentation,
                    ## report/checkpoint1_evolution.md, report/presentation_equations.tex (reads result files only)
	$(PY) scripts/08_presentation.py

guide:              ## the grader's companion tables: every chart, every number of the final deck, chart data -> report/*.csv,
                    ## and the page source of the guide -> results/guide/ (reads result files and the deck in report/ only)
	$(PY) scripts/10_guide.py

guide-pdf:          ## print the six-page guide and its appendix -> report/TSMOM_Repository_Guide.pdf, ..._Appendix.pdf (needs Chrome; not part of `make reproduce`)
	uv run --with pypdf python scripts/10_guide.py --pdf

spec:               ## hash code, settings, specification and extension results -> report/extension_manifest_*.txt
	$(PY) scripts/06_spec_hash.py $(LABEL)

final-manifest:     ## hash the final code, settings, reference files and every result -> report/final_submission_manifest.txt
	$(PY) scripts/07_final_manifest.py

verify:             ## 53 checks on the result files (names, columns, panels, numbers) -> report/final_verification_report.txt
	$(PY) scripts/05_verify.py

test:
	uv run pytest -q

clean:              ## delete everything derived (raw downloads are kept)
	rm -rf data/interim/* data/processed/* results/replication/* results/extension/* results/presentation/* results/guide
