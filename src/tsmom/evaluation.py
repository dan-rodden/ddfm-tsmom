"""Step 3 metrics: strategy statistics (proposal Section 5 table) and benchmark loaders.

Loaders read the files scripts/01_get_data.py put in data/raw/benchmarks/.  AQR's workbooks
change layout occasionally, so the readers locate the header row by content rather than by
a fixed row number.
"""
from __future__ import annotations

import csv
import warnings
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from tsmom.config import load_config
from tsmom.paths import RAW_BENCHMARKS_DIR


# ----------------------------------------------------------------- statistics ----
def drawdowns(r: pd.Series) -> pd.Series:
    """Loss from the running peak of wealth.  Wealth starts at 1 before the first return, so
    a loss in the first month is a drawdown: -10%, +4%, +5% has a maximum drawdown of -10%."""
    level = (1 + r.dropna()).cumprod()
    return level / level.cummax().clip(lower=1.0) - 1


def performance(r: pd.Series, periods: int = 12) -> pd.Series:
    """Annualised return / vol / Sharpe, max drawdown, skew, hit rate, sample (proposal 5)."""
    r = r.dropna()
    if r.empty:
        return pd.Series(dtype=float)
    dd = drawdowns(r)
    sd = r.std() if r.std() > 0 else np.nan
    return pd.Series({
        "ann_return": periods * r.mean(), "ann_vol": np.sqrt(periods) * sd,
        "sharpe": r.mean() / sd * np.sqrt(periods), "t_mean": r.mean() / sd * np.sqrt(len(r)),
        "max_drawdown": dd.min(), "skew": r.skew(), "hit_rate": (r > 0).mean(),
        "start": r.index[0], "end": r.index[-1], "n": len(r)})


def performance_table(returns: pd.DataFrame, periods: int = 12) -> pd.DataFrame:
    return pd.DataFrame({c: performance(returns[c], periods) for c in returns}).T


def sharpe_by_instrument(strategy: pd.DataFrame) -> pd.Series:
    """MOP Fig. 2: annualised Sharpe of each instrument's own 12-1 TSMOM strategy."""
    return strategy.apply(lambda s: s.dropna().mean() / s.dropna().std() * np.sqrt(12) if s.notna().sum() > 12 else np.nan)


def scale_to_vol(r: pd.Series, target: float = 0.12, periods: int = 12) -> pd.Series:
    """Rescale a return series to a given ex-post annual vol (for Fig. 3 comparability)."""
    return r * target / (r.std() * np.sqrt(periods))


def quarterly(r: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
    """Compound monthly returns to calendar quarters (NaN quarter if any month missing)."""
    q = (1 + r).resample("QE").prod() - 1
    return q.where(r.notna().resample("QE").sum() == 3)


# ------------------------------------------------------------------- loaders ----
def _read_excel(path, **kwargs):
    """pd.read_excel without openpyxl's 'Unknown extension' warning (AQR workbooks carry
    conditional-formatting extensions openpyxl does not implement; values are unaffected)."""
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unknown extension", category=UserWarning)
        return pd.read_excel(path, **kwargs)


def _find_header(df: pd.DataFrame, token: str) -> int:
    """Row index of the first row with a cell exactly equal to token (case-insensitive).  AQR's
    disclaimer text above the table mentions the factor names, so substring matching is not safe."""
    cells = df.astype(str).apply(lambda col: col.str.strip().str.upper())
    hits = df.index[(cells == token.upper()).any(axis=1)]
    if len(hits) == 0:
        raise ValueError(f"no row with a cell equal to {token!r}")
    return int(hits[0])


def load_aqr_tsmom(path: Path | None = None) -> pd.DataFrame:
    """AQR 'Time Series Momentum: Factors, Monthly': columns TSMOM, TSMOM^CM, ^EQ, ^FI, ^FX
    (and the original-paper file has the same shape).  Index = month end."""
    path = path or RAW_BENCHMARKS_DIR / "Time-Series-Momentum-Factors-Monthly.xlsx"
    raw = _read_excel(path, sheet_name=0, header=None)
    hdr = _find_header(raw, "TSMOM")
    df = raw.iloc[hdr + 1:].copy()
    df.columns = [str(c).strip() for c in raw.iloc[hdr]]
    df = df.rename(columns={df.columns[0]: "date"}).dropna(subset=["date"])
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).set_index("date").apply(pd.to_numeric, errors="coerce")
    df.index = df.index + pd.offsets.MonthEnd(0)
    return df.rename(columns=lambda c: c.replace("^", "_").upper())


