"""Step 1: download raw data into data/raw/.  Idempotent: files already present are kept.

WRDS comes first and uses one connection for all of it, so there is one login per run: none
is asked if ~/.pgpass has a WRDS entry, otherwise the user name and password are asked once.

  data/raw/datastream/contract_info_<contrcode>.parquet   one row per contract
  data/raw/datastream/prices_<contrcode>.parquet          one row per contract-day
  data/raw/benchmarks/                                    AQR TSMOM factors, Ken French factors, VIX, TED, sentiment
  data/raw/cftc/deacot<year>.zip                          CFTC legacy Commitments of Traders, one file per year
  data/interim/download_summary.csv                       what was pulled, date ranges, gaps

Usage:  uv run scripts/01_get_data.py              # from the repo root
        uv run scripts/01_get_data.py --overwrite  # re-pull everything (e.g. after a WRDS refresh)
"""
import sys

from tsmom.data import (
    connect,
    download_benchmarks,
    download_cftc,
    download_index_series,
    download_state_variables,
    download_universe,
    missing_raw_files,
)
from tsmom.paths import ensure_dirs


def main(overwrite: bool = False) -> None:
    ensure_dirs()
    print("--- Datastream futures via WRDS (one login for the whole download)")
    conn = connect()
    try:
        summary = download_universe(conn, overwrite)
        print("\n--- index regressors via WRDS (S&P 500, S&P GSCI, CRSP Treasury index)")
        download_index_series(conn, overwrite)
    finally:
        conn.close()

    print("\n--- benchmarks")
    download_benchmarks(overwrite)
    print("\n--- state variables (VIX, TED, sentiment; Table 3 Panel C)")
    download_state_variables(overwrite)
    print("\n--- CFTC Commitments of Traders (Sections 2.2 and 6)")
    download_cftc(overwrite)

    ok = summary[summary["status"] == "ok"]
    print(f"\n{len(ok)}/{len(summary)} contrcodes downloaded; "
          f"{(summary['status'] != 'ok').sum()} still need attention:")
    print(summary.loc[summary["status"] != "ok", ["Instrument", "Segment", "status"]].to_string(index=False))

    missing = missing_raw_files()
    if missing:
        print(f"\n{len(missing)} raw files are still missing: " + ", ".join(p.name for p in missing))
        print("Run `make data` again for those it fetches (files already present are kept); the two FRED files are saved by hand "
              "(see README, \"Get the raw data\").")
    else:
        print("\nThe raw data are complete. Next: make reproduce")


if __name__ == "__main__":
    main(overwrite="--overwrite" in sys.argv)
