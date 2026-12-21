"""Step 4 driver: strategies A-D, gross and after costs -> results/extension/strategies/.

One continuous backtest.  Forecasts, volatilities and eligibility are computed on the history
up to `extension.evaluate_through` and nothing later is read, so a gated run cannot contain a
later return.  Results are split by the month the return is realised: 1985-2009 (the paper's
sample) and, once the gate is opened, 2010-2024.

Outputs (tables/ unless noted):
  baseline_check.csv        strategy A against the frozen Step 11 baseline, month by month
  comparison.csv            A-D: return, volatility, Sharpe, drawdown, gross and at each cost multiple
  costs.csv                 annual roll-over, rebalancing and total cost by strategy and multiple
  cost_by_class.csv, cost_by_instrument.csv   who pays the published (1x) costs
  cost_australian_bonds.csv with and without the Australian bond cost-exposure adjustment
  diagnostics.csv           exposure, turnover, forecast size, cap frequency, correlation with A
  regressions.csv           B, C, D on A; C on B; D on C (alpha, Newey-West t, beta, R^2)
  by_asset_class.csv        gross Sharpe of each strategy within each asset class
  stress.csv                returns in months of equity stress (threshold from 1985-2009)
  trend_scores.csv          mean and spread of X(k) by lookback, 1985-2009
  position_events.csv       entries, exits, reversals, zero forecasts, months without a return
  example_brent_1998.csv    a real exit: decision month, return month, first inactive month
  series/                   forecasts, allocated weights, eligibility, monthly returns and costs
  figures/                  Sharpe gross vs net; net cumulative return and drawdown
  ../dashboard.html         one page: performance, risk, costs, drawdowns
"""
from __future__ import annotations

import base64
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

from tsmom import costs
from tsmom import evaluation as ev
from tsmom import features as ft
from tsmom import forecasts as fc
from tsmom.config import load_config, load_instrument_config
from tsmom.paths import PROCESSED_DATA_DIR, RAW_BENCHMARKS_DIR, RESULTS_DIR, ROOT

plt.switch_backend("Agg")

OUT = RESULTS_DIR / "extension" / "strategies"
DASHBOARD = RESULTS_DIR / "extension" / "dashboard.html"
BASELINE_REFERENCE = ROOT / "tests" / "reference" / "step11_tsmom_returns.csv"
AQR_ORIGINAL = RAW_BENCHMARKS_DIR / "Time-Series-Momentum-Original-Paper-Data.xlsx"
CLASSES = ("commodity", "equity", "bond", "currency")
REGRESSIONS = (("B", "A"), ("C", "A"), ("D", "A"), ("C", "B"), ("D", "C"))
PRIMARY_TEST = ("2010-2024", "D", "A")       # the one test named in advance: net D on net A at 1x costs
COLOURS = {"A": "#444444", "B": "#0072B2", "C": "#E69F00", "D": "#009E73"}   # colour-blind safe; one colour per strategy everywhere
CLASS_COLOURS = {"commodity": "#882255", "equity": "#88CCEE", "bond": "#999933", "currency": "#AA4499"}


# --------------------------------------------------------------------- inputs ----
def evaluation_periods(cfg: dict) -> list[tuple[str, str, str]]:
    """(label, start, end) of each sample that ends on or before the gate."""
    s, gate = cfg["sample"], pd.Timestamp(cfg["extension"]["evaluate_through"])
    periods = [(s["replication_start"], s["replication_end"]), (s["extension_start"], s["extension_end"])]
    return [(f"{a[:4]}-{b[:4]}", a, b) for a, b in periods if pd.Timestamp(b) <= gate]


def window(df, start: str, end: str):
    return df.loc[pd.Timestamp(start):pd.Timestamp(end) + pd.offsets.MonthEnd(0)]


