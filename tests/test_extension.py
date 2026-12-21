"""Checks on the extension as built (results/extension/strategies, written by `make extend`):
the frozen baseline is reproduced, the gate holds, and costs reconcile.  Skipped until it has run."""
import copy

import numpy as np
import pandas as pd
import pytest

from tsmom import costs
from tsmom import extension as ex
from tsmom.config import load_config
from tsmom.paths import PROCESSED_DATA_DIR

TABLES, SERIES = ex.OUT / "tables", ex.OUT / "series"
pytestmark = pytest.mark.skipif(not ((SERIES / "returns.csv").exists() and (PROCESSED_DATA_DIR / "monthly_returns.parquet").exists()),
                                reason="run `make build` and `make extend` first")
gate_open = pytest.mark.skipif(len(ex.evaluation_periods(load_config())) < 2, reason="the 2010-2024 gate is closed")


def read(path, **kwargs) -> pd.DataFrame:
    return pd.read_csv(path, index_col=0, parse_dates=True, float_precision="round_trip", **kwargs)


@pytest.fixture(scope="module")
def cfg():
    return load_config()


@pytest.fixture(scope="module")
def returns():
    return read(SERIES / "returns.csv")


def test_strategy_a_is_the_frozen_step_11_baseline_month_for_month(returns):
    """All 300 gross monthly returns of 1985-2009 equal the frozen replication's.  The tolerance of
    1e-12 allows for the last binary digit, which differs between processors (2.8e-17 on Apple silicon)."""
    frozen = read(ex.BASELINE_REFERENCE)["TSMOM_ALL"]
    ours = returns.loc["1985-01-31":"2009-12-31", "A_x0"]
    assert len(frozen) == len(ours) == 300 and ours.index.equals(frozen.index)
    assert (ours - frozen).abs().max() < 1e-12
    ann_return, ann_vol = 12 * ours.mean(), np.sqrt(12) * ours.std()
    level = (1 + ours).cumprod()
    assert round(ann_return, 4) == 0.1647 and round(ann_vol, 4) == 0.1221
    assert round(ann_return / ann_vol, 3) == 1.349 and round((level / level.cummax() - 1).min(), 3) == -0.162


def test_nothing_after_the_gate_is_written(cfg):
    gate = pd.Timestamp(cfg["extension"]["evaluate_through"]) + pd.offsets.MonthEnd(0)
    for path in SERIES.glob("*.csv"):
        assert read(path).index.max() <= gate, path.name
    allowed = {label for label, _, _ in ex.evaluation_periods(cfg)}
    for path in TABLES.glob("*.csv"):
        table = pd.read_csv(path)
        if "period" in table:
            assert set(table["period"]) <= allowed, path.name


def test_the_gate_decides_which_periods_are_evaluated(cfg):
    def periods(gate):
        c = copy.deepcopy(cfg)
        c["extension"]["evaluate_through"] = gate
        return [label for label, _, _ in ex.evaluation_periods(c)]
    assert periods("2009-12-31") == ["1985-2009"]
    assert periods("2017-06-30") == ["1985-2009"]                       # a part of the later sample is never reported
    assert periods(cfg["sample"]["extension_end"]) == ["1985-2009", "2010-2024"]


def test_zero_cost_column_is_gross_and_the_other_scenarios_scale_exactly(returns):
    for name in "ABCD":
        drag = returns[f"{name}_x0"] - returns[f"{name}_x1"]
        assert (drag >= 0).all() and drag.sum() > 0
        for multiple in ("0.5", "2"):
            np.testing.assert_allclose(returns[f"{name}_x0"] - returns[f"{name}_x{multiple}"], float(multiple) * drag,
                                       rtol=0, atol=1e-15)


