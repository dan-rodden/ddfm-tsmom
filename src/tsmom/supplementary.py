"""Step 4, supplementary diagnostics -> results/extension/supplementary/.

Post-Gate-2 additions (specification, Section 9.3).  They were specified after the 2010-2024
results had been seen, while the presentation was being prepared.  They are descriptive: none
is a pre-specified test, none replaces the primary test (net D on net A), and none changes a
strategy, forecast, position, cost, period or any file outside this folder.  Everything is
computed from objects the extension already builds or from tables already on disk.

  asset_class_contributions_monthly.csv   strategy A, gross: allocated weight at t-1 times the
                                          return in t, summed within each asset class
  asset_class_contributions.csv           annualised contribution by period, change, shares
  asset_class_contributions_reconciliation.csv   contributions against the portfolio return
  figS3_asset_class_contributions         the grouped bar chart of the summary (PNG, PDF)
  mean_return_tests.csv                   A-D net of 1x costs: is the mean monthly return zero?
  replication_cumulative_wealth.csv       the two lines of Fig. 3 (40%/sigma sizing), 1985-2009
  replication_cumulative_wealth_vol_matched.csv   the same, both rescaled to 10% ex-post volatility
  drawdowns_net_<period>.csv              monthly drawdown of A-D net of 1x costs (Fig. 6, lower panel)
  drawdown_summary.csv                    peak, trough, depth and recovery of each maximum drawdown
  speculator_positions_summary.csv        Fig. 5 counted: instruments with larger net speculator
                                          positions after positive than after negative 12-month returns
  figS4_drawdowns_net_<period>            the drawdown files as charts (PNG, PDF)
  figS5_growth_of_1_1985-2009             replication_cumulative_wealth.csv as a chart, log scale
  figS6_speculator_positions              fig6b_event_positions.csv of both periods side by side
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

from tsmom import evaluation as ev
from tsmom import exhibits as xh
from tsmom import extension as ex
from tsmom import features as ft
from tsmom import forecasts as fc
from tsmom import positions
from tsmom.config import load_config
from tsmom.paths import EXTENSION_TABLES, REPLICATION_TABLES, RESULTS_DIR
from tsmom.pipeline import FIG3_TARGET_VOL

OUT = RESULTS_DIR / "extension" / "supplementary"
CLASS_NAMES = {"commodity": "Commodities", "equity": "Equity indices", "bond": "Government bonds",
               "currency": "Currencies", "total": "Total portfolio"}
FIGURE = "figS3_asset_class_contributions"


# ------------------------------------------- 1. asset-class contributions ----
def contributions_by_class(B: dict, strategy: str = "A") -> pd.DataFrame:
    """Each asset class's part of the diversified gross return of one strategy, by return month.

    An instrument's contribution in month t is its allocated weight decided at the end of
    month t-1 (the position divided by S_{t-1}, the number of positions decided that month)
    times its return in t: ft.strategy_returns applied to the allocated weights, so the timing
    and the treatment of a return that goes missing after the decision are the extension's own.
    Summed over all instruments this is the portfolio return; summed within a class it is that
    class's contribution.  It is not the return of a portfolio that trades the class alone
    (by_asset_class.csv), which divides by the number of instruments in the class."""
    s = B["strategies"][strategy]
    by_instrument = ft.strategy_returns(s["allocated"], B["monthly"])
    out = pd.DataFrame({c: by_instrument.loc[:, B["groups"] == c].sum(axis=1) for c in ex.CLASSES})
    out["total"] = out.sum(axis=1)
    out["portfolio_gross_return"] = s["gross"]["ALL"]
    out["reconciliation_error"] = out["total"] - out["portfolio_gross_return"]
    return out.where(out["portfolio_gross_return"].notna())


def contribution_summary(monthly: pd.DataFrame, periods) -> pd.DataFrame:
    """Annualised contribution (12 x the mean monthly contribution, as ev.performance annualises
    a return) by period, in per cent; its change between the first and last period in percentage
    points; each class's share of that change; and its share of the period's total return.
    Shares are plain ratios: a class that lost money has a negative share and the others then
    add to more than 100%."""
    rows = ["commodity", "equity", "bond", "currency", "total"]
    ann = pd.DataFrame({label: 12 * ex.window(monthly[rows], start, end).mean() for label, start, end in periods})
    out = pd.DataFrame({"asset_class": [CLASS_NAMES[r] for r in rows]}, index=rows)
    for label in ann:
        out[f"contribution_{label}_pct"] = 100 * ann[label]
    if len(ann.columns) > 1:
        first, last = ann.columns[0], ann.columns[-1]
        out["change_pp"] = 100 * (ann[last] - ann[first])
        out["share_of_decline_pct"] = 100 * (ann[first] - ann[last]) / (ann.loc["total", first] - ann.loc["total", last])
    for label in ann:
        out[f"share_of_return_{label}_pct"] = 100 * ann[label] / ann.loc["total", label]
    return out.rename_axis("key").reset_index()


def contribution_reconciliation(monthly: pd.DataFrame, periods) -> pd.DataFrame:
    rows = []
    for label, start, end in periods:
        m = ex.window(monthly, start, end)
        classes, portfolio = 12 * m[list(ex.CLASSES)].mean().sum(), 12 * m["portfolio_gross_return"].mean()
        rows.append({"period": label, "months": len(m), "max_abs_monthly_error": m["reconciliation_error"].abs().max(),
                     "sum_of_class_contributions_ann": classes, "portfolio_gross_return_ann": portfolio,
                     "annualized_error": classes - portfolio})
    return pd.DataFrame(rows)


def fig_contributions(summary: pd.DataFrame) -> plt.Figure:
    cols = [c for c in summary.columns if c.startswith("contribution_")]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    x, width = np.arange(len(summary)), 0.8 / len(cols)
    low, high = summary[cols].min().min(), summary[cols].max().max()
    limits = xh.padded(low, high)
    for j, col in enumerate(cols):
        at = x + (j - (len(cols) - 1) / 2) * width
        ax.bar(at, summary[col], width, color=xh.PERIOD_COLOURS[j], label=col.split("_")[1])
        xh.label_bars(ax, at, summary[col], limits[1] - limits[0], fmt="{:.2f}%")
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xticks(x, summary["asset_class"])
    ax.set_ylim(*limits)
    ax.set_ylabel("annualised gross return contribution (%)")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}%")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(frameon=False)
    ax.set_title("Strategy A before costs: contribution of each asset class to the portfolio return")
    fig.tight_layout()
    return fig


# ------------------------------------------------ 2. mean-return tests ----
def mean_return_test(r: pd.Series, lags: int) -> dict:
    """H0: the expected monthly return is zero.  r = mu + e by OLS on a constant with
    Newey-West standard errors, called exactly as ex.alpha_regression calls it: Bartlett
    kernel, `lags` monthly lags, no small-sample correction, normal critical values."""
    r = r.dropna()
    fit = sm.OLS(r, np.ones(len(r))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    low, high = fit.conf_int().iloc[0]
    return {"mean_monthly": fit.params.iloc[0], "nw_se_monthly": fit.bse.iloc[0], "t_nw": fit.tvalues.iloc[0],
            "p_value": fit.pvalues.iloc[0], "ci_low_annualized": 12 * low, "ci_high_annualized": 12 * high, "n": int(fit.nobs)}


def mean_return_table(B: dict, periods, main: float, lags: int) -> pd.DataFrame:
    rows = []
    for label, start, end in periods:
        for name, s in B["strategies"].items():
            r = ex.window(ex.net(s, main), start, end)
            p = ev.performance(r)
            rows.append({"period": label, "strategy": name, "label": fc.LABELS[name], "cost_multiple": main,
                         "ann_return": p["ann_return"], "ann_vol": p["ann_vol"], "sharpe": p["sharpe"],
                         "max_drawdown": p["max_drawdown"], **mean_return_test(r, lags), "nw_lags": lags})
    return pd.DataFrame(rows)


# ------------------------------------- 3. cumulative wealth of Fig. 3 ----
def replication_wealth(tables: Path = REPLICATION_TABLES) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The two lines of each Fig. 3 file, computed as plotting.fig3_cumulative computes them
    from the saved gross monthly returns: wealth is 1 before the first return, so the first
    row is 1 + the first month's return.  First frame: both series at the 40%/sigma position
    size (fig3_cumulative.png).  Second: each rescaled to the same ex-post volatility
    (fig3_cumulative_10pct.png)."""
    r = pd.read_csv(tables / "tsmom_returns.csv", index_col=0, parse_dates=True, float_precision="round_trip")

    def wealth(tsmom: pd.Series, passive: pd.Series) -> pd.DataFrame:
        df = pd.concat({"tsmom_wealth": tsmom, "passive_long_wealth": passive}, axis=1).dropna()
        return (1 + df).cumprod().rename_axis("month").reset_index()

    return (wealth(r["TSMOM_ALL"], r["LONG_ALL"]),
            wealth(ev.scale_to_vol(r["TSMOM_ALL"], FIG3_TARGET_VOL), ev.scale_to_vol(r["LONG_ALL"], FIG3_TARGET_VOL)))


