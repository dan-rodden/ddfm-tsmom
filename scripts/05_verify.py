"""Step 5: check the result files of a finished run -> report/final_verification_report.txt.

Each check reads result files and tests file names, columns, panels and numbers; none of
them counts files only.  Nothing is recomputed from data/raw here, so the script also runs
on the submission copy, which has the result files but no licensed data: there it shows the
shipped results are complete and consistent with each other, not that they can be rebuilt.
The rebuild itself is `make reproduce`, and the unit tests are `make test`.

Exits non-zero if any check fails.

Usage:  uv run scripts/05_verify.py
"""
from __future__ import annotations

import re
import sys

import numpy as np
import pandas as pd

from tsmom import comparison
from tsmom import evaluation as ev
from tsmom import presentation as pr
from tsmom import supplementary as sp
from tsmom.config import load_config
from tsmom.paths import ROOT

REP = ROOT / "results" / "replication"
OOS = ROOT / "results" / "extension"
STRAT, ROBUST, EXHIBITS, SUPPLEMENT = OOS / "strategies", OOS / "robustness", OOS / "exhibits", OOS / "supplementary"
REPORT = ROOT / "report" / "final_verification_report.txt"

PANELS = ("ALL", "bond", "commodity", "currency", "equity")
TABLES = sorted(
    ["aqr_comparison.csv", "fig1_lag_tstats.csv", "fig2_illiquidity.csv", "fig2_instrument_tests.csv",
     "fig2_sharpe_by_instrument.csv", "fig5_positions_by_sign.csv", "fig6a_event_returns.csv", "fig6a_event_returns_raw.csv",
     "fig6b_event_positions.csv", "fig7_irf_futures.csv", "fig7_irf_spot.csv", "fig7_irf_roll.csv", "performance_summary.csv",
     "table1_instruments.csv", "table3_factor_regressions.csv", "table4_corr_passive.csv", "table4_corr_tsmom.csv",
     "table4_within_class.csv", "table5a_tsmom_on_xsmom.csv", "table5b_decomposition.csv", "table5c_factors_on_tsmom.csv",
     "table6_predictors.csv", "table6_predictors_scaled.csv", "tsmom_returns.csv"]
    + [f"table2_{p}_{kind}.csv" for p in PANELS for kind in ("long", "sharpe", "t_alpha", "t_alpha_nw", "t_mean")])
FIGURES = sorted(["fig1_lag_tstats.png", "fig2_illiquidity.png", "fig2_sharpe_by_instrument.png", "fig3_cumulative.png",
                  "fig3_cumulative_10pct.png", "fig4_smile.png", "fig5_positions.png", "fig6_event_study.png",
                  "fig7_impulse_responses.png"])
STRATEGY_TABLES = sorted(["baseline_check.csv", "baseline_check_months.csv", "by_asset_class.csv", "comparison.csv",
                          "cost_australian_bonds.csv", "cost_by_class.csv", "cost_by_instrument.csv", "costs.csv", "diagnostics.csv",
                          "example_brent_1998.csv", "forecast_distribution.csv", "position_events.csv", "regressions.csv",
                          "strategy_correlations.csv", "stress.csv", "trend_scores.csv"])
SERIES = sorted(["returns.csv", "costs_monthly.csv", "eligibility.csv", "positions_decided.csv"]
                + [f"{kind}_{s}.csv" for kind in ("forecast", "allocated_weight") for s in "ABCD"])
ROBUSTNESS = sorted(["aqr_benchmark_by_period.csv", "aqr_rolling_sharpe.csv", "benchmark_coverage.csv", "factor_exposures.csv",
                     "market_conditions.csv", "paper_findings.csv", "reverse_regressions.csv", "summary_by_period.csv",
                     "table1_by_period.csv", "tsmom_vs_xsmom.csv"])
EXHIBIT_STEMS = sorted(["fig01_return_predictability", "fig02_instrument_sharpe", "fig03_lookback_holding_tstats",
                        "fig04_tsmom_xsmom_passive", "fig05_sharpe_gross_net", "fig06_cumulative_net_1985-2009",
                        "fig06_cumulative_net_2010-2024", "fig07_cost_decomposition", "fig08_cost_sensitivity", "fig09_factor_alphas",
                        "fig10_asset_class_sharpe", "figS1_cost_by_asset_class", "figS2_rolling_sharpe_aqr"])
SUPPLEMENTARY = sorted(["asset_class_contributions.csv", "asset_class_contributions_monthly.csv",
                        "asset_class_contributions_reconciliation.csv", "mean_return_tests.csv", "replication_cumulative_wealth.csv",
                        "replication_cumulative_wealth_vol_matched.csv", "drawdowns_net_1985-2009.csv", "drawdowns_net_2010-2024.csv",
                        "drawdown_summary.csv", "speculator_positions_summary.csv", "figS3_asset_class_contributions.png",
                        "figS3_asset_class_contributions.pdf", "figS4_drawdowns_net_1985-2009.png", "figS4_drawdowns_net_1985-2009.pdf",
                        "figS4_drawdowns_net_2010-2024.png", "figS4_drawdowns_net_2010-2024.pdf", "figS5_growth_of_1_1985-2009.png",
                        "figS5_growth_of_1_1985-2009.pdf", "figS6_speculator_positions.png", "figS6_speculator_positions.pdf"])
PRESENTATION_TABLES = sorted([
    "new_asset_class_contributions", "new_checkpoint1_before_after", "new_moskowitz_vs_replication", "performance_gross_1985-2009", "performance_gross_2010-2024",
    "performance_net_1985-2009", "performance_net_2010-2024", "slide02_tsmom_vs_passive", "slide04_aqr_original",
    "slide04_paper_vs_replication", "slide05_aqr_updated", "slide05_correlation", "slide07_cost_rates", "slide07_costs_1985-2009",
    "slide07_costs_2010-2024", "slide08_14_sharpe_by_cost_1985-2009", "slide08_14_sharpe_by_cost_2010-2024",
    "slide09_net_performance_and_tests_1985-2009", "slide09_net_performance_and_tests_2010-2024", "slide09_primary_test", "slide11_counts",
    "slide11_lookback_holding_1985-2009", "slide11_lookback_holding_2010-2024", "slide12_benchmarks", "slide13_drawdowns_1985-2009",
    "slide13_drawdowns_2010-2024", "slide15_factor_alpha", "slide15_factor_p", "slide15_factor_t", "slide16_speculators"])
PRESENTATION_FILES = sorted(["checkpoint1_before_after.csv", "equations.csv", "figure_map.csv", "slide_values.csv", "table_index.csv", "tables"])
PERIODS = {"1985-2009": ("1985-01-31", "2009-12-31", 300), "2010-2024": ("2010-01-31", "2024-12-31", 180)}
MULTIPLES = (0.0, 0.5, 1.0, 2.0)
GROSS_SHARPE = {"1985-2009": {"A": 1.349, "B": 1.323, "C": 1.240, "D": 1.185},        # approved Gate 2 values
                "2010-2024": {"A": 0.274, "B": 0.339, "C": 0.381, "D": 0.392}}
AQR_REFERENCE = {"1985-2009": (1.349, 1.411, 0.917, 300), "2010-2024": (0.274, 0.346, 0.972, 180)}
T6_ROWS = comparison.T6_SPECS

results: list[tuple[str, bool, str]] = []
todo: list[str] = []                                   # things only the authors can finish; reported, not failed


def read(path, **kw) -> pd.DataFrame:
    return pd.read_csv(path, float_precision="round_trip", **kw)