def build(cfg: dict) -> dict:
    """Everything that is a function of the history up to the gate: forecasts, weights,
    per-instrument and diversified returns, and the monthly cost series of each strategy."""
    ext, vol, rules, cost_cfg = cfg["extension"], cfg["volatility"], cfg["universe_rules"], cfg["costs"]
    gate = pd.Timestamp(ext["evaluate_through"]) + pd.offsets.MonthEnd(0)
    daily = pd.read_parquet(PROCESSED_DATA_DIR / "daily_returns.parquet").loc[:gate]
    monthly = pd.read_parquet(PROCESSED_DATA_DIR / "monthly_returns.parquet").loc[:gate]
    quote = (pd.read_parquet(PROCESSED_DATA_DIR / "daily_settlement.parquet").loc[:gate]
             .resample("ME").last().reindex(monthly.index))
    groups = load_instrument_config(cfg)["AssetClass"].reindex(monthly.columns)

    sigma_m = ft.month_end_vol(daily, vol["ewma_com_days"], rules["min_daily_returns"]).reindex(monthly.index)
    eligible = ft.eligibility(daily, monthly, rules["min_monthly_returns"], rules["min_daily_returns"])
    decided = fc.decided_positions(monthly, sigma_m, eligible, ext["lookback_months"])
    roll_rate = costs.rates_by_instrument(cost_cfg["rollover_bp_per_year"], groups)
    rebalance_rate = costs.rates_by_instrument(cost_cfg["rebalancing_bp"], groups)

    out = {"daily": daily, "monthly": monthly, "groups": groups, "sigma_m": sigma_m, "eligible": eligible, "decided": decided,
           "scores": {k: fc.trend_score(monthly, sigma_m, k) for k in ext["horizons"]}, "strategies": {}}
    for name, forecast in fc.build_forecasts(monthly, sigma_m, ext).items():
        weights = fc.forecast_weights(forecast, sigma_m, vol["target_annual_vol"], decided)
        alloc = fc.allocated(weights)
        strategy = ft.strategy_returns(weights, monthly)
        s = {"forecast": forecast.where(decided), "weights": weights, "allocated": alloc,
             "strategy": strategy, "gross": ft.diversified(strategy, groups)}
        # costs under three treatments of the Australian bonds; "asx" is the one reported
        for label, kwargs in (("asx", {"month_end_quote": quote, "quoted_as_yield": cost_cfg["quoted_as_yield"]}),
                              ("none", {}),
                              ("fixed", {"fixed_divisors": cost_cfg["fixed_divisors_sensitivity"]})):
            exposure = costs.cost_exposure(alloc, **kwargs)
            s[f"exposure_{label}"] = exposure
            s[f"rollover_{label}"] = costs.charged_to_holding_month(costs.rollover_cost(exposure, roll_rate))
            s[f"rebalancing_{label}"] = costs.charged_to_holding_month(costs.rebalancing_cost(exposure, rebalance_rate))
        s["exposure"], s["rollover"], s["rebalancing"] = s["exposure_asx"], s["rollover_asx"], s["rebalancing_asx"]
        s["cost"] = s["rollover"].sum(axis=1) + s["rebalancing"].sum(axis=1)
        out["strategies"][name] = s
    return out


def net(s: dict, multiple: float, treatment: str = "asx") -> pd.Series:
    cost = s[f"rollover_{treatment}"].sum(axis=1) + s[f"rebalancing_{treatment}"].sum(axis=1)
    return costs.net_returns(s["gross"]["ALL"], cost, multiple)


