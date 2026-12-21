"""Step 3 figures: MOP Figs. 1-4, matplotlib (Agg), one function per figure, each returns the
saved path.  Course convention: reported figures come only from scripts, never notebooks."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.switch_backend("Agg")           # headless: scripts write PNGs, nothing is shown

PANEL_ORDER = ["ALL", "commodity", "equity", "bond", "currency"]
PANEL_TITLES = {"ALL": "All asset classes", "commodity": "Commodity futures",
                "equity": "Equity index futures", "bond": "Bond futures", "currency": "Currency futures"}


def fig1_lag_tstats(table: pd.DataFrame, out: Path, title: str = "") -> Path:
    """MOP Fig. 1: t-stats of beta_h by lag, size and sign regressions, one panel per asset class."""
    panels = [p for p in PANEL_ORDER if p in set(table["panel"])]
    fig, axes = plt.subplots(len(panels), 2, figsize=(11, 2.4 * len(panels)), sharex=True, squeeze=False)
    for i, p in enumerate(panels):
        for j, spec in enumerate(("size", "sign")):
            d = table[(table["panel"] == p) & (table["spec"] == spec)].sort_values("h")
            ax = axes[i, j]
            ax.bar(d["h"], d["t"], color=np.where(d["t"] >= 0, "tab:blue", "tab:red"), width=0.8)
            ax.axhline(0, color="k", lw=0.6)
            for y in (-1.96, 1.96):
                ax.axhline(y, color="grey", lw=0.6, ls="--")
            ax.set_title(f"{PANEL_TITLES.get(p, p)} — {spec}", fontsize=9)
            ax.set_ylabel("t-stat")
    for ax in axes[-1]:
        ax.set_xlabel("lag h (months)")
    fig.suptitle(title or "Time series predictability: t-statistics by lag (MOP Fig. 1)")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def fig2_sharpe_by_instrument(sharpe: pd.Series, groups: pd.Series, out: Path, title: str = "") -> Path:
    """MOP Fig. 2: annualised Sharpe of the 12-1 TSMOM strategy per instrument, grouped."""
    order = []
    for g in ("commodity", "equity", "bond", "currency"):
        order += sorted(groups.index[groups == g].intersection(sharpe.index).tolist())
    s = sharpe.reindex(order)
    palette = {"commodity": "tab:orange", "equity": "tab:blue", "bond": "tab:green", "currency": "tab:purple"}
    colors = [palette[groups[i]] for i in order]
    fig, ax = plt.subplots(figsize=(13, 4.5))
    ax.bar(range(len(s)), s.values, color=colors)
    ax.set_xticks(range(len(s)), s.index, rotation=90, fontsize=7)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_ylabel("annualised Sharpe ratio")
    ax.set_title(title or "12-month TSMOM Sharpe ratio by instrument (MOP Fig. 2)")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def fig3_cumulative(tsmom: pd.Series, passive: pd.Series, out: Path, title: str = "") -> Path:
    """MOP Fig. 3: cumulative excess return (log scale) of diversified TSMOM vs the diversified
    passive long, both rescaled to the same ex-post volatility."""
    df = pd.concat({"TSMOM": tsmom, "Passive long": passive}, axis=1).dropna()
    level = (1 + df).cumprod()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    level.plot(ax=ax, logy=True)
    ax.set_ylabel("cumulative excess return (log scale)")
    ax.set_title(title or "Diversified TSMOM vs diversified passive long (MOP Fig. 3)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def fig4_smile(tsmom_q: pd.Series, market_q: pd.Series, out: Path, title: str = "") -> Path:
    """MOP Fig. 4: quarterly TSMOM return against the quarterly market return, quadratic fit."""
    df = pd.concat({"y": tsmom_q, "x": market_q}, axis=1).dropna()
    coef = np.polyfit(df["x"], df["y"], 2)
    xs = np.linspace(df["x"].min(), df["x"].max(), 100)
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    ax.scatter(df["x"], df["y"], s=14, alpha=0.7)
    ax.plot(xs, np.polyval(coef, xs), color="tab:red", lw=1.5)
    ax.axhline(0, color="k", lw=0.5)
    ax.axvline(0, color="k", lw=0.5)
    ax.set_xlabel("market quarterly return")
    ax.set_ylabel("TSMOM quarterly return")
    ax.set_title(title or "The TSMOM smile (MOP Fig. 4)")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def fig2_illiquidity(illiq: pd.DataFrame, out: Path, sharpe: pd.Series | None = None) -> Path:
    """MOP Fig. 2 bottom: standardised illiquidity rank within asset class (positive = less
    liquid than the class median)."""
    order = []
    for g in ("commodity", "equity", "bond", "currency"):
        order += sorted(illiq.index[illiq["AssetClass"] == g].tolist())
    d = illiq.reindex(order)
    palette = {"commodity": "tab:orange", "equity": "tab:blue", "bond": "tab:green", "currency": "tab:purple"}
    fig, ax = plt.subplots(figsize=(13, 4))
    ax.bar(range(len(d)), d["illiquidity"].values, color=[palette[g] for g in d["AssetClass"]])
    ax.set_xticks(range(len(d)), d.index, rotation=90, fontsize=7)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_ylabel("illiquidity (normalised rank)")
    title = "Illiquidity of futures contracts by daily dollar volume (MOP Fig. 2, bottom)"
    if sharpe is not None:
        both = pd.concat({"s": sharpe, "i": d["illiquidity"]}, axis=1).dropna()
        title += f"\ncorrelation(Sharpe, illiquidity) = {both['s'].corr(both['i']):.2f}"
    ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def fig5_positions(by_sign: pd.DataFrame, groups: pd.Series, out: Path) -> Path:
    """MOP Fig. 5: de-meaned net speculator position after positive / negative 12-month returns."""
    order = []
    for g in ("commodity", "equity", "bond", "currency"):
        order += sorted(groups.index[groups == g].intersection(by_sign.index).tolist())
    d = by_sign.reindex(order)
    x = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.bar(x - 0.2, d["positive"], width=0.4, label="Positive TSMOM", color="tab:blue")
    ax.bar(x + 0.2, d["negative"], width=0.4, label="Negative TSMOM", color="tab:red")
    ax.set_xticks(x, d.index, rotation=90, fontsize=7)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_ylabel("de-meaned net speculator position")
    ax.set_title("Net speculator positions by sign of past 12-month return (MOP Fig. 5)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def fig6_event_study(returns_ev: pd.DataFrame, out: Path, positions_ev: pd.DataFrame | None = None) -> Path:
    """MOP Fig. 6: Panel A cumulative returns in event time; Panel B net speculator positions."""
    n = 2 if positions_ev is not None else 1
    fig, axes = plt.subplots(1, n, figsize=(6 * n, 4), squeeze=False)
    ax = axes[0, 0]
    returns_ev.plot(ax=ax, color=["tab:blue", "tab:red"])
    ax.axvline(0, color="k", lw=0.6)
    ax.set_xlabel("event time (months)")
    ax.set_ylabel("cumulative return (1 at event)")
    ax.set_title("Panel A: returns after positive / negative 12-month return")
    if positions_ev is not None:
        ax = axes[0, 1]
        positions_ev.plot(ax=ax, color=["tab:blue", "tab:red"])
        ax.axvline(0, color="k", lw=0.6)
        ax.set_xlabel("event time (months)")
        ax.set_ylabel("net speculator position")
        ax.set_title("Panel B: net speculator positions")
    fig.suptitle("Event study of time series momentum (MOP Fig. 6)")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def fig7_impulse_responses(irfs: dict[str, pd.DataFrame], out: Path) -> Path:
    """MOP Fig. 7: cumulative return (left axis) and net speculator position (right axis)
    after a one-s.d. return shock; one panel per return definition."""
    fig, axes = plt.subplots(1, len(irfs), figsize=(5.5 * len(irfs), 4), squeeze=False)
    for ax, (label, irf) in zip(axes[0], irfs.items()):
        ax.plot(irf.index, irf["cum_return"], color="tab:blue", label="cumulative return (left)")
        ax.set_ylabel("cumulative return")
        ax2 = ax.twinx()
        ax2.plot(irf.index, irf["net_position"], color="tab:red", ls="--", label="net speculator position (right)")
        ax2.set_ylabel("net speculator position")
        ax.set_xlabel("months after shock")
        ax.set_title(label, fontsize=10)
        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, fontsize=8, loc="lower right")
    fig.suptitle("Impulse response to a return shock, pooled VAR(24) (MOP Fig. 7)")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out