def check(name: str):
    """Run one check now and record the outcome.  A failed condition, or a file, column or row
    that is not there, is a failed check and makes the script exit non-zero."""
    def wrap(fn):
        try:
            detail = fn()
            results.append((name, True, detail or ""))
        except AssertionError as err:
            results.append((name, False, str(err) or "assertion failed"))
        except (OSError, KeyError, IndexError, ValueError) as err:  # a missing file, column or row is a failed check;
            results.append((name, False, f"{type(err).__name__}: {err}"))   # any other error stops the script
        return fn
    return wrap


def need(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def names(folder, pattern="*.csv") -> list[str]:
    return sorted(p.name for p in folder.glob(pattern))


def sharpe(r: pd.Series) -> float:
    r = r.dropna()
    return float(np.sqrt(12) * r.mean() / r.std(ddof=1))


# ------------------------------------------------- paper exhibits, both periods ----
for label, base in (("1985-2009", REP), ("2010-2024", OOS)):
    tables, figures = base / "tables", base / "figures"
    first, last, months = PERIODS[label]

    @check(f"{label}: the 49 paper tables and 9 figures, no other file")
    def _(tables=tables, figures=figures):
        got = names(tables)
        need(got == TABLES, f"missing {sorted(set(TABLES) - set(got))}, unexpected {sorted(set(got) - set(TABLES))}")
        need(names(figures, "*.png") == FIGURES, f"figures differ: {sorted(set(FIGURES) ^ set(names(figures, '*.png')))}")
        need(all((figures / f).stat().st_size > 10_000 for f in FIGURES), "an empty figure file")
        return f"{len(got)} tables, {len(FIGURES)} figures"

    @check(f"{label}: no obsolete output (fig7_irf_panel, table2_kh_*)")
    def _(base=base):
        stale = [p.name for p in base.rglob("*") if p.name == "fig7_irf_panel.csv" or p.name.startswith("table2_kh_")]
        need(not stale, f"found {stale}")

    @check(f"{label}: {months} months of returns, 54 instruments")
    def _(tables=tables, first=first, last=last, months=months):
        r = read(tables / "tsmom_returns.csv", index_col=0, parse_dates=True)
        need(len(r) == months and r["TSMOM_ALL"].notna().all(), f"{len(r)} rows")
        need(str(r.index[0].date()) == first and str(r.index[-1].date()) == last, f"{r.index[0].date()} to {r.index[-1].date()}")
        n = len(read(tables / "table1_instruments.csv", index_col=0))
        need(n == 54, f"{n} instruments in Table 1")
        need(len(read(tables / "fig2_sharpe_by_instrument.csv", index_col=0)) == 54, "Fig. 2 does not have 54 instruments")
        return f"{r.index[0].date()} to {r.index[-1].date()}"

    @check(f"{label}: performance summary equals the return series")
    def _(tables=tables):
        r = read(tables / "tsmom_returns.csv", index_col=0, parse_dates=True)
        perf = read(tables / "performance_summary.csv", index_col=0)
        for col in r.columns:
            need(abs(perf.loc[col, "sharpe"] - sharpe(r[col])) < 1e-9, f"Sharpe of {col} differs from the series")
            need(abs(perf.loc[col, "ann_return"] - 12 * r[col].mean()) < 1e-12, f"return of {col} differs")
        return f"{len(r.columns)} series"

    @check(f"{label}: Fig. 1 has every panel, specification and lag")
    def _(tables=tables):
        f1 = read(tables / "fig1_lag_tstats.csv")
        need(len(f1) == 600 and f1["t"].notna().all(), f"{len(f1)} rows")
        want = {(p, s, h) for p in PANELS for s in ("size", "sign") for h in range(1, 61)}
        need(set(zip(f1["panel"], f1["spec"], f1["h"])) == want, "a panel, specification or lag is missing")

    @check(f"{label}: Table 2 grids are complete for all five panels")
    def _(tables=tables):
        for p in PANELS:
            g = read(tables / f"table2_{p}_long.csv")
            need(len(g) == 64 and g["t_alpha"].notna().all(), f"panel {p}: {len(g)} cells")
            wide = read(tables / f"table2_{p}_t_alpha.csv", index_col=0)
            need(abs(wide.loc[12, "1"] - g.set_index(["k", "h"]).loc[(12, 1), "t_alpha"]) < 1e-12, f"panel {p}: grid and long table differ")

    @check(f"{label}: Tables 3, 5 and 6 have every required specification")
    def _(tables=tables):
        t3 = read(tables / "table3_factor_regressions.csv")
        own = t3[t3["strategy"].isna() | (t3["strategy"] == "TSMOM_ALL")]
        for panel in ("A:", "B:"):
            for freq in ("monthly", "quarterly"):
                need(len(own[own["panel"].str.startswith(panel) & (own["freq"] == freq)]) == 1, f"Table 3 panel {panel} {freq}")
        for panel in ("C1: smile vs MKT", "C1: smile vs S&P 500", "C: TED", "C: VIX", "C: sentiment level"):
            need(own["panel"].str.startswith(panel).sum() == 1, f"Table 3 row '{panel}'")
        t5a = read(tables / "table5a_tsmom_on_xsmom.csv")
        need(set(t5a["dependent"]) == {"TSMOM_ALL", "TSMOM_CM", "TSMOM_EQ", "TSMOM_FI", "TSMOM_FX"} and len(t5a) == 6, "Table 5A rows")
        need(list(read(tables / "table5b_decomposition.csv")["panel"]) == ["ALL", "CM", "EQ", "FI", "FX"], "Table 5B rows")
        t5c = read(tables / "table5c_factors_on_tsmom.csv")
        need(list(t5c["dependent"]) == ["XSMOM_ALL", "XSMOM_CM", "XSMOM_EQ", "XSMOM_FI", "XSMOM_FX", "UMD", "HML", "SMB"], "Table 5C rows")
        for name in ("table6_predictors.csv", "table6_predictors_scaled.csv"):
            need(list(read(tables / name)["regressors"]) == T6_ROWS, f"{name} rows")

    @check(f"{label}: Fig. 7 has three separate, complete exports")
    def _(tables=tables):
        frames = [read(tables / f"fig7_irf_{n}.csv", index_col=0) for n in ("futures", "spot", "roll")]
        for f in frames:
            need(list(f.columns) == ["cum_return", "net_position"] and list(f.index) == list(range(37)) and f.notna().all().all(), "shape")
        need(not frames[0].equals(frames[1]) and not frames[1].equals(frames[2]) and not frames[0].equals(frames[2]), "two panels are identical")


@check("1985-2009: headline numbers of the replication")
def _():
    perf = read(REP / "tables" / "performance_summary.csv", index_col=0).loc["TSMOM_ALL"]
    need(abs(perf["sharpe"] - 1.349) < 5e-4 and abs(perf["ann_vol"] - 0.1221) < 5e-5, f"Sharpe {perf['sharpe']:.4f}, vol {perf['ann_vol']:.4f}")
    aqr = read(REP / "tables" / "aqr_comparison.csv")
    aqr = aqr[aqr["series"] == "ALL"].set_index("dataset")["corr"]
    need(abs(aqr["original paper data"] - 0.886) < 5e-4 and abs(aqr["updated monthly factors"] - 0.917) < 5e-4, f"AQR correlations {aqr.round(4).to_dict()}")
    t = read(REP / "tables" / "table2_ALL_long.csv").set_index(["k", "h"]).loc[(12, 1), "t_alpha"]
    need(abs(t - 5.81) < 5e-3, f"Table 2 (12,1) t-statistic {t:.3f}")
    return f"Sharpe {perf['sharpe']:.3f}; AQR correlation {aqr['original paper data']:.3f} (original paper data), {aqr['updated monthly factors']:.3f} (updated); Table 2 (12,1) t {t:.2f}"


@check("paper vs replication: files in report/ match the reference file and the result tables")
def _():
    fresh = comparison.build(REP / "tables")
    saved = read(ROOT / "report" / comparison.CSV_NAME)
    need(list(saved.columns) == comparison.COLUMNS, "columns")
    need(len(saved) == len(fresh) == len(pd.read_csv(comparison.REFERENCE)), "row count differs from configs/paper_reference.csv")
    need(np.allclose(saved["published_value"], fresh["published_value"], rtol=0, atol=1e-12), "published values differ from the reference file")
    need(np.allclose(saved["replicated_value"], fresh["replicated_value"], rtol=1e-5, atol=1e-9, equal_nan=True), "replicated values are not those of the result tables")
    panels = saved.groupby("exhibit")["panel"].apply(lambda s: "".join(sorted({p[0] for p in s})))
    need(panels["Figure 2"] == "bt" and panels["Table 2"] == "ABCDE" and panels["Table 3"] == "ABC" and panels["Table 4"] == "AB" and panels["Table 5"] == "ABC", f"panels {panels.to_dict()}")
    text = (ROOT / "report" / comparison.MD_NAME).read_text()
    need(all(h in text for h in ("### Figure 2", "### Table 6", "### Figure 7, Panels B and C")), "partial-match notes missing")
    return f"{len(saved)} published numbers, {int(saved['replicated_value'].notna().sum())} compared"


# ------------------------------------------------------------ strategies A to D ----
@check("strategies: required tables and series, no other file")
def _():
    need(names(STRAT / "tables") == STRATEGY_TABLES, f"tables differ: {sorted(set(STRATEGY_TABLES) ^ set(names(STRAT / 'tables')))}")
    need(names(STRAT / "series") == SERIES, f"series differ: {sorted(set(SERIES) ^ set(names(STRAT / 'series')))}")
    need(names(ROBUST) == ROBUSTNESS, f"robustness tables differ: {sorted(set(ROBUSTNESS) ^ set(names(ROBUST)))}")


@check("strategies: four strategies x four cost scenarios x two periods")
def _():
    r = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True)
    want = [f"{s}_x{m:g}" for s in "ABCD" for m in MULTIPLES]
    need(list(r.columns) == want and len(r) == 480 and r.notna().all().all(), f"columns {list(r.columns)}, {len(r)} months")
    c = read(STRAT / "tables" / "comparison.csv")
    need(len(c) == 32 and set(c["period"]) == set(PERIODS) and set(c["strategy"]) == set("ABCD") and set(c["cost_multiple"]) == set(MULTIPLES), "comparison table rows")
    for label, (first, last, months) in PERIODS.items():
        need((c.loc[c["period"] == label, "months"] == months).all(), f"{label}: months")
    need(read(STRAT / "series" / "eligibility.csv", index_col=0).shape[1] == 54, "eligibility does not have 54 instruments")


