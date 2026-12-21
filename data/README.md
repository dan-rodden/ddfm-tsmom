# data/

This copy contains no data. The futures prices come from Datastream through WRDS and are
licensed, so `data/raw`, `data/interim` and `data/processed` are empty. In the submission ZIP
the results under `results/` are the ones built from the full data and can be read as they are.
In a Git clone `results/` is empty as well, because `.gitignore` excludes it; `report/` then
carries the guide (`TSMOM_Repository_Guide.pdf`), the slides and the companion tables.

To rebuild everything you need a WRDS account with the Datastream futures library (`trdstrm`)
and CRSP. From the repository folder:

1. `uv sync --extra dev` installs the environment.
2. `make data` (about 30 minutes) logs in to WRDS once and downloads the 63 contract tables and
   3 index series over that one connection, then the AQR, Ken French, Baker-Wurgler and CFTC
   files from the web, into `data/raw/`. If `~/.pgpass` has a WRDS entry nothing is asked.
   Otherwise it asks once for your WRDS user name and password and offers to create `~/.pgpass`
   (answer `y`). No file needs editing. Files already downloaded are kept if you run it again.
3. Save these two FRED series from a browser into `data/raw/benchmarks/` (FRED blocks scripted
   downloads): `https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS` as `FRED_VIXCLS.csv`
   and `https://fred.stlouisfed.org/graph/fredgraph.csv?id=TEDRATE` as `FRED_TEDRATE.csv`.
4. `make reproduce` (about 3 minutes) rebuilds the return series, the replication and the
   extension, and runs the checks and tests. It reads `data/raw/` only and never asks for a
   login. If the contract tables are missing it stops at once and deletes nothing.

A later download differs slightly from ours (October 2026), because WRDS and the public factor
files are revised over time. With a download of 21 December 2026, `make verify` passed 49 of 53
checks and `make reproduce` stopped there; that is expected, and the differences were in the
fourth decimal of the Sharpe ratio and up to 0.02 in some t-statistics (see the README). The
manifests in `report/` record the hashes of the results built from the data we used.

Without data, `make test` still runs: the tests that need `data/processed` or `results/` are
skipped where those are missing. `make verify` checks the result files and so needs either the
shipped `results/` (submission ZIP) or a `make reproduce`.
