"""Step 0 (run once, by hand): find the WRDS Datastream contrcode for each instrument.

For every row of configs/contrcodes.csv that has no ContrCode yet, search
wrds_contract_info by the row's SearchKeyword(s) and print the candidate products with
their contract counts and date ranges.  All candidates are also written to
data/interim/contrcode_candidates.csv.

This is deliberately NOT automatic: Datastream often has several products per keyword
(COMEX vs LME copper, CBOT vs KC wheat, big vs e-mini S&P).  Pick the one matching the
exchange in the Note column, paste the contrcode into configs/contrcodes.csv, then run
scripts/01_get_data.py.

Usage:  uv run scripts/00_resolve_universe.py            # only rows missing a code
        uv run scripts/00_resolve_universe.py --all      # every row, to double-check seeded codes
"""
import sys

import pandas as pd

from tsmom.config import load_config, load_contrcodes
from tsmom.data import connect, resolve_library, search_products
from tsmom.paths import INTERIM_DATA_DIR

MAX_SHOW = 8                                   # candidates printed per keyword


def main(show_all: bool = False) -> None:
    cfg = load_config()["wrds"]
    codes = load_contrcodes()
    todo = codes if show_all else codes[codes["ContrCode"].isna()]
    print(f"{len(todo)} rows to resolve ({len(codes) - len(todo)} already have a contrcode)\n")

    conn = connect()
    try:
        library = resolve_library(conn, cfg["library"])
        print(f"using WRDS library {library}\n")
        found = []
        for r in todo.itertuples(index=False):
            print(f"=== {r.Instrument} (segment {r.Segment})  note: {r.Note}")
            for kw in str(r.SearchKeyword).split("|"):
                hits = search_products(conn, kw.strip(), library)
                if hits.empty:
                    print(f"  '{kw}': nothing")
                    continue
                hits.insert(0, "Instrument", r.Instrument)
                hits.insert(1, "Segment", r.Segment)
                hits.insert(2, "Keyword", kw)
                found.append(hits)
                print(hits.head(MAX_SHOW).to_string(index=False))
            print()
    finally:
        conn.close()

    if found:
        out = pd.concat(found, ignore_index=True)
        INTERIM_DATA_DIR.mkdir(parents=True, exist_ok=True)
        out.to_csv(INTERIM_DATA_DIR / "contrcode_candidates.csv", index=False)
        print(f"all candidates written to {INTERIM_DATA_DIR / 'contrcode_candidates.csv'}")


if __name__ == "__main__":
    main(show_all="--all" in sys.argv)