@check("strategies: summary table equals the return series")
def _():
    r = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True)
    c = read(STRAT / "tables" / "comparison.csv")
    worst = 0.0
    for row in c.itertuples():
        first, last, _ = PERIODS[row.period]
        x = r.loc[first:last, f"{row.strategy}_x{row.cost_multiple:g}"]
        worst = max(worst, abs(row.sharpe - sharpe(x)), abs(row.ann_return - 12 * x.mean()), abs(row.ann_vol - np.sqrt(12) * x.std(ddof=1)))
    need(worst < 1e-9, f"largest difference {worst:.2e}")
    return f"32 rows, largest difference {worst:.1e}"


@check("strategies: net return = gross return - multiple x cost, every month")
def _():
    r = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True)
    cost = read(STRAT / "series" / "costs_monthly.csv", index_col=0, parse_dates=True)
    worst = max(float((r[f"{s}_x{m:g}"] - (r[f"{s}_x0"] - m * (cost[f"{s}_rollover"] + cost[f"{s}_rebalancing"]))).abs().max())
                for s in "ABCD" for m in MULTIPLES)
    need(worst < 1e-12, f"largest difference {worst:.2e}")
    table = read(STRAT / "tables" / "costs.csv")
    for row in table[table["cost_multiple"] == 1].itertuples():
        first, last, _ = PERIODS[row.period]
        ann = 12 * (cost.loc[first:last, f"{row.strategy}_rollover"] + cost.loc[first:last, f"{row.strategy}_rebalancing"]).mean()
        need(abs(row.total_ann - ann) < 1e-12, f"cost table differs from the cost series ({row.period}, {row.strategy})")
    return f"largest difference {worst:.1e}"


@check("strategies: strategy A equals the frozen replication, and the replication's own series")
def _():
    c = read(STRAT / "tables" / "baseline_check.csv", index_col=0)["value"]
    need(c["max_abs_diff"] < 1e-12 and c["months_compared"] == 300 and c["position_cells_differing"] == 0, f"baseline check {c.to_dict()}")   # 1e-12: the last binary digit differs between processors
    a = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True)["A_x0"]
    frozen = read(ROOT / "tests" / "reference" / "step11_tsmom_returns.csv", index_col=0, parse_dates=True)["TSMOM_ALL"]
    need(float((a.loc[frozen.index] - frozen).abs().max()) < 1e-12, "strategy A differs from tests/reference/step11_tsmom_returns.csv")
    for base, (first, last, _) in ((REP, PERIODS["1985-2009"]), (OOS, PERIODS["2010-2024"])):
        own = read(base / "tables" / "tsmom_returns.csv", index_col=0, parse_dates=True)["TSMOM_ALL"]
        need(float((a.loc[first:last] - own).abs().max()) < 1e-12, f"strategy A differs from {base.name}/tables/tsmom_returns.csv")
    return f"equal in all 480 months (largest difference {c['max_abs_diff']:.1e}, tolerance 1e-12; positions identical)"


@check("strategies: approved gross Sharpe ratios")
def _():
    c = read(STRAT / "tables" / "comparison.csv")
    g = c[c["cost_multiple"] == 0].set_index(["period", "strategy"])["sharpe"]
    for label, want in GROSS_SHARPE.items():
        for s, v in want.items():
            need(abs(g[(label, s)] - v) < 6e-4, f"{label} {s}: {g[(label, s)]:.4f}, expected {v}")
    return "; ".join(f"{label} " + " ".join(f"{s} {g[(label, s)]:.3f}" for s in "ABCD") for label in GROSS_SHARPE)


@check("strategies: primary test (net D on net A, 1x costs, 2010-2024, Newey-West 4 lags)")
def _():
    reg = read(STRAT / "tables" / "regressions.csv")
    p = reg[reg["primary_test"]]
    need(len(p) == 1, f"{len(p)} rows flagged as the primary test")
    p = p.iloc[0]
    need((p["period"], p["returns"], p["dependent"], p["regressor"], p["n"]) == ("2010-2024", "net 1x", "D", "A", 180), "specification")
    need(abs(p["alpha_annualized"] - 0.0176) < 1e-4 and abs(p["t_alpha_nw"] - 0.785) < 1e-3 and abs(p["p_alpha"] - 0.432) < 1e-3,
         f"alpha {p['alpha_annualized']:.4f}, t {p['t_alpha_nw']:.3f}, p {p['p_alpha']:.3f}")
    need(abs(p["alpha_annualized"] - 12 * p["alpha_monthly"]) < 1e-15, "annualized alpha is not 12 x monthly alpha")
    r = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True).loc["2010-01-31":"2024-12-31"]
    x, y = r["A_x1"], r["D_x1"]
    beta = float(np.cov(x, y, ddof=1)[0, 1] / x.var(ddof=1))
    need(abs(beta - p["beta"]) < 1e-9 and abs((y.mean() - beta * x.mean()) - p["alpha_monthly"]) < 1e-12, "alpha and beta are not those of the return series")
    return f"alpha {100 * p['alpha_annualized']:.2f}% a year, t {p['t_alpha_nw']:.3f}, p {p['p_alpha']:.3f}, n {int(p['n'])}"