# ----------------------------------------------------------------- statistics ----
def alpha_regression(y: pd.Series, x: pd.Series, lags: int) -> dict:
    """y = alpha + beta x + e by OLS with Newey-West standard errors (`lags` monthly lags).
    alpha_monthly is the intercept; alpha_annualized and its 95% interval are 12 times the
    monthly values.  t-statistics, the two-sided p-value and the interval use the Newey-West
    standard error and normal critical values."""
    df = pd.concat([y.rename("y"), x.rename("x")], axis=1).dropna()
    fit = sm.OLS(df["y"], sm.add_constant(df["x"])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    low, high = fit.conf_int().loc["const"]
    return {"alpha_monthly": fit.params["const"], "alpha_annualized": 12 * fit.params["const"],
            "alpha_ci_low_annualized": 12 * low, "alpha_ci_high_annualized": 12 * high,
            "t_alpha_nw": fit.tvalues["const"], "p_alpha": fit.pvalues["const"], "beta": fit.params["x"],
            "t_beta_nw": fit.tvalues["x"], "r2": fit.rsquared, "n": int(fit.nobs)}


def comparison_table(B: dict, periods, scenarios) -> pd.DataFrame:
    rows = []
    for label, start, end in periods:
        base = {m: ev.performance(window(net(B["strategies"]["A"], m), start, end))["sharpe"] for m in scenarios}
        for name, s in B["strategies"].items():
            for m in scenarios:
                p = ev.performance(window(net(s, m), start, end))
                rows.append({"period": label, "strategy": name, "label": fc.LABELS[name], "cost_multiple": m,
                             "ann_return": p["ann_return"], "ann_vol": p["ann_vol"], "sharpe": p["sharpe"],
                             "max_drawdown": p["max_drawdown"], "sharpe_minus_A": p["sharpe"] - base[m],
                             "months": int(p["n"])})
    return pd.DataFrame(rows)


def cost_table(B: dict, periods, scenarios) -> pd.DataFrame:
    """Annualised cost drag (12 x the monthly mean), split into roll-over and rebalancing."""
    rows = []
    for label, start, end in periods:
        for name, s in B["strategies"].items():
            roll = 12 * window(s["rollover"].sum(axis=1), start, end).mean()
            reb = 12 * window(s["rebalancing"].sum(axis=1), start, end).mean()
            for m in scenarios:
                rows.append({"period": label, "strategy": name, "cost_multiple": m, "rollover_ann": m * roll,
                             "rebalancing_ann": m * reb, "total_ann": m * (roll + reb)})
    return pd.DataFrame(rows)


def cost_contributions(B: dict, periods) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Published (1x) annual cost by instrument and by asset class, with each one's share."""
    rows = []
    for label, start, end in periods:
        for name, s in B["strategies"].items():
            roll = 12 * window(s["rollover"], start, end).mean()
            reb = 12 * window(s["rebalancing"], start, end).mean()
            exposure = window(s["exposure"].shift(1), start, end).abs().mean()
            total = (roll + reb).sum()
            for inst in roll.index:
                rows.append({"period": label, "strategy": name, "instrument": inst, "asset_class": B["groups"][inst],
                             "mean_abs_exposure": exposure[inst], "rollover_ann": roll[inst],
                             "rebalancing_ann": reb[inst], "total_ann": roll[inst] + reb[inst],
                             "share_of_cost": (roll[inst] + reb[inst]) / total})
    by_inst = pd.DataFrame(rows)
    by_class = (by_inst.groupby(["period", "strategy", "asset_class"], sort=False)
                [["mean_abs_exposure", "rollover_ann", "rebalancing_ann", "total_ann", "share_of_cost"]].sum().reset_index())
    return by_inst.sort_values(["period", "strategy", "total_ann"], ascending=[True, True, False]), by_class


def australian_sensitivity(B: dict, periods, lags: int) -> pd.DataFrame:
    """The published (1x) cost and net result under three treatments of the two Australian
    bond futures: true notional from the ASX formula (reported), no adjustment, and the two
    constants first proposed."""
    names = {"asx": "ASX pricing formula (reported)", "none": "no adjustment", "fixed": "fixed divisors 2.9 and 8.5"}
    rows = []
    for label, start, end in periods:
        for treatment, text in names.items():
            a = window(net(B["strategies"]["A"], 1, treatment), start, end)
            for name, s in B["strategies"].items():
                r = window(net(s, 1, treatment), start, end)
                cost = window(s["gross"]["ALL"], start, end) - r
                au = 12 * window(s[f"rollover_{treatment}"] + s[f"rebalancing_{treatment}"], start, end)[["AUS3", "AUS10"]].mean().sum()
                row = {"period": label, "treatment": text, "strategy": name, "total_cost_ann": 12 * cost.mean(),
                       "australian_bonds_cost_ann": au, "net_sharpe": ev.performance(r)["sharpe"],
                       "net_sharpe_minus_A": ev.performance(r)["sharpe"] - ev.performance(a)["sharpe"]}
                if name != "A":
                    reg = alpha_regression(r, a, lags)
                    row.update({"alpha_on_A_annualized": reg["alpha_annualized"], "t_alpha_on_A_nw": reg["t_alpha_nw"]})
                rows.append(row)
    return pd.DataFrame(rows)


def diagnostics_table(B: dict, periods, cfg: dict) -> pd.DataFrame:
    """Per strategy: how large and how active the positions are.  Everything decided at the
    end of month t is reported in month t+1, the month it is held."""
    caps = {"A": 1.0, "B": cfg["extension"]["cap_low"], "C": cfg["extension"]["cap_high"], "D": cfg["extension"]["cap_high"]}
    rows = []
    for label, start, end in periods:
        gross_a = window(B["strategies"]["A"]["gross"]["ALL"], start, end)
        for name, s in B["strategies"].items():
            f = window(s["forecast"].shift(1), start, end).stack()
            gross = window(s["gross"]["ALL"], start, end)
            turnover = (s["exposure"] - s["exposure"].shift(1, fill_value=0.0)).abs().sum(axis=1).shift(1)
            p = ev.performance(gross)
            rows.append({
                "period": label, "strategy": name, "ann_vol": p["ann_vol"], "max_drawdown": p["max_drawdown"],
                "max_drawdown_at_vol_of_A": ev.performance(ev.scale_to_vol(gross, gross_a.std() * np.sqrt(12)))["max_drawdown"],
                "corr_with_A": gross.corr(gross_a),
                "mean_abs_forecast": f.abs().mean(), "share_long": (f > 0).mean(), "share_short": (f < 0).mean(),
                "share_at_upper_cap": (f >= caps[name]).mean() if name != "A" else np.nan,      # A has no cap
                "share_at_lower_cap": (f <= -caps[name]).mean() if name != "A" else np.nan,
                "mean_gross_exposure": window(s["allocated"].shift(1).abs().sum(axis=1), start, end).mean(),
                "mean_cost_exposure": window(s["exposure"].shift(1).abs().sum(axis=1), start, end).mean(),
                "monthly_turnover": window(turnover, start, end).mean(),
                "mean_positions": window(s["allocated"].shift(1).notna().sum(axis=1), start, end).mean()})
    return pd.DataFrame(rows)


def regression_table(B: dict, periods, lags: int, main: float, primary: tuple[str, str, str]) -> pd.DataFrame:
    """Each strategy pair, gross and net.  `primary` = (period, dependent, regressor) marks the
    one test named in advance (on net returns); every other row is secondary."""
    rows = []
    for label, start, end in periods:
        for costs_label, m in (("gross", 0), (f"net {main:g}x", main)):
            r = {name: window(net(s, m), start, end) for name, s in B["strategies"].items()}
            for y, x in REGRESSIONS:
                rows.append({"period": label, "returns": costs_label, "dependent": y, "regressor": x,
                             "primary_test": (label, y, x) == primary and m == main,
                             **alpha_regression(r[y], r[x], lags)})
    return pd.DataFrame(rows)


def forecast_distribution(B: dict, periods) -> pd.DataFrame:
    """Where the forecasts held in each period lie: mean, spread and percentiles."""
    rows = []
    for label, start, end in periods:
        for name, s in B["strategies"].items():
            f = window(s["forecast"].shift(1), start, end).stack()
            rows.append({"period": label, "strategy": name, "n": len(f), "mean": f.mean(), "std": f.std(),
                         "mean_abs": f.abs().mean(), **{f"p{q:02d}": f.quantile(q / 100) for q in (1, 5, 25, 50, 75, 95, 99)}})
    return pd.DataFrame(rows)


def strategy_correlations(B: dict, periods, main: float) -> pd.DataFrame:
    """Correlation of monthly returns between the four strategies, gross and net."""
    rows = []
    for label, start, end in periods:
        for costs_label, m in (("gross", 0), (f"net {main:g}x", main)):
            corr = pd.DataFrame({name: window(net(s, m), start, end) for name, s in B["strategies"].items()}).corr()
            rows += [{"period": label, "returns": costs_label, "strategy": name, **corr.loc[name]} for name in corr.index]
    return pd.DataFrame(rows)


def asset_class_table(B: dict, periods) -> pd.DataFrame:
    rows = []
    for label, start, end in periods:
        for name, s in B["strategies"].items():
            for g in ("ALL", *CLASSES):
                p = ev.performance(window(s["gross"][g], start, end))
                rows.append({"period": label, "strategy": name, "asset_class": g, "ann_return": p["ann_return"],
                             "ann_vol": p["ann_vol"], "sharpe": p["sharpe"]})
    return pd.DataFrame(rows)


def stress_table(B: dict, periods, market: pd.Series, quantile: float, main: float) -> pd.DataFrame:
    """Equity stress: months when the global equity excess return is at or below its
    `quantile` of the first period.  The same cutoff is applied to every period."""
    threshold = window(market, periods[0][1], periods[0][2]).quantile(quantile)
    rows = []
    for label, start, end in periods:
        mkt = window(market, start, end)
        for state, mask in (("stress", mkt <= threshold), ("other", mkt > threshold)):
            row = {"period": label, "state": state, "threshold": threshold, "months": int(mask.sum()),
                   "equity_mean_monthly": mkt[mask].mean()}
            for name, s in B["strategies"].items():
                row[f"{name}_gross_mean_monthly"] = window(net(s, 0), start, end).reindex(mkt.index)[mask].mean()
                row[f"{name}_net_mean_monthly"] = window(net(s, main), start, end).reindex(mkt.index)[mask].mean()
            rows.append(row)
    return pd.DataFrame(rows)


def trend_score_table(B: dict, start: str, end: str) -> pd.DataFrame:
    """Is X(k) on the scale the caps assume?  Pooled over decided positions held in the period."""
    rows = []
    for k, x in B["scores"].items():
        v = window(x.where(B["decided"]).shift(1), start, end).stack()
        rows.append({"lookback_months": k, "mean": v.mean(), "std": v.std(), "mean_abs": v.abs().mean(),
                     "share_above_1": (v > 1).mean(), "share_below_minus_1": (v < -1).mean(),
                     "share_above_2": (v > 2).mean(), "share_below_minus_2": (v < -2).mean(), "n": len(v)})
    return pd.DataFrame(rows)


def position_events(B: dict, periods) -> pd.DataFrame:
    """Counts that keep three things apart: no position (not in S_t), a position of size zero
    (forecast exactly 0, still in S_t), and a position whose instrument then has no return."""
    rows = []
    for label, start, end in periods:
        for name, s in B["strategies"].items():
            held = window(s["allocated"].shift(1), start, end)
            before = window(s["allocated"].shift(2), start, end)
            f = window(s["forecast"].shift(1), start, end)
            rows.append({"period": label, "strategy": name, "positions_held": int(held.notna().sum().sum()),
                         "entries": int((held.notna() & before.isna()).sum().sum()),
                         "exits": int((held.isna() & before.notna()).sum().sum()),
                         "sign_reversals": int((np.sign(held) * np.sign(before) < 0).sum().sum()),
                         "zero_forecasts": int((f == 0).sum().sum()),
                         "held_without_a_return": int((held.notna() & window(B["monthly"], start, end).isna()).sum().sum())})
    return pd.DataFrame(rows)


def brent_example(B: dict) -> pd.DataFrame:
    """A real exit under strategy A.  The position decided at the end of May 1998 is held in
    June, when Brent has no return (it earns zero and stays in S_t).  No position is decided
    at the end of June, so the exit trade is charged to July, the first inactive month."""
    a, months = B["strategies"]["A"], pd.date_range("1998-04-30", "1998-08-31", freq="ME")
    months = months.intersection(B["monthly"].index)
    return pd.DataFrame({"brent_return": B["monthly"]["BRENT"], "position_decided_at_month_end": B["decided"]["BRENT"],
                         "allocated_weight_held": a["allocated"]["BRENT"].shift(1),
                         "contribution_to_portfolio_return": a["allocated"]["BRENT"].shift(1) * B["monthly"]["BRENT"].fillna(0.0),
                         "rollover_cost_charged": a["rollover"]["BRENT"],
                         "rebalancing_cost_charged": a["rebalancing"]["BRENT"]}).loc[months].rename_axis("return_month")


def baseline_check(B: dict, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Strategy A through the extension code against the frozen Step 11 monthly returns."""
    s = cfg["sample"]
    ref = pd.read_csv(BASELINE_REFERENCE, index_col=0, parse_dates=True, float_precision="round_trip")["TSMOM_ALL"]
    ours = window(B["strategies"]["A"]["gross"]["ALL"], s["replication_start"], s["replication_end"])
    months = pd.DataFrame({"frozen_step11": ref, "strategy_A": ours})
    months["abs_diff"] = (months["strategy_A"] - months["frozen_step11"]).abs()
    frozen_w = ft.tsmom_weights(B["monthly"], B["sigma_m"], cfg["signal"]["lookback_months"], 1,
                                cfg["volatility"]["target_annual_vol"], B["eligible"])
    p = ev.performance(ours)
    summary = {"months_compared": int(months["abs_diff"].notna().sum()), "max_abs_diff": months["abs_diff"].max(),
               "months_not_identical": int((months["abs_diff"] > 0).sum()),
               "months_missing_on_either_side": int(months[["frozen_step11", "strategy_A"]].isna().any(axis=1).sum()),
               "position_cells_differing": int((frozen_w.notna() != B["strategies"]["A"]["weights"].notna()).sum().sum()),
               "ann_return": p["ann_return"], "ann_vol": p["ann_vol"], "sharpe": p["sharpe"], "max_drawdown": p["max_drawdown"]}
    if AQR_ORIGINAL.exists():
        summary["corr_with_aqr_original"] = ours.corr(ev.load_aqr_tsmom(AQR_ORIGINAL)["TSMOM"].reindex(ours.index))
    return pd.Series(summary).rename("value").to_frame(), months


# -------------------------------------------------------------------- figures ----
def fig_sharpe(comparison: pd.DataFrame, main: float) -> plt.Figure:
    """Sharpe of A-D before and after the published costs, one panel per period on one common
    axis.  The short black lines mark the net Sharpe at the other cost multiples."""
    periods = list(dict.fromkeys(comparison["period"]))
    low, high = min(comparison["sharpe"].min(), 0.0), max(comparison["sharpe"].max(), 0.0)
    span = high - low
    fig, axes = plt.subplots(1, len(periods), figsize=(7.2 if len(periods) == 1 else 5.8 * len(periods), 4.6),
                             sharey=True, squeeze=False)
    for ax, period in zip(axes[0], periods):
        d = comparison[comparison["period"] == period]
        names = list(dict.fromkeys(d["strategy"]))
        x = np.arange(len(names))
        sharpe = {m: d[d["cost_multiple"] == m].set_index("strategy")["sharpe"].reindex(names) for m in sorted(set(d["cost_multiple"]))}
        colours = [COLOURS[n] for n in names]
        ax.bar(x - 0.2, sharpe[0], 0.4, color=colours, alpha=0.45, label="gross")
        ax.bar(x + 0.2, sharpe[main], 0.4, color=colours, label=f"net of {main:g}x published costs")
        for m in set(sharpe) - {0, main}:
            ax.hlines(sharpe[m], x + 0.06, x + 0.34, color="k", lw=1.2)
            ax.annotate(f"{m:g}x", (x[-1] + 0.37, sharpe[m].iloc[-1]), fontsize=7, va="center")
        for xi, name in enumerate(names):
            marks = [sharpe[m][name] for m in sharpe]                    # the net label clears every scenario mark
            for dx, value, far in ((-0.2, sharpe[0][name], sharpe[0][name]),
                                   (0.2, sharpe[main][name], max(marks) if sharpe[main][name] >= 0 else min(marks))):
                up = value >= 0
                ax.annotate(f"{value:.2f}", (xi + dx, far + 0.015 * span * (1 if up else -1)), ha="center",
                            va="bottom" if up else "top", fontsize=8)
        ax.set_xticks(x, [f"{n}\n" + fc.LABELS[n].replace(" strength, ", "\nstrength, ") for n in names], fontsize=8)
        ax.axhline(0, color="k", lw=0.6)
        ax.set_xlim(-0.6, len(names) - 0.25)
        ax.set_title(period, fontsize=10)
        ax.grid(axis="y", alpha=0.3)
    axes[0][0].set_ylim(low - (0.12 * span if low < 0 else 0), high + 0.22 * span)   # one range: every period and scenario
    axes[0][0].set_ylabel("annualised Sharpe ratio")
    handles, labels = axes[0][-1].get_legend_handles_labels()
    others = ", ".join(f"{m:g}x" for m in sorted(set(comparison["cost_multiple"]) - {0, main}))
    handles.append(plt.Line2D([], [], color="k", lw=1.2))
    axes[0][-1].legend(handles, [*labels, f"net at {others} costs"], fontsize=8, frameon=False, loc="upper right")
    fig.suptitle("Sharpe ratio of strategies A-D, gross and net of transaction costs")
    fig.tight_layout()
    return fig


def fig_cumulative(B: dict, start: str, end: str, main: float, drawdown_floor: float | None = None) -> plt.Figure:
    """Net cumulative return (log scale) and drawdown of A-D over one period.  Wealth starts
    at 1 at the end of the month before the period."""
    r = pd.DataFrame({name: window(net(s, main), start, end) for name, s in B["strategies"].items()}).dropna()
    origin = pd.DataFrame(1.0, index=[r.index[0] - pd.offsets.MonthEnd(1)], columns=r.columns)
    level = pd.concat([origin, (1 + r).cumprod()])
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(9, 6), sharex=True, height_ratios=[2, 1])
    for name in r:
        top.plot(level.index, level[name], color=COLOURS[name], lw=1.4,
                 label=f"{name}  {fc.LABELS[name]}  (volatility {r[name].std() * np.sqrt(12):.1%})")
        dd = pd.concat([origin[name] - 1, ev.drawdowns(r[name])])
        bottom.plot(dd.index, dd, color=COLOURS[name], lw=1.0)
    top.set_yscale("log")
    wide = level.max().max() / level.min().min() > 10                    # over a decade: label 1, 2, 5, 10, 20, ...
    top.yaxis.set_major_formatter(lambda v, _: f"{v:g}")
    top.yaxis.set_minor_formatter(lambda v, _: f"{v:g}" if not wide or f"{v:e}"[0] in "25" else "")
    top.set_ylabel("growth of 1 (log scale)")
    top.set_title(f"Cumulative return net of {main:g}x published costs, {start[:4]}-{end[:4]} "
                  "(the strategies run at different volatility)", fontsize=10)
    top.legend(fontsize=8, frameon=False)
    bottom.set_ylabel("drawdown from peak")
    bottom.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    if drawdown_floor is not None:
        bottom.set_ylim(drawdown_floor, 0.01)
    for ax in (top, bottom):
        ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def fig_cost_by_class(by_class: pd.DataFrame) -> plt.Figure:
    periods = list(dict.fromkeys(by_class["period"]))
    fig, axes = plt.subplots(1, len(periods), figsize=(5.2 * len(periods), 3.6), sharey=True, squeeze=False)
    for ax, period in zip(axes[0], periods):
        d = by_class[by_class["period"] == period].pivot(index="strategy", columns="asset_class", values="total_ann")
        bottom = np.zeros(len(d))
        for g in CLASSES:
            ax.bar(d.index, d[g] * 100, bottom=bottom, color=CLASS_COLOURS[g], label=g)
            bottom += d[g].values * 100
        ax.set_title(period)
        ax.grid(axis="y", alpha=0.3)
    axes[0][0].set_ylabel("cost, % of portfolio value per year")
    axes[0][0].legend(fontsize=8, frameon=False)
    fig.suptitle("Transaction costs at 1x published rates, by asset class")
    fig.tight_layout()
    return fig


# ------------------------------------------------------------------- dashboard ----
def write_dashboard(tables: dict[str, pd.DataFrame], figures: list[Path], cfg: dict, out: Path) -> Path:
    """One self-contained page: the main tables and the figures, embedded."""
    main = cfg["costs"]["main_scenario"]
    c, k = tables["comparison"], tables["costs"]
    perf = c[c["cost_multiple"].isin([0, main])].assign(returns=lambda d: np.where(d["cost_multiple"] == 0, "gross", f"net {main:g}x"))
    perf = perf[["period", "strategy", "label", "returns", "ann_return", "ann_vol", "sharpe", "max_drawdown", "sharpe_minus_A"]]
    cost = k[k["cost_multiple"] == main].drop(columns="cost_multiple")
    risk = tables["diagnostics"][["period", "strategy", "ann_vol", "max_drawdown", "max_drawdown_at_vol_of_A",
                                  "corr_with_A", "mean_abs_forecast", "mean_gross_exposure", "monthly_turnover"]]
    def table(df, percent):
        """An HTML table with plain-word headers; `percent` columns as %, other numbers to 2 decimals."""
        names = {"ann_return": "return / year", "ann_vol": "volatility", "sharpe": "Sharpe", "max_drawdown": "max drawdown",
                 "sharpe_minus_A": "Sharpe minus A", "rollover_ann": "roll-over / year", "rebalancing_ann": "rebalancing / year",
                 "total_ann": "total cost / year", "max_drawdown_at_vol_of_A": "max drawdown at A's volatility",
                 "corr_with_A": "correlation with A", "mean_abs_forecast": "mean |forecast|",
                 "mean_gross_exposure": "gross exposure (x portfolio)", "monthly_turnover": "turnover / month (x portfolio)"}
        names.update({"alpha_annualized": "alpha / year", "alpha_ci_low_annualized": "95% low", "alpha_ci_high_annualized": "95% high",
                      "t_alpha_nw": "t (Newey-West)", "p_alpha": "p-value", "primary_test": "primary test", "r2": "R²",
                      "n": "months", "corr_with_tsmom": "correlation with TSMOM"})
        return df.rename(columns=names).to_html(index=False, float_format="{:.2f}".format,
                                                formatters={names[c]: "{:.2%}".format for c in percent})

    reg = tables["regressions"][["period", "returns", "dependent", "regressor", "primary_test", "alpha_annualized",
                                 "alpha_ci_low_annualized", "alpha_ci_high_annualized", "t_alpha_nw", "p_alpha", "beta", "r2", "n"]]

    intro = (f"<h1>Time series momentum: strategies A-D</h1><p>Evaluated through "
             f"{cfg['extension']['evaluate_through'][:7]}. Costs: Baltas and Kosowski, Table V. "
             f"Net figures use {main:g}x the published costs. The strategies run at different volatility: "
             f"compare Sharpe ratios, not returns or drawdowns.</p>")
    parts = [intro, "<h2>Performance, gross and net</h2>", table(perf, ["ann_return", "ann_vol", "max_drawdown"]),
             "<h2>Costs per year</h2>", table(cost, ["rollover_ann", "rebalancing_ann", "total_ann"]),
             "<h2>Risk and exposure (gross)</h2>", table(risk, ["ann_vol", "max_drawdown", "max_drawdown_at_vol_of_A"]),
             "<h2>Strategy regressions (Newey-West, 4 lags)</h2>",
             table(reg, ["alpha_annualized", "alpha_ci_low_annualized", "alpha_ci_high_annualized"])]
    if "tsmom_vs_xsmom" in tables:
        bench = tables["tsmom_vs_xsmom"].drop(columns="months")
        parts += ["<h2>Original strategy and its benchmarks (gross)</h2>", table(bench, ["ann_return", "ann_vol", "max_drawdown"])]
    if "aqr_benchmark_by_period" in tables:
        aqr = tables["aqr_benchmark_by_period"].rename(columns={"monthly_correlation": "correlation of the two", "matched_months": "months"})
        note = ("<p>External benchmark check, added after the 2010-2024 results had been seen. AQR's factor uses a closely related "
                "method on overlapping markets. Descriptive only: it is not a pre-specified test and changes no other result. "
                "In the rolling figure (S2) consecutive 60-month windows share 59 months; the first window that lies wholly "
                "after 2009 ends in December 2014.</p>")
        parts += ["<h2>Supplementary: strategy A and AQR's updated TSMOM factor (gross)</h2>", table(aqr, ["ann_return", "ann_vol"]), note]
    where = ("<h2>Figures</h2><p>Figures 1 to 10 are the main set; S1 and S2 are supplementary. Each is also in "
             "<code>results/extension/exhibits</code> as PNG and PDF, with its numbers in <code>exhibits/data</code>.</p>")
    parts.append(where)
    for path in figures:
        data = base64.b64encode(path.read_bytes()).decode()
        parts.append(f'<h3>{path.stem.replace("_", " ")}</h3><img src="data:image/png;base64,{data}" style="max-width:100%">')
    style = ("<style>body{font-family:sans-serif;max-width:1100px;margin:auto;padding:1em}"
             "table{border-collapse:collapse;font-size:13px}td,th{border:1px solid #ccc;padding:3px 8px;text-align:right}"
             "h2{margin-top:1.4em}</style>")
    out.write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>TSMOM extension</title>{style}</head>"
                   f"<body>{''.join(parts)}</body></html>", encoding="utf-8")
    return out


# ---------------------------------------------------------------------- driver ----
def run_extension(cfg: dict | None = None) -> dict:
    cfg = cfg or load_config()
    ext, cost_cfg = cfg["extension"], cfg["costs"]
    scenarios, main, lags = cost_cfg["scenarios"], cost_cfg["main_scenario"], ext["newey_west_lags"]
    periods = evaluation_periods(cfg)
    tab, ser = OUT / "tables", OUT / "series"
    for d in (tab, ser):
        d.mkdir(parents=True, exist_ok=True)
    print(f"--- extension, strategies A-D: evaluated through {ext['evaluate_through']}; periods {[p[0] for p in periods]}")
    B = build(cfg)

    check, months = baseline_check(B, cfg)
    by_inst, by_class = cost_contributions(B, periods)
    tables = {"baseline_check": check, "comparison": comparison_table(B, periods, scenarios),
              "costs": cost_table(B, periods, scenarios), "cost_by_class": by_class, "cost_by_instrument": by_inst,
              "cost_australian_bonds": australian_sensitivity(B, periods, lags),
              "diagnostics": diagnostics_table(B, periods, cfg),
              "regressions": regression_table(B, periods, lags, main, PRIMARY_TEST),
              "forecast_distribution": forecast_distribution(B, periods),
              "strategy_correlations": strategy_correlations(B, periods, main),
              "by_asset_class": asset_class_table(B, periods),
              "trend_scores": trend_score_table(B, periods[0][1], periods[0][2]),
              "position_events": position_events(B, periods), "example_brent_1998": brent_example(B)}
    market = ev.load_index_regressors().get("MKT_WORLD")
    if market is not None:
        tables["stress"] = stress_table(B, periods, market.loc[:B["monthly"].index[-1]], ext["stress_quantile"], main)
    for name, t in tables.items():
        t.to_csv(tab / f"{name}.csv", index=name in ("baseline_check", "example_brent_1998"))
    months.to_csv(tab / "baseline_check_months.csv")

    first, last = periods[0][1], periods[-1][2]
    returns = pd.DataFrame({f"{name}_x{m:g}": net(s, m) for name, s in B["strategies"].items() for m in scenarios})
    window(returns, first, last).to_csv(ser / "returns.csv")
    window(pd.DataFrame({f"{name}_{part}": s[part].sum(axis=1) for name, s in B["strategies"].items()
                         for part in ("rollover", "rebalancing")}), first, last).to_csv(ser / "costs_monthly.csv")
    B["eligible"].to_csv(ser / "eligibility.csv")
    B["decided"].to_csv(ser / "positions_decided.csv")
    for name, s in B["strategies"].items():
        s["forecast"].to_csv(ser / f"forecast_{name}.csv")
        s["allocated"].to_csv(ser / f"allocated_weight_{name}.csv")

    c = tables["comparison"]
    print("\n  strategy A against the frozen Step 11 baseline:")
    print(check.to_string(header=False))
    print(f"\n  A-D, gross and net of {main:g}x published costs:")
    print(c[c["cost_multiple"].isin([0, main])].drop(columns=["label", "months"]).to_string(index=False, float_format=lambda v: f"{v:8.4f}"))
    k = tables["costs"]
    print("\n  published (1x) costs per year:")
    print(k[k["cost_multiple"] == main].to_string(index=False, float_format=lambda v: f"{v:8.4%}"))
    return {"build": B, "tables": tables}
