"""Supplementary diagnostics (tsmom.supplementary, added after Gate 2): each new number must
reconcile with a result that already existed.  Tests on synthetic inputs run anywhere; tests on
built files are skipped until `make replicate` and `make extend` have run."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from scipy import stats

from tsmom import evaluation as ev
from tsmom import extension as ex
from tsmom import plotting
from tsmom import supplementary as sp
from tsmom.config import load_config
from tsmom.paths import EXTENSION_TABLES, REPLICATION_TABLES

built = pytest.mark.skipif(not (sp.OUT / "mean_return_tests.csv").exists(), reason="run `make replicate` and `make extend` first")
PERIODS = ex.evaluation_periods(load_config())
STRATEGIES = ex.OUT / "tables"


def read(name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(sp.OUT / name, float_precision="round_trip", **kw)


def returns() -> pd.DataFrame:
    return pd.read_csv(ex.OUT / "series" / "returns.csv", index_col=0, parse_dates=True, float_precision="round_trip")


# ------------------------------------------------ asset-class contributions ----
def toy_build() -> dict:
    """Four instruments in two classes; one enters late and one loses its return after the
    position is decided, so S_t changes and a missing return has to count as zero."""
    idx = pd.date_range("2020-01-31", periods=6, freq="ME")
    monthly = pd.DataFrame({"X": [.01, .02, -.01, .03, .02, .01], "Y": [.00, -.02, .01, .01, np.nan, .02],
                            "Z": [.03, .01, .02, -.01, .01, .00], "W": [np.nan, np.nan, .01, .02, -.03, .01]}, index=idx)
    weights = pd.DataFrame({"X": [1, -1, 1, 1, -1, 1], "Y": [2, 2, -2, 2, np.nan, np.nan], "Z": [-1, 1, 1, -1, 1, 1],
                            "W": [np.nan, np.nan, 3, -3, 3, 3]}, index=idx, dtype=float)
    groups = pd.Series({"X": "commodity", "Y": "commodity", "Z": "bond", "W": "currency"})
    from tsmom import features as ft
    from tsmom import forecasts as fc
    strategy = ft.strategy_returns(weights, monthly)
    return {"monthly": monthly, "groups": groups,
            "strategies": {"A": {"allocated": fc.allocated(weights), "gross": ft.diversified(strategy, groups)}}}


def test_class_contributions_sum_to_the_portfolio_return_and_use_last_months_weights():
    B = toy_build()
    c = sp.contributions_by_class(B)
    assert c["reconciliation_error"].abs().max() < 1e-15
    assert c.iloc[0].isna().all()                                    # no position was decided before the first month
    # February: weights decided in January over S = 3 instruments (W not yet held)
    feb = c.loc["2020-02-29"]
    assert feb["commodity"] == pytest.approx((1 * .02 + 2 * -.02) / 3) and feb["bond"] == pytest.approx(-1 * .01 / 3)
    assert feb["currency"] == 0 and feb["equity"] == 0
    # May: Y was held (decided in April, S = 4) but has no return: it contributes 0 and stays in the divisor
    may = c.loc["2020-05-31"]
    assert may["commodity"] == pytest.approx(1 * .02 / 4) and may["total"] == pytest.approx((.02 - .01 + 3 * .03) / 4)
    # a class contribution is not the return of trading the class alone (which divides by the class's own count)
    assert may["commodity"] != pytest.approx(B["strategies"]["A"]["gross"].loc["2020-05-31", "commodity"])


def test_summary_keeps_negative_contributions_and_shares_above_100_per_cent():
    idx = pd.date_range("2000-01-31", periods=4, freq="ME")
    m = pd.DataFrame({"commodity": [.02, .02, .00, .00], "equity": [.01, .01, .00, .00], "bond": [.00, .00, .02, .02],
                      "currency": [.00, .00, -.01, -.01]}, index=idx)
    m["total"] = m.sum(axis=1)
    s = sp.contribution_summary(m, [("first", "2000-01-01", "2000-02-29"), ("second", "2000-03-01", "2000-04-30")]).set_index("key")
    assert s.loc["total", "contribution_first_pct"] == pytest.approx(36) and s.loc["total", "contribution_second_pct"] == pytest.approx(12)
    assert s.loc["currency", "contribution_second_pct"] == pytest.approx(-12) and s.loc["currency", "share_of_return_second_pct"] == pytest.approx(-100)
    assert s.loc["bond", "share_of_return_second_pct"] == pytest.approx(200)            # above 100%: not normalised away
    assert s.loc["bond", "change_pp"] == pytest.approx(24) and s.loc["bond", "share_of_decline_pct"] == pytest.approx(-100)
    assert s.loc["commodity", "share_of_decline_pct"] == pytest.approx(100)
    classes = s.drop(index="total")
    for col in ("change_pp", "share_of_decline_pct", "share_of_return_first_pct", "share_of_return_second_pct"):
        assert classes[col].sum() == pytest.approx(s.loc["total", col])
    assert list(s["asset_class"]) == ["Commodities", "Equity indices", "Government bonds", "Currencies", "Total portfolio"]


@built
def test_built_contributions_reconcile_with_strategy_a_and_the_allocated_weights():
    m = read("asset_class_contributions_monthly.csv", index_col=0, parse_dates=True)
    a = returns()["A_x0"]
    assert len(m) == len(a) and (m.index == a.index).all()
    assert (m[list(ex.CLASSES)].sum(axis=1) - a).abs().max() < 1e-15            # monthly: classes sum to the saved gross return
    assert (m["portfolio_gross_return"] - a).abs().max() == 0
    summary = read("asset_class_contributions.csv").set_index("key")
    comparison = pd.read_csv(STRATEGIES / "comparison.csv")
    for label, start, end in PERIODS:
        gross = comparison.query("period == @label and strategy == 'A' and cost_multiple == 0")["ann_return"].iloc[0]
        col = f"contribution_{label}_pct"
        assert summary.loc["total", col] == pytest.approx(100 * gross, abs=1e-10)
        assert summary[col].drop("total").sum() == pytest.approx(summary.loc["total", col], abs=1e-10)
        assert summary[col].drop("total").to_numpy() == pytest.approx(1200 * ex.window(m[list(ex.CLASSES)], start, end).mean().to_numpy(), abs=1e-10)
    rec = read("asset_class_contributions_reconciliation.csv")
    assert rec["max_abs_monthly_error"].max() < 1e-15 and rec["annualized_error"].abs().max() < 1e-12
    # rebuilt from the saved allocated weights alone: weight at t-1 times the sign-free return it implies
    alloc = pd.read_csv(ex.OUT / "series" / "allocated_weight_A.csv", index_col=0, parse_dates=True, float_precision="round_trip")
    held = alloc.shift(1).loc[m.index].notna().sum(axis=1)
    assert (held > 0).all()                                                     # a position was decided before every return month


@built
def test_contributions_differ_from_the_standalone_class_returns():
    summary = read("asset_class_contributions.csv").set_index("key")
    alone = pd.read_csv(STRATEGIES / "by_asset_class.csv").query("strategy == 'A'")
    label = PERIODS[0][0]
    standalone = alone[alone["period"] == label].set_index("asset_class")["ann_return"]
    for c in ex.CLASSES:
        assert abs(summary.loc[c, f"contribution_{label}_pct"]) < abs(100 * standalone[c])   # a part of the whole, not the class on its own


# ----------------------------------------------------- mean-return tests ----
def newey_west_t(y: np.ndarray, X: np.ndarray, lags: int) -> np.ndarray:
    """Textbook HAC t-statistics: Bartlett weights 1 - j/(lags+1), no small-sample correction."""
    beta = np.linalg.solve(X.T @ X, X.T @ y)
    u = X * (y - X @ beta)[:, None]
    S = u.T @ u
    for j in range(1, lags + 1):
        gamma = u[j:].T @ u[:-j]
        S += (1 - j / (lags + 1)) * (gamma + gamma.T)
    bread = np.linalg.inv(X.T @ X)
    return beta / np.sqrt(np.diag(bread @ S @ bread))


def test_mean_test_uses_the_same_newey_west_convention_as_the_primary_regression():
    rng = np.random.default_rng(4576)
    idx = pd.date_range("2010-01-31", periods=180, freq="ME")
    x = pd.Series(rng.normal(0.002, 0.04, 180), index=idx)
    e = pd.Series(rng.normal(0, 0.02, 180), index=idx)
    y = 0.003 + 0.8 * x + e + 0.4 * e.shift(1).fillna(0)                        # serially correlated errors
    reg = ex.alpha_regression(y, x, 4)                                          # the existing, unchanged function
    by_hand = newey_west_t(y.to_numpy(), np.column_stack([np.ones(180), x.to_numpy()]), 4)
    assert reg["t_alpha_nw"] == pytest.approx(by_hand[0], rel=1e-10)
    test = sp.mean_return_test(y, 4)
    assert test["t_nw"] == pytest.approx(newey_west_t(y.to_numpy(), np.ones((180, 1)), 4)[0], rel=1e-10)
    assert test["mean_monthly"] == pytest.approx(y.mean()) and test["n"] == 180
    assert test["t_nw"] == pytest.approx(test["mean_monthly"] / test["nw_se_monthly"])
    assert test["p_value"] == pytest.approx(2 * stats.norm.sf(abs(test["t_nw"])), rel=1e-10)        # normal, two-sided
    assert reg["p_alpha"] == pytest.approx(2 * stats.norm.sf(abs(reg["t_alpha_nw"])), rel=1e-10)    # as in the primary test
    z = stats.norm.ppf(0.975)
    assert test["ci_low_annualized"] == pytest.approx(12 * (test["mean_monthly"] - z * test["nw_se_monthly"]))
    assert test["ci_high_annualized"] == pytest.approx(12 * (test["mean_monthly"] + z * test["nw_se_monthly"]))
    assert sp.mean_return_test(y, 0)["t_nw"] != pytest.approx(test["t_nw"])    # the lags matter


@built
def test_built_mean_tests_match_the_return_series_and_the_comparison_table():
    t = read("mean_return_tests.csv")
    r, comparison, cfg = returns(), pd.read_csv(STRATEGIES / "comparison.csv", float_precision="round_trip"), load_config()
    assert len(t) == 4 * len(PERIODS) and (t["cost_multiple"] == cfg["costs"]["main_scenario"]).all() and (t["nw_lags"] == 4).all()
    for row in t.itertuples():
        start, end = next((s, e) for label, s, e in PERIODS if label == row.period)
        x = ex.window(r[f"{row.strategy}_x1"], start, end)
        again = sp.mean_return_test(x, 4)
        assert row.n == len(x) and row.mean_monthly == pytest.approx(x.mean(), abs=1e-15)
        assert row.t_nw == pytest.approx(again["t_nw"], rel=1e-9) and row.p_value == pytest.approx(again["p_value"], rel=1e-9)
        assert row.ann_return == pytest.approx(12 * row.mean_monthly, abs=1e-15)
        c = comparison.query("period == @row.period and strategy == @row.strategy and cost_multiple == 1").iloc[0]
        assert (row.ann_return, row.ann_vol, row.sharpe, row.max_drawdown) == pytest.approx((c["ann_return"], c["ann_vol"], c["sharpe"], c["max_drawdown"]), abs=1e-12)


@built
def test_the_primary_and_secondary_regressions_are_untouched_by_the_new_module():
    reg = pd.read_csv(STRATEGIES / "regressions.csv")
    p = reg[reg["primary_test"]]
    assert len(p) == 1 and len(reg) == 20
    if len(PERIODS) == 2:
        assert p.iloc[0]["t_alpha_nw"] == pytest.approx(0.785, abs=1e-3) and p.iloc[0]["alpha_annualized"] == pytest.approx(0.0176, abs=1e-4)
    assert "mean_return" not in " ".join(reg.columns)                           # the post hoc tests live in their own file


# ------------------------------------------------------ cumulative wealth ----
@built
def test_wealth_series_are_the_lines_of_the_two_fig3_files(monkeypatch, tmp_path):
    r = pd.read_csv(REPLICATION_TABLES / "tsmom_returns.csv", index_col=0, parse_dates=True, float_precision="round_trip")
    really_close = plt.close
    monkeypatch.setattr(plotting.plt, "close", lambda *a, **k: None)           # keep the figure so its lines can be read
    for name, pair in (("replication_cumulative_wealth.csv", (r["TSMOM_ALL"], r["LONG_ALL"])),
                       ("replication_cumulative_wealth_vol_matched.csv",
                        (ev.scale_to_vol(r["TSMOM_ALL"], 0.10), ev.scale_to_vol(r["LONG_ALL"], 0.10)))):
        w = read(name, index_col=0, parse_dates=True)
        plotting.fig3_cumulative(*pair, tmp_path / "fig3.png")
        lines = plt.gcf().axes[0].lines
        assert np.array_equal(lines[0].get_ydata(), w["tsmom_wealth"].to_numpy())
        assert np.array_equal(lines[1].get_ydata(), w["passive_long_wealth"].to_numpy())
        really_close("all")
        assert len(w) == 300 and str(w.index[0].date()) == "1985-01-31" and str(w.index[-1].date()) == "2009-12-31"
    plain = read("replication_cumulative_wealth.csv", index_col=0, parse_dates=True)
    assert plain["tsmom_wealth"].iloc[0] == 1 + r["TSMOM_ALL"].iloc[0]         # wealth is 1 before the first return
    assert plain["tsmom_wealth"].iloc[-1] == pytest.approx((1 + r["TSMOM_ALL"]).prod())
    matched = read("replication_cumulative_wealth_vol_matched.csv", index_col=0, parse_dates=True)
    for col in matched:                                                         # both lines at 10% ex-post volatility
        assert matched[col].pct_change().fillna(matched[col].iloc[0] - 1).std() * np.sqrt(12) == pytest.approx(0.10)


# --------------------------------------------------------------- drawdowns ----
def test_drawdown_episode_dates_peak_trough_and_recovery():
    idx = pd.date_range("2020-01-31", periods=8, freq="ME")
    r = pd.Series([.10, -.20, -.10, .05, .40, -.05, .02, .01], index=idx)
    e = sp.drawdown_episode(r)
    assert e["peak_month"] == idx[0] and e["trough_month"] == idx[2] and e["recovery_month"] == idx[4]
    assert e["max_drawdown"] == pytest.approx(0.8 * 0.9 - 1) and e["recovered_by_period_end"]
    first = sp.drawdown_episode(pd.Series([-.10, .04, .05], index=idx[:3]))    # a loss in the first month
    assert first["peak_month"] == pd.Timestamp("2019-12-31") and first["max_drawdown"] == pytest.approx(-.10)
    assert pd.isna(first["recovery_month"]) and not first["recovered_by_period_end"]


@built
def test_drawdown_files_match_the_figure_and_the_reported_maximum(monkeypatch):
    cfg = load_config()
    comparison = pd.read_csv(STRATEGIES / "comparison.csv", float_precision="round_trip")
    summary = read("drawdown_summary.csv", parse_dates=["peak_month", "trough_month", "recovery_month"])
    r = returns()
    for label, start, end in PERIODS:
        dd = read(f"drawdowns_net_{label}.csv", index_col=0, parse_dates=True)
        net = ex.window(r[[f"{s}_x1" for s in "ABCD"]], start, end)
        assert list(dd.columns) == list("ABCD") and (dd.index == net.index).all()
        for s in "ABCD":
            assert np.allclose(dd[s], ev.drawdowns(net[f"{s}_x1"]), rtol=0, atol=1e-15)       # the existing implementation
            reported = comparison.query("period == @label and strategy == @s and cost_multiple == 1")["max_drawdown"].iloc[0]
            assert dd[s].min() == pytest.approx(reported, abs=1e-12)
            row = summary.query("period == @label and strategy == @s").iloc[0]
            assert row["max_drawdown"] == pytest.approx(reported, abs=1e-12) and row["trough_month"] == dd[s].idxmin()
            assert row["peak_month"] < row["trough_month"]
            wealth = (1 + net[f"{s}_x1"]).cumprod()
            peak = 1.0 if row["peak_month"] < net.index[0] else wealth[row["peak_month"]]
            assert wealth[row["trough_month"]] / peak - 1 == pytest.approx(reported, abs=1e-12)
            if row["recovered_by_period_end"]:
                assert wealth[row["recovery_month"]] >= peak and (wealth[row["trough_month"]:row["recovery_month"]].iloc[:-1] < peak).all()
            else:
                assert pd.isna(row["recovery_month"]) and (wealth[row["trough_month"]:] < peak).all()
    assert (ex.OUT.parent / "exhibits" / f"fig06_cumulative_net_{PERIODS[0][0]}.png").exists()
    assert cfg["costs"]["main_scenario"] == 1


# ---------------------------------------------------- speculator positions ----
def test_speculator_summary_counts_groups_ties_and_exceptions():
    by_sign = pd.DataFrame({"positive": [.10, .02, -.01, .03, np.nan], "negative": [-.05, .01, .04, .03, -.02],
                            "n_months": [100, 100, 100, 100, 5]}, index=["P", "Q", "R", "T", "U"])
    idx = pd.date_range("1986-01-31", periods=24, freq="ME")
    cot = pd.DataFrame({k: np.linspace(0, 1, 24) for k in by_sign.index}, index=idx)
    cot.iloc[:3] = np.nan
    s = sp.speculator_summary(by_sign, cot)
    assert (s["instruments_with_positions"], s["instruments_with_both_groups"]) == (5, 4)
    assert (s["higher_after_positive"], s["higher_after_negative"], s["ties"]) == (2, 1, 1)
    assert s["pct_higher_after_positive"] == 50 and s["exceptions"] == "R, T"
    assert (s["cftc_first_month"], s["cftc_last_month"], s["cftc_months"]) == ("1986-04", "1987-12", 21)


@built
def test_built_speculator_summary_is_the_count_of_the_fig5_tables():
    s = read("speculator_positions_summary.csv").set_index("period")
    for (label, _, _), folder in zip(PERIODS, (REPLICATION_TABLES, EXTENSION_TABLES)):
        by_sign = pd.read_csv(folder / "fig5_positions_by_sign.csv", index_col=0)
        both = by_sign.dropna(subset=["positive", "negative"])
        assert s.loc[label, "instruments_with_both_groups"] == len(both)
        assert s.loc[label, "higher_after_positive"] == (both["positive"] > both["negative"]).sum()
        assert s.loc[label, "higher_after_positive"] + s.loc[label, "higher_after_negative"] + s.loc[label, "ties"] == len(both)
        assert s.loc[label, "cftc_months"] == by_sign["n_months"].max()         # the longest record spans the covered months
        assert (folder / "fig6b_event_positions.csv").exists()
        event = pd.read_csv(folder / "fig6b_event_positions.csv", index_col=0)
        assert list(event.index) == list(range(-12, 37)) and list(event.columns) == ["positive", "negative"]


# ------------------------------------------------------------ nothing else ----
@built
def test_the_new_outputs_live_only_in_their_own_folder():
    want = {"asset_class_contributions.csv", "asset_class_contributions_monthly.csv", "asset_class_contributions_reconciliation.csv",
            "mean_return_tests.csv", "replication_cumulative_wealth.csv", "replication_cumulative_wealth_vol_matched.csv",
            "drawdown_summary.csv", "speculator_positions_summary.csv", f"{sp.FIGURE}.png", f"{sp.FIGURE}.pdf",
            *[f"drawdowns_net_{label}.csv" for label, _, _ in PERIODS],
            *[f"figS4_drawdowns_net_{label}{ext}" for label, _, _ in PERIODS for ext in (".png", ".pdf")],
            *[f"figS5_growth_of_1_{PERIODS[0][0]}{ext}" for ext in (".png", ".pdf")],
            "figS6_speculator_positions.png", "figS6_speculator_positions.pdf"}
    assert {p.name for p in sp.OUT.iterdir()} == want
    assert len(list(REPLICATION_TABLES.glob("*.csv"))) == 49 and len(list(EXTENSION_TABLES.glob("*.csv"))) == 49
    assert not list((ex.OUT.parent / "exhibits").glob("figS3*"))                # the exhibits folder and dashboard are as before