@check("robustness: factor regressions 3A, 3B, 5A for A to D in both periods")
def _():
    f = read(ROBUST / "factor_exposures.csv")
    need(set(zip(f["period"], f["strategy"], f["model"])) == {(p, s, m) for p in PERIODS for s in "ABCD" for m in ("3A", "3B", "5A")}, "a regression is missing")
    need(len(f) == 24 and f["alpha_monthly"].notna().all(), f"{len(f)} rows")
    full = f[f["model"].isin(["3A", "5A"])]
    need(all(row.n == PERIODS[row.period][2] for row in full.itertuples()), "a 3A or 5A regression does not use every month")


# ---------------------------------------------------- AQR external benchmark ----
@check("AQR benchmark: period table equals the reference values")
def _():
    t = read(ROBUST / "aqr_benchmark_by_period.csv")
    ours, aqr = (t[t["series"].str.startswith(s)].set_index("period") for s in ("strategy A", "AQR"))
    for label, (s_ours, s_aqr, corr, n) in AQR_REFERENCE.items():
        need(abs(ours.loc[label, "sharpe"] - s_ours) < 6e-4 and abs(aqr.loc[label, "sharpe"] - s_aqr) < 6e-4, f"{label}: Sharpe {ours.loc[label, 'sharpe']:.4f} / {aqr.loc[label, 'sharpe']:.4f}")
        need(abs(ours.loc[label, "monthly_correlation"] - corr) < 6e-4 and ours.loc[label, "matched_months"] == n, f"{label}: correlation or months")
        first, last, _ = PERIODS[label]
        a = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True).loc[first:last, "A_x0"]
        need(abs(ours.loc[label, "sharpe"] - sharpe(a)) < 1e-9 and abs(ours.loc[label, "ann_return"] - 12 * a.mean()) < 1e-12, f"{label}: our row is not the strategy A series")
    return "; ".join(f"{k}: ours {ours.loc[k, 'sharpe']:.3f}, AQR {aqr.loc[k, 'sharpe']:.3f}, correlation {ours.loc[k, 'monthly_correlation']:.3f}, {int(ours.loc[k, 'matched_months'])} months" for k in AQR_REFERENCE)


@check("AQR benchmark: rolling 60-month Sharpe is continuous, complete-window, ddof = 1")
def _():
    roll = read(ROBUST / "aqr_rolling_sharpe.csv", parse_dates=["window_end_month"])
    months = pd.period_range("1989-12", "2024-12", freq="M")
    need(roll["window_end_month"].dt.to_period("M").tolist() == list(months), f"not one row per month from 1989-12 to 2024-12 ({len(roll)} rows)")
    need((roll["window_months"] == 60).all() and roll[["strategy_A_gross", "aqr_updated_tsmom"]].notna().all().all(), "window length or a missing value")
    a = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True)["A_x0"]
    again = np.sqrt(12) * a.rolling(60, min_periods=60).mean() / a.rolling(60, min_periods=60).std(ddof=1)
    worst = float(np.abs(again.dropna().to_numpy() - roll["strategy_A_gross"].to_numpy()).max())
    need(worst < 1e-9, f"our rolling series differs from the return series by {worst:.2e}")
    need(roll.loc[roll["window_end_month"] == "2014-12-31"].index[0] == 300, "the first window wholly after 2009 is not the 301st row")
    return f"{len(roll)} windows, first ends 1989-12, largest difference from the return series {worst:.1e}"


# ------------------------------------------------------------------ exhibits ----
@check("exhibits: every figure has PNG, PDF and its numbers")
def _():
    need(names(EXHIBITS, "*.png") == [s + ".png" for s in EXHIBIT_STEMS], f"PNG files differ: {sorted({s + '.png' for s in EXHIBIT_STEMS} ^ set(names(EXHIBITS, '*.png')))}")
    need(names(EXHIBITS, "*.pdf") == [s + ".pdf" for s in EXHIBIT_STEMS], "PDF files differ")
    need(names(EXHIBITS / "data") == [s + ".csv" for s in EXHIBIT_STEMS], "data files differ")
    need(all(len(read(EXHIBITS / "data" / f"{s}.csv")) > 0 for s in EXHIBIT_STEMS), "an empty data file")
    return f"{len(EXHIBIT_STEMS)} figures"


@check("exhibits: plotted numbers equal the result tables")
def _():
    c = read(STRAT / "tables" / "comparison.csv")
    f5 = read(EXHIBITS / "data" / "fig05_sharpe_gross_net.csv")
    both = f5.merge(c, on=["period", "strategy", "cost_multiple"], suffixes=("_fig", ""))
    need(len(both) == len(f5) == 32 and float((both["sharpe_fig"] - both["sharpe"]).abs().max()) < 1e-12, "Fig. 5 differs from comparison.csv")
    s2 = read(EXHIBITS / "data" / "figS2_rolling_sharpe_aqr.csv")
    roll = read(ROBUST / "aqr_rolling_sharpe.csv")
    need(s2.shape == roll.shape and np.allclose(s2[["strategy_A_gross", "aqr_updated_tsmom"]], roll[["strategy_A_gross", "aqr_updated_tsmom"]], rtol=0, atol=1e-12), "Fig. S2 differs from aqr_rolling_sharpe.csv")
    r = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True)
    for label, (first, last, months) in PERIODS.items():
        f6 = read(EXHIBITS / "data" / f"fig06_cumulative_net_{label}.csv", index_col=0, parse_dates=True)
        need(len(f6) == months and list(f6.columns) == list("ABCD"), f"Fig. 6 {label}: {f6.shape}")
        net = r.loc[first:last, [f"{s}_x1" for s in "ABCD"]]
        need(float(np.abs(f6.to_numpy() - net.to_numpy()).max()) < 1e-12, f"Fig. 6 {label}: plotted net returns differ from the return series")
    return "Fig. 5, Fig. 6 (both periods) and Fig. S2"


@check("dashboard: one self-contained page with the final figures and tables")
def _():
    html = (OOS / "dashboard.html").read_text(encoding="utf-8")
    need(html.count("data:image/png;base64") == len(EXHIBIT_STEMS), f"{html.count('data:image/png;base64')} embedded figures, {len(EXHIBIT_STEMS)} expected")
    need(html.count("<table") >= 6, f"{html.count('<table')} tables")
    need("<script src=" not in html and 'src="http' not in html and "<link" not in html, "the page loads something from outside")
    need("AQR" in html and "2010-2024" in html and "1985-2009" in html, "a period or the AQR check is missing")
    return f"{html.count('data:image/png;base64')} embedded figures, {len(html) // 1024} KB"


# -------------------------------------- supplementary diagnostics (post Gate 2) ----
@check("supplementary: required files in their own folder, no other")
def _():
    got = names(SUPPLEMENT, "*")
    need(got == SUPPLEMENTARY, f"missing {sorted(set(SUPPLEMENTARY) - set(got))}, unexpected {sorted(set(got) - set(SUPPLEMENTARY))}")
    need(not list(EXHIBITS.glob("figS3*")), "the supplementary figure was written into exhibits/")
    return f"{len(got)} files"


