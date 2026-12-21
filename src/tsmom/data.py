"""Step 1: get raw data.  Nothing here edits, rolls or splices anything.

Futures come from the Datastream futures module on WRDS, which the professor's HW2/HW3
reads as trdstrm.wrds_fut_contract.  The library has three tables that matter:

    wrds_contract_info   one row per individual contract
                         (contrcode = product, futcode = contract, contrdate = delivery,
                          startdate, lasttrddate)
    wrds_fut_contract    one row per contract-day (settlement, open, high, low, volume,
                         open interest)
    wrds_cseries_info    Datastream's own continuous series; we do NOT use these, we roll
                         the individual contracts ourselves (pysystemtrade style)

Retrieval is two-step, as in the HW: find the futcodes for a contrcode, then pull their
daily bars.  Every pull is cached to parquet in data/raw/datastream/, one file per
contrcode, and skipped on the next run unless overwrite=True (same idea as load_cot()
in HW2 and crsp_returns() in HW3).

Benchmarks (AQR's published TSMOM factors, Ken French factors) are plain file downloads
into data/raw/benchmarks/.
"""
from __future__ import annotations

import os
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

from tsmom.config import load_config, load_contrcodes, load_instrument_config
from tsmom.paths import INTERIM_DATA_DIR, RAW_BENCHMARKS_DIR, RAW_CONTRACTS_DIR

# wrds_fut_contract column names vary between WRDS copies (date_ vs date, open_ vs open,
# oi vs openinterest).  We select whichever of these exist and rename to the HW's names.
PRICE_COLUMNS = {                      # our name -> candidate names on WRDS, in order of preference
    "date": ["date_", "date"],
    "settlement": ["settlement", "settle", "close_", "close"],
    "open": ["open_", "open"],
    "high": ["high"],
    "low": ["low"],
    "volume": ["volume"],
    "oi": ["oi", "openinterest", "open_interest", "openint"],
}
# Confirmed on WRDS 2026-11 (scripts/00b_inspect_contrcodes.py).  firstnoticedate is populated for
# only a few products (Bund, Buxl, RBOB); the roll rule uses it when present, else RollOffsetDays.
CONTRACT_INFO_COLUMNS = ["futcode", "contrcode", "contrname", "dsmnem", "exchtickersymb", "isocurrcode",
                         "currunitcode", "contrdate", "startdate", "lasttrddate", "firstnoticedate",
                         "trdstatcode"]
FUTCODE_CHUNK = 500                    # futcodes per IN (...) clause


DATE_FORMAT = "%Y-%m-%d"               # WRDS returns ISO dates; parsing with an explicit format is
                                        # ~100x faster than wrds' date_cols= (which falls back to dateutil)