def load_ff_factors() -> pd.DataFrame:
    """Ken French monthly Mkt-RF, SMB, HML, RF and UMD as decimals, index = month end."""
    out = []
    for zname, csv_token in (("F-F_Research_Data_Factors_CSV.zip", "Mkt-RF"), ("F-F_Momentum_Factor_CSV.zip", "Mom")):
        with zipfile.ZipFile(RAW_BENCHMARKS_DIR / zname) as zf:
            name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
            lines = zf.read(name).decode("latin1").splitlines()
        # the header is the first line whose first field is empty and that names the factor
        # (",Mkt-RF,SMB,HML,RF" / ",Mom   "); the descriptive text above it can mention the
        # factor too, so a plain substring search is not safe
        start = next(i for i, ln in enumerate(lines)
                     if ln.startswith(",") and csv_token in ln)
        cols = ["date"] + [c.strip() for c in lines[start].split(",")[1:]]
        rows = []
        for ln in lines[start + 1:]:
            parts = [p.strip() for p in ln.split(",")]
            if len(parts[0]) == 6 and parts[0].isdigit():       # YYYYMM monthly rows; annual block has 4 digits
                rows.append(parts[:len(cols)])
            elif rows:
                break
        df = pd.DataFrame(rows, columns=cols)
        df["date"] = pd.to_datetime(df["date"], format="%Y%m") + pd.offsets.MonthEnd(0)
        df = df.set_index("date").apply(pd.to_numeric) / 100
        out.append(df.where(df > -0.99))                        # -99.99 / -999 = missing
    ff = pd.concat(out, axis=1)
    return ff.rename(columns={"Mkt-RF": "MKT_RF", "Mom": "UMD"})


def load_aqr_vme() -> pd.DataFrame:
    """AQR 'Value and Momentum Everywhere' monthly factors: VAL^AA and MOM^AA (all assets)."""
    path = RAW_BENCHMARKS_DIR / "Value-and-Momentum-Everywhere-Factors-Monthly.xlsx"
    book = _read_excel(path, sheet_name=None, header=None)
    frames = []
    for sheet, raw in book.items():
        try:
            hdr = _find_header(raw, "DATE")
        except ValueError:
            continue
        df = raw.iloc[hdr + 1:].copy()
        df.columns = [str(c).strip() for c in raw.iloc[hdr]]
        df = df.rename(columns={df.columns[0]: "date"})
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date"]).set_index("date").apply(pd.to_numeric, errors="coerce")
        df.index = df.index + pd.offsets.MonthEnd(0)
        prefix = str(sheet)
        frames.append(df.rename(columns=lambda c, p=prefix: f"{p}_{c}".replace("^", "_").replace(" ", "_").upper()))
    return pd.concat(frames, axis=1)


# ------------------------------------------------- per-instrument claims (Sec. 4.1) ----
def instrument_significance(strategy: pd.DataFrame, passive: pd.DataFrame) -> pd.DataFrame:
    """MOP Section 4.1 text: per instrument, the t-stat of the mean TSMOM return and the alpha
    (and its t-stat) of TSMOM regressed on the passive long in the same instrument."""
    import statsmodels.api as sm
    rows = {}
    for s in strategy:
        r = strategy[s].dropna()
        if len(r) < 24:
            continue
        both = pd.concat({"y": strategy[s], "x": passive[s]}, axis=1).dropna()
        fit = sm.OLS(both["y"], sm.add_constant(both["x"])).fit()
        rows[s] = {"n": len(r), "sharpe": r.mean() / r.std() * np.sqrt(12),
                   "t_mean": r.mean() / r.std() * np.sqrt(len(r)),
                   "alpha_vs_long": fit.params["const"], "t_alpha_vs_long": fit.tvalues["const"],
                   "beta_long": fit.params["x"]}
    return pd.DataFrame(rows).T


