"""The diagnostics of tsmom.robustness: the 1985-2009 column must reproduce the frozen
replication tables, short factors must not be filled, and the gate must hold.  The checks
on built files are skipped until `make replicate` and `make extend` have run."""
import numpy as np
import pandas as pd
import pytest

from tsmom import extension as ex
from tsmom import robustness as rb
from tsmom.config import load_config
from tsmom.paths import REPLICATION_TABLES

built = pytest.mark.skipif(not ((rb.OUT / "factor_exposures.csv").exists() and (REPLICATION_TABLES / "table2_ALL_long.csv").exists()),
                           reason="run `make replicate` and `make extend` first")
PERIOD = "1985-2009"


def test_a_short_factor_shortens_only_its_own_regression_and_nothing_is_filled():
    """Two factor sets, one ending 40 months early.  Its regression uses the 80 months it has
    and gives what a regression on those 80 months gives; the other still uses all 120."""
    rng = np.random.default_rng(4576)
    idx = pd.date_range("2010-01-31", periods=120, freq="ME")
    full = pd.DataFrame({"F": rng.normal(0, 0.03, 120)}, index=idx)
    short = pd.DataFrame({"G": rng.normal(0, 0.03, 120)}, index=idx)
    short.iloc[80:] = np.nan
    y = 0.004 + 0.5 * full["F"] + 0.3 * short["G"].fillna(0.0) + rng.normal(0, 0.01, 120)
    periods = [("2010-2019", "2010-01-01", "2019-12-31")]
    fits = rb.factor_exposures({"A": y}, {"3A": full, "3B": short}, periods, lags=4).set_index("model")
    assert fits.loc["3A", "n"] == 120 and fits.loc["3B", "n"] == 80
    first80 = rb.factor_exposures({"A": y.iloc[:80]}, {"3B": short.iloc[:80]}, periods, lags=4).iloc[0]
    assert fits.loc["3B", "alpha_monthly"] == pytest.approx(first80["alpha_monthly"], abs=1e-15)
    assert fits.loc["3A", "alpha_annualized"] == 12 * fits.loc["3A", "alpha_monthly"]
    assert set(fits["returns"]) == {"gross"}


@built
def test_strategy_a_alphas_reproduce_the_frozen_table_3_and_table_5():
    fits = pd.read_csv(rb.OUT / "factor_exposures.csv").query("strategy == 'A' and period == @PERIOD").set_index("model")
    t3 = pd.read_csv(REPLICATION_TABLES / "table3_factor_regressions.csv")
    t3 = t3[(t3["strategy"] == "TSMOM_ALL") & (t3["freq"] == "monthly")]
    t5 = pd.read_csv(REPLICATION_TABLES / "table5a_tsmom_on_xsmom.csv").query("dependent == 'TSMOM_ALL' and regressors == 'XSMOM_ALL'")
    frozen = {"3A": t3[t3["panel"].str.startswith("A:")].iloc[0], "3B": t3[t3["panel"].str.startswith("B:")].iloc[0],
              "5A": t5.iloc[0]}
    for model, row in frozen.items():
        for ours, theirs in (("alpha_monthly", "alpha"), ("t_alpha", "t_alpha"), ("r2", "r2"), ("n", "n")):
            assert fits.loc[model, ours] == pytest.approx(row[theirs], rel=1e-9), (model, ours)
        assert fits.loc[model, "alpha_annualized"] == pytest.approx(12 * row["alpha"], rel=1e-9)
    assert fits.loc["3A", "b_UMD"] == pytest.approx(frozen["3A"]["b_UMD"], rel=1e-9)
    assert fits.loc["5A", "b_XSMOM_ALL"] == pytest.approx(frozen["5A"]["b_XSMOM_ALL"], rel=1e-9)


@built
def test_reverse_regressions_reproduce_the_frozen_table_5c():
    ours = pd.read_csv(rb.OUT / "reverse_regressions.csv").query("period == @PERIOD").set_index("dependent")
    frozen = pd.read_csv(REPLICATION_TABLES / "table5c_factors_on_tsmom.csv").set_index("dependent")
    for name in ("XSMOM_ALL", "UMD", "HML", "SMB"):
        assert ours.loc[name, "alpha_monthly"] == pytest.approx(frozen.loc[name, "alpha"], rel=1e-9)
        assert ours.loc[name, "t_alpha"] == pytest.approx(frozen.loc[name, "t_alpha"], rel=1e-9)
        assert ours.loc[name, "b_TSMOM_ALL"] == pytest.approx(frozen.loc[name, "b_TSMOM_ALL"], rel=1e-9)