def parse_dates(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Convert the named columns to datetime in place with a fixed format."""
    for c in cols:
        if c in df:
            df[c] = pd.to_datetime(df[c], format=DATE_FORMAT, errors="coerce")
    return df


# ------------------------------------------------------------------ connection ----
WRDS_HOST = "wrds-pgdata.wharton.upenn.edu"
NO_USERNAME = ("", "YOUR_WRDS_USERNAME")     # config values that mean "not set"
_connection = None                           # the one WRDS connection of this process


def pgpass_username() -> str | None:
    """The WRDS user name saved in the PostgreSQL password file (~/.pgpass, or the file named by
    PGPASSFILE, or %APPDATA%/postgresql/pgpass.conf on Windows), if it has a WRDS entry."""
    default = Path(os.environ.get("APPDATA", "")) / "postgresql" / "pgpass.conf" if sys.platform == "win32" else Path.home() / ".pgpass"
    try:
        lines = Path(os.environ.get("PGPASSFILE") or default).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        fields = line.replace("\\:", "\0").split(":")       # host:port:database:user:password, "\:" is a colon inside a field
        if len(fields) >= 5 and fields[0] == WRDS_HOST and fields[3] not in ("", "*"):
            return fields[3].replace("\0", ":")
    return None


def connect(username: str | None = None):
    """The WRDS connection of this process: opened on the first call and reused by every later
    one, so a run asks for credentials at most once however many tables it pulls.

    The user name is, in this order: the argument; the environment variable WRDS_USERNAME;
    `wrds: username:` in the config, unless it is empty or still the placeholder; the WRDS entry
    of ~/.pgpass.  With a ~/.pgpass entry nothing is asked.  Without one, wrds asks for the user
    name and the password once and offers to write ~/.pgpass, after which nothing is asked again.
    No user name or password is stored in the repository.
    """
    global _connection
    import wrds  # imported here so the package loads without wrds installed (tests, notebooks)

    if _connection is not None and getattr(_connection, "engine", None) is not None:      # still open
        return _connection
    configured = str(load_config()["wrds"].get("username") or "").strip()
    username = username or os.environ.get("WRDS_USERNAME") or (None if configured in NO_USERNAME else configured) or pgpass_username()
    _connection = wrds.Connection(wrds_username=username) if username else wrds.Connection()
    return _connection


def resolve_library(conn, preferred: str) -> str:
    """Return the Datastream futures library name available on this WRDS account."""
    libs = set(conn.list_libraries())
    for lib in (preferred, "trdstrm", "tr_ds_fut"):
        if lib in libs:
            return lib
    raise RuntimeError(f"no Datastream futures library found; libraries containing 'ds': "
                       f"{sorted(lib for lib in libs if 'ds' in lib.lower())}")


def table_columns(conn, library: str, table: str) -> list[str]:
    """Column names of library.table, lower-cased."""
    desc = conn.describe_table(library=library, table=table)
    return [c.lower() for c in desc["name"]]


def _select_clause(available: list[str]) -> tuple[str, dict[str, str]]:
    """Map our price column names onto whatever this WRDS copy calls them."""
    chosen = {}
    for ours, candidates in PRICE_COLUMNS.items():
        hit = next((c for c in candidates if c in available), None)
        if hit is not None:
            chosen[ours] = hit
    missing = {"date", "settlement"} - set(chosen)
    if missing:
        raise RuntimeError(f"price table lacks required columns {missing}; has {available}")
    select = ", ".join(f"{src} AS {ours}" if src != ours else ours for ours, src in chosen.items())
    return select, chosen


# ----------------------------------------------------------------- discovery ----
def search_products(conn, keyword: str, library: str,
                    table: str = "wrds_contract_info") -> pd.DataFrame:
    """Products (contrcodes) whose name contains keyword, with contract counts and date
    range.  Used by scripts/00_resolve_universe.py to fill configs/contrcodes.csv.
    """
    kw = keyword.lower().replace("'", "''")
    return parse_dates(conn.raw_sql(f"""
        SELECT contrcode, contrname,
               COUNT(*)           AS n_contracts,
               MIN(startdate)     AS first_start,
               MAX(lasttrddate)   AS last_ltd
        FROM {library}.{table}
        WHERE LOWER(contrname) LIKE '%%{kw}%%'
        GROUP BY contrcode, contrname
        ORDER BY n_contracts DESC"""), ["first_start", "last_ltd"])


# ------------------------------------------------------------------ contracts ----
def contract_info_path(contrcode: int) -> Path:
    return RAW_CONTRACTS_DIR / f"contract_info_{int(contrcode)}.parquet"


def prices_path(contrcode: int) -> Path:
    return RAW_CONTRACTS_DIR / f"prices_{int(contrcode)}.parquet"


def missing_raw_files() -> list[Path]:
    """Raw inputs that are not in data/raw yet: the contract tables of configs/contrcodes.csv, the
    three WRDS index series, the public benchmark and CFTC files (all fetched by `make data`), and
    the two FRED files that are saved by hand.  File names are formed as the downloads form them."""
    cfg = load_config()
    codes = load_contrcodes()["ContrCode"].dropna().astype(int)
    need = [p for code in codes for p in (contract_info_path(code), prices_path(code))]
    need += [RAW_BENCHMARKS_DIR / f"index_{name}.parquet" for name in ("sp500", "gsci_excess", "bond")]
    need += [RAW_BENCHMARKS_DIR / Path(url).name for url in (*cfg["benchmarks"].values(), cfg["index_series"]["world_equity"]["url"])]
    need += [RAW_BENCHMARKS_DIR / (f"FRED_{url.rsplit('=', 1)[-1]}.csv" if "fredgraph.csv" in url else Path(url.split("?")[0]).name)
             for url in cfg["state_variables"].values()]
    need += [RAW_BENCHMARKS_DIR.parent / "cftc" / f"deacot{year}.zip" for year in range(cfg["cftc"]["first_year"], cfg["cftc"]["last_year"] + 1)]
    return [p for p in need if not p.exists()]


def load_contract_info(contrcode: int, conn=None, library: str | None = None,
                       overwrite: bool = False) -> pd.DataFrame:
    """All individual contracts of one product: futcode, contrname, contrdate (delivery
    month), startdate, lasttrddate.  Cached per contrcode.
    """
    cache = contract_info_path(contrcode)
    if cache.exists() and not overwrite:
        info = pd.read_parquet(cache)
        if pd.api.types.is_numeric_dtype(info["contrdate"]):
            return info
        print(f"contract_info_{int(contrcode)}: contrdate cached as datetime (old bug); re-pulling")
    cfg = load_config()["wrds"]
    conn = conn or connect()
    library = library or resolve_library(conn, cfg["library"])
    cols = ", ".join(CONTRACT_INFO_COLUMNS)
    info = parse_dates(conn.raw_sql(f"""
        SELECT {cols}
        FROM {library}.{cfg["contract_info_table"]}
        WHERE contrcode = {int(contrcode)}
        ORDER BY contrdate"""), ["startdate", "lasttrddate", "firstnoticedate"])
    info["futcode"] = info["futcode"].astype("int64")
    info["contrdate"] = pd.to_numeric(info["contrdate"], errors="coerce")   # MMYY code, NOT a date
    cache.parent.mkdir(parents=True, exist_ok=True)
    info.to_parquet(cache)
    return info


def load_contract_prices(contrcode: int, conn=None, library: str | None = None,
                         since: str | None = None, overwrite: bool = False) -> pd.DataFrame:
    """Daily bars for every contract of one product, one long frame keyed by
    (futcode, date).  Columns: futcode, date, settlement, open, high, low, volume, oi
    (whichever exist on WRDS).  Cached per contrcode.
    """
    cache = prices_path(contrcode)
    if cache.exists() and not overwrite:
        return pd.read_parquet(cache)
    cfg = load_config()
    conn = conn or connect()
    library = library or resolve_library(conn, cfg["wrds"]["library"])
    table = cfg["wrds"]["prices_table"]
    since = since or cfg["sample"]["download_start"]

    info = load_contract_info(contrcode, conn, library, overwrite)
    select, chosen = _select_clause(table_columns(conn, library, table))
    futcodes = info["futcode"].tolist()
    frames = []
    for i in range(0, len(futcodes), FUTCODE_CHUNK):
        codes = ", ".join(str(f) for f in futcodes[i:i + FUTCODE_CHUNK])
        frames.append(parse_dates(conn.raw_sql(f"""
            SELECT futcode, {select}
            FROM {library}.{table}
            WHERE futcode IN ({codes}) AND {chosen["date"]} >= '{since}'
            ORDER BY futcode, {chosen["date"]}"""), ["date"]))
    px = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["futcode", "date"])
    px["futcode"] = px["futcode"].astype("int64")
    for c in px.columns.drop(["futcode", "date"]):
        px[c] = pd.to_numeric(px[c], errors="coerce")
    cache.parent.mkdir(parents=True, exist_ok=True)
    px.to_parquet(cache)
    return px


def download_universe(conn=None, overwrite: bool = False) -> pd.DataFrame:
    """Pull contract info + prices for every contrcode in configs/contrcodes.csv.
    Returns a one-row-per-contrcode summary; rows with no ContrCode are reported, not
    downloaded.
    """
    codes = load_contrcodes()
    status = load_instrument_config()["Status"]        # core / if_available / to_decide (proposal Sec. 2); an excluded
                                                       # instrument (NOK) is not in it, and its raw data are still pulled
    cfg = load_config()["wrds"]
    conn = conn or connect()
    library = resolve_library(conn, cfg["library"])
    rows = []
    for r in codes.itertuples(index=False):
        if pd.isna(r.ContrCode):
            rows.append({"Instrument": r.Instrument, "Segment": r.Segment, "ContrCode": None,
                         "universe_status": status.get(r.Instrument, "excluded"),
                         "status": "no contrcode in configs/contrcodes.csv"})
            continue
        info = load_contract_info(int(r.ContrCode), conn, library, overwrite)
        px = load_contract_prices(int(r.ContrCode), conn, library, overwrite=overwrite)
        rows.append({"Instrument": r.Instrument, "Segment": r.Segment, "ContrCode": int(r.ContrCode),
                     "universe_status": status.get(r.Instrument, "excluded"),
                     "status": "ok" if len(px) else "no price rows",
                     "contrname": info["contrname"].iloc[0] if len(info) else None,
                     "n_contracts": len(info), "n_bars": len(px),
                     "first_date": px["date"].min() if len(px) else None,
                     "last_date": px["date"].max() if len(px) else None})
        print(f"{r.Instrument:14s} seg {r.Segment} contrcode {int(r.ContrCode):6d} "
              f"{rows[-1]['status']:14s} {rows[-1].get('n_contracts', 0):4d} contracts "
              f"{rows[-1].get('n_bars', 0):7d} bars")
    summary = pd.DataFrame(rows)
    INTERIM_DATA_DIR.mkdir(parents=True, exist_ok=True)
    summary.to_csv(INTERIM_DATA_DIR / "download_summary.csv", index=False)
    return summary


# ----------------------------------------------------------------- benchmarks ----
DOWNLOAD_TIMEOUT = 120      # seconds; FRED and cftc.gov can be slow to start streaming
DOWNLOAD_RETRIES = 2


def download_file(url: str, dest: Path, overwrite: bool = False) -> Path:
    """Download url to dest unless dest already exists (getting_data_guide.md pattern)."""
    if dest.exists() and not overwrite:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")      # never leave a half file under the real name
    for attempt in range(DOWNLOAD_RETRIES):
        try:
            with requests.get(url, stream=True, timeout=DOWNLOAD_TIMEOUT,
                              headers={"User-Agent": "Mozilla/5.0"}) as resp:
                resp.raise_for_status()
                with open(tmp, "wb") as fh:
                    fh.writelines(resp.iter_content(chunk_size=1 << 20))
            break
        except requests.exceptions.Timeout:
            if attempt == DOWNLOAD_RETRIES - 1:
                raise
    tmp.rename(dest)
    return dest


def download_benchmarks(overwrite: bool = False) -> dict[str, Path]:
    """AQR TSMOM factors (validation series for our replication) and Ken French factors
    (regressors for Table 3).  Returns {name: local path}.
    """
    cfg = load_config()
    urls = dict(cfg["benchmarks"])
    if "index_series" in cfg and "world_equity" in cfg["index_series"]:
        urls["aqr_bab_url"] = cfg["index_series"]["world_equity"]["url"]
    out = {}
    for name, url in urls.items():
        dest = RAW_BENCHMARKS_DIR / Path(url).name
        try:
            out[name] = download_file(url, dest, overwrite)
            print(f"{name:24s} -> {dest.name}")
        except requests.RequestException as err:          # AQR moves files; keep going
            print(f"{name:24s} FAILED ({err}); download by hand into {RAW_BENCHMARKS_DIR}")
    for p in list(out.values()):
        if p.suffix == ".zip":
            with zipfile.ZipFile(p) as zf:
                zf.extractall(RAW_BENCHMARKS_DIR)
    return out


def download_state_variables(overwrite: bool = False) -> dict[str, Path]:
    """Table 3 Panel C rows 2-5 inputs: VIX and TED spread from FRED (plain CSV endpoint) and
    the Baker-Wurgler sentiment workbook from Jeffrey Wurgler's NYU page.  Any failure is
    reported and skipped: these rows are optional in the proposal."""
    cfg = load_config()["state_variables"]
    out = {}
    for name, url in cfg.items():
        dest = RAW_BENCHMARKS_DIR / Path(url.split("?")[0]).name
        if "fredgraph.csv" in url:                      # FRED serves every series as fredgraph.csv
            dest = RAW_BENCHMARKS_DIR / f"FRED_{url.rsplit('=', 1)[-1]}.csv"
        try:
            out[name] = download_file(url, dest, overwrite)
            print(f"{name:24s} -> {dest.name}")
        except requests.RequestException as err:
            print(f"{name:24s} FAILED ({err}); download by hand into {RAW_BENCHMARKS_DIR}")
    return out


def _pick_column(cols: list[str], *hints: str) -> str | None:
    for h in hints:
        hit = next((c for c in cols if h in c.lower()), None)
        if hit:
            return hit
    return None


def download_index_series(conn=None, overwrite: bool = False) -> dict[str, Path]:
    """The index regressors that live on WRDS (configs: index_series): the S&P 500 index from
    Datastream's equity-index table, the S&P GSCI excess-return index from Datastream's
    commodity module, and CRSP's monthly Treasury index returns.  Each is cached as
    data/raw/benchmarks/index_<name>.parquet; a failure is reported and skipped."""
    cfg = load_config()
    idx = cfg["index_series"]
    conn = conn or connect()
    library = resolve_library(conn, cfg["wrds"]["library"])
    out = {}

    def _pull(name, sql):
        dest = RAW_BENCHMARKS_DIR / f"index_{name}.parquet"
        if dest.exists() and not overwrite:
            out[name] = dest
            print(f"{name:24s} cached")
            return
        try:
            df = conn.raw_sql(sql)
            dest.parent.mkdir(parents=True, exist_ok=True)
            df.to_parquet(dest)
            out[name] = dest
            print(f"{name:24s} -> {dest.name} ({len(df)} rows)")
        except Exception as err:                       # noqa: BLE001 - optional input
            print(f"{name:24s} FAILED ({err})")

    sp = idx["sp500"]
    _pull("sp500", f"""SELECT valuedate AS date, pi_ AS price_index, ri AS total_return_index
                       FROM {library}.{sp["table"]} WHERE dsindexcode = {int(sp["code"])} ORDER BY valuedate""")

    g = idx["gsci_excess"]
    try:
        cols = table_columns(conn, library, g["table"])
        date_col = _pick_column(cols, "date")
        val_col = _pick_column(cols, "value", "close", "price", "index")
        key_col = _pick_column(cols, "comcode")
        _pull("gsci_excess", f"""SELECT {date_col} AS date, {val_col} AS level FROM {library}.{g["table"]}
                                 WHERE {key_col} = {int(g["code"])} ORDER BY {date_col}""")
    except Exception as err:                           # noqa: BLE001
        print(f"gsci_excess              FAILED ({err}); columns of {g['table']} not recognised")

    b = idx["bond"]
    _pull("bond", f"""SELECT caldt AS date, {b["field"]} AS bond_return, {b["rf_field"]} AS bill_return
                      FROM {b["library"]}.{b["table"]} ORDER BY caldt""")
    return out


def download_cftc(overwrite: bool = False) -> list[Path]:
    """CFTC Commitments of Traders, legacy futures-only report, one zip per year (Table 1
    columns 4-5, Table 6, Figs. 5-7).  Files land in data/raw/cftc/."""
    cfg = load_config()["cftc"]
    dest_dir = RAW_BENCHMARKS_DIR.parent / "cftc"
    out = []
    for year in range(cfg["first_year"], cfg["last_year"] + 1):
        url = cfg["url_template"].format(year=year)
        dest = dest_dir / Path(url).name
        try:
            out.append(download_file(url, dest, overwrite))
        except requests.RequestException as err:
            print(f"cftc {year}: FAILED ({err})")
    print(f"cftc: {len(out)} yearly files in {dest_dir}")
    return out