# ------------------------------------------------------- 4. drawdowns ----
def net_returns(B: dict, start: str, end: str, main: float) -> pd.DataFrame:
    """The returns ex.fig_cumulative draws: A-D net of `main` x costs over one period."""
    return pd.DataFrame({name: ex.window(ex.net(s, main), start, end) for name, s in B["strategies"].items()}).dropna()


def drawdown_series(returns: pd.DataFrame) -> pd.DataFrame:
    """ev.drawdowns of each column: loss from the running peak of wealth, wealth 1 before the
    first return.  The figure also draws a zero at the month-end before the period."""
    return returns.apply(ev.drawdowns)


def drawdown_episode(r: pd.Series) -> dict:
    """The maximum drawdown of one series: the month wealth stood at the peak it fell from,
    the month of the trough, the depth, and the first later month at or above that peak (none
    if wealth had not recovered by the end of the series).  A peak dated one month before the
    first return is the starting wealth of 1."""
    r = r.dropna()
    level, dd = (1 + r).cumprod(), ev.drawdowns(r)
    trough = dd.idxmin()
    before = level.loc[:trough]
    peak = max(before.max(), 1.0)
    at_peak = before.index[before >= peak]
    recovered = level.loc[trough:].index[level.loc[trough:] >= peak]
    return {"peak_month": at_peak[-1] if len(at_peak) else r.index[0] - pd.offsets.MonthEnd(1), "trough_month": trough,
            "max_drawdown": dd.min(), "recovery_month": recovered[0] if len(recovered) else pd.NaT,
            "recovered_by_period_end": bool(len(recovered))}


