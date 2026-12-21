"""The comparison figures (results/extension/exhibits, written by `make extend`): every figure
exists as PNG and PDF, and the numbers saved beside it are the numbers of its source table."""
import pandas as pd
import pytest

from tsmom import exhibits as xh
from tsmom import extension as ex
from tsmom import robustness as rb
from tsmom.config import load_config
from tsmom.paths import REPLICATION_TABLES

pytestmark = pytest.mark.skipif(not (xh.OUT / "data" / "fig05_sharpe_gross_net.csv").exists(), reason="run `make extend` first")
PERIODS = [label for label, _, _ in ex.evaluation_periods(load_config())]
FIGURES = ["fig01_return_predictability", "fig02_instrument_sharpe", "fig03_lookback_holding_tstats", "fig04_tsmom_xsmom_passive",
           "fig05_sharpe_gross_net", *[f"fig06_cumulative_net_{p}" for p in PERIODS], "fig07_cost_decomposition",
           "fig08_cost_sensitivity", "fig09_factor_alphas", "fig10_asset_class_sharpe", "figS1_cost_by_asset_class"]


def data(stem: str) -> pd.DataFrame:
    return pd.read_csv(xh.OUT / "data" / f"{stem}.csv")


@pytest.mark.parametrize("stem", FIGURES)
def test_every_figure_has_a_png_a_pdf_and_its_data(stem):
    for suffix in (".png", ".pdf"):
        assert (xh.OUT / f"{stem}{suffix}").stat().st_size > 5_000, stem + suffix
    plotted = data(stem)
    assert len(plotted) > 0
    if "period" in plotted:
        assert list(dict.fromkeys(plotted["period"])) == PERIODS            # every evaluated period, none after the gate


def test_figure_data_are_the_source_tables():
    tables = ex.OUT / "tables"
    for stem, source in (("fig05_sharpe_gross_net", tables / "comparison.csv"), ("fig08_cost_sensitivity", tables / "comparison.csv"),
                         ("fig07_cost_decomposition", tables / "costs.csv"), ("fig10_asset_class_sharpe", tables / "by_asset_class.csv"),
                         ("fig04_tsmom_xsmom_passive", rb.OUT / "tsmom_vs_xsmom.csv"), ("fig09_factor_alphas", rb.OUT / "factor_exposures.csv")):
        pd.testing.assert_frame_equal(data(stem), pd.read_csv(source), obj=stem)
    returns = pd.read_csv(ex.OUT / "series" / "returns.csv", index_col=0)
    for period in PERIODS:
        plotted = data(f"fig06_cumulative_net_{period}").set_index("month")
        for name in "ABCD":
            assert (plotted[name] - returns.loc[plotted.index, f"{name}_x1"]).abs().max() < 1e-15


def test_paper_exhibit_figures_show_the_replication_numbers():
    grid = data("fig03_lookback_holding_tstats").query("period == '1985-2009'")
    frozen = pd.read_csv(REPLICATION_TABLES / "table2_ALL_long.csv")
    assert grid["t_alpha"].tolist() == pytest.approx(frozen["t_alpha"].tolist())
    sharpe = data("fig02_instrument_sharpe").query("period == '1985-2009'").set_index("instrument")["sharpe"]
    frozen = pd.read_csv(REPLICATION_TABLES / "fig2_instrument_tests.csv", index_col=0)["sharpe"]
    assert sharpe.to_dict() == pytest.approx(frozen.to_dict())
    lags = data("fig01_return_predictability").query("period == '1985-2009' and spec == 'sign'")
    assert len(lags) == 60 and (lags["h"] == range(1, 61)).all()
