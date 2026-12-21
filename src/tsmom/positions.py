"""MOP Sections 2.2 and 6: CFTC Commitments of Traders positions and the spot / roll split.

Net speculator position = (non-commercial long - non-commercial short) / open interest
(MOP Section 2.2), from the legacy futures-only report.  Positions are as of Tuesday and
published Friday; we date each report by its release (proposal appendix) and take the last
release in each calendar month as the month-end value.
"""
from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from tsmom.config import load_config
from tsmom.paths import RAW_DATA_DIR, ROOT

CFTC_DIR = RAW_DATA_DIR / "cftc"
COT_COLUMNS = {                      # regex on the legacy header -> our name
    "market": r"market.*and.*exchange",
    "date": r"as of date in form yyyy-mm-dd",
    "date_short": r"as of date in form yymmdd",
    "code": r"contract market code",
    "oi": r"^open interest \(all\)",
    "spec_long": r"^noncommercial positions-long \(all\)",
    "spec_short": r"^noncommercial positions-short \(all\)",
    "comm_long": r"^commercial positions-long \(all\)",
    "comm_short": r"^commercial positions-short \(all\)",
}


def _pick(columns, pattern: str) -> str | None:
    for c in columns:
        if re.search(pattern, c.strip().lower()):
            return c
    return None


def load_cot_raw(cftc_dir: Path | None = None) -> pd.DataFrame:
    """Every weekly legacy report in data/raw/cftc/*.zip as one frame: date (as-of Tuesday),
    code, market, oi, spec_long, spec_short, comm_long, comm_short."""
    cftc_dir = cftc_dir or CFTC_DIR
    frames = []
    for z in sorted(cftc_dir.glob("deacot*.zip")):
        with zipfile.ZipFile(z) as zf:
            name = next(n for n in zf.namelist() if n.lower().endswith(".txt"))
            raw = pd.read_csv(io.BytesIO(zf.read(name)), dtype=str, low_memory=False)
        cols = {k: _pick(raw.columns, v) for k, v in COT_COLUMNS.items()}
        df = pd.DataFrame({"market": raw[cols["market"]].str.strip(), "code": raw[cols["code"]].str.strip()})
        if cols["date"] is not None:
            df["date"] = pd.to_datetime(raw[cols["date"]], errors="coerce")
        else:
            df["date"] = pd.to_datetime(raw[cols["date_short"]].str.zfill(6), format="%y%m%d", errors="coerce")
        for k in ("oi", "spec_long", "spec_short", "comm_long", "comm_short"):
            df[k] = pd.to_numeric(raw[cols[k]], errors="coerce") if cols[k] else np.nan
        frames.append(df)
    if not frames:
        raise FileNotFoundError(f"no deacot*.zip files in {cftc_dir}; run make data")
    return pd.concat(frames, ignore_index=True).dropna(subset=["date"])


def net_speculator_monthly(cfg: dict | None = None) -> pd.DataFrame:
    """Month-end net speculator position (share of open interest), date x instrument, for the
    instruments in configs/cftc_codes.csv.  An instrument may list several CFTC codes (the
    CFTC renumbered the grains in 1998; unleaded became RBOB; the big S&P gave way to the
    e-mini): each month the code with the larger open interest is used."""
    cfg = cfg or load_config()
    codes = pd.read_csv(ROOT / cfg["cftc"]["codes"], dtype={"CFTCCode": str})
    raw = load_cot_raw()
    raw = raw[raw["code"].isin(codes["CFTCCode"])]
    raw = raw.assign(net=(raw["spec_long"] - raw["spec_short"]) / raw["oi"].replace(0, np.nan),
                     release=raw["date"] + pd.Timedelta(days=cfg["cftc"]["release_lag_days"]))
    name_of = dict(zip(codes["CFTCCode"], codes["Instrument"]))
    raw["Instrument"] = raw["code"].map(name_of)
    raw["month"] = raw["release"].dt.to_period("M")
    last = raw.sort_values("release").groupby(["Instrument", "code", "month"]).last().reset_index()
    best = last.sort_values("oi").groupby(["Instrument", "month"]).last()     # largest OI wins
    wide = best["net"].unstack("Instrument")
    wide.index = wide.index.to_timestamp("M")
    wide.index.name = "date"
    return wide


# ---------------------------------------------------------- Section 6.3: spot vs roll ----
MAX_ROLL_GAP = 0.50      # |spot - futures| above this in one month is a units break, not a roll yield