def test_monthly_costs_reconcile_with_gross_minus_net_and_with_the_tables(returns):
    monthly = read(SERIES / "costs_monthly.csv")
    costs_table = pd.read_csv(TABLES / "costs.csv")
    comparison = pd.read_csv(TABLES / "comparison.csv")
    by_class = pd.read_csv(TABLES / "cost_by_class.csv")
    by_instrument = pd.read_csv(TABLES / "cost_by_instrument.csv")
    for name in "ABCD":
        total = monthly[f"{name}_rollover"] + monthly[f"{name}_rebalancing"]
        np.testing.assert_allclose(returns[f"{name}_x0"] - returns[f"{name}_x1"], total, rtol=0, atol=1e-15)
        for period in costs_table["period"].unique():
            row = costs_table.query("period == @period and strategy == @name and cost_multiple == 1").iloc[0]
            assert row["rollover_ann"] + row["rebalancing_ann"] == pytest.approx(row["total_ann"], abs=1e-14)
            scaled = costs_table.query("period == @period and strategy == @name").set_index("cost_multiple")["total_ann"]
            assert scaled[0] == 0.0 and scaled[0.5] == pytest.approx(0.5 * scaled[1], rel=1e-13)
            assert scaled[2] == pytest.approx(2 * scaled[1], rel=1e-13)
            perf = comparison.query("period == @period and strategy == @name").set_index("cost_multiple")["ann_return"]
            assert perf[0] - perf[1] == pytest.approx(row["total_ann"], abs=1e-12)          # gross minus net is the cost
            for split in (by_class, by_instrument):
                part = split.query("period == @period and strategy == @name")
                assert part["total_ann"].sum() == pytest.approx(row["total_ann"], abs=1e-12)
                assert part["share_of_cost"].sum() == pytest.approx(1.0)


def test_all_four_strategies_hold_the_same_positions_in_the_real_build():
    held = read(SERIES / "allocated_weight_A.csv").notna()
    assert held.equals(read(SERIES / "positions_decided.csv").astype(bool))
    for name in "BCD":
        assert read(SERIES / f"allocated_weight_{name}.csv").notna().equals(held)
    forecast = {name: read(SERIES / f"forecast_{name}.csv") for name in "ABCD"}
    assert set(np.unique(forecast["A"].stack())) <= {-1.0, 0.0, 1.0}
    assert forecast["B"].abs().max().max() <= 1.0 and forecast["C"].abs().max().max() <= 2.0 and forecast["D"].abs().max().max() <= 2.0
    assert (np.sign(forecast["B"]).fillna(0) == np.sign(forecast["A"]).fillna(0)).all().all()    # B and C only resize A


def test_real_results_up_to_a_month_do_not_depend_on_later_data(cfg):
    """The whole extension rebuilt with the data cut five years earlier gives the same
    forecasts, weights, returns and costs up to that month."""
    early = copy.deepcopy(cfg)
    early["extension"]["evaluate_through"] = "2004-12-31"
    cut = pd.Timestamp("2004-12-31")
    short = ex.build(early)["strategies"]
    for name in "ABCD":
        np.testing.assert_allclose(short[name]["allocated"].values,
                                   read(SERIES / f"allocated_weight_{name}.csv").loc[:cut].values, rtol=0, atol=1e-15)
        gross = read(SERIES / "returns.csv").loc["1985-01-31":cut]
        np.testing.assert_allclose(ex.net(short[name], 0).loc["1985-01-31":cut], gross[f"{name}_x0"], rtol=0, atol=1e-15)
        np.testing.assert_allclose(ex.net(short[name], 1).loc["1985-01-31":cut], gross[f"{name}_x1"], rtol=0, atol=1e-15)