@check("supplementary: asset-class contributions sum to strategy A's gross return")
def _():
    m = read(SUPPLEMENT / "asset_class_contributions_monthly.csv", index_col=0, parse_dates=True)
    a = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True)["A_x0"]
    need(len(m) == 480 and (m.index == a.index).all(), f"{len(m)} months")
    classes = ["commodity", "equity", "bond", "currency"]
    monthly_error = float((m[classes].sum(axis=1) - a).abs().max())
    need(monthly_error < 1e-15, f"largest monthly error {monthly_error:.2e}")
    s = read(SUPPLEMENT / "asset_class_contributions.csv").set_index("key")
    c = read(STRAT / "tables" / "comparison.csv")
    worst = 0.0
    for label, (first, last, _) in PERIODS.items():
        gross = c[(c["period"] == label) & (c["strategy"] == "A") & (c["cost_multiple"] == 0)]["ann_return"].iloc[0]
        col = f"contribution_{label}_pct"
        worst = max(worst, abs(s[col].drop("total").sum() - 100 * gross), abs(s.loc["total", col] - 100 * gross),
                    float(np.abs(s[col].drop("total").to_numpy() - 1200 * m.loc[first:last, classes].mean().to_numpy()).max()))
        need(abs(s[f"share_of_return_{label}_pct"].drop("total").sum() - 100) < 1e-9, f"{label}: shares of return do not sum to 100%")
    need(worst < 1e-10, f"largest annualised error {worst:.2e} percentage points")
    need(abs(s["share_of_decline_pct"].drop("total").sum() - 100) < 1e-9 and abs(s["change_pp"].drop("total").sum() - s.loc["total", "change_pp"]) < 1e-10,
         "changes or shares of the decline do not add up")
    return f"largest monthly error {monthly_error:.1e}; largest annualised error {worst:.1e} percentage points"


@check("supplementary: mean-return tests equal the net return series and comparison.csv")
def _():
    t = read(SUPPLEMENT / "mean_return_tests.csv")
    r = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True)
    c = read(STRAT / "tables" / "comparison.csv")
    need(len(t) == 8 and (t["cost_multiple"] == 1).all() and (t["nw_lags"] == 4).all(), "rows, cost multiple or lags")
    for row in t.itertuples():
        first, last, months = PERIODS[row.period]
        x = r.loc[first:last, f"{row.strategy}_x1"]
        again = sp.mean_return_test(x, 4)
        need(row.n == months and abs(row.mean_monthly - x.mean()) < 1e-15 and abs(row.t_nw - again["t_nw"]) < 1e-9 and abs(row.p_value - again["p_value"]) < 1e-9,
             f"{row.period} {row.strategy}: not the test of the saved series")
        ref = c[(c["period"] == row.period) & (c["strategy"] == row.strategy) & (c["cost_multiple"] == 1)].iloc[0]
        need(max(abs(row.ann_return - ref["ann_return"]), abs(row.ann_vol - ref["ann_vol"]), abs(row.sharpe - ref["sharpe"]),
                 abs(row.max_drawdown - ref["max_drawdown"])) < 1e-12, f"{row.period} {row.strategy}: differs from comparison.csv")
    late = t[t["period"] == "2010-2024"].set_index("strategy")
    return "2010-2024 t: " + ", ".join(f"{s} {late.loc[s, 't_nw']:.2f}" for s in "ABCD")


@check("supplementary: cumulative wealth is the cumulated return of the replication series")
def _():
    r = read(REP / "tables" / "tsmom_returns.csv", index_col=0, parse_dates=True)
    w = read(SUPPLEMENT / "replication_cumulative_wealth.csv", index_col=0, parse_dates=True)
    need(len(w) == 300 and np.array_equal(w["tsmom_wealth"], (1 + r["TSMOM_ALL"]).cumprod()) and np.array_equal(w["passive_long_wealth"], (1 + r["LONG_ALL"]).cumprod()),
         "not (1 + r).cumprod() of TSMOM_ALL and LONG_ALL")
    v = read(SUPPLEMENT / "replication_cumulative_wealth_vol_matched.csv", index_col=0, parse_dates=True)
    for col, src in (("tsmom_wealth", "TSMOM_ALL"), ("passive_long_wealth", "LONG_ALL")):
        need(np.allclose(v[col], (1 + ev.scale_to_vol(r[src], 0.10)).cumprod(), rtol=0, atol=1e-12), f"volatility-matched {col}")
    return f"end of 2009: TSMOM {w['tsmom_wealth'].iloc[-1]:.2f}, passive long {w['passive_long_wealth'].iloc[-1]:.2f}"


@check("supplementary: drawdown series reconcile with the reported maximum drawdowns")
def _():
    r = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True)
    c = read(STRAT / "tables" / "comparison.csv")
    summary = read(SUPPLEMENT / "drawdown_summary.csv")
    worst = 0.0
    for label, (first, last, months) in PERIODS.items():
        dd = read(SUPPLEMENT / f"drawdowns_net_{label}.csv", index_col=0, parse_dates=True)
        need(len(dd) == months and list(dd.columns) == list("ABCD"), f"{label}: {dd.shape}")
        for s in "ABCD":
            need(np.allclose(dd[s], ev.drawdowns(r.loc[first:last, f"{s}_x1"]), rtol=0, atol=1e-15), f"{label} {s}: not ev.drawdowns of the net series")
            ref = c[(c["period"] == label) & (c["strategy"] == s) & (c["cost_multiple"] == 1)]["max_drawdown"].iloc[0]
            row = summary[(summary["period"] == label) & (summary["strategy"] == s)].iloc[0]
            worst = max(worst, abs(dd[s].min() - ref), abs(row["max_drawdown"] - ref))
            need(str(dd[s].idxmin().date()) == row["trough_month"], f"{label} {s}: trough month")
    need(worst < 1e-12, f"largest difference from comparison.csv {worst:.2e}")
    return f"8 series; largest difference from comparison.csv {worst:.1e}"


@check("supplementary: speculator summary is the count of the Fig. 5 tables; Fig. 6B is exported")
def _():
    s = read(SUPPLEMENT / "speculator_positions_summary.csv").set_index("period")
    out = []
    for label, base in (("1985-2009", REP), ("2010-2024", OOS)):
        by_sign = read(base / "tables" / "fig5_positions_by_sign.csv", index_col=0).dropna(subset=["positive", "negative"])
        higher = int((by_sign["positive"] > by_sign["negative"]).sum())
        need(s.loc[label, "instruments_with_both_groups"] == len(by_sign) and s.loc[label, "higher_after_positive"] == higher, f"{label}: counts")
        need(s.loc[label, "higher_after_positive"] + s.loc[label, "higher_after_negative"] + s.loc[label, "ties"] == len(by_sign), f"{label}: groups do not add up")
        event = read(base / "tables" / "fig6b_event_positions.csv", index_col=0)
        need(list(event.index) == list(range(-12, 37)) and event.notna().all().all(), f"{label}: Fig. 6B table")
        out.append(f"{label}: {higher} of {len(by_sign)}, CFTC {s.loc[label, 'cftc_first_month']} to {s.loc[label, 'cftc_last_month']}")
    return "; ".join(out)


@check("presentation sources: every file named in report/presentation_sources.md exists")
def _():
    text = (ROOT / "report" / "presentation_sources.md").read_text(encoding="utf-8")
    paths = sorted({p for p in re.findall(r"`((?:results|report|configs|src|scripts|tests)/[^`*<> ]+)`", text)})
    missing = [p for p in paths if not (ROOT / p).exists()]
    need(len(paths) >= 30 and not missing, f"{len(paths)} paths, missing {missing}")
    return f"{len(paths)} files"


# ------------------------------------------- presentation values (post Gate 2) ----
@check("presentation: required files in their own folder, no other")
def _():
    got = names(pr.OUT, "*")
    need(got == PRESENTATION_FILES, f"missing {sorted(set(PRESENTATION_FILES) - set(got))}, unexpected {sorted(set(got) - set(PRESENTATION_FILES))}")
    expected = sorted([f"{t}.csv" for t in PRESENTATION_TABLES] + [f"{t}_unrounded.csv" for t in PRESENTATION_TABLES])
    tables = names(pr.OUT / "tables", "*")
    need(tables == expected, f"tables: missing {sorted(set(expected) - set(tables))}, unexpected {sorted(set(tables) - set(expected))}")
    return f"{len(got) - 1} files and {len(tables)} table files"