def spot_and_roll(monthly: pd.DataFrame, nearest_settlement: pd.DataFrame, rf: pd.Series) -> tuple:
    """Monthly spot price change in excess of the risk-free rate from the nearest-to-expiry
    settlement, and the roll return = futures return - spot change (MOP Section 6.3).

    The nearest contract can switch between WRDS segments quoted in different units (pit vs
    electronic, big vs e-mini), which the within-contract futures return never sees; a
    month where the two differ by more than MAX_ROLL_GAP is set to NaN in both series."""
    p = nearest_settlement.astype("float64").resample("ME").last()
    spot = p.pct_change(fill_method=None).sub(rf.astype("float64").reindex(p.index), axis=0)
    monthly = monthly.astype("float64")
    spot = spot.reindex(monthly.index).where(monthly.notna())
    bad = ((spot - monthly).abs() > MAX_ROLL_GAP).fillna(False).astype(bool)   # NaN is not a break
    if bad.values.sum():
        print(f"  spot/roll split: {int(bad.values.sum())} instrument-months dropped as units breaks "
              f"({', '.join(bad.sum().loc[lambda s: s > 0].index)})")
    spot = spot.where(~bad)
    roll = monthly - spot
    return spot, roll


# ------------------------------------------------------------- Figs. 5 and 6B ----
def positions_by_sign(net: pd.DataFrame, monthly: pd.DataFrame, k: int = 12) -> pd.DataFrame:
    """MOP Fig. 5: average de-meaned net speculator position in months where the past
    k-month return is positive / negative, per instrument."""
    from tsmom.features import trailing_return
    sign = np.sign(trailing_return(monthly, k)).reindex(net.index)
    dm = net - net.mean()
    out = {}
    for s in net.columns.intersection(monthly.columns):
        out[s] = {"positive": dm[s].where(sign[s] > 0).mean(), "negative": dm[s].where(sign[s] < 0).mean(),
                  "n_months": int(net[s].notna().sum())}
    return pd.DataFrame(out).T


def positions_event_study(net: pd.DataFrame, monthly: pd.DataFrame, k: int = 12,
                          pre: int = 12, post: int = 36) -> pd.DataFrame:
    """MOP Fig. 6 Panel B: average net speculator position in event time around positive /
    negative past k-month returns."""
    from tsmom.features import trailing_return
    cols = net.columns.intersection(monthly.columns)
    sign = np.sign(trailing_return(monthly[cols], k)).reindex(net.index)
    out = {}
    for label, value in (("positive", 1), ("negative", -1)):
        avg = {}
        for j in range(-pre, post + 1):
            avg[j] = net[cols].shift(-j).where(sign == value).stack().mean()
        out[label] = pd.Series(avg)
    return pd.DataFrame(out)


# ------------------------------------------------------------------ Fig. 7: VAR ----
def pooled_var_irf(ret: pd.DataFrame, dpos: pd.DataFrame, lags: int = 24, horizon: int = 36) -> pd.DataFrame:
    """MOP Fig. 7: bivariate VAR(lags) of [return, change in net speculator position], pooled
    across instruments with instrument fixed effects, Cholesky with the return first; the
    impulse response to a one-standard-deviation return shock.  Returns cumulative return
    and the net position (cumulative change) for months 0..horizon."""
    import statsmodels.api as sm
    cols = ret.columns.intersection(dpos.columns)
    blocks = []
    for s in cols:
        df = pd.concat({"r": ret[s], "d": dpos[s]}, axis=1)
        for lag in range(1, lags + 1):
            df[f"r_l{lag}"], df[f"d_l{lag}"] = df["r"].shift(lag), df["d"].shift(lag)
        df["inst"] = s
        blocks.append(df.dropna())
    panel = pd.concat(blocks)
    X = pd.concat([panel.filter(regex=r"_l\d+$"), pd.get_dummies(panel["inst"], dtype=float)], axis=1)
    order = [f"{v}_l{lag}" for lag in range(1, lags + 1) for v in ("r", "d")]
    coef, resid = {}, {}
    for eq in ("r", "d"):
        fit = sm.OLS(panel[eq], X).fit()
        coef[eq] = fit.params[order].values
        resid[eq] = fit.resid.values
    A = np.array([[coef["r"][2 * (lag - 1):2 * lag] for lag in range(1, lags + 1)],
                  [coef["d"][2 * (lag - 1):2 * lag] for lag in range(1, lags + 1)]])   # eq x lag x var
    sigma = np.cov(np.vstack([resid["r"], resid["d"]]))
    shock = np.linalg.cholesky(sigma)[:, 0]                      # return ordered first
    hist = np.zeros((horizon + 1, 2))
    hist[0] = shock
    for t in range(1, horizon + 1):
        y = np.zeros(2)
        for lag in range(1, min(lags, t) + 1):
            y += A[:, lag - 1, :] @ hist[t - lag]
        hist[t] = y
    out = pd.DataFrame(hist, columns=["return", "dpos"])
    out.index.name = "month"
    return pd.DataFrame({"cum_return": out["return"].cumsum(), "net_position": out["dpos"].cumsum()})