def test_alpha_regression_recovers_a_known_alpha_and_beta():
    rng = np.random.default_rng(4576)
    idx = pd.date_range("2000-01-31", periods=240, freq="ME")
    x = pd.Series(rng.normal(0.01, 0.04, 240), index=idx)
    y = 0.002 + 0.8 * x + pd.Series(rng.normal(0, 0.005, 240), index=idx)
    fit = ex.alpha_regression(y, x, lags=4)
    assert fit["n"] == 240 and fit["beta"] == pytest.approx(0.8, abs=0.03)
    assert fit["alpha_ci_low_annualized"] < 12 * 0.002 < fit["alpha_ci_high_annualized"]
    assert fit["alpha_annualized"] == pytest.approx(0.024, abs=0.01) and fit["alpha_annualized"] == 12 * fit["alpha_monthly"]
    assert 0 <= fit["p_alpha"] <= 1 and fit["t_alpha_nw"] > 2


def test_regression_table_labels_alphas_and_marks_only_the_primary_test(cfg):
    reg = pd.read_csv(TABLES / "regressions.csv")
    assert {"alpha_monthly", "alpha_annualized", "alpha_ci_low_annualized", "alpha_ci_high_annualized", "t_alpha_nw", "p_alpha",
            "beta", "r2", "n"} <= set(reg.columns)
    assert reg["alpha_annualized"].tolist() == pytest.approx((12 * reg["alpha_monthly"]).tolist())
    primary = reg[reg["primary_test"]]
    if len(ex.evaluation_periods(cfg)) < 2:
        assert primary.empty                                            # the primary test is on 2010-2024 only
    else:
        assert len(primary) == 1
        row = primary.iloc[0]
        assert (row["period"], row["returns"], row["dependent"], row["regressor"], row["n"]) == ("2010-2024", "net 1x", "D", "A", 180)


@gate_open
def test_both_periods_have_every_month(returns):
    assert len(returns.loc["1985-01-31":"2009-12-31"].dropna()) == 300
    assert len(returns.loc["2010-01-31":"2024-12-31"].dropna()) == 180 and len(returns) == 480
    comparison = pd.read_csv(TABLES / "comparison.csv")
    assert comparison.groupby("period")["months"].unique().map(list).to_dict() == {"1985-2009": [300], "2010-2024": [180]}


@gate_open
def test_the_december_2009_decision_is_what_january_2010_earns_and_pays_for(cfg, returns):
    """Rebuild with the data cut at December 2009.  Its last decision (taken with nothing later
    in memory) must be the position the open build holds in January 2010: same gross return,
    same cost, and an unchanged history before it.  The backtest is not restarted in 2010."""
    closed = copy.deepcopy(cfg)
    closed["extension"]["evaluate_through"] = "2009-12-31"
    early = ex.build(closed)
    monthly = pd.read_parquet(PROCESSED_DATA_DIR / "monthly_returns.parquet")
    nov, dec, jan = pd.Timestamp("2009-11-30"), pd.Timestamp("2009-12-31"), pd.Timestamp("2010-01-31")
    roll = costs.rates_by_instrument(cfg["costs"]["rollover_bp_per_year"], early["groups"])
    rebalance = costs.rates_by_instrument(cfg["costs"]["rebalancing_bp"], early["groups"])
    charged = read(SERIES / "costs_monthly.csv")
    for name in "ABCD":
        s = early["strategies"][name]
        held = s["allocated"].loc[dec]
        assert held.notna().sum() > 50                                  # a full book carried over, not a restart
        assert (held * monthly.loc[jan].fillna(0.0)).sum() == pytest.approx(returns.loc[jan, f"{name}_x0"], abs=1e-15)
        e = s["exposure"]
        cost = (e.loc[dec].abs() * roll / 12).sum() + ((e.loc[dec] - e.loc[nov]).abs() * rebalance).sum()
        assert cost == pytest.approx(charged.loc[jan, f"{name}_rollover"] + charged.loc[jan, f"{name}_rebalancing"], abs=1e-15)
        np.testing.assert_allclose(ex.net(s, 1).loc["1985-01-31":dec], returns.loc[:dec, f"{name}_x1"], rtol=0, atol=1e-15)
        np.testing.assert_allclose(s["allocated"].values, read(SERIES / f"allocated_weight_{name}.csv").loc[:dec].values, rtol=0, atol=1e-15)
