"""Step 0b (run once, by hand): show everything WRDS knows about each picked contrcode.

contrname alone does not say which exchange a product trades on (two plain "COCOA"
series, two "PLATINUM"s, ...).  wrds_contract_info has more columns than the resolver
prints, so this pulls ALL columns of the most recent contract for every contrcode in
configs/contrcodes.csv, plus the price-table date range, and writes
data/interim/contrcode_check.csv for review.  Currency and exchange-like columns settle
the ambiguous picks.

Usage:  uv run scripts/00b_inspect_contrcodes.py
"""
import pandas as pd

from tsmom.config import load_config, load_contrcodes
from tsmom.data import connect, resolve_library, table_columns
from tsmom.paths import INTERIM_DATA_DIR

HIDE = {"futcode", "contrcode"}          # printed separately


def main() -> None:
    cfg = load_config()["wrds"]
    codes = load_contrcodes().dropna(subset=["ContrCode"])
    conn = connect()
    try:
        library = resolve_library(conn, cfg["library"])
        info_t, px_t = cfg["contract_info_table"], cfg["prices_table"]
        print("wrds_contract_info columns:", table_columns(conn, library, info_t))
        print("wrds_fut_contract columns: ", table_columns(conn, library, px_t), "\n")
        date_col = next(c for c in ("date_", "date") if c in table_columns(conn, library, px_t))
        rows = []
        for r in codes.itertuples(index=False):
            code = int(r.ContrCode)
            info = conn.raw_sql(f"""
                SELECT * FROM {library}.{info_t}
                WHERE contrcode = {code} ORDER BY contrdate DESC LIMIT 1""")
            span = conn.raw_sql(f"""
                SELECT MIN({date_col}) AS first_px, MAX({date_col}) AS last_px, COUNT(*) AS n_bars
                FROM {library}.{px_t}
                WHERE futcode IN (SELECT futcode FROM {library}.{info_t} WHERE contrcode = {code})""")
            row = {"Instrument": r.Instrument, "Segment": r.Segment, "ContrCode": code}
            row.update(info.iloc[0].to_dict() if len(info) else {})
            row.update(span.iloc[0].to_dict())
            rows.append(row)
            shown = {k: v for k, v in row.items() if k not in HIDE}
            print(f"{r.Instrument:14s} seg {r.Segment} {code:5d}  " +
                  "  ".join(f"{k}={v}" for k, v in shown.items() if k not in ("Instrument", "Segment")))
    finally:
        conn.close()
    out = pd.DataFrame(rows)
    INTERIM_DATA_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(INTERIM_DATA_DIR / "contrcode_check.csv", index=False)
    print(f"\nwritten to {INTERIM_DATA_DIR / 'contrcode_check.csv'}")


if __name__ == "__main__":
    main()