@built
def test_tsmom_xsmom_and_passive_long_are_the_frozen_series():
    ours = pd.read_csv(rb.OUT / "tsmom_vs_xsmom.csv").query("period == @PERIOD").set_index("series")
    frozen = pd.read_csv(ex.BASELINE_REFERENCE, index_col=0, parse_dates=True, float_precision="round_trip")
    for name, col in (("TSMOM (strategy A)", "TSMOM_ALL"), ("XSMOM, same instruments", "XSMOM_ALL"), ("passive long", "LONG_ALL")):
        r = frozen[col]
        assert ours.loc[name, "ann_return"] == pytest.approx(12 * r.mean(), rel=1e-12)
        assert ours.loc[name, "sharpe"] == pytest.approx(r.mean() / r.std() * np.sqrt(12), rel=1e-12)
        assert ours.loc[name, "corr_with_tsmom"] == pytest.approx(r.corr(frozen["TSMOM_ALL"]), rel=1e-9)
        assert ours.loc[name, "returns"] == "gross" and ours.loc[name, "months"] == 300


@built
def test_summary_table_matches_its_sources_and_labels_every_alpha():
    summary = pd.read_csv(rb.OUT / "summary_by_period.csv", index_col=0)[PERIOD]
    grid = pd.read_csv(REPLICATION_TABLES / "table2_ALL_long.csv").query("k == 12 and h == 1").iloc[0]
    assert summary["(12,1) alpha on the paper's six factors, annualized (gross)"] == pytest.approx(grid["alpha_ann"], rel=1e-9)
    assert summary["(12,1) alpha t-stat"] == pytest.approx(grid["t_alpha"], rel=1e-9)
    assert summary["Sharpe, gross"] == pytest.approx(1.3491, abs=1e-4) and summary["months"] == 300
    assert summary["share of instruments with positive Sharpe (gross)"] == 1.0
    alphas = [name for name in summary.index if "alpha" in name and "t-stat" not in name and "months" not in name]
    assert alphas and all(("monthly" in name) != ("annualized" in name) for name in alphas)       # each says which
    for name in alphas:
        if "annualized" in name:
            assert summary[name] == pytest.approx(12 * summary[name.replace("annualized", "monthly")], rel=1e-9)
    findings = pd.read_csv(rb.OUT / "paper_findings.csv", index_col=0)[PERIOD]
    assert findings["Table 2: (12,1) alpha t-stat"] == pytest.approx(5.814, abs=1e-3)
    assert findings["Fig. 2: share with positive Sharpe"] == 1.0


@built
def test_benchmark_coverage_reports_the_short_series():
    cover = pd.read_csv(rb.OUT / "benchmark_coverage.csv").set_index("series")
    assert cover.loc["TED spread (daily)", "last"] == "2022-01-21" and cover.loc["TED spread (daily)", "months_2010_2024"] == 145
    assert cover.loc["Baker-Wurgler sentiment: SENT", "last"] == "2018-12-31"
    assert cover.loc["Baker-Wurgler sentiment: SENT", "months_2010_2024"] == 108
    for name in ("Ken French: UMD", "index regressor: MKT_WORLD", "AQR value and momentum everywhere: MOM_EVERYWHERE"):
        assert cover.loc[name, "months_1985_2009"] == 300 and cover.loc[name, "months_2010_2024"] == 180


@built
def test_no_diagnostic_table_reports_a_period_after_the_gate():
    allowed = {label for label, _, _ in ex.evaluation_periods(load_config())}
    for path in rb.OUT.glob("*.csv"):
        table = pd.read_csv(path)
        if "period" in table:
            assert set(table["period"]) <= allowed, path.name
    for name in ("summary_by_period.csv", "paper_findings.csv"):
        assert set(pd.read_csv(rb.OUT / name, index_col=0).columns) <= allowed, name


@built
def test_figure_4_and_table_3c_are_reported_separately_on_their_own_markets():
    findings = pd.read_csv(rb.OUT / "paper_findings.csv", index_col=0)[PERIOD]
    sp = "Fig. 4: quarterly TSMOM on the S&P 500 return and its square"
    world = "Table 3C: quarterly TSMOM on the global equity market return and its square"
    t3 = pd.read_csv(REPLICATION_TABLES / "table3_factor_regressions.csv").query("strategy == 'TSMOM_ALL'")
    for label, panel in ((sp, "C1: smile vs S&P"), (world, "C1: smile vs MKT")):
        frozen = t3[t3["panel"].str.startswith(panel)].iloc[0]
        assert float(findings[f"{label}, coefficient on the square"]) == pytest.approx(frozen["b_mkt2"], rel=1e-9)
        assert float(findings[f"{label}, t-stat on the square"]) == pytest.approx(frozen["t_mkt2"], rel=1e-9)
    assert findings[f"{sp}, coefficient on the square"] != findings[f"{world}, coefficient on the square"]
    assert not any(name.startswith("Fig. 4 / Table 3C") for name in findings.index)


@built
def test_market_conditions_leave_out_the_differenced_sentiment_row_and_count_quarters():
    mc = pd.read_csv(rb.OUT / "market_conditions.csv")
    assert not mc["panel"].str.contains("change in sentiment").any()
    assert mc["panel"].str.contains("sentiment level").any() and mc["panel"].str.contains("TED").any()
    assert (mc["n"] > 0).all() and mc.query("period == @PERIOD")["panel"].str.startswith("C1: smile").sum() == 2