@check("presentation: every saved value is what its result file holds now, rounded once")
def _():
    saved = pd.read_csv(pr.OUT / "slide_values.csv", dtype=str, keep_default_na=False).set_index("key")
    fresh = pr.slide_values(pr.collect(pr.Book(), load_config())).astype(str).set_index("key")
    need(saved.index.is_unique and list(saved.index) == list(fresh.index), "the saved keys differ from a fresh read")
    stale = [k for k in saved.index if saved.loc[k, "display"] != fresh.loc[k, "display"]]
    need(not stale, f"stale values: {stale[:5]}")
    need((saved["source_file"] != "").all(), "a value has no source file")
    missing = sorted({f for files in saved["source_file"] for f in files.split("; ") if not (ROOT / f).exists()})
    need(not missing, f"source files missing: {missing}")
    numeric = saved[saved["scale"] != ""]
    for key, row in numeric.iterrows():                               # the display is the unrounded value to the shown digits
        m = re.search(r"-?\d+(?:\.(\d+))?(e-?\d+)?", row["display"].replace(pr.MINUS, "-").replace(",", ""))
        if m.group(2):
            continue
        need(abs(float(m.group()) - float(row["scaled_value"])) <= 0.5 * 10 ** -len(m.group(1) or "") + 1e-12, f"{key}: {row['display']} is not {row['scaled_value']} rounded")
    counts = saved["status"].value_counts()
    differs = saved.index[saved["status"] == "DIFFERS"].tolist()
    in_deck = int(counts.sum() - counts.get("not in the deck", 0))
    return f"{len(saved)} values, {len(numeric)} numeric; of {in_deck} shown in the deck of 15 Dec 2026, {len(differs)} differ" + (f": {differs}" if differs else "")


@check("presentation: tables hold only listed values; every figure of the map exists")
def _():
    shown = set(pd.read_csv(pr.OUT / "slide_values.csv", dtype=str, keep_default_na=False)["display"])
    cells = 0
    for t in PRESENTATION_TABLES:
        display = pd.read_csv(pr.OUT / "tables" / f"{t}.csv", index_col=0, dtype=str, keep_default_na=False)
        unrounded = pd.read_csv(pr.OUT / "tables" / f"{t}_unrounded.csv", index_col=0)
        need(display.shape == unrounded.shape, f"{t}: display and unrounded tables differ in shape")
        need(set(display.to_numpy().ravel()) <= shown, f"{t}: a cell is not in slide_values.csv")
        cells += display.size
    figures = read(pr.OUT / "figure_map.csv")
    need(len(figures) == len(pr.FIGURES), f"{len(figures)} figures in the map, {len(pr.FIGURES)} expected")
    missing = [f for col in ("png", "pdf") for f in figures[col] if not (ROOT / f).exists()]
    missing += [d for cell in figures["data"] for d in cell.split("; ") if not (ROOT / d).exists()]
    need(not missing, f"missing {missing}")
    return f"{len(PRESENTATION_TABLES)} tables, {cells} cells; {len(figures)} figures as PNG and PDF"


@check("presentation: Checkpoint 1 comparison starts from the Checkpoint 1 submission")
def _():
    ba = read(pr.OUT / "checkpoint1_before_after.csv").set_index("key")
    ref = read(pr.CHECKPOINT1).set_index("key")
    need(list(ba.index) == list(ref.index) and np.allclose(ba["checkpoint1_value"], ref["checkpoint1_value"], rtol=0, atol=1e-12, equal_nan=True), "the before column is not configs/checkpoint1_reference.csv")
    need(ref.loc["instruments", "checkpoint1_value"] == 55 and ref.loc["test_files", "checkpoint1_value"] == 0 and ref.loc["stale_tables", "checkpoint1_value"] == 5,
         "the reference is not the Checkpoint 1 submission (55 instruments, no tests, five stale tables)")
    perf = read(REP / "tables" / "performance_summary.csv", index_col=0)
    need(abs(ba.loc["tsmom_sharpe", "final_value"] - perf.loc["TSMOM_ALL", "sharpe"]) < 1e-12, "the final Sharpe ratio is not the replication's")
    need(ba.loc["instruments", "final_value"] == len(read(REP / "tables" / "table1_instruments.csv")), "the final instrument count is wrong")
    need(ba.loc["stale_tables", "final_value"] == 0, "stale table2_kh files are back")
    text = pr.EVOLUTION.read_text(encoding="utf-8")
    need(all(f". {title}" in text for title in pr.CATEGORIES.values()) and len(re.findall(r"^- ", text.split("## 2.")[1].split("## 3.")[0], flags=re.MULTILINE)) == 5,
         "the evolution document lost a category or one of its five main points")
    need(ref.loc["rolls_backward", "checkpoint1_value"] == 125 and ref.loc["rolls_backward", "final_value"] == 0, "the roll diagnostics are not the audited ones")
    text = text.split("Deleted files:")[0]                           # the files listed after it no longer exist, by definition
    need(ba.loc["tsmom_sharpe", "checkpoint1_display"] in text and ba.loc["tsmom_sharpe", "final_display"] in text, "the evolution document does not show the Sharpe ratios")
    paths = sorted(set(re.findall(r"`((?:src|tests|configs|scripts|report|results)/[^`:*]+)", text)))
    missing = [p for p in paths if not (ROOT / p).exists()]
    tests_named = re.findall(r"`(tests/\w+\.py)::(\w+)`", text)
    missing += [f"{f}::{t}" for f, t in tests_named if f"def {t}(" not in (ROOT / f).read_text(encoding="utf-8")]
    need(not missing, f"the evolution document names something that does not exist: {missing}")
    return (f"gross Sharpe {ba.loc['tsmom_sharpe', 'checkpoint1_display']} -> {ba.loc['tsmom_sharpe', 'final_display']}; {len(paths)} files and "
            f"{len(tests_named)} tests named, all present")


@check("audit: Checkpoint 1 baseline, change table, intermediate builds and file inventory")
def _():
    from tsmom import audit
    base = read(pr.BASELINE).set_index("path")
    need(len(base) == 302 and base["git_blob_sha1"].str.fullmatch(r"[0-9a-f]{40}").all(), f"{len(base)} baseline files")
    need(not any(p.startswith(("tests/", "report/")) for p in base.index), "the baseline has a tests/ or report/ folder: it is not the Checkpoint 1 submission")
    arch = read(pr.ARCHIVES)
    need((arch["files_identical_to_baseline"] == len(base)).all() and (arch["files_not_in_baseline"] == 0).all() and arch["sha256"].str.fullmatch(r"[0-9a-f]{64}").all(),
         "a recorded ZIP of the submission does not hold exactly the baseline's files")
    saved, fresh = read(pr.INVENTORY, keep_default_na=False), pr.file_inventory()
    need(saved["path"].tolist() == fresh["path"].tolist() and saved["status"].tolist() == fresh["status"].tolist(), "report/checkpoint1_file_inventory.csv is stale: run `make presentation`")
    same = fresh.loc[fresh["status"] == "unchanged", "path"]
    need(all(audit.git_blob_sha1((ROOT / p).read_bytes()) == base.loc[p, "git_blob_sha1"] for p in same), "a file marked unchanged differs from the baseline")
    gone = fresh.loc[fresh["status"] == "deleted", "path"]
    need(gone.str.startswith("results/").all() and gone.str.contains("table2_kh_").sum() == 5, f"unexpected deletions: {gone.tolist()}")
    changes = read(pr.CHANGES, keep_default_na=False)
    need(sorted(set(changes["category"])) == list(pr.CATEGORIES) and (changes[["original", "final", "reason", "effect", "files", "verification", "classification"]] != "").all().all(),
         "the change table lacks a category or a cell")
    last = read(pr.BUILDS, dtype=str, keep_default_na=False).iloc[-1]
    final = read(pr.OUT / "checkpoint1_before_after.csv", keep_default_na=False).set_index("key")["final_display"].str.replace(pr.MINUS, "-")
    pairs = {"annual_return": "tsmom_ann_return", "volatility": "tsmom_ann_vol", "sharpe": "tsmom_sharpe", "max_drawdown": "tsmom_max_drawdown", "table2_12_1_t": "table2_12_1_t",
             "corr_aqr_original": "aqr_original_corr", "corr_aqr_updated": "aqr_updated_corr", "instruments": "instruments", "rolls_backward": "rolls_backward",
             "one_day_substitutions": "one_day_substitutions", "rolls_with_uncaptured_move": "rolls_uncaptured_move", "contracts_held_on_first_notice_1985_2024": "contracts_on_first_notice"}
    differ = {col: (last[col], final[key]) for col, key in pairs.items() if last[col] != final[key]}
    need(not differ, f"the last intermediate build is not the final build: {differ}")
    counts = fresh["status"].value_counts()
    return (f"{len(base)} baseline files; inventory {counts.get('added', 0)} added, {counts.get('modified', 0)} modified, {counts.get('unchanged', 0)} unchanged, "
            f"{counts.get('deleted', 0)} deleted; {len(changes)} changes in {changes['category'].nunique()} categories; the frozen build's recorded numbers equal the final build")