def within_class_correlation(returns: pd.DataFrame, groups: pd.Series) -> pd.Series:
    """MOP Table 4 Panel A: average pairwise correlation of per-instrument series within class."""
    out = {}
    for g, cols in groups.groupby(groups).groups.items():
        cols = [c for c in cols if c in returns]
        c = returns[cols].corr(min_periods=24).values
        iu = np.triu_indices(len(cols), k=1)
        out[g] = np.nanmean(c[iu]) if len(cols) > 1 else np.nan
    return pd.Series(out)


def illiquidity_rank(volume: pd.DataFrame, settlement: pd.DataFrame, pointsize: pd.Series,
                     groups: pd.Series, snapshot: str) -> pd.DataFrame:
    """MOP Fig. 2 bottom: standardised rank of daily dollar volume within asset class,
    (rank - mean) / std with rank 1 = most liquid, on a snapshot month (paper: June 2010).
    Dollar volume = contracts x settlement x pointsize in local currency; ranks are within
    class so the currency mismatch only matters inside the equity and bond sleeves."""
    dollar = (volume * settlement).mul(pointsize.reindex(volume.columns), axis=1)
    snap = dollar.loc[snapshot].mean()
    year = dollar.loc[snapshot[:4]].mean()                     # fallback: the snapshot's calendar year
    snap = snap.fillna(year)
    out = pd.DataFrame({"dollar_volume": snap, "AssetClass": groups.reindex(snap.index)})
    out = out.dropna(subset=["dollar_volume"])
    out["rank"] = out.groupby("AssetClass")["dollar_volume"].rank(ascending=False)
    z = out.groupby("AssetClass")["rank"].transform(lambda r: (r - r.mean()) / r.std())
    out["illiquidity"] = z
    return out


# ----------------------------------------------------- state variables (Table 3C) ----
def load_fred(series: str) -> pd.Series:
    """A FRED series downloaded by data.download_state_variables, as a daily Series."""
    df = pd.read_csv(RAW_BENCHMARKS_DIR / f"FRED_{series}.csv")
    date_col = next(c for c in df.columns if "date" in c.lower())
    s = pd.to_numeric(df[series], errors="coerce")
    s.index = pd.to_datetime(df[date_col])
    return s.dropna().rename(series)


def load_sentiment() -> pd.DataFrame:
    """Baker-Wurgler monthly sentiment index (level), month-end index.  The workbook's DATA
    sheet has a 'yearmo' column and SENT (raw) / SENT^ (orthogonalised) columns; we keep both
    where present."""
    path = next(RAW_BENCHMARKS_DIR.glob("Investor_Sentiment_Data*.xlsx"))
    book = _read_excel(path, sheet_name=None, header=None)
    for raw in book.values():
        try:
            hdr = _find_header(raw, "yearmo")
        except ValueError:
            continue
        df = raw.iloc[hdr + 1:].copy()
        df.columns = [str(c).strip() for c in raw.iloc[hdr]]
        ym = pd.to_numeric(df["yearmo"], errors="coerce")
        df = df[ym.notna()]
        df.index = pd.to_datetime(ym.dropna().astype(int).astype(str), format="%Y%m") + pd.offsets.MonthEnd(0)
        df.index.name = "date"
        keep = [c for c in df.columns if c.upper().startswith("SENT")]
        return df[keep].apply(pd.to_numeric, errors="coerce").rename(columns=lambda c: c.replace("^", "_ORTH"))
    raise ValueError("no sheet with a 'yearmo' header in the sentiment workbook")


# ------------------------------------------------- MOP eq. (4) index regressors ----
def _month_end(s: pd.Series) -> pd.Series:
    s = s.copy()
    s.index = pd.to_datetime(s.index) + pd.offsets.MonthEnd(0)
    return s[~s.index.duplicated(keep="last")]


