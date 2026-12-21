"""Step 4, figures: the comparison exhibits -> results/extension/exhibits/.

Ten figures that put the two sample periods side by side.  Each is drawn from a table that
is already on disk (or from the monthly return series) and is saved as a PNG, a vector PDF
and, under data/, the exact numbers it shows.  Nothing is computed here beyond selecting
and arranging; panels that are compared share one axis.

  fig01  return predictability by lag (Fig. 1 of the paper), both specifications
  fig02  Sharpe ratio of each instrument's own strategy (Fig. 2), by asset class
  fig03  Table 2 alpha t-statistics, lookback x holding period
  fig04  original TSMOM, cross-sectional momentum and passive long
  fig05  strategies A-D, gross and net Sharpe with the cost multiples
  fig06  cumulative net return and drawdown of A-D, one file per period
  fig07  roll-over and rebalancing cost by strategy
  fig08  net Sharpe by cost multiple
  fig09  annualised alpha of A-D on each factor set, with 95% intervals
  fig10  Sharpe of A-D within each asset class
  figS1  transaction cost by asset class (supplementary)
  figS2  rolling 60-month Sharpe of strategy A and of AQR's updated TSMOM factor (supplementary)
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from tsmom import evaluation as ev
from tsmom import extension as ex
from tsmom import forecasts as fc
from tsmom.paths import EXTENSION_TABLES, REPLICATION_TABLES, RESULTS_DIR

OUT = RESULTS_DIR / "extension" / "exhibits"
PERIOD_COLOURS = ("#332288", "#DDCC77")                  # first and second sample period
CLASS_LABELS = {"commodity": "commodities", "equity": "equity indices", "bond": "government bonds", "currency": "currencies"}
SPEC_LABELS = {"size": "lagged excess return (volatility-scaled)", "sign": "sign of lagged excess return"}
MODEL_LABELS = {"3A": "market, SMB, HML, UMD", "3B": "market, value and\nmomentum everywhere", "5A": "cross-sectional momentum"}

plt.rcParams.update({"figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
                     "font.size": 9, "axes.titlesize": 10, "axes.spines.top": False, "axes.spines.right": False})


def save(fig: plt.Figure, stem: str, data: pd.DataFrame | None = None) -> Path:
    """PNG (200 dpi), vector PDF and the plotted numbers as CSV.  The PDF carries no creation
    date, so a rebuild gives the same bytes."""
    (OUT / "data").mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{stem}.png", dpi=200)
    fig.savefig(OUT / f"{stem}.pdf", metadata={"CreationDate": None})
    plt.close(fig)
    if data is not None:
        data.to_csv(OUT / "data" / f"{stem}.csv", index=False)
    return OUT / f"{stem}.png"


def panels(n: int, width: float, height: float, **kwargs):
    fig, axes = plt.subplots(1, n, figsize=(width * n if n > 1 else width * 1.25, height), squeeze=False, **kwargs)
    return fig, axes[0]


def label_bars(ax, xs, values, span: float, fmt: str = "{:.2f}", size: int = 8) -> None:
    for x, v in zip(xs, values):
        if np.isfinite(v):
            ax.annotate(fmt.format(v), (x, v + 0.012 * span * (1 if v >= 0 else -1)), ha="center",
                        va="bottom" if v >= 0 else "top", fontsize=size)


def padded(low: float, high: float, below: float = 0.10, above: float = 0.12) -> tuple[float, float]:
    """Axis limits that include zero and leave room for the value labels."""
    low, high = min(low, 0.0), max(high, 0.0)
    span = high - low
    return low - (below * span if low < 0 else 0.0), high + above * span


# ------------------------------------------------------- the paper's exhibits ----
def fig01_predictability(lags: pd.DataFrame) -> plt.Figure:
    periods = list(dict.fromkeys(lags["period"]))
    fig, axes = plt.subplots(2, len(periods), figsize=(5.6 * len(periods) if len(periods) > 1 else 7.0, 5.8),
                             sharex=True, sharey=True, squeeze=False)
    for i, (spec, text) in enumerate(SPEC_LABELS.items()):
        for j, period in enumerate(periods):
            d = lags[(lags["period"] == period) & (lags["spec"] == spec)]
            ax = axes[i][j]
            ax.bar(d["h"], d["t"], width=0.8, color=PERIOD_COLOURS[j])
            for level in (-1.96, 1.96):
                ax.axhline(level, color="0.4", lw=0.7, ls="--")
            ax.axhline(0, color="k", lw=0.6)
            ax.set_title(f"{period}: {text}", fontsize=9)
            ax.grid(axis="y", alpha=0.3)
            if i == 1:
                ax.set_xlabel("lag (months)")
        axes[i][0].set_ylabel("t-statistic")
    axes[0][0].set_xlim(0, 61)
    fig.suptitle("Predictability of monthly excess returns by lag: pooled regression across all instruments\n"
                 "(standard errors clustered by month; dashed lines at ±1.96)", fontsize=10)
    fig.tight_layout()
    return fig


def fig02_instrument_sharpe(sharpe: pd.DataFrame) -> plt.Figure:
    periods = list(dict.fromkeys(sharpe["period"]))
    order = (sharpe.drop_duplicates("instrument").assign(rank=lambda d: d["asset_class"].map({c: i for i, c in enumerate(ex.CLASSES)}))
             .sort_values(["rank", "instrument"]))
    names, x = order["instrument"].tolist(), np.arange(len(order))
    colours = order["asset_class"].map(ex.CLASS_COLOURS).tolist()
    fig, axes = plt.subplots(len(periods), 1, figsize=(11.5, 3.3 * len(periods) + 0.9), sharex=True, sharey=True, squeeze=False)
    for ax, period in zip(axes[:, 0], periods):
        values = sharpe[sharpe["period"] == period].set_index("instrument")["sharpe"].reindex(names)
        ax.bar(x, values, color=colours, width=0.8)
        ax.axhline(0, color="k", lw=0.6)
        ax.set_title(f"{period}: {int((values > 0).sum())} of {int(values.notna().sum())} instruments positive", fontsize=9)
        ax.set_ylabel("annualised Sharpe ratio (gross)")
        ax.grid(axis="y", alpha=0.3)
    axes[-1, 0].set_xticks(x, names, rotation=90, fontsize=6.5)
    low, high = padded(sharpe["sharpe"].min(), sharpe["sharpe"].max(), above=0.22)       # room for the legend
    axes[0, 0].set_ylim(low, high)
    axes[-1, 0].set_xlim(-0.8, len(x) - 0.2)
    handles = [plt.Rectangle((0, 0), 1, 1, color=ex.CLASS_COLOURS[c]) for c in ex.CLASSES]
    axes[0, 0].legend(handles, [CLASS_LABELS[c] for c in ex.CLASSES], fontsize=8, frameon=False, ncol=4, loc="upper right")
    fig.suptitle("Sharpe ratio of each instrument's own 12-month time series momentum strategy", fontsize=10)
    fig.tight_layout()
    return fig


def fig03_table2_heatmaps(grid: pd.DataFrame) -> plt.Figure:
    periods = list(dict.fromkeys(grid["period"]))
    limit = np.ceil(grid["t_alpha"].abs().max())
    fig, axes = panels(len(periods), 5.2, 4.9)
    for ax, period in zip(axes, periods):
        t = grid[grid["period"] == period].pivot(index="k", columns="h", values="t_alpha").sort_index().sort_index(axis=1)
        image = ax.imshow(t.values, cmap="RdBu_r", vmin=-limit, vmax=limit, aspect="auto")
        for (i, j), v in np.ndenumerate(t.values):
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=7, color="w" if abs(v) > 0.6 * limit else "k")
        i, j = list(t.index).index(12), list(t.columns).index(1)
        ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, ec="k", lw=1.8))
        ax.set_xticks(range(t.shape[1]), t.columns)
        ax.set_yticks(range(t.shape[0]), t.index)
        ax.set_xlabel("holding period (months)")
        ax.set_title(period)
        ax.spines[:].set_visible(False)
    axes[0].set_ylabel("lookback period (months)")
    fig.suptitle("Alpha t-statistics by lookback and holding period, all instruments (the outlined cell is 12, 1)", fontsize=10)
    fig.tight_layout()
    fig.colorbar(image, ax=list(axes), shrink=0.85, pad=0.02, label="t-statistic of alpha (same scale in every panel)")
    return fig


def fig04_benchmarks(bench: pd.DataFrame) -> plt.Figure:
    periods = list(dict.fromkeys(bench["period"]))
    series = list(dict.fromkeys(bench["series"]))
    x, width = np.arange(len(series)), 0.8 / len(periods)
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    low, high = padded(bench["sharpe"].min(), bench["sharpe"].max())
    for j, period in enumerate(periods):
        values = bench[bench["period"] == period].set_index("series")["sharpe"].reindex(series)
        at = x + (j - (len(periods) - 1) / 2) * width
        ax.bar(at, values, width, color=PERIOD_COLOURS[j], label=period)
        label_bars(ax, at, values, high - low)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xticks(x, [s.replace(", same instruments", "\n(same instruments)").replace(" (strategy A)", "\n(strategy A)") for s in series])
    ax.set_ylim(low, high)
    ax.set_ylabel("annualised Sharpe ratio (gross)")
    ax.legend(frameon=False, fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    ax.set_title("Time series momentum, cross-sectional momentum and the passive long portfolio")
    fig.tight_layout()
    return fig


# -------------------------------------------------------------- strategies A-D ----
def fig07_cost_decomposition(costs: pd.DataFrame, main: float) -> plt.Figure:
    d = costs[costs["cost_multiple"] == main]
    periods = list(dict.fromkeys(d["period"]))
    fig, axes = panels(len(periods), 4.6, 4.0, sharey=True)
    top = d["total_ann"].max() * 100
    for ax, period in zip(axes, periods):
        p = d[d["period"] == period].set_index("strategy")
        x = np.arange(len(p))
        colours = [ex.COLOURS[n] for n in p.index]
        ax.bar(x, p["rollover_ann"] * 100, color=colours, alpha=0.45, label="roll-over")
        ax.bar(x, p["rebalancing_ann"] * 100, bottom=p["rollover_ann"] * 100, color=colours, label="rebalancing")
        label_bars(ax, x, p["total_ann"] * 100, top, "{:.2f}%")
        ax.set_xticks(x, p.index)
        ax.set_title(period)
        ax.grid(axis="y", alpha=0.3)
    axes[0].set_ylim(0, top * 1.15)
    axes[0].set_ylabel("cost, % of portfolio value per year")
    axes[-1].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle(f"Transaction costs at {main:g}x published rates: roll-over (light) and rebalancing (dark)", fontsize=10)
    fig.tight_layout()
    return fig


def fig08_cost_sensitivity(comparison: pd.DataFrame) -> plt.Figure:
    periods = list(dict.fromkeys(comparison["period"]))
    fig, axes = panels(len(periods), 4.6, 4.0, sharey=True)
    for ax, period in zip(axes, periods):
        for name, d in comparison[comparison["period"] == period].groupby("strategy", sort=False):
            ax.plot(d["cost_multiple"], d["sharpe"], marker="o", ms=4, lw=1.4, color=ex.COLOURS[name], label=f"{name}  {fc.LABELS[name]}")
        ax.axhline(0, color="k", lw=0.6)
        ax.set_xticks(sorted(set(comparison["cost_multiple"])))
        ax.set_xlabel("multiple of published transaction costs")
        ax.set_title(period)
        ax.grid(alpha=0.3)
    axes[0].set_ylim(*padded(comparison["sharpe"].min(), comparison["sharpe"].max(), above=0.05))
    axes[0].set_ylabel("annualised Sharpe ratio, net")
    axes[-1].legend(frameon=False, fontsize=8)
    fig.suptitle("Net Sharpe ratio by transaction cost multiple (0 = gross)", fontsize=10)
    fig.tight_layout()
    return fig


def fig09_factor_alphas(exposures: pd.DataFrame) -> plt.Figure:
    periods = list(dict.fromkeys(exposures["period"]))
    models = list(dict.fromkeys(exposures["model"]))
    names = list(dict.fromkeys(exposures["strategy"]))
    fig, axes = panels(len(models), 3.7, 4.2, sharey=True)
    x = np.arange(len(names))
    for ax, model in zip(axes, models):
        for j, period in enumerate(periods):
            d = exposures[(exposures["model"] == model) & (exposures["period"] == period)].set_index("strategy").reindex(names)
            at = x + (j - (len(periods) - 1) / 2) * 0.28
            for xi, name in zip(at, names):
                row = d.loc[name]
                ax.errorbar(xi, row["alpha_annualized"] * 100,
                            yerr=[[(row["alpha_annualized"] - row["alpha_ci_low_annualized"]) * 100],
                                  [(row["alpha_ci_high_annualized"] - row["alpha_annualized"]) * 100]],
                            fmt="o" if j == 0 else "s", ms=5, color=ex.COLOURS[name], mfc=ex.COLOURS[name] if j == 0 else "white",
                            capsize=3, lw=1.2)
        ax.axhline(0, color="k", lw=0.6)
        ax.set_xticks(x, names)
        ax.set_title(f"{model}: {MODEL_LABELS[model]}", fontsize=9)
        ax.grid(axis="y", alpha=0.3)
    axes[0].set_ylabel("alpha, % per year (gross returns)")
    handles = [plt.Line2D([], [], marker="o" if j == 0 else "s", color="0.3", mfc="0.3" if j == 0 else "white", ls="", ms=5)
               for j in range(len(periods))]
    axes[-1].legend(handles, periods, frameon=False, fontsize=8)
    fig.suptitle("Annualised alpha of strategies A-D after each factor set, with 95% intervals (Newey-West, 4 lags)", fontsize=10)
    fig.tight_layout()
    return fig


def fig10_asset_classes(by_class: pd.DataFrame) -> plt.Figure:
    periods = list(dict.fromkeys(by_class["period"]))
    groups = ["ALL", *ex.CLASSES]
    names = list(dict.fromkeys(by_class["strategy"]))
    fig, axes = panels(len(periods), 6.4, 4.2, sharey=True)
    x, width = np.arange(len(groups)), 0.8 / len(names)
    for ax, period in zip(axes, periods):
        d = by_class[by_class["period"] == period].pivot(index="asset_class", columns="strategy", values="sharpe").reindex(groups)
        for j, name in enumerate(names):
            ax.bar(x + (j - (len(names) - 1) / 2) * width, d[name], width, color=ex.COLOURS[name], label=f"{name}  {fc.LABELS[name]}")
        ax.axhline(0, color="k", lw=0.6)
        ax.set_xticks(x, ["all instruments", *[CLASS_LABELS[c] for c in ex.CLASSES]], fontsize=8)
        ax.set_title(period)
        ax.grid(axis="y", alpha=0.3)
    axes[0].set_ylim(*padded(by_class["sharpe"].min(), by_class["sharpe"].max(), above=0.05))
    axes[0].set_ylabel("annualised Sharpe ratio (gross)")
    axes[-1].legend(frameon=False, fontsize=8)
    fig.suptitle("Sharpe ratio of strategies A-D within each asset class", fontsize=10)
    fig.tight_layout()
    return fig


def figS2_rolling_sharpe(rolling: pd.DataFrame, boundary: str | None) -> plt.Figure:
    """Trailing 60-month Sharpe ratio of strategy A (gross) and of AQR's updated monthly TSMOM
    factor.  `boundary` is the last month of the first sample period."""
    months = pd.to_datetime(rolling["window_end_month"])
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(months, rolling["strategy_A_gross"], color=ex.COLOURS["A"], lw=1.6, label="strategy A, gross (this replication)")
    ax.plot(months, rolling["aqr_updated_tsmom"], color="#CC3311", lw=1.4, ls="--", label="AQR updated monthly TSMOM factor")
    ax.axhline(0, color="k", lw=0.7)
    if boundary is not None and months.max() > pd.Timestamp(boundary):
        ax.axvline(pd.Timestamp(boundary), color="0.35", lw=1.0, ls=":")
        ax.annotate("December 2009:\nend of the paper's sample", (pd.Timestamp(boundary), 1), xycoords=("data", "axes fraction"),
                    xytext=(-6, -6), textcoords="offset points", va="top", ha="right", fontsize=8, color="0.25")
        first_clean = pd.Timestamp(boundary) + pd.offsets.MonthEnd(int(rolling["window_months"].iloc[0]))
        ax.axvline(first_clean, color="0.6", lw=0.8, ls=":")
        ax.annotate(f"{first_clean:%B %Y}: first window\nentirely after 2009", (first_clean, 1), xycoords=("data", "axes fraction"),
                    xytext=(6, -6), textcoords="offset points", va="top", fontsize=8, color="0.4")
    ax.set_ylabel("annualised Sharpe ratio, trailing 60 months")
    ax.set_xlabel("last month of the 60-month window")
    ax.set_title("Rolling 60-month Sharpe ratio: strategy A and AQR's time series momentum factor")
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------- driver ----
def run_exhibits(cfg: dict, B: dict, tables: dict, diagnostics: dict) -> list[Path]:
    """Draw every exhibit for the evaluated periods and rewrite the dashboard."""
    periods, main = ex.evaluation_periods(cfg), cfg["costs"]["main_scenario"]
    folders = {label: folder for (label, _, _), folder in zip(periods, (REPLICATION_TABLES, EXTENSION_TABLES))
               if (folder / "fig1_lag_tstats.csv").exists()}
    print(f"--- exhibits: periods {[p[0] for p in periods]} -> {OUT}")
    done = []
    if folders:
        lags = pd.concat([pd.read_csv(f / "fig1_lag_tstats.csv").query("panel == 'ALL'").assign(period=label)
                          for label, f in folders.items()])[["period", "spec", "h", "t", "beta", "n"]]
        sharpe = pd.concat([pd.read_csv(f / "fig2_instrument_tests.csv", index_col=0).rename_axis("instrument").reset_index()
                            .assign(period=label) for label, f in folders.items()])
        sharpe["asset_class"] = sharpe["instrument"].map(B["groups"])
        sharpe = sharpe[["period", "instrument", "asset_class", "sharpe", "t_mean", "n"]]
        grid = pd.concat([pd.read_csv(f / "table2_ALL_long.csv").assign(period=label) for label, f in folders.items()])
        grid = grid[["period", "k", "h", "t_alpha", "alpha_ann", "n"]]
        done += [save(fig01_predictability(lags), "fig01_return_predictability", lags),
                 save(fig02_instrument_sharpe(sharpe), "fig02_instrument_sharpe", sharpe),
                 save(fig03_table2_heatmaps(grid), "fig03_lookback_holding_tstats", grid)]
    done.append(save(fig04_benchmarks(diagnostics["tsmom_vs_xsmom"]), "fig04_tsmom_xsmom_passive", diagnostics["tsmom_vs_xsmom"]))
    done.append(save(ex.fig_sharpe(tables["comparison"], main), "fig05_sharpe_gross_net", tables["comparison"]))
    returns = pd.DataFrame({name: ex.net(s, main) for name, s in B["strategies"].items()})
    floor = 1.1 * min(ev.drawdowns(ex.window(returns[name], start, end)).min() for _, start, end in periods for name in returns)
    cumulative = []
    for label, start, end in periods:
        data = ex.window(returns, start, end).rename_axis("month").reset_index()
        cumulative.append(save(ex.fig_cumulative(B, start, end, main, floor), f"fig06_cumulative_net_{label}", data))
    done += cumulative
    done += [save(fig07_cost_decomposition(tables["costs"], main), "fig07_cost_decomposition", tables["costs"]),
             save(fig08_cost_sensitivity(tables["comparison"]), "fig08_cost_sensitivity", tables["comparison"]),
             save(fig09_factor_alphas(diagnostics["factor_exposures"]), "fig09_factor_alphas", diagnostics["factor_exposures"]),
             save(fig10_asset_classes(tables["by_asset_class"]), "fig10_asset_class_sharpe", tables["by_asset_class"]),
             save(ex.fig_cost_by_class(tables["cost_by_class"]), "figS1_cost_by_asset_class", tables["cost_by_class"])]
    extra = {"tsmom_vs_xsmom": diagnostics["tsmom_vs_xsmom"]}
    if "aqr_rolling_sharpe" in diagnostics:
        rolling = diagnostics["aqr_rolling_sharpe"]
        done.append(save(figS2_rolling_sharpe(rolling, cfg["sample"]["replication_end"]), "figS2_rolling_sharpe_aqr", rolling))
        extra["aqr_benchmark_by_period"] = diagnostics["aqr_benchmark_by_period"]
    ex.write_dashboard({**tables, **extra}, done, cfg, ex.DASHBOARD)      # every final figure, in order
    print(f"  {len(done)} figures (PNG and PDF) with their data, and {ex.DASHBOARD.name}")
    return done