# ------------------------------------------ 5. speculator positions ----
def speculator_summary(by_sign: pd.DataFrame, cot: pd.DataFrame | None = None) -> dict:
    """Fig. 5 counted.  by_sign is fig5_positions_by_sign.csv: per instrument, the average
    de-meaned net speculator position in months after a positive and after a negative past
    12-month return.  An instrument counts only if it has both averages.  cot, the month-end
    positions of the same period, gives the date coverage."""
    both = by_sign.dropna(subset=["positive", "negative"])
    higher, lower = both["positive"] > both["negative"], both["positive"] < both["negative"]
    out = {"instruments_with_positions": len(by_sign), "instruments_with_both_groups": len(both),
           "higher_after_positive": int(higher.sum()), "higher_after_negative": int(lower.sum()),
           "ties": int((~higher & ~lower).sum()),
           "pct_higher_after_positive": 100 * higher.mean() if len(both) else np.nan,
           "exceptions": ", ".join(both.index[~higher])}
    if cot is not None:
        have = cot[by_sign.index.intersection(cot.columns)].dropna(how="all")
        out.update({"cftc_first_month": have.index[0].strftime("%Y-%m"), "cftc_last_month": have.index[-1].strftime("%Y-%m"),
                    "cftc_months": len(have)})
    return out


# ------------------------------------- charts of series that already exist ----
def fig_drawdowns(dd: pd.DataFrame, label: str) -> plt.Figure:
    """The drawdown file of one period as a chart; the legend carries each maximum."""
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for name in dd:
        ax.plot(dd.index, 100 * dd[name], color=ex.COLOURS[name], lw=1.4, label=f"{name}  {fc.LABELS[name]}  (max {100 * dd[name].min():.1f}%)")
    ax.axhline(0, color="k", lw=0.6)
    ax.set_ylabel("drawdown from the previous peak (%)")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}%")
    ax.grid(alpha=0.3)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncols=2, fontsize=8.5)
    ax.set_title(f"Monthly drawdown net of 1x costs, {label}")
    fig.tight_layout()
    return fig


def fig_growth(wealth: pd.DataFrame, label: str) -> plt.Figure:
    """replication_cumulative_wealth.csv on a log scale: growth of 1 before costs."""
    w = wealth.set_index("month")
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for col, name, colour, style in (("tsmom_wealth", "Time series momentum", "#0072B2", "-"), ("passive_long_wealth", "Passive long", "0.35", "--")):
        ax.plot(w.index, w[col], color=colour, ls=style, lw=1.6, label=f"{name}  (ends at {w[col].iloc[-1]:.2f})")
    ax.set_yscale("log")
    ticks = [t for t in (1, 2, 5, 10, 20, 50, 100) if w.min().min() / 1.5 <= t <= w.max().max() * 1.5]
    ax.set_yticks(ticks, [f"{t:g}" for t in ticks])
    ax.minorticks_off()
    ax.set_ylabel("value of 1 invested (log scale)")
    ax.grid(alpha=0.3)
    ax.legend(frameon=False, loc="upper left")
    ax.set_title(f"Growth of 1 before costs, {label}: both sized at 40% / sigma per position")
    fig.tight_layout()
    return fig


