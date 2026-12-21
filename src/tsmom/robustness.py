"""Step 4, diagnostics: do the paper's findings persist beyond its sample?

Secondary analyses, kept apart from the extension's primary test (net D on net A).  Nothing
here chooses a parameter.  Every number comes from the replication's own functions
(`pipeline.build_strategies`, `models.factor_regression`, `models.kh_grid_alphas`) applied
to each evaluated period, so the 1985-2009 column reproduces the frozen replication tables
and the 2010-2024 column, once the gate is open, is the same calculation on later months.

All regressions are on GROSS returns: the factors and cross-sectional momentum carry no
costs.  Each regression uses the months in which all of its own regressors exist; no
factor is forward-filled and a short factor never shortens another regression.

Outputs -> results/extension/robustness/:
  benchmark_coverage.csv     first and last date of every benchmark, months available per period
  factor_exposures.csv       A-D on (3A) market, SMB, HML, UMD; (3B) market, value and momentum
                             everywhere; (5A) cross-sectional momentum on the same instruments
  reverse_regressions.csv    Table 5C: XSMOM, UMD, HML, SMB on TSMOM
  tsmom_vs_xsmom.csv         TSMOM, XSMOM and the passive long side by side
  paper_findings.csv         Figs. 1-4, Tables 2 and 4 summarised from the replication outputs
  market_conditions.csv      Table 3 Panel C by period (smile, TED, VIX, sentiment level)
  table1_by_period.csv       Table 1: full-history coverage and per-period statistics, kept apart
  aqr_benchmark_by_period.csv, aqr_rolling_sharpe.csv
                             supplementary: strategy A against AQR's updated monthly TSMOM factor
  summary_by_period.csv      one consolidated table for the original strategy
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from tsmom import evaluation as ev
from tsmom import extension as ex
from tsmom import models, pipeline
from tsmom.config import load_config
from tsmom.paths import EXTENSION_TABLES, REPLICATION_TABLES, RESULTS_DIR

OUT = RESULTS_DIR / "extension" / "robustness"
MODELS = {"3A": "market, SMB, HML, UMD", "3B": "market, value everywhere, momentum everywhere",
          "5A": "cross-sectional momentum, same instruments"}
SHORT_LAGS, LONG_LAGS = range(1, 13), range(13, 61)


# -------------------------------------------------------------------- inputs ----
def factor_sets(bm: dict, xsmom: pd.Series) -> dict[str, pd.DataFrame]:
    """The regressors of Table 3 Panels A and B and Table 5 Panel A, exactly as the
    replication builds them: MKT is the AQR global equity market excess return."""
    market = bm["factors"][["MKT"]]
    return {"3A": pd.concat([market, bm["ff"][["SMB", "HML", "UMD"]]], axis=1),
            "3B": pd.concat([market, bm["vme"][["VAL_EVERYWHERE", "MOM_EVERYWHERE"]]], axis=1),
            "5A": xsmom.rename("XSMOM_ALL").to_frame()}


def benchmark_coverage(bm: dict, cfg: dict) -> pd.DataFrame:
    """First and last observation of every benchmark and the number of months it covers in
    each sample period.  Dates only, so both periods are listed whatever the gate."""
    s = cfg["sample"]
    spans = (("months_1985_2009", s["replication_start"], s["replication_end"]),
             ("months_2010_2024", s["extension_start"], s["extension_end"]))
    series = {}
    for key, label in (("ff", "Ken French"), ("idx", "index regressor"), ("vme", "AQR value and momentum everywhere"),
                       ("aqr", "AQR TSMOM, original paper data"), ("aqr_updated", "AQR TSMOM, updated"),
                       ("sentiment", "Baker-Wurgler sentiment")):
        if bm.get(key) is not None:
            series.update({f"{label}: {c}": bm[key][c] for c in bm[key]})
    for key, label in (("vix", "VIX (daily)"), ("ted", "TED spread (daily)")):
        if bm.get(key) is not None:
            series[label] = bm[key]
    rows = []
    for name, x in series.items():
        x = x.dropna()
        months = x.resample("ME").count()
        row = {"series": name, "first": x.index[0].date(), "last": x.index[-1].date()}
        for col, start, end in spans:
            row[col] = int((ex.window(months, start, end) > 0).sum())
        rows.append(row)
    out = pd.DataFrame(rows)
    out["of_300"], out["of_180"] = 300, 180
    return out[["series", "first", "last", "months_1985_2009", "of_300", "months_2010_2024", "of_180"]]


# --------------------------------------------------------------- regressions ----
def factor_exposures(returns: dict[str, pd.Series], sets: dict[str, pd.DataFrame], periods, lags: int) -> pd.DataFrame:
    """Each strategy's gross monthly return on each factor set.  alpha_monthly is the
    regression intercept; alpha_annualized is 12 times it.  t_alpha is the OLS t-statistic
    (as in the replication's Table 3) and t_alpha_nw the Newey-West one."""
    rows = []
    for label, start, end in periods:
        for name, r in returns.items():
            for model, factors in sets.items():
                fit = models.factor_regression(ex.window(r, start, end), factors, nw_lags=lags)
                rows.append({"period": label, "strategy": name, "returns": "gross", "model": model,
                             "regressors": MODELS[model], **with_interval(fit)})
    return pd.DataFrame(rows)


def with_interval(fit: dict) -> dict:
    """A `models.factor_regression` result with the alpha labelled monthly and annualized, and
    the Newey-West 95% interval and two-sided p-value (normal critical values) added."""
    fit = dict(fit)
    alpha, t = fit.pop("alpha"), fit["t_alpha_nw"]
    half = norm.ppf(0.975) * abs(alpha / t)
    return {"alpha_monthly": alpha, "alpha_annualized": 12 * alpha, "alpha_ci_low_annualized": 12 * (alpha - half),
            "alpha_ci_high_annualized": 12 * (alpha + half), "p_alpha_nw": 2 * norm.sf(abs(t)), **fit}


def reverse_regressions(tsmom: pd.Series, xsmom: pd.Series, ff: pd.DataFrame, periods, lags: int) -> pd.DataFrame:
    """Table 5 Panel C: does TSMOM explain cross-sectional momentum and the stock factors?"""
    x = tsmom.rename("TSMOM_ALL").to_frame()
    dependents = {"XSMOM_ALL": xsmom, "UMD": ff["UMD"], "HML": ff["HML"], "SMB": ff["SMB"]}
    rows = []
    for label, start, end in periods:
        for name, y in dependents.items():
            fit = models.factor_regression(ex.window(y, start, end), ex.window(x, start, end), nw_lags=lags)
            rows.append({"period": label, "dependent": name, "regressor": "TSMOM_ALL (gross)", **with_interval(fit)})
    return pd.DataFrame(rows)


def tsmom_vs_xsmom(tsmom: pd.Series, xsmom: pd.Series, passive: pd.Series, periods) -> pd.DataFrame:
    rows = []
    for label, start, end in periods:
        base = ex.window(tsmom, start, end)
        for name, r in (("TSMOM (strategy A)", tsmom), ("XSMOM, same instruments", xsmom), ("passive long", passive)):
            r = ex.window(r, start, end)
            p = ev.performance(r)
            rows.append({"period": label, "series": name, "returns": "gross", "ann_return": p["ann_return"],
                         "ann_vol": p["ann_vol"], "sharpe": p["sharpe"], "max_drawdown": p["max_drawdown"],
                         "corr_with_tsmom": r.corr(base), "months": int(p["n"])})
    return pd.DataFrame(rows)


# ------------------------------------------- the paper's exhibits, summarised ----
def paper_findings(tables: Path) -> pd.Series:
    """The headline of each exhibit, read from one folder of `pipeline.run_sample` outputs."""
    out = {}
    lags = pd.read_csv(tables / "fig1_lag_tstats.csv").query("panel == 'ALL'")
    for spec in ("size", "sign"):
        t = lags[lags["spec"] == spec].set_index("h")["t"]
        out[f"Fig. 1 {spec}: mean t-stat, lags 1-12"] = t.reindex(SHORT_LAGS).mean()
        out[f"Fig. 1 {spec}: positive lags of 1-12"] = int((t.reindex(SHORT_LAGS) > 0).sum())
        out[f"Fig. 1 {spec}: lags of 1-12 with t > 1.96"] = int((t.reindex(SHORT_LAGS) > 1.96).sum())
        out[f"Fig. 1 {spec}: mean t-stat, lags 13-60"] = t.reindex(LONG_LAGS).mean()
    inst = pd.read_csv(tables / "fig2_instrument_tests.csv", index_col=0).dropna(subset=["sharpe"])
    out["Fig. 2: instruments with a strategy"] = len(inst)
    out["Fig. 2: share with positive Sharpe"] = (inst["sharpe"] > 0).mean()
    out["Fig. 2: median instrument Sharpe"] = inst["sharpe"].median()
    out["Fig. 2: instruments with t > 1.96"] = int((inst["t_mean"] > 1.96).sum())
    out["Fig. 2: share with positive alpha vs passive long"] = (inst["alpha_vs_long"] > 0).mean()
    perf = pd.read_csv(tables / "performance_summary.csv", index_col=0)
    r = pd.read_csv(tables / "tsmom_returns.csv", index_col=0)
    out["Fig. 3: TSMOM Sharpe"] = perf.loc["TSMOM_ALL", "sharpe"]
    out["Fig. 3: passive long Sharpe"] = perf.loc["LONG_ALL", "sharpe"]
    out["Fig. 3: correlation, TSMOM and passive long"] = r["TSMOM_ALL"].corr(r["LONG_ALL"])
    t3 = pd.read_csv(tables / "table3_factor_regressions.csv")
    t3 = t3[t3["strategy"] == "TSMOM_ALL"]
    for label, panel in (("Fig. 4: quarterly TSMOM on the S&P 500 return and its square", "C1: smile vs S&P"),
                         ("Table 3C: quarterly TSMOM on the global equity market return and its square", "C1: smile vs MKT")):
        smile = t3[t3["panel"].str.startswith(panel)].iloc[0]
        out[f"{label}, coefficient on the square"] = smile["b_mkt2"]
        out[f"{label}, t-stat on the square"] = smile["t_mkt2"]
        out[f"{label}, quarters"] = int(smile["n"])
    grid = pd.read_csv(tables / "table2_ALL_long.csv")
    main = grid[(grid["k"] == 12) & (grid["h"] == 1)].iloc[0]
    out["Table 2: (12,1) alpha, annualized"] = main["alpha_ann"]
    out["Table 2: (12,1) alpha t-stat"] = main["t_alpha"]
    short = grid[(grid["k"] <= 12) & (grid["h"] <= 12)]
    out[f"Table 2: cells with t > 1.96, of the {len(short)} with k, h <= 12"] = int((short["t_alpha"] > 1.96).sum())
    out[f"Table 2: cells with t > 1.96, of all {len(grid)}"] = int((grid["t_alpha"] > 1.96).sum())
    within = pd.read_csv(tables / "table4_within_class.csv", index_col=0)
    out["Table 4A: mean within-class correlation, TSMOM"] = within.loc["TSMOM strategies"].mean()
    out["Table 4A: mean within-class correlation, passive long"] = within.loc["Passive long positions"].mean()
    for label, name in (("TSMOM", "table4_corr_tsmom.csv"), ("passive long", "table4_corr_passive.csv")):
        c = pd.read_csv(tables / name, index_col=0).values
        out[f"Table 4B: mean correlation across classes, {label}"] = c[np.triu_indices_from(c, 1)].mean()
    return pd.Series(out)


def market_conditions(folders: dict[str, Path]) -> pd.DataFrame:
    """Table 3 Panel C for the diversified strategy, by period: the smile on the global equity
    market and on the S&P 500, and the TED, VIX and sentiment-level rows, each with its number
    of quarters.  The "change in sentiment" row is left out: it differences a series its
    authors say must not be differenced."""
    frames = []
    for label, folder in folders.items():
        t3 = pd.read_csv(folder / "table3_factor_regressions.csv")
        c = t3[t3["panel"].str.startswith("C") & (t3["strategy"].isna() | (t3["strategy"] == "TSMOM_ALL"))]
        c = c[~c["panel"].str.contains("change in sentiment")]
        frames.append(c.assign(period=label, dependent="TSMOM_ALL, quarterly, gross"))
    out = pd.concat(frames).dropna(axis=1, how="all").drop(columns=["freq", "strategy", "variable"], errors="ignore")
    return out[["period", "panel", "dependent", "n", *[c for c in out.columns if c not in ("period", "panel", "dependent", "n")]]]


def table1_by_period(monthly: pd.DataFrame, groups: pd.Series, periods) -> pd.DataFrame:
    """Table 1 with coverage and statistics kept apart: each instrument's full history
    (first and last month with a return, months), then mean and volatility of its excess
    return within each period, from the months it has in that period."""
    full = pipeline.table1(monthly, groups, None)
    out = full[["AssetClass"]].rename(columns={"AssetClass": "asset_class"})
    out["full_history_first_month"], out["full_history_last_month"] = full["start"], full["end"]
    out["full_history_months"] = full["n_months"]
    for label, start, end in periods:
        t = pipeline.table1(ex.window(monthly, start, end), groups, None).reindex(out.index)
        out[f"{label}_months"], out[f"{label}_ann_mean"], out[f"{label}_ann_vol"] = t["n_months"], t["ann_mean"], t["ann_vol"]
    return out.rename_axis("instrument")


# ------------------------------------------- external benchmark (supplementary) ----
ROLLING_MONTHS = 60


def rolling_sharpe(r: pd.Series, months: int = ROLLING_MONTHS) -> pd.Series:
    """Trailing annualised Sharpe ratio of monthly excess returns: sqrt(12) x mean / sample
    standard deviation (ddof = 1) of the last `months` returns, month t included.  A window
    with any month missing gives no value; nothing is filled or smoothed."""
    window = r.rolling(months, min_periods=months)
    return np.sqrt(12) * window.mean() / window.std(ddof=1)


def aqr_benchmark(tsmom: pd.Series, aqr: pd.Series, periods) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Strategy A (gross) against AQR's updated monthly TSMOM factor, an external build of the
    same strategy on overlapping markets.  Both are excess returns, so no risk-free rate is
    subtracted.  Returns the period table (on the months both series have) and the rolling
    60-month Sharpe ratios over the continuous history of the evaluated periods; the rolling
    calculation is not restarted at a period boundary."""
    both = pd.DataFrame({"strategy_A_gross": tsmom, "aqr_updated_tsmom": aqr})
    both = ex.window(both, periods[0][1], periods[-1][2])
    rows = []
    for label, start, end in periods:
        matched = ex.window(both, start, end).dropna()
        for name, text in (("strategy_A_gross", "strategy A, gross (ours)"), ("aqr_updated_tsmom", "AQR updated monthly TSMOM factor")):
            r = matched[name]
            rows.append({"period": label, "series": text, "ann_return": 12 * r.mean(), "ann_vol": np.sqrt(12) * r.std(ddof=1),
                         "sharpe": np.sqrt(12) * r.mean() / r.std(ddof=1),
                         "monthly_correlation": matched["strategy_A_gross"].corr(matched["aqr_updated_tsmom"]),
                         "matched_months": len(matched)})
    rolling = both.apply(rolling_sharpe).dropna(how="all").rename_axis("window_end_month").reset_index()
    rolling.insert(1, "window_months", ROLLING_MONTHS)
    return pd.DataFrame(rows), rolling


# -------------------------------------------------------------- consolidated ----
def summary_by_period(B: dict, S: dict, bm: dict, exposures: pd.DataFrame, comparison: pd.DataFrame,
                      periods, cfg: dict) -> pd.DataFrame:
    """One column per period for the original strategy (A).  Row names say whether a number
    is gross or net and whether an alpha is monthly or annualized."""
    main = cfg["costs"]["main_scenario"]
    a = B["strategies"]["A"]
    cols = {}
    for label, start, end in periods:
        sharpe = ev.sharpe_by_instrument(ex.window(S["strategy"], start, end)).dropna()
        grid = models.kh_grid_alphas({(12, 1): ex.window(S["grid"][(12, 1)]["ALL"], start, end)}, bm["factors"]).iloc[0]
        rows = {"months": len(ex.window(a["gross"]["ALL"], start, end).dropna()),
                "Sharpe, gross": ev.performance(ex.window(ex.net(a, 0), start, end))["sharpe"],
                f"Sharpe, net of {main:g}x costs": ev.performance(ex.window(ex.net(a, main), start, end))["sharpe"],
                f"transaction costs at {main:g}x, annualized": 12 * ex.window(a["cost"], start, end).mean() * main,
                "instruments with a strategy": len(sharpe),
                "share of instruments with positive Sharpe (gross)": (sharpe > 0).mean(),
                "(12,1) alpha on the paper's six factors, annualized (gross)": grid["alpha_ann"],
                "(12,1) alpha on the paper's six factors, monthly (gross)": grid["alpha_ann"] / 12,
                "(12,1) alpha t-stat": grid["t_alpha"]}
        fits = exposures[(exposures["period"] == label) & (exposures["strategy"] == "A")].set_index("model")
        for model, text in (("3A", "market, SMB, HML, UMD"), ("3B", "market, value and momentum everywhere"),
                            ("5A", "cross-sectional momentum")):
            rows[f"alpha after {text}, annualized (gross)"] = fits.loc[model, "alpha_annualized"]
            rows[f"alpha after {text}, monthly (gross)"] = fits.loc[model, "alpha_monthly"]
            rows[f"alpha after {text}, t-stat (OLS)"] = fits.loc[model, "t_alpha"]
            rows[f"alpha after {text}, t-stat (Newey-West)"] = fits.loc[model, "t_alpha_nw"]
            rows[f"alpha after {text}, months"] = int(fits.loc[model, "n"])
        bench = comparison[comparison["period"] == label].set_index("series")
        rows["passive long Sharpe (gross)"] = bench.loc["passive long", "sharpe"]
        rows["XSMOM Sharpe (gross)"] = bench.loc["XSMOM, same instruments", "sharpe"]
        rows["correlation of TSMOM with XSMOM (gross)"] = bench.loc["XSMOM, same instruments", "corr_with_tsmom"]
        cols[label] = rows
    return pd.DataFrame(cols).rename_axis("original strategy (A)")


# ---------------------------------------------------------------------- driver ----
def run_robustness(cfg: dict | None = None, B: dict | None = None) -> dict:
    cfg = cfg or load_config()
    B = B or ex.build(cfg)
    periods, lags = ex.evaluation_periods(cfg), cfg["extension"]["newey_west_lags"]
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"--- robustness of the paper's findings (diagnostic): periods {[p[0] for p in periods]}")
    bm = pipeline.load_benchmarks()
    S = pipeline.build_strategies(B["daily"], B["monthly"], cfg)           # the replication's own series, cut at the gate
    tsmom, xsmom, passive = S["diversified"]["ALL"], S["xsmom"]["ALL"], S["passive"]["LONG_ALL"]

    exposures = factor_exposures({name: s["gross"]["ALL"] for name, s in B["strategies"].items()},
                                 factor_sets(bm, xsmom), periods, lags)
    comparison = tsmom_vs_xsmom(tsmom, xsmom, passive, periods)
    tables = {"benchmark_coverage": benchmark_coverage(bm, cfg), "factor_exposures": exposures,
              "reverse_regressions": reverse_regressions(tsmom, xsmom, bm["ff"], periods, lags),
              "tsmom_vs_xsmom": comparison,
              "summary_by_period": summary_by_period(B, S, bm, exposures, comparison, periods, cfg),
              "table1_by_period": table1_by_period(B["monthly"], B["groups"], periods)}
    if bm["aqr_updated"] is not None:
        tables["aqr_benchmark_by_period"], tables["aqr_rolling_sharpe"] = aqr_benchmark(tsmom, bm["aqr_updated"]["TSMOM"], periods)
    folders = {label: folder for (label, _, _), folder in zip(periods, (REPLICATION_TABLES, EXTENSION_TABLES))
               if (folder / "table2_ALL_long.csv").exists()}
    if folders:
        tables["paper_findings"] = pd.DataFrame({label: paper_findings(f) for label, f in folders.items()}).rename_axis("exhibit: measure")
        tables["market_conditions"] = market_conditions(folders)
    for name, t in tables.items():
        t.to_csv(OUT / f"{name}.csv", index=name in ("summary_by_period", "paper_findings", "table1_by_period"))
    print(tables["summary_by_period"].to_string(float_format=lambda v: f"{v:10.4f}"))
    return tables
