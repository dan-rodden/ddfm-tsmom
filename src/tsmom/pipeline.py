"""Step 3/4 driver: from data/processed/ returns to every table and figure in the paper.

One function, `run_sample`, takes a date window and an output folder so the replication
(1985-2009, scripts/03_replicate.py) and the extension (2010-2026, scripts/04_extend.py)
are the same code with different dates.  Signals and volatilities are always computed on
the FULL history and only the strategy returns are cut to the window, so a January-1985
position really is sized from 1984 data (proposal Section 3.1 look-ahead rule).

Outputs, named after the paper's exhibits (all under results/<sample>/tables|figures):

  core (proposal Section 3)
  table1_instruments.csv           start, ann. mean / vol / Sharpe per instrument (+ CFTC columns if present)
  fig1_lag_tstats.csv/.png         pooled regressions on lagged scaled return (size) and sign, h = 1..60
  fig2_sharpe_by_instrument        Sharpe of each instrument's own 12-1 TSMOM strategy (top panel)
  fig2_illiquidity                 standardised rank of daily dollar volume within class (bottom panel)
  fig2_instrument_tests.csv        text of Sec. 4.1: t-stat of each strategy, alpha vs its passive long
  fig3_cumulative                  diversified TSMOM vs diversified passive long, same ex-post vol
  fig4_smile                       quarterly TSMOM vs quarterly S&P 500 futures return
  table2_<panel>_<stat>.csv        (k, h) alpha t-stats: panels ALL, commodity, equity, bond, currency
  table3_factor_regressions.csv    Panels A, B (monthly + quarterly), C (smile, VIX, TED, sentiment)
  table4_within_class.csv          Panel A: average pairwise correlation within class
  table4_corr_tsmom/passive.csv    Panel B: correlations across classes
  performance_summary.csv          proposal Section 5 metrics; tsmom_returns.csv the series
  aqr_comparison.csv               our factors against AQR's published TSMOM: the original paper
                                   data first (primary check), then AQR's updated monthly factors

  stretch (paper Sections 5-6)
  table5a_tsmom_on_xsmom.csv       TSMOM on cross-sectional momentum built on the same assets
  table5b_decomposition.csv        auto / cross / mean components (eqs. 6-7)
  table5c_factors_on_tsmom.csv     XSMOM, UMD, HML, SMB regressed on TSMOM
  fig6_event_study                 cumulative returns (and CFTC positions) in event time
  fig5_positions, table6_predictors.csv, fig7_impulse_responses   need data/raw/cftc
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from tsmom import evaluation as ev
from tsmom import features as ft
from tsmom import models, plotting, positions
from tsmom.config import load_config, load_instrument_config
from tsmom.paths import PROCESSED_DATA_DIR, RAW_BENCHMARKS_DIR

FIG1_LAGS = range(1, 61)
FIG3_TARGET_VOL = 0.10          # both Fig. 3 lines rescaled to this ex-post annual vol
MARKET_PROXY = "SP500"          # our S&P 500 futures series stands in for the index in Fig. 4 / Table 3C
CLASSES = ("commodity", "equity", "bond", "currency")
CLASS_LABEL = {"commodity": "CM", "equity": "EQ", "bond": "FI", "currency": "FX"}
AQR_ORIGINAL = RAW_BENCHMARKS_DIR / "Time-Series-Momentum-Original-Paper-Data.xlsx"   # the paper's own factors, 1985-2009


# -------------------------------------------------------------------- inputs ----
def load_processed() -> dict[str, pd.DataFrame | None]:
    """data/processed/*.parquet; the volume / settlement panels are optional (older builds)."""
    out = {"daily": pd.read_parquet(PROCESSED_DATA_DIR / "daily_returns.parquet"),
           "monthly": pd.read_parquet(PROCESSED_DATA_DIR / "monthly_returns.parquet")}
    for key, fname in (("settlement", "daily_settlement"), ("volume", "daily_volume"),
                       ("nearest", "nearest_settlement")):
        path = PROCESSED_DATA_DIR / f"{fname}.parquet"
        out[key] = pd.read_parquet(path) if path.exists() else None
    return out


def _window(df, start: str, end: str):
    return df.loc[pd.Timestamp(start):pd.Timestamp(end) + pd.offsets.MonthEnd(0)]


class ExhibitError(RuntimeError):
    """A required table or figure could not be computed.  Stops the run with a non-zero exit."""


def _optional_input(name: str, fn, *args):
    """Load a downloaded benchmark that is allowed to be absent (`make data` not run, or the
    two FRED files not saved).  Only "the file is not there" is tolerated: the exhibits that
    need it are then left out and the console says which input is missing.  A file that is
    present but cannot be read raises."""
    try:
        return fn(*args)
    except (FileNotFoundError, StopIteration) as err:          # no such file / no file matches the pattern
        print(f"  [optional input missing] {name}: {type(err).__name__}: {err}")
        return None


def _required(name: str, fn, *args, **kwargs):
    """Compute an exhibit that must exist.  Any failure stops the run and names the exhibit;
    the original error stays attached as the cause."""
    try:
        return fn(*args, **kwargs)
    except Exception as err:
        raise ExhibitError(f"{name} could not be computed: {type(err).__name__}: {err}") from err


FIG7_FILES = {"Panel A: futures returns": "fig7_irf_futures.csv", "Panel B: spot returns": "fig7_irf_spot.csv",
              "Panel C: roll returns": "fig7_irf_roll.csv"}


def load_benchmarks() -> dict:
    """Downloaded series: Ken French, AQR TSMOM, AQR VME (all columns), VIX, TED, sentiment,
    CFTC net speculator positions.  Missing ones are None."""
    out = {"ff": _optional_input("Ken French factors", ev.load_ff_factors),
           "aqr": _optional_input("AQR TSMOM original paper data", ev.load_aqr_tsmom, AQR_ORIGINAL),
           "aqr_updated": _optional_input("AQR TSMOM monthly (updated)", ev.load_aqr_tsmom),
           "vme": _optional_input("AQR Value-Momentum Everywhere", ev.load_aqr_vme),
           "vix": _optional_input("VIX (FRED)", ev.load_fred, "VIXCLS"),
           "ted": _optional_input("TED spread (FRED)", ev.load_fred, "TEDRATE"),
           "sentiment": _optional_input("Baker-Wurgler sentiment", ev.load_sentiment),
           "cot": _optional_input("CFTC positions", positions.net_speculator_monthly)}
    rf = out["ff"]["RF"] if out["ff"] is not None else None
    out["idx"] = _optional_input("index regressors (S&P 500, GSCI, bond, world market)", ev.load_index_regressors, rf)
    if out["idx"] is not None and out["idx"].empty:
        out["idx"] = None
    out["factors"] = paper_factors(out)
    mkt_src = ("AQR global market (MSCI World stand-in)" if out["idx"] is not None and "MKT_WORLD" in out["idx"]
               else "Ken French US MKT-RF")
    print(f"  regressors for eq. (4): {list(out['factors'].columns)}; MKT = {mkt_src}")
    if out["vme"] is not None:
        out["vme"] = _vme_pick(out["vme"])
    return out


def paper_factors(bm: dict) -> pd.DataFrame:
    """MOP eq. (4): MKT, BOND, GSCI, SMB, HML, UMD, from whatever is on disk.  MKT is the AQR
    global market excess return when present (MSCI World stand-in), else Ken French MKT-RF;
    BOND and GSCI are included when their files exist.  The column order records which was used."""
    cols = []
    idx, ff = bm.get("idx"), bm.get("ff")
    if idx is not None and "MKT_WORLD" in idx:
        cols.append(idx["MKT_WORLD"].rename("MKT"))
    elif ff is not None:
        cols.append(ff["MKT_RF"].rename("MKT"))
    for c in ("BOND", "GSCI"):
        if idx is not None and c in idx:
            cols.append(idx[c])
    if ff is not None:
        cols += [ff[c] for c in ("SMB", "HML", "UMD")]
    return pd.concat(cols, axis=1) if cols else pd.DataFrame()


def market_series(bm: dict, monthly: pd.DataFrame) -> tuple[pd.Series | None, str]:
    """The market return for Fig. 4 / Table 3C row 1: the S&P 500 index (paper) when on disk,
    else our S&P 500 futures series."""
    idx = bm.get("idx")
    if idx is not None and "SP500" in idx:
        return idx["SP500"], "S&P 500 index"
    if MARKET_PROXY in monthly:
        return monthly[MARKET_PROXY], f"{MARKET_PROXY} futures"
    return None, ""


def _vme_pick(vme: pd.DataFrame) -> pd.DataFrame:
    """Pick the VME factors the paper uses, from AQR's sheet names as loaded (the sheet-name
    prefix 'VME_FACTORS_' is stripped):  VAL / MOM = "value / momentum everywhere" (Table 3B);
    VAL_SS / MOM_SS = stock selection (the "individual stocks" XSMOM of Table 5A);
    VAL_AA / MOM_AA = asset allocation.  Country and class long-short series are ignored."""
    rename = {"VAL": "VAL_EVERYWHERE", "MOM": "MOM_EVERYWHERE", "VAL_SS": "VAL_SS", "MOM_SS": "MOM_SS",
              "VAL_AA": "VAL_AA", "MOM_AA": "MOM_AA"}
    keep = {}
    for c in vme.columns:
        suffix = c.upper().split("_FACTORS_", 1)[-1]
        if suffix in rename and rename[suffix] not in keep:
            keep[rename[suffix]] = c
    out = vme[list(keep.values())].copy()
    out.columns = list(keep)
    return out


# ----------------------------------------------------------------- strategies ----
def build_strategies(daily: pd.DataFrame, monthly: pd.DataFrame, cfg: dict) -> dict:
    """Everything that is a function of the full history: sigma, eligibility, the 12-1 strategy
    per instrument, the diversified series, the passive long, the (k, h) grid by class, and
    cross-sectional momentum on the same assets."""
    vol, rules, sig = cfg["volatility"], cfg["universe_rules"], cfg["signal"]
    inst = load_instrument_config(cfg)
    groups = inst["AssetClass"].reindex(monthly.columns)
    target = vol["target_annual_vol"]

    sigma_m = ft.month_end_vol(daily, vol["ewma_com_days"], rules["min_daily_returns"]).reindex(monthly.index)
    elig = ft.eligibility(daily, monthly, rules["min_monthly_returns"], rules["min_daily_returns"])

    w = ft.tsmom_weights(monthly, sigma_m, sig["lookback_months"], sig["holding_months"], target, elig)
    strat = ft.strategy_returns(w, monthly)
    div = ft.diversified(strat, groups)

    w_long = ft.passive_long_weights(monthly, sigma_m, target, elig)
    long_strat = ft.strategy_returns(w_long, monthly)
    long_div = ft.diversified(long_strat, groups).add_prefix("LONG_")

    grid = {}
    for k in sig["lookback_grid"]:
        for h in sig["holding_grid"]:
            wk = ft.tsmom_weights(monthly, sigma_m, k, h, target, elig)
            grid[(k, h)] = ft.diversified(ft.strategy_returns(wk, monthly), groups)

    # cross-sectional momentum (Table 5) on returns scaled to the same 40% ex-ante vol, so
    # TSMOM and XSMOM are in the same units; one XSMOM per class and one across all assets
    scaled40 = ft.strategy_returns(w_long, monthly)            # r * 0.40 / sigma_{t-1}, eligible only
    xs = {"ALL": ft.strategy_returns(ft.xsmom_weights(scaled40, sig["lookback_months"]), scaled40).sum(axis=1, min_count=1)}
    for g in CLASSES:
        cols = [c for c in groups.index[groups == g] if c in scaled40]
        if len(cols) > 2:
            xs[g] = ft.strategy_returns(ft.xsmom_weights(scaled40[cols], sig["lookback_months"]), scaled40[cols]).sum(axis=1, min_count=1)
    xsmom = pd.DataFrame(xs)

    return {"groups": groups, "sigma_m": sigma_m, "eligible": elig, "weights": w,
            "strategy": strat, "diversified": div, "passive_strategy": long_strat, "passive": long_div,
            "grid": grid, "scaled": ft.scaled_returns(monthly, sigma_m), "scaled40": scaled40, "xsmom": xsmom}


# -------------------------------------------------------------------- exhibits ----
def table1(monthly: pd.DataFrame, groups: pd.Series, cot: pd.DataFrame | None) -> pd.DataFrame:
    rows = {}
    for s in monthly:
        r = monthly[s].dropna()
        if r.empty:
            continue
        rows[s] = {"AssetClass": groups[s], "start": r.index[0].date(), "end": r.index[-1].date(),
                   "n_months": len(r), "ann_mean": 12 * r.mean(), "ann_vol": np.sqrt(12) * r.std(),
                   "sharpe": r.mean() / r.std() * np.sqrt(12)}
        if cot is not None and s in cot:
            ns = cot[s].reindex(monthly.index).dropna()
            rows[s]["net_spec_mean"], rows[s]["net_spec_std"] = ns.mean(), ns.std()
    return pd.DataFrame(rows).T


def table2(grid: dict, factors: pd.DataFrame, tables: Path) -> pd.DataFrame:
    """Panels A-E: the (k, h) alpha t-stat grid for ALL and for each asset class."""
    panels = {}
    for panel in ("ALL", *CLASSES):
        sub = {kh: df[panel] for kh, df in grid.items() if panel in df}
        if not sub:
            continue
        kh = models.kh_grid_alphas(sub, factors)
        kh.to_csv(tables / f"table2_{panel}_long.csv", index=False)
        for col in ("t_alpha", "t_alpha_nw", "sharpe", "t_mean"):
            kh.pivot(index="k", columns="h", values=col).to_csv(tables / f"table2_{panel}_{col}.csv")
        panels[panel] = kh
    return panels["ALL"]


def table3(div: pd.DataFrame, monthly: pd.DataFrame, bm: dict) -> pd.DataFrame:
    rows = []
    series = {"TSMOM_ALL": div["ALL"]}
    series.update({f"TSMOM_{CLASS_LABEL[c]}": div[c] for c in CLASSES if c in div})
    y_q = ev.quarterly(div["ALL"])
    fac = bm["factors"]
    mkt = fac[["MKT"]] if "MKT" in fac else None
    if bm["ff"] is not None and mkt is not None:
        f = pd.concat([mkt, bm["ff"][["SMB", "HML", "UMD"]]], axis=1)
        for name, y in series.items():
            rows.append({"panel": "A: MKT + SMB, HML, UMD", "freq": "monthly", "strategy": name,
                         **models.factor_regression(y, f)})
        rows.append({"panel": "A: MKT + SMB, HML, UMD", "freq": "quarterly", "strategy": "TSMOM_ALL",
                     **models.factor_regression(y_q, ev.quarterly(f))})
    if bm["vme"] is not None and {"VAL_EVERYWHERE", "MOM_EVERYWHERE"} <= set(bm["vme"].columns):
        f = bm["vme"][["VAL_EVERYWHERE", "MOM_EVERYWHERE"]]
        if mkt is not None:
            f = pd.concat([mkt, f], axis=1)
        for name, y in series.items():
            rows.append({"panel": "B: MKT + AQR VAL/MOM everywhere", "freq": "monthly", "strategy": name,
                         **models.factor_regression(y, f)})
        rows.append({"panel": "B: MKT + AQR VAL/MOM everywhere", "freq": "quarterly", "strategy": "TSMOM_ALL",
                     **models.factor_regression(y_q, ev.quarterly(f))})
    # Panel C row 1: the smile, on the market used in eq. (4) (paper: MSCI World) and on the S&P 500
    if mkt is not None:
        for name, y in series.items():
            rows.append({"panel": "C1: smile vs MKT", "freq": "quarterly", "strategy": name,
                         **models.smile_regression(ev.quarterly(y), ev.quarterly(mkt["MKT"]))})
    sp, sp_label = market_series(bm, monthly)
    if sp is not None:
        rows.append({"panel": f"C1: smile vs {sp_label}", "freq": "quarterly", "strategy": "TSMOM_ALL",
                     **models.smile_regression(y_q, ev.quarterly(sp))})
    # Panel C rows 2-5: TED, VIX, sentiment level and change, with top / bottom 20% dummies
    for key, label in (("ted", "TED"), ("vix", "VIX")):
        if bm[key] is not None:
            x_q = bm[key].resample("QE").mean()
            rows.append({"panel": f"C: {label} and its top 20%", "freq": "quarterly", "strategy": "TSMOM_ALL",
                         **models.extremes_regression(y_q, x_q, label, top=True)})
    if bm["sentiment"] is not None:
        sent = bm["sentiment"].iloc[:, 0].rename("SENT")
        level_q = sent.resample("QE").mean()
        change_q = sent.resample("QE").last().diff().rename("dSENT")
        rows.append({"panel": "C: sentiment level, top and bottom 20%", "freq": "quarterly", "strategy": "TSMOM_ALL",
                     **models.extremes_regression(y_q, level_q, "SENT", top=True, bottom=True)})
        rows.append({"panel": "C: change in sentiment, top and bottom 20%", "freq": "quarterly", "strategy": "TSMOM_ALL",
                     **models.extremes_regression(y_q, change_q, "dSENT", top=True, bottom=True)})
    return pd.DataFrame(rows)


def table4(strat: pd.DataFrame, passive_strat: pd.DataFrame, div: pd.DataFrame, passive: pd.DataFrame,
           groups: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Panel A: average pairwise correlation within class of per-instrument TSMOM and passive
    long strategies.  Panel B: correlations of the class-level diversified series."""
    a = pd.DataFrame({"TSMOM strategies": ev.within_class_correlation(strat, groups),
                      "Passive long positions": ev.within_class_correlation(passive_strat, groups)}).T
    classes = [c for c in CLASSES if c in div]
    b1 = div[classes].rename(columns=lambda c: f"TSMOM_{CLASS_LABEL[c]}").corr()
    b2 = passive[[f"LONG_{c}" for c in classes]].rename(columns=lambda c: f"LONG_{CLASS_LABEL[c[5:]]}").corr()
    return a, b1, b2


def table5(div: pd.DataFrame, xsmom: pd.DataFrame, scaled40: pd.DataFrame, bm: dict, groups: pd.Series,
           k: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Panel A: TSMOM on XSMOM (same assets, same class; ALL on every class + US stock momentum).
    Panel B: eqs. (6)-(7) decomposition.  Panel C: XSMOM, UMD, HML, SMB on TSMOM."""
    lab = {"ALL": "ALL", **CLASS_LABEL}
    a, c = [], []
    for g in ["ALL", *CLASSES]:
        if g not in div or g not in xsmom:
            continue
        a.append({"dependent": f"TSMOM_{lab[g]}", "regressors": f"XSMOM_{lab[g]}",
                  **models.factor_regression(div[g], xsmom[[g]].rename(columns={g: f"XSMOM_{lab[g]}"}))})
        c.append({"dependent": f"XSMOM_{lab[g]}", **models.factor_regression(xsmom[g], div[["ALL"]].rename(columns={"ALL": "TSMOM_ALL"}))})
    multi = xsmom[[g for g in CLASSES if g in xsmom]].rename(columns=lambda g: f"XSMOM_{CLASS_LABEL[g]}")
    if bm["vme"] is not None and "MOM_SS" in bm["vme"]:
        multi = pd.concat([multi, bm["vme"][["MOM_SS"]].rename(columns={"MOM_SS": "XSMOM_STOCKS"})], axis=1)
    a.append({"dependent": "TSMOM_ALL", "regressors": ", ".join(multi.columns), **models.factor_regression(div["ALL"], multi)})
    if bm["ff"] is not None:
        for f in ("UMD", "HML", "SMB"):
            c.append({"dependent": f, **models.factor_regression(bm["ff"][f], div[["ALL"]].rename(columns={"ALL": "TSMOM_ALL"}))})
    b = []
    for g in ["ALL", *CLASSES]:
        cols = list(scaled40.columns) if g == "ALL" else [s for s in groups.index[groups == g] if s in scaled40]
        if len(cols) > 2:
            b.append({"panel": lab[g], **ft.momentum_decomposition(scaled40[cols], k)})
    return pd.DataFrame(a), pd.DataFrame(b), pd.DataFrame(c)


def table6(monthly: pd.DataFrame, nearest: pd.DataFrame | None, cot: pd.DataFrame, rf: pd.Series | None,
           k: int, sigma_m: pd.DataFrame | None = None) -> tuple[pd.DataFrame, dict]:
    """MOP Table 6: next-month futures return on the past k-month futures return, its spot and
    roll parts, and the change / level of net speculator positions (pooled, month-clustered).

    The paper's text uses raw returns (coefficients ~0.02 are in raw units).  With sigma_m
    given, every return variable (both sides) is divided by the instrument's ex ante
    volatility at the decision month, the Section 3.1 'GLS-like' treatment, so that natural
    gas does not dominate the pooled panel; positions are left as shares of open interest."""
    cols = monthly.columns.intersection(cot.columns)
    m = monthly[cols]
    ns = cot[cols].reindex(m.index)
    full = ft.trailing_return(m, k)
    xs = {"full_tsmom": full, "chg_net_spec": ns - ns.shift(k), "net_spec": ns.rolling(k, min_periods=k).mean()}
    if nearest is not None and rf is not None:
        spot_m, _ = positions.spot_and_roll(m, nearest[cols], rf)
        xs["spot_mom"] = spot_m.rolling(k, min_periods=k).sum()
        xs["roll_mom"] = full - xs["spot_mom"]
    y = m.shift(-1)                                            # regressors known at t, return over t -> t+1
    if sigma_m is not None:
        sig = sigma_m[cols].reindex(m.index)
        y = y / sig
        for key in ("full_tsmom", "spot_mom", "roll_mom"):
            if key in xs:
                xs[key] = xs[key] / sig
    if "spot_mom" in xs:
        xs["spot_x_chg"], xs["roll_x_chg"] = xs["spot_mom"] * xs["chg_net_spec"], xs["roll_mom"] * xs["chg_net_spec"]
    specs = [["full_tsmom"], ["spot_mom"], ["roll_mom"], ["chg_net_spec"], ["net_spec"],
             ["full_tsmom", "chg_net_spec"], ["full_tsmom", "net_spec"], ["spot_mom", "roll_mom"],
             ["spot_mom", "roll_mom", "chg_net_spec"],
             ["spot_mom", "roll_mom", "chg_net_spec", "spot_x_chg", "roll_x_chg"]]
    rows = []
    for spec in specs:
        if all(s in xs for s in spec):
            rows.append({"regressors": " + ".join(spec), **models.pooled_regression(y, {s: xs[s] for s in spec})})
    return pd.DataFrame(rows), xs


# ---------------------------------------------------------------------- driver ----
def run_sample(start: str, end: str, tables: Path, figures: Path, label: str,
               cfg: dict | None = None) -> dict:
    cfg = cfg or load_config()
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    data = load_processed()
    daily, monthly = data["daily"], data["monthly"]
    k = cfg["signal"]["lookback_months"]
    print(f"--- {label}: {start} .. {end}; {monthly.shape[1]} instruments in data/processed")
    bm = load_benchmarks()
    S = build_strategies(daily, monthly, cfg)
    groups = S["groups"]

    m = _window(monthly, start, end)
    div, passive = _window(S["diversified"], start, end), _window(S["passive"], start, end)
    strat, passive_strat = _window(S["strategy"], start, end), _window(S["passive_strategy"], start, end)
    grid = {kh: _window(r, start, end) for kh, r in S["grid"].items()}
    xsmom, scaled40 = _window(S["xsmom"], start, end), _window(S["scaled40"], start, end)
    cot = _window(bm["cot"], start, end) if bm["cot"] is not None else None
    factors = bm["factors"] if len(bm["factors"].columns) else pd.DataFrame(index=m.index)

    # Table 1 ---------------------------------------------------------------------
    table1(monthly.loc[:m.index[-1]], groups, cot).to_csv(tables / "table1_instruments.csv")   # full history

    # Fig. 1 ----------------------------------------------------------------------
    scaled_full = S["scaled"]
    y_mask = pd.Series(False, index=scaled_full.index)
    y_mask.loc[m.index] = True
    print("  Fig. 1: 60 lags x 2 specs x 5 panels of clustered regressions ...")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        lag_tab = models.lag_regression_table(scaled_full.where(y_mask, np.nan), FIG1_LAGS, groups,
                                              x_source=scaled_full)
    lag_tab.to_csv(tables / "fig1_lag_tstats.csv", index=False)
    plotting.fig1_lag_tstats(lag_tab, figures / "fig1_lag_tstats.png",
                             f"Lagged-return predictability, {label} ({start[:4]}-{end[:4]})")

    # Fig. 2 (top, bottom) and the Section 4.1 per-instrument claims --------------
    sharpe = ev.sharpe_by_instrument(strat)
    sharpe.rename("sharpe").to_frame().join(groups.rename("AssetClass")).to_csv(tables / "fig2_sharpe_by_instrument.csv")
    plotting.fig2_sharpe_by_instrument(sharpe.dropna(), groups, figures / "fig2_sharpe_by_instrument.png")
    tests = ev.instrument_significance(strat, passive_strat)
    tests.to_csv(tables / "fig2_instrument_tests.csv")
    if data["volume"] is not None and data["settlement"] is not None:
        inst = load_instrument_config(cfg)
        illiq = _required(f"Fig. 2 illiquidity panel ({label})", ev.illiquidity_rank, data["volume"], data["settlement"],
                          inst["Pointsize"], groups, cfg["illiquidity_snapshot"])
        illiq.to_csv(tables / "fig2_illiquidity.csv")
        plotting.fig2_illiquidity(illiq, figures / "fig2_illiquidity.png", sharpe)
    else:
        print("  [optional input missing] Fig. 2 bottom: rerun `make build` to get daily_volume.parquet")

    # Fig. 3 / Fig. 4 -------------------------------------------------------------
    plotting.fig3_cumulative(div["ALL"], passive["LONG_ALL"], figures / "fig3_cumulative.png",
                             "Diversified TSMOM vs diversified passive long, 40%/sigma sizing (MOP Fig. 3)")
    plotting.fig3_cumulative(ev.scale_to_vol(div["ALL"], FIG3_TARGET_VOL),
                             ev.scale_to_vol(passive["LONG_ALL"], FIG3_TARGET_VOL),
                             figures / "fig3_cumulative_10pct.png",
                             f"Same, both rescaled to {FIG3_TARGET_VOL:.0%} ex-post vol")
    sp, sp_label = market_series(bm, m)
    if sp is not None:
        plotting.fig4_smile(ev.quarterly(div["ALL"]), ev.quarterly(_window(sp, start, end)), figures / "fig4_smile.png",
                            f"Quarterly TSMOM vs {sp_label} return (MOP Fig. 4)")

    # Tables 2, 3, 4 --------------------------------------------------------------
    kh = table2(grid, factors, tables)
    table3(div, m, bm).to_csv(tables / "table3_factor_regressions.csv", index=False)
    t4a, t4b1, t4b2 = table4(strat, passive_strat, div, passive, groups)
    t4a.to_csv(tables / "table4_within_class.csv")
    t4b1.to_csv(tables / "table4_corr_tsmom.csv")
    t4b2.to_csv(tables / "table4_corr_passive.csv")

    # performance, AQR check --------------------------------------------------------
    both = pd.concat([div.add_prefix("TSMOM_"), passive, xsmom.add_prefix("XSMOM_")], axis=1)
    perf = ev.performance_table(both)
    perf.to_csv(tables / "performance_summary.csv")
    both.to_csv(tables / "tsmom_returns.csv")
    # the factors MOP published with the paper come first (1985-2009 only); AQR's updated file second
    cmp_ = pd.concat([aqr_comparison(div, _window(bm[key], start, end) if bm[key] is not None else None).assign(dataset=name)
                      for key, name in (("aqr", "original paper data"), ("aqr_updated", "updated monthly factors"))],
                     ignore_index=True)
    cmp_ = cmp_[["dataset"] + [c for c in cmp_ if c != "dataset"]]
    cmp_.to_csv(tables / "aqr_comparison.csv", index=False)

    # Section 5: Table 5 ----------------------------------------------------------
    t5 = _required(f"Table 5 ({label})", table5, div, xsmom, scaled40, bm, groups, k)
    t5[0].to_csv(tables / "table5a_tsmom_on_xsmom.csv", index=False)
    t5[1].to_csv(tables / "table5b_decomposition.csv", index=False)
    t5[2].to_csv(tables / "table5c_factors_on_tsmom.csv", index=False)

    # Section 6: event study, positions, Table 6, VAR -----------------------------
    ev_ret = ft.event_study(scaled40, k)                        # vol-scaled so no instrument dominates
    ev_ret.to_csv(tables / "fig6a_event_returns.csv")
    ft.event_study(m, k).to_csv(tables / "fig6a_event_returns_raw.csv")   # paper's literal reading
    ev_pos = None
    if cot is not None:
        by_sign = positions.positions_by_sign(cot, m, k)
        by_sign.to_csv(tables / "fig5_positions_by_sign.csv")
        plotting.fig5_positions(by_sign, groups, figures / "fig5_positions.png")
        ev_pos = positions.positions_event_study(cot, m, k)
        ev_pos.to_csv(tables / "fig6b_event_positions.csv")
        rf = bm["ff"]["RF"] if bm["ff"] is not None else None
        t6 = _required(f"Table 6, raw returns ({label})", table6, m, data["nearest"], cot, rf, k)
        t6[0].to_csv(tables / "table6_predictors.csv", index=False)
        t6s = _required(f"Table 6, volatility-scaled returns ({label})", table6, m, data["nearest"], cot, rf, k, S["sigma_m"])
        t6s[0].to_csv(tables / "table6_predictors_scaled.csv", index=False)
        irfs = _required(f"Fig. 7 impulse responses ({label})", _impulse_responses, m, data["nearest"], cot, rf, cfg)
        for name, irf in irfs.items():                          # one file per panel: futures, spot, roll
            irf.to_csv(tables / FIG7_FILES[name])
        plotting.fig7_impulse_responses(irfs, figures / "fig7_impulse_responses.png")
    else:
        print("  [optional input missing] Figs. 5, 6B, 7 and Table 6: no CFTC data (make data downloads it)")
    plotting.fig6_event_study(ev_ret, figures / "fig6_event_study.png", ev_pos)

    # console summary -------------------------------------------------------------
    print(f"\n  instruments in sample: {m.notna().any().sum()}; months: {len(m)}")
    print("  performance (annualised):")
    print(perf.loc[[c for c in perf.index if not c.startswith("XSMOM")], ["ann_return", "ann_vol", "sharpe", "t_mean", "max_drawdown", "n"]]
          .to_string(float_format=lambda x: f"{x:8.3f}"))
    print("\n  Table 2 Panel A alpha t-stats (rows k, cols h):")
    print(kh.pivot(index="k", columns="h", values="t_alpha").round(2).to_string())
    print(f"\n  Fig. 2: {int((tests['t_mean'] > 1.96).sum())} of {len(tests)} instruments significant at 5%; "
          f"alpha vs passive long positive in {(tests['alpha_vs_long'] > 0).mean():.0%}, "
          f"significant in {(tests['t_alpha_vs_long'] > 1.96).mean():.0%}")
    print("\n  Table 4 Panel A (within-class average pairwise correlation):")
    print(t4a.round(2).to_string())
    if not cmp_.empty:
        print("\n  vs AQR TSMOM factors:")
        print(cmp_[["dataset", "series", "corr", "n_months", "ours_sharpe", "aqr_sharpe"]].round(3).to_string(index=False))
    return {"diversified": div, "passive": passive, "grid": grid, "perf": perf, "kh": kh, "aqr": cmp_}


def _impulse_responses(m: pd.DataFrame, nearest: pd.DataFrame | None, cot: pd.DataFrame,
                       rf: pd.Series | None, cfg: dict) -> dict[str, pd.DataFrame]:
    """Fig. 7 panels: futures return; spot change; roll return (the last two need nearest
    settlements and the risk-free rate)."""
    cols = m.columns.intersection(cot.columns)
    dpos = cot[cols].reindex(m.index).diff()
    lags = cfg.get("var_lags", 24)
    out = {"Panel A: futures returns": positions.pooled_var_irf(m[cols], dpos, lags)}
    if nearest is not None and rf is not None:
        spot, roll = positions.spot_and_roll(m[cols], nearest[cols], rf)
        out["Panel B: spot returns"] = positions.pooled_var_irf(spot, dpos, lags)
        out["Panel C: roll returns"] = positions.pooled_var_irf(roll, dpos, lags)
    return out


def aqr_comparison(div: pd.DataFrame, aqr: pd.DataFrame | None) -> pd.DataFrame:
    if aqr is None:
        return pd.DataFrame()
    pairs = {"ALL": "TSMOM"}
    pairs.update({c: f"TSMOM_{CLASS_LABEL[c]}" for c in CLASS_LABEL})
    rows = []
    for ours, theirs in pairs.items():
        if ours not in div or theirs not in aqr:
            continue
        both = pd.concat({"ours": div[ours], "aqr": aqr[theirs]}, axis=1).dropna()
        if both.empty:
            continue
        rows.append({"series": ours, "aqr_column": theirs, "corr": both["ours"].corr(both["aqr"]),
                     "n_months": len(both), "ours_sharpe": ev.performance(both["ours"])["sharpe"],
                     "aqr_sharpe": ev.performance(both["aqr"])["sharpe"],
                     "ours_ann_mean": 12 * both["ours"].mean(), "aqr_ann_mean": 12 * both["aqr"].mean(),
                     "ours_ann_vol": np.sqrt(12) * both["ours"].std(), "aqr_ann_vol": np.sqrt(12) * both["aqr"].std()})
    return pd.DataFrame(rows)