@check("paper vs replication: every printed cell of Fig. 2 and Tables 2 to 5 is listed")
def _():
    saved = read(ROOT / "report" / "paper_vs_replication.csv", keep_default_na=False)
    cells = saved.groupby(["exhibit", saved["panel"].str[0]]).size()
    expected = {("Table 2", p): 64 for p in "ABCDE"} | {("Table 3", "A"): 22, ("Table 3", "B"): 18, ("Table 3", "C"): 24, ("Table 4", "A"): 8, ("Table 4", "B"): 12,
                                                         ("Table 5", "A"): 90, ("Table 5", "B"): 35, ("Table 5", "C"): 50}
    wrong = {k: int(cells.get(k, 0)) for k, n in expected.items() if cells.get(k, 0) != n}
    need(not wrong, f"cells per panel differ from the article: {wrong}")
    need(cells["Figure 2"].sum() == 7, "Fig. 2 has lost a statistic")
    blank = saved[saved["replicated_value"] == ""]
    need(blank["qualification"].str.startswith("Not replicated:").all(), "a value without a replicated counterpart has no reason")
    need((saved.loc[saved["exhibit"] == "Table 2", "replicated_value"] != "").all(), "a Table 2 cell has no replicated value")
    return f"{len(saved)} published values, {len(saved) - len(blank)} with a replicated value, {len(blank)} marked not replicated with the reason"


@check("presentation: equations written with a source each; published ones name a page")
def _():
    eq = pd.read_csv(pr.OUT / "equations.csv", keep_default_na=False)
    tex = (ROOT / "report" / "presentation_equations.tex").read_text(encoding="utf-8")
    need(len(eq) == len(pr.EQUATIONS) and eq["id"].is_unique and (eq["source"] != "").all(), "an equation is missing or has no source")
    need(all(latex in tex for latex in eq["latex"]), "the .tex file and equations.csv differ")
    published = eq[eq["origin"] == "Published"]
    need(published["source"].str.contains(r"pp?\. \d+").all(), "a published equation has no page")
    need(eq.loc[eq["id"] == "mop_instrument", "source"].str.contains(r"p\. 236, Eq\. \(5\)").all(), "Eq. (5) is not cited to p. 236")
    need(eq.loc[eq["id"] == "mop_volatility", "source"].str.contains(r"p\. 233, Eq\. \(1\)").all(), "Eq. (1) is not cited to p. 233")
    return f"{len(eq)} equations: {len(published)} published, {int((eq['origin'] == 'Adapted').sum())} adapted, {int(eq['origin'].str.startswith('Ours').sum())} ours"


# --------------------------------------------------------------------- guide ----
@check("guide: every chart of the build is in the registry, and Figures 1 to 7 of the paper carry their journal page")
def _():
    from tsmom import guide
    saved, fresh = read(guide.REPORT / "chart_inventory.csv", keep_default_na=False, dtype=str), guide.chart_inventory()   # raises if a PNG is unlisted
    need(saved["png"].tolist() == fresh["png"].tolist() and saved["mop_page"].tolist() == fresh["mop_page"].tolist(), "report/chart_inventory.csv is stale: run `make guide`")
    need(len(fresh) == 2 * len(FIGURES) + len(EXHIBIT_STEMS) + 5, f"{len(fresh)} charts")
    pages = {1: "234", 2: "237", 3: "239", 4: "239", 5: "245", 6: "246", 7: "247"}
    rep = fresh[fresh["png"].str.startswith("results/replication/")]
    for n, page in pages.items():
        hit = rep[rep["mop_exhibit"].str.startswith(f"MOP Figure {n}")]
        need(len(hit) >= 1 and (hit["mop_page"] == page).all(), f"Figure {n} of the paper is not mapped to page {page}")
    linked = fresh[fresh["mop_page"] != ""]
    need(all(link.endswith(f"#page={int(re.match(r'\d+', page).group()) - 227}") for link, page in zip(linked["paper_link"], linked["mop_page"])), "a link does not open the cited page")
    files = {m for cell in fresh["source_data"] for m in re.findall(r"results/[\w./-]+\.csv", cell)}
    need(all((ROOT / f).exists() for f in files), "a data file named in the registry is missing")
    need((fresh.loc[fresh["png"].str.startswith("results/extension/figures/"), "relation"].str.startswith("Extension")).all(), "a 2010-2024 figure is not labelled as our extension")
    return f"{len(fresh)} charts, {len(linked)} mapped to a page of the paper, {(fresh['in_figure_map'] == 'no').sum()} charts not in figure_map.csv"


@check("guide: every number of the final deck is traced, and every result agrees with its result file")
def _():
    from tsmom import deck, guide
    slides = deck.read_deck(guide.DECK)
    values = pd.read_csv(pr.OUT / "slide_values.csv", dtype=str, keep_default_na=False)
    fresh = guide.deck_number_trace(slides, values)                     # raises if the deck and configs/deck_number_map.csv differ
    saved = pd.read_csv(guide.REPORT / "deck_number_trace.csv", dtype=str, keep_default_na=False)
    need(saved[["number", "key", "status"]].equals(fresh[["number", "key", "status"]].astype(str).reset_index(drop=True)), "report/deck_number_trace.csv is stale: run `make guide`")
    results_ = fresh[fresh["key"] != ""]
    differ = results_[results_["status"] == "DIFFERS"]
    need(differ.empty, f"numbers of the deck that differ from the result files: {differ[['slide', 'number', 'key']].to_dict('records')}")
    need(len(slides) == 17 and (fresh.loc[fresh["key"] == "", "kind"].isin(["period", "parameter", "citation", "label"])).all(), "a number of the deck is unclassified")
    return f"{len(fresh)} numbers on {len(slides)} slides; {len(results_)} results, all equal to their result file at the deck's rounding"


@check("guide: the points stored in the deck's native charts equal the result files")
def _():
    from tsmom import deck, guide
    points = guide.deck_chart_data(deck.read_deck(guide.DECK))          # raises if a series of the deck is unknown or has a different length
    series = guide.deck_chart_series(points)
    need((series["status"] == "matches").all(), f"chart series that differ: {series.loc[series['status'] != 'matches', ['slide', 'series']].to_dict('records')}")
    saved = pd.read_csv(guide.REPORT / "deck_chart_data.csv", float_precision="round_trip")
    need(len(saved) == len(points) and np.array_equal(saved["deck_value"].to_numpy(), points["deck_value"].to_numpy()), "report/deck_chart_data.csv is stale: run `make guide`")
    return f"{len(points)} points in {len(series)} series, largest difference {points['abs_difference'].max():.1e}"


