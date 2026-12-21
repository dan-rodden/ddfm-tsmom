"""Step 0e: locate the paper's index regressors in Datastream on WRDS.

MOP eq. (4) regresses on MSCI World (excess), the Barclays Aggregate bond index and the
S&P GSCI; Fig. 4 uses the S&P 500.  Datastream on WRDS keeps index series in three places:

  trdstrm.ds2equityindex / ds2indexdata   equity-style indices (MSCI, S&P, also GSCI as an index)
  trdstrm.wrds_cmdy_info / wrds_cmdy_data commodity module (GSCI sub-indices live here too)
  trdstrm.wrds_ecoinfo / ecodata          economics module (bond indices sometimes here)

This script searches all three by keyword and prints code, mnemonic, description, currency
and the date span of each candidate, then writes data/interim/index_candidates.csv.  Pick
the series by hand and put the codes into configs/config.yaml -> datastream_indices.

Usage:  uv run scripts/00e_find_index_series.py
"""
import pandas as pd

from tsmom.data import connect, table_columns
from tsmom.paths import INTERIM_DATA_DIR

LIB = "trdstrm"
KEYWORDS = {
    "msci_world": ["MSCI WORLD", "MSCI THE WORLD", "MSWRLD"],
    "sp500": ["S&P 500 COMPOSITE", "S&P 500", "S&PCOMP"],
    "gsci": ["GSCI", "GOLDMAN SACHS COMMODITY"],
    "bond_agg": ["AGGREGATE", "BARCLAYS", "LEHMAN", "BLOOMBERG US AGG", "LHAGGBD"],
}
MAX_SHOW = 12


def _like(col: str, kw: str) -> str:
    return f"UPPER({col}) LIKE '%%{kw.upper().replace(chr(39), chr(39) * 2)}%%'"


def search_equity_index(conn, kw: str) -> pd.DataFrame:
    sql = f"""
        SELECT i.dsindexcode, i.dsindexmnem, i.indexdesc, i.isocurrcode, i.islocalcurrency, i.region,
               i.basedate, i.indexstatuscode
        FROM {LIB}.ds2equityindex i
        WHERE {_like('i.indexdesc', kw)} OR {_like('i.dsindexmnem', kw)}
        ORDER BY i.dsindexmnem LIMIT {MAX_SHOW}"""
    df = conn.raw_sql(sql)
    spans = []
    for code in df["dsindexcode"]:
        s = conn.raw_sql(f"""
            SELECT MIN(valuedate) AS first_date, MAX(valuedate) AS last_date, COUNT(*) AS n,
                   COUNT(ri) AS n_ri, COUNT(pi_) AS n_pi
            FROM {LIB}.ds2indexdata WHERE dsindexcode = {int(code)}""")
        spans.append(s.iloc[0])
    return pd.concat([df.reset_index(drop=True), pd.DataFrame(spans).reset_index(drop=True)], axis=1).assign(source="ds2equityindex")


def search_text_table(conn, table: str, kw: str) -> pd.DataFrame:
    """Search every text-looking column of an info table (column names differ by module)."""
    cols = table_columns(conn, LIB, table)
    text_cols = [c for c in cols if any(h in c for h in ("desc", "name", "mnem", "title", "code"))]
    if not text_cols:
        return pd.DataFrame()
    where = " OR ".join(_like(c, kw) for c in text_cols)
    try:
        return conn.raw_sql(f"SELECT * FROM {LIB}.{table} WHERE {where} LIMIT {MAX_SHOW}").assign(source=table)
    except Exception as err:                       # noqa: BLE001 - a column may not be text
        print(f"    {table}: search failed ({err})")
        return pd.DataFrame()


def main() -> None:
    conn = connect()
    frames = []
    try:
        for name, kws in KEYWORDS.items():
            print(f"\n=== {name}")
            for kw in kws:
                eq = search_equity_index(conn, kw)
                if len(eq):
                    print(f"--- ds2equityindex LIKE '{kw}'")
                    print(eq[["dsindexcode", "dsindexmnem", "indexdesc", "isocurrcode", "first_date", "last_date", "n_ri"]].to_string(index=False))
                    frames.append(eq.assign(target=name, keyword=kw))
                for table in ("wrds_cmdy_info", "wrds_ecoinfo"):
                    hit = search_text_table(conn, table, kw)
                    if len(hit):
                        print(f"--- {table} LIKE '{kw}'")
                        print(hit.to_string(index=False))
                        frames.append(hit.assign(target=name, keyword=kw))
    finally:
        conn.close()
    if frames:
        out = pd.concat(frames, ignore_index=True)
        INTERIM_DATA_DIR.mkdir(parents=True, exist_ok=True)
        out.to_csv(INTERIM_DATA_DIR / "index_candidates.csv", index=False)
        print(f"\nwritten {INTERIM_DATA_DIR / 'index_candidates.csv'}")


if __name__ == "__main__":
    main()