@built
def test_table_1_keeps_full_history_coverage_apart_from_period_statistics():
    t1 = pd.read_csv(rb.OUT / "table1_by_period.csv", index_col=0)
    assert {"full_history_first_month", "full_history_last_month", "full_history_months", f"{PERIOD}_months",
            f"{PERIOD}_ann_mean", f"{PERIOD}_ann_vol"} <= set(t1.columns)
    assert len(t1) == 54 and (t1[f"{PERIOD}_months"] <= 300).all() and t1[f"{PERIOD}_months"].max() == 300
    assert (t1[f"{PERIOD}_months"] <= t1["full_history_months"]).all()
    assert (t1["full_history_months"] > t1[f"{PERIOD}_months"]).any()          # some histories start before 1985


@built
def test_factor_regressions_report_interval_and_p_value():
    fits = pd.read_csv(rb.OUT / "factor_exposures.csv")
    assert ((fits["alpha_ci_low_annualized"] < fits["alpha_annualized"]) & (fits["alpha_annualized"] < fits["alpha_ci_high_annualized"])).all()
    assert fits["p_alpha_nw"].between(0, 1).all()
    assert fits["alpha_annualized"].tolist() == pytest.approx((12 * fits["alpha_monthly"]).tolist())
    assert set(fits["strategy"]) == set("ABCD") and set(fits["model"]) == {"3A", "3B", "5A"}


# ------------------------------------------------ AQR external benchmark (supplementary) ----
def test_rolling_sharpe_uses_complete_windows_and_the_sample_standard_deviation():
    idx = pd.date_range("1985-01-31", periods=130, freq="ME")
    r = pd.Series(np.random.default_rng(7).normal(0.01, 0.03, 130), index=idx)
    roll = rb.rolling_sharpe(r)
    assert roll.first_valid_index() == pd.Timestamp("1989-12-31") and roll.notna().sum() == 71
    last = r.iloc[-60:]
    assert roll.iloc[-1] == pytest.approx(np.sqrt(12) * last.mean() / last.std(ddof=1), rel=1e-12)
    gap = r.copy()
    gap.iloc[100] = np.nan                                     # a missing month: no window that contains it has a value
    assert rb.rolling_sharpe(gap).iloc[100:160].isna().all() and rb.rolling_sharpe(gap).iloc[99] == roll.iloc[99]


def test_aqr_benchmark_matches_months_and_does_not_restart_at_the_period_boundary():
    idx = pd.date_range("1984-01-31", "2014-12-31", freq="ME")
    rng = np.random.default_rng(11)
    ours = pd.Series(rng.normal(0.01, 0.03, len(idx)), index=idx)
    aqr = 0.8 * ours + pd.Series(rng.normal(0, 0.01, len(idx)), index=idx)
    periods = [("1985-2009", "1985-01-01", "2009-12-31"), ("2010-2014", "2010-01-01", "2014-12-31")]
    table, rolling = rb.aqr_benchmark(ours, aqr, periods)
    assert table["matched_months"].tolist() == [300, 300, 60, 60]
    first = table.iloc[0]
    r = ours["1985":"2009"]
    assert first["sharpe"] == pytest.approx(np.sqrt(12) * r.mean() / r.std(ddof=1), rel=1e-12)
    assert first["monthly_correlation"] == pytest.approx(r.corr(aqr["1985":"2009"]), rel=1e-12)
    assert rolling["window_end_month"].iloc[0] == pd.Timestamp("1989-12-31")        # 1984 is not used
    assert len(rolling) == 12 * 30 - 59 and (rolling["window_months"] == 60).all()
    mid = rolling.set_index("window_end_month").loc["2010-06-30", "strategy_A_gross"]   # a window that spans the boundary
    span = ours["2005-07":"2010-06"]
    assert len(span) == 60 and mid == pytest.approx(np.sqrt(12) * span.mean() / span.std(ddof=1), rel=1e-12)


@built
def test_aqr_benchmark_files_match_the_return_series():
    table = pd.read_csv(rb.OUT / "aqr_benchmark_by_period.csv")
    rolling = pd.read_csv(rb.OUT / "aqr_rolling_sharpe.csv", parse_dates=["window_end_month"])
    assert rolling["window_end_month"].iloc[0] == pd.Timestamp("1989-12-31") and rolling.notna().all().all()
    months = pd.period_range("1989-12", rolling["window_end_month"].iloc[-1].to_period("M"), freq="M")
    assert rolling["window_end_month"].dt.to_period("M").tolist() == list(months)   # continuous, one row per month
    ours = pd.read_csv(ex.OUT / "series" / "returns.csv", index_col=0, parse_dates=True)
    a = ours["A_x0"]                                           # strategy A at a cost multiple of zero: gross
    w = a[:"1989-12-31"].iloc[-60:]
    assert rolling["strategy_A_gross"].iloc[0] == pytest.approx(np.sqrt(12) * w.mean() / w.std(ddof=1), rel=1e-9)
    ours_rows = table[table["series"].str.startswith("strategy A")].set_index("period")
    assert ours_rows.loc[PERIOD, "matched_months"] == 300
    assert ours_rows.loc[PERIOD, "sharpe"] == pytest.approx(1.349, abs=5e-4)