@check("guide: headline Sharpe ratios recomputed from the monthly returns equal the cross-check values")
def _():
    r = read(STRAT / "series" / "returns.csv", index_col=0, parse_dates=True)
    ours = {p: sharpe(r.loc[PERIODS[p][0]:PERIODS[p][1], "A_x0"]) for p in PERIODS}
    need(f"{ours['1985-2009']:.3f}" == "1.349" and f"{ours['2010-2024']:.3f}" == "0.274", f"strategy A gross Sharpe {ours}")
    orig = read(REP / "tables" / "aqr_comparison.csv").query("dataset == 'original paper data' and series == 'ALL'").iloc[0]
    need(abs(orig["ours_sharpe"] - ours["1985-2009"]) < 1e-12 and f"{orig['aqr_sharpe']:.3f}" == "1.385" and f"{orig['corr']:.3f}" == "0.886", "comparison with AQR's original paper data")
    by = read(ROBUST / "aqr_benchmark_by_period.csv")
    for p, aqr, corr in (("1985-2009", "1.411", "0.917"), ("2010-2024", "0.346", "0.972")):
        mine, theirs = by[(by["period"] == p) & by["series"].str.startswith("strategy A")].iloc[0], by[(by["period"] == p) & by["series"].str.startswith("AQR")].iloc[0]
        need(abs(mine["sharpe"] - ours[p]) < 1e-12 and f"{theirs['sharpe']:.3f}" == aqr and f"{mine['monthly_correlation']:.3f}" == corr, f"comparison with AQR's updated factor, {p}")
    t = read(OOS / "tables" / "table2_ALL_t_alpha.csv").set_index("k").loc[12, "1"]
    need(f"{t:.2f}" == "0.66" and abs(t - 0.6649846) < 1e-6, f"out-of-sample (12, 1) alpha t-statistic {t}")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    need("2.1% (t 0.66); alpha after market" in readme, "the README does not quote the out-of-sample (12, 1) alpha t-statistic as 0.66")
    return f"A {ours['1985-2009']:.3f} and {ours['2010-2024']:.3f}; AQR 1.385, 1.411, 0.346; correlations 0.886, 0.917, 0.972; out-of-sample (12, 1) t {t:.7f}"


@check("guide: the guide, the final deck and the companion files are in report/ and linked from the top of the README")
def _():
    from tsmom import deck, guide
    for f in (guide.GUIDE_PDF, guide.APPENDIX_PDF, guide.DECK, guide.REPORT / "dashboard.html", guide.REPORT / "slide_values.csv"):
        need(f.exists() and f.stat().st_size > 0, f"{f.relative_to(ROOT)} is missing")
    need(guide.GUIDE_PDF.read_bytes()[:5] == b"%PDF-" and guide.APPENDIX_PDF.read_bytes()[:5] == b"%PDF-", "the guide or its appendix is not a PDF")
    need((guide.REPORT / "slide_values.csv").read_bytes() == (pr.OUT / "slide_values.csv").read_bytes(), "report/slide_values.csv is not the copy of results/presentation/slide_values.csv: run `make guide`")
    need((guide.REPORT / "dashboard.html").read_bytes() == (OOS / "dashboard.html").read_bytes(), "report/dashboard.html is not the copy of results/extension/dashboard.html: run `make guide`")
    slides = deck.read_deck(guide.DECK)
    pictures = names(guide.REPORT / "slides", "slide-*.jpg")
    need(len(pictures) == len(slides), f"{len(pictures)} slide pictures for {len(slides)} slides")
    top = "\n".join((ROOT / "README.md").read_text(encoding="utf-8").splitlines()[:16])
    need(f"(report/{guide.GUIDE_PDF.name})" in top and f"(report/{guide.DECK.name})" in top, "the README does not link the guide and the deck near its top")
    return f"{guide.GUIDE_PDF.name} and its appendix, {guide.DECK.name} ({len(slides)} slides), 4 companion tables, dashboard copy"


# ---------------------------------------------------------------- repository ----
@check("repository: tests/, report/ and the documents the feedback asked for")
def _():
    tests = names(ROOT / "tests", "test_*.py")
    need(len(tests) >= 15 and "test_features.py" in tests and "test_fail_loudly.py" in tests, f"{len(tests)} test files")
    look_ahead = sum("look-ahead" in p.read_text() or "look_ahead" in p.read_text() for p in (ROOT / "tests").glob("test_*.py"))
    need(look_ahead >= 4, f"look-ahead tests found in {look_ahead} test files, 4 expected")
    for f in ("paper_vs_replication.md", "paper_vs_replication.csv", "checkpoint1_response.md", "extension_specification.md", "code_walkthrough.pdf",
              "presentation_sources.md"):
        need((ROOT / "report" / f).exists(), f"report/{f} is missing")
    ignore = [ln.strip() for ln in (ROOT / ".gitignore").read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    need(not any(ln.lstrip("/").startswith(("report", "tests")) for ln in ignore), ".gitignore excludes report/ or tests/")
    readme = (ROOT / "README.md").read_text()
    need(bool(re.search(r"Daniel Rodden \(\w+\d+\)", readme)) and bool(re.search(r"Zoey Fan \(\w+\d+\)", readme)), "README does not name both team members with their UNIs")
    if "[INSERT UNI]" in readme:
        todo.append(f"README.md still has {readme.count('[INSERT UNI]')} placeholder(s) '[INSERT UNI]': enter the UNIs before submitting")
    makefile = (ROOT / "Makefile").read_text()
    need("pytest" in makefile and (ROOT / "tests").is_dir(), "`make test` has nothing to run")
    return f"{len(tests)} test files"


@check("repository: no machine-specific path or credential in code, settings or documents")
def _():
    hits = []
    for pattern in ("src/tsmom/*.py", "scripts/*.py", "tests/*.py", "configs/*", "Makefile", "README.md", "report/*.md", "report/*.tex"):
        for p in ROOT.glob(pattern):
            if p.is_file() and p.name != "05_verify.py":
                text = p.read_text(encoding="utf-8", errors="ignore")
                if any(marker in text for marker in ("/home/", "/Users/", "C:\\Users", "/mnt/user-data")):
                    hits.append(p.relative_to(ROOT).as_posix())
    need(not hits, f"absolute path in {hits}")
    need(not any((ROOT / f).exists() for f in (".env", ".pgpass", "s3_credentials.json")), "a credentials file is in the repository")


def main() -> int:
    counted = pd.read_csv(pr.OUT / "slide_values.csv", dtype=str, keep_default_na=False).set_index("key")["display"].get("n2_final_verification_checks", "")
    total = len(results) + 1                                         # this check included
    results.append(("presentation: the number of checks quoted in the Checkpoint 1 comparison is this run's", counted == str(total),
                    f"{total} checks" if counted == str(total) else f"the comparison says {counted}, this run has {total}: run `make presentation`, then `make verify` again"))
    width = max(len(name) for name, _, _ in results)
    lines = ["Final verification report", "",
             "Checks on the result files in results/ and report/ (scripts/05_verify.py).  They test file names, columns,",
             "panels and numbers against each other and against the approved reference values.  They do not rebuild",
             "anything from data/raw: `make reproduce` does that, and needs the licensed data.", ""]
    for name, ok, detail in results:
        lines.append(f"{'ok    ' if ok else 'FAILED'}  {name:<{width}}  {detail}".rstrip())
    failed = [name for name, ok, _ in results if not ok]
    lines += ["", *[f"TO DO   {item}" for item in todo]]
    lines += ["", f"{len(results) - len(failed)} of {len(results)} checks passed" + ("" if not failed else f"; FAILED: {'; '.join(failed)}"),
              "VERIFY OK" if not failed else "VERIFY FAILED", ""]
    text = "\n".join(lines)
    print(text)
    REPORT.write_text(text, encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
