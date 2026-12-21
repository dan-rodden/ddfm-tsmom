"""Step 0f: targeted check of the index regressors after 00e.

00e showed S&PCOMP (41620) with data; the MSCI World hits were hedged variants with no data
rows (a licensing symptom) and the commodity-module search was inconclusive.  This script:
  1. looks up specific mnemonics and descriptions with their data spans (no LIMIT by name);
  2. prints the columns of the commodity and economics info tables and searches every
     text column for GSCI;
  3. lists Datastream's own world market index and government-bond benchmark indices as
     fallbacks if MSCI / the bond aggregate are not licensed.

Usage:  uv run scripts/00f_check_index_series.py
"""
import pandas as pd

from tsmom.data import connect, table_columns
from tsmom.paths import INTERIM_DATA_DIR

LIB = "trdstrm"
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)

EXACT_MNEMONICS = ["MSWRLD$", "MSWRLDL", "MSWRLD", "TOTMKWD", "TOTMKUS", "S&PCOMP", "GSCITOT", "GSCIEXR", "GSCISPT",
                   "LHAGGBD", "LHAGGLD", "BMUS10Y", "BMUS05Y", "BMUS02Y", "BMUS30Y", "USGOVT", "JPMGUSU"]
DESC_PATTERNS = ["MSCI WORLD U$", "MSCI WORLD", "WORLD-DS MARKET", "WORLD-DS", "S&P GSCI", "GSCI", "GOLDMAN SACHS COMMODITY",
                 "US BENCHMARK", "BENCHMARK 10 YEAR", "US GOVT", "TREASURY", "AGGREGATE BOND", "LEHMAN", "BARCLAYS US"]


def span(conn, code) -> pd.Series:
    return conn.raw_sql(f"""
        SELECT MIN(valuedate) AS first_date, MAX(valuedate) AS last_date, COUNT(*) AS n,
               COUNT(ri) AS n_ri, COUNT(pi_) AS n_pi
        FROM {LIB}.ds2indexdata WHERE dsindexcode = {int(code)}""").iloc[0]


def equity_index(conn, where: str, limit: int = 40) -> pd.DataFrame:
    df = conn.raw_sql(f"""
        SELECT dsindexcode, dsindexmnem, indexdesc, isocurrcode, region, basedate
        FROM {LIB}.ds2equityindex WHERE {where} ORDER BY dsindexmnem LIMIT {limit}""")
    if df.empty:
        return df
    spans = pd.DataFrame([span(conn, c) for c in df["dsindexcode"]]).reset_index(drop=True)
    out = pd.concat([df.reset_index(drop=True), spans], axis=1)
    return out[out["n"] > 0]                                  # only series that actually carry data


def main() -> None:
    conn = connect()
    frames = []
    try:
        print("=== exact mnemonics")
        mn = ", ".join(f"'{m}'" for m in EXACT_MNEMONICS)
        df = equity_index(conn, f"dsindexmnem IN ({mn})")
        print(df.to_string(index=False) if len(df) else "  none with data")
        frames.append(df.assign(query="exact mnemonic"))

        for pat in DESC_PATTERNS:
            df = equity_index(conn, f"UPPER(indexdesc) LIKE '%%{pat.replace(chr(39), chr(39) * 2)}%%'")
            print(f"\n=== ds2equityindex description LIKE '{pat}' (with data, up to 40)")
            print(df.to_string(index=False) if len(df) else "  none with data")
            frames.append(df.assign(query=pat))

        for table in ("wrds_cmdy_info", "wrds_ecoinfo", "dscminfo"):
            try:
                cols = table_columns(conn, LIB, table)
            except Exception as err:                       # noqa: BLE001
                print(f"\n=== {table}: cannot describe ({err})")
                continue
            print(f"\n=== {table} columns: {cols}")
            where = " OR ".join(f"UPPER(CAST({c} AS TEXT)) LIKE '%%GSCI%%'" for c in cols)
            try:
                hit = conn.raw_sql(f"SELECT * FROM {LIB}.{table} WHERE {where} LIMIT 30")
                print(hit.to_string(index=False) if len(hit) else "  no GSCI rows")
                frames.append(hit.assign(query=f"{table} GSCI"))
            except Exception as err:                       # noqa: BLE001
                print(f"  search failed: {err}")
    finally:
        conn.close()
    out = pd.concat([f for f in frames if len(f)], ignore_index=True) if any(len(f) for f in frames) else pd.DataFrame()
    INTERIM_DATA_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(INTERIM_DATA_DIR / "index_check.csv", index=False)
    print(f"\nwritten {INTERIM_DATA_DIR / 'index_check.csv'}")


if __name__ == "__main__":
    main()