def fig_positions(events: dict) -> plt.Figure:
    """Fig. 6 Panel B of each period: average net speculator position (share of open interest)
    in event time, after a positive and after a negative past 12-month return."""
    fig, axes = plt.subplots(1, len(events), figsize=(5 * len(events), 4.2), sharey=True, squeeze=False)
    for ax, (label, e) in zip(axes[0], events.items()):
        ax.plot(e.index, 100 * e["positive"], color="#0072B2", lw=1.6, label="after a positive 12-month return")
        ax.plot(e.index, 100 * e["negative"], color="#CC3311", lw=1.6, label="after a negative 12-month return")
        ax.axvline(0, color="k", lw=0.6, ls=":")
        ax.set_title(label)
        ax.set_xlabel("months from the end of the 12-month look-back")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}%")
        ax.grid(alpha=0.3)
    axes[0][0].set_ylabel("net speculator position (% of open interest)")
    axes[0][0].legend(frameon=False, loc="upper right", fontsize=8)
    fig.suptitle("Average net speculator position around the signal date")
    fig.tight_layout()
    return fig


# -------------------------------------------------------------- driver ----
def save_figure(fig: plt.Figure, stem: str) -> Path:
    """PNG (200 dpi) and a PDF without a creation date, as exhibits.save writes them."""
    fig.savefig(OUT / f"{stem}.png", dpi=200)
    fig.savefig(OUT / f"{stem}.pdf", metadata={"CreationDate": None})
    plt.close(fig)
    return OUT / f"{stem}.png"


def run_supplementary(cfg: dict | None = None, B: dict | None = None) -> dict:
    cfg = cfg or load_config()
    B = B or ex.build(cfg)
    periods, main, lags = ex.evaluation_periods(cfg), cfg["costs"]["main_scenario"], cfg["extension"]["newey_west_lags"]
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"--- supplementary diagnostics (added after Gate 2; descriptive): periods {[p[0] for p in periods]} -> {OUT}")

    monthly = ex.window(contributions_by_class(B), periods[0][1], periods[-1][2])
    summary = contribution_summary(monthly, periods)
    tables = {"asset_class_contributions_monthly": monthly.rename_axis("month").reset_index(),
              "asset_class_contributions": summary,
              "asset_class_contributions_reconciliation": contribution_reconciliation(monthly, periods),
              "mean_return_tests": mean_return_table(B, periods, main, lags)}
    save_figure(fig_contributions(summary), FIGURE)

    if (REPLICATION_TABLES / "tsmom_returns.csv").exists():
        tables["replication_cumulative_wealth"], tables["replication_cumulative_wealth_vol_matched"] = replication_wealth()
        save_figure(fig_growth(tables["replication_cumulative_wealth"], periods[0][0]), f"figS5_growth_of_1_{periods[0][0]}")

    episodes = []
    for label, start, end in periods:
        r = net_returns(B, start, end, main)
        tables[f"drawdowns_net_{label}"] = drawdown_series(r).rename_axis("month").reset_index()
        save_figure(fig_drawdowns(drawdown_series(r), label), f"figS4_drawdowns_net_{label}")
        episodes += [{"period": label, "strategy": name, "cost_multiple": main, **drawdown_episode(r[name])} for name in r]
    tables["drawdown_summary"] = pd.DataFrame(episodes)

    folders = {label: (folder, start, end) for (label, start, end), folder in zip(periods, (REPLICATION_TABLES, EXTENSION_TABLES))
               if (folder / "fig5_positions_by_sign.csv").exists()}
    if folders:
        cot = positions.net_speculator_monthly(cfg)
        tables["speculator_positions_summary"] = pd.DataFrame(
            [{"period": label, **speculator_summary(pd.read_csv(folder / "fig5_positions_by_sign.csv", index_col=0),
                                                    ex.window(cot, start, end))}
             for label, (folder, start, end) in folders.items()])
        events = {f"{tables['speculator_positions_summary'].set_index('period').loc[label, 'cftc_first_month'][:4]}-{end[:4]}":
                  pd.read_csv(folder / "fig6b_event_positions.csv", index_col=0) for label, (folder, start, end) in folders.items()}
        save_figure(fig_positions(events), "figS6_speculator_positions")
    else:
        print("  [optional input missing] speculator positions summary: no fig5_positions_by_sign.csv (no CFTC data)")

    for name, t in tables.items():
        t.to_csv(OUT / f"{name}.csv", index=False)
    print(summary.drop(columns="key").to_string(index=False, float_format=lambda v: f"{v:8.2f}"))
    print(tables["asset_class_contributions_reconciliation"].to_string(index=False))
    print(tables["mean_return_tests"].drop(columns=["label", "cost_multiple", "nw_lags"]).to_string(index=False, float_format=lambda v: f"{v:8.4f}"))
    print(tables["drawdown_summary"].to_string(index=False))
    if "speculator_positions_summary" in tables:
        print(tables["speculator_positions_summary"].to_string(index=False))
    return tables
