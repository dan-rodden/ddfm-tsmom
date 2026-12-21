"""Step 0c: find where Datastream index series (MSCI World, S&P GSCI, Bloomberg US Aggregate,
S&P 500) live on WRDS, for the paper's Table 2 / Table 3 regressors.

Lists every WRDS library whose name looks like Datastream / Refinitiv, the tables in each,
and the columns of any table whose name mentions an index.  Paste the output back; once the
table is known, the pull goes into tsmom.data and configs/config.yaml `datastream_indices`.

Usage:  uv run scripts/00c_find_datastream_indices.py
"""
from tsmom.data import connect

LIBRARY_HINTS = ("ds", "datastream", "tr_", "trds", "lseg", "refinitiv")
TABLE_HINTS = ("index", "indx", "idx", "msci", "econ")


def main() -> None:
    conn = connect()
    try:
        libs = [lib for lib in conn.list_libraries() if any(h in lib.lower() for h in LIBRARY_HINTS)]
        print(f"{len(libs)} candidate libraries: {libs}\n")
        for lib in libs:
            try:
                tables = conn.list_tables(lib)
            except Exception as err:                       # noqa: BLE001 - permissions vary by library
                print(f"{lib}: cannot list ({err})")
                continue
            print(f"--- {lib}: {len(tables)} tables")
            print("   ", ", ".join(tables))
            for t in tables:
                if any(h in t.lower() for h in TABLE_HINTS):
                    try:
                        cols = conn.describe_table(lib, t)
                        print(f"    {lib}.{t}: {cols['name'].tolist()}")
                    except Exception as err:               # noqa: BLE001
                        print(f"    {lib}.{t}: cannot describe ({err})")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