def load_index_regressors(rf: pd.Series | None = None) -> pd.DataFrame:
    """Monthly excess returns of the paper's eq. (4) market regressors, whichever are on disk:
      MKT_WORLD  AQR Betting-Against-Beta global market excess return (stand-in for MSCI World)
      SP500      Datastream S&P 500 total-return index (price index before ri starts) less RF
      GSCI       Datastream S&P GSCI excess-return index (already excess; no RF subtracted)
      BOND       CRSP 10-year Treasury index return less the 30-day bill return
    Each column is independent; a missing file simply leaves the column out."""
    cols = {}
    cfg = load_config()["index_series"]

    path = RAW_BENCHMARKS_DIR / "index_sp500.parquet"
    if path.exists():
        df = pd.read_parquet(path)
        df["date"] = pd.to_datetime(df["date"])
        lvl = df.set_index("date").sort_index().resample("ME").last()
        r_ri = lvl["total_return_index"].pct_change(fill_method=None)
        r_pi = lvl["price_index"].pct_change(fill_method=None)
        r = r_ri.where(r_ri.notna(), r_pi)
        cols["SP500"] = r - rf.reindex(r.index) if rf is not None else r

    path = RAW_BENCHMARKS_DIR / "index_gsci_excess.parquet"
    if path.exists():
        df = pd.read_parquet(path)
        df["date"] = pd.to_datetime(df["date"])
        lvl = pd.to_numeric(df.set_index("date").sort_index()["level"], errors="coerce").resample("ME").last()
        cols["GSCI"] = lvl.pct_change(fill_method=None)

    path = RAW_BENCHMARKS_DIR / "index_bond.parquet"
    if path.exists():
        df = pd.read_parquet(path)
        df["date"] = pd.to_datetime(df["date"])
        b = df.set_index("date").sort_index()
        cols["BOND"] = _month_end(pd.to_numeric(b["bond_return"], errors="coerce") - pd.to_numeric(b["bill_return"], errors="coerce"))

    we = cfg.get("world_equity", {})
    path = RAW_BENCHMARKS_DIR / Path(we.get("url", "x")).name
    if we and path.exists():
        raw = _read_excel(path, sheet_name=we["sheet"], header=None)
        hdr = _find_header(raw, "DATE")
        df = raw.iloc[hdr + 1:].copy()
        df.columns = [str(c).strip() for c in raw.iloc[hdr]]
        col = next(c for c in df.columns if c.strip().lower() == we["column"].lower())
        s = pd.Series(pd.to_numeric(df[col], errors="coerce").values,
                      index=pd.to_datetime(df[df.columns[0]], errors="coerce")).dropna()
        cols["MKT_WORLD"] = _month_end(s)

    # hand-downloaded histories override the stand-ins (MSCI's own site, a Bloomberg export)
    for key, name in (("msci_world", "MKT_WORLD"), ("bond_agg", "BOND")):
        pattern = cfg.get("drop_in", {}).get(key)
        hit = next(iter(sorted(RAW_BENCHMARKS_DIR.glob(pattern))), None) if pattern else None
        if hit is not None:
            lvl = load_index_history(hit)
            r = lvl.resample("ME").last().pct_change(fill_method=None)
            cols[name] = r - rf.reindex(r.index) if rf is not None else r
            print(f"  {name}: using {hit.name} (drop-in) in place of the stand-in")
    out = pd.DataFrame(cols)
    out.index.name = "date"
    return out


def load_index_history(path: Path) -> pd.Series:
    """A two-column index history (date, level) from an xls/xlsx/csv saved by hand, e.g. the
    MSCI end-of-day download or a Bloomberg export.  The header row is the first row with a
    cell equal to 'Date'; the level is the first numeric column to its right.  Levels are
    returned as a float Series indexed by date (not yet converted to returns)."""
    if path.suffix.lower() == ".csv":                     # ragged title rows: read row by row
        with open(path, newline="", encoding="utf-8-sig") as fh:
            rows = list(csv.reader(fh))
        width = max(len(r) for r in rows)
        raw = pd.DataFrame([r + [None] * (width - len(r)) for r in rows])
    else:
        raw = _read_excel(path, sheet_name=0, header=None)
    hdr = _find_header(raw, "Date")
    df = raw.iloc[hdr + 1:].copy()
    df.columns = [str(c).strip() for c in raw.iloc[hdr]]
    date_col = next(c for c in df.columns if c.strip().lower() == "date")
    dates = pd.to_datetime(df[date_col], errors="coerce")
    for c in df.columns:
        if c == date_col:
            continue
        vals = pd.to_numeric(df[c].astype(str).str.replace(",", ""), errors="coerce")
        if vals.notna().sum() >= max(2, 0.5 * len(df)):      # a real level column, not a stray code
            s = pd.Series(vals.values, index=dates).dropna()
            return s[~s.index.duplicated(keep="last")].sort_index()
    raise ValueError(f"no numeric level column found in {path.name}")
