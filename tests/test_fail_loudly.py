"""A required table or regression that cannot be computed stops the run and says which one;
only a missing optional input file is allowed to pass, and it is announced."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tsmom import models, pipeline
from tsmom.paths import EXTENSION_TABLES, REPLICATION_TABLES


def test_a_required_exhibit_that_fails_raises_and_names_the_exhibit():
    def broken(*_):
        raise np.linalg.LinAlgError("singular matrix")
    with pytest.raises(pipeline.ExhibitError, match=r"Table 6 \(extension\) could not be computed: LinAlgError: singular matrix"):
        pipeline._required("Table 6 (extension)", broken, 1, 2)
    assert pipeline._required("Table 5", lambda x: x + 1, 1) == 2          # a working one passes its value through


def test_only_a_missing_file_makes_an_optional_input_none(capsys):
    def absent():
        raise FileNotFoundError("FRED_TEDRATE.csv")
    assert pipeline._optional_input("TED spread", absent) is None
    assert "[optional input missing] TED spread" in capsys.readouterr().out
    def corrupt():
        raise ValueError("could not convert string to float")
    with pytest.raises(ValueError):                                         # a file that is there but unreadable is an error
        pipeline._optional_input("TED spread", corrupt)


def test_a_failed_lag_regression_says_panel_specification_and_lag(monkeypatch):
    idx = pd.date_range("2000-01-31", periods=40, freq="ME")
    scaled = pd.DataFrame(np.random.default_rng(1).normal(size=(40, 3)), index=idx, columns=["A", "B", "C"])
    groups = pd.Series({"A": "bond", "B": "bond", "C": "equity"})
    real = models.pooled_lag_regression

    def fails_once(block, h, use_sign, xs=None):
        if h == 2 and use_sign and list(block.columns) == ["C"]:
            raise ValueError("no observations")
        return real(block, h, use_sign, xs)
    monkeypatch.setattr(models, "pooled_lag_regression", fails_once)
    with pytest.raises(RuntimeError, match=r"Fig\. 1 lag regression failed \(panel equity, sign specification, lag 2\): ValueError: no observations"):
        models.lag_regression_table(scaled, range(1, 4), groups)


def test_the_pipeline_has_no_silent_skip():
    source = Path(pipeline.__file__).read_text()
    assert "_try(" not in source and "[skip]" not in source
    assert "except (ValueError, np.linalg.LinAlgError)" not in Path(models.__file__).read_text()


def test_figure_7_writes_one_file_per_panel():
    assert len(set(pipeline.FIG7_FILES.values())) == 3 == len(pipeline.FIG7_FILES)
    assert sorted(pipeline.FIG7_FILES.values()) == ["fig7_irf_futures.csv", "fig7_irf_roll.csv", "fig7_irf_spot.csv"]


@pytest.mark.parametrize("tables", [REPLICATION_TABLES, EXTENSION_TABLES], ids=["1985-2009", "2010-2024"])
def test_figure_7_exports_are_complete_and_stale_files_are_gone(tables):
    if not (tables / "table2_ALL_long.csv").exists():
        pytest.skip("run `make replicate` and `make extend` first")
    frames = {name: pd.read_csv(tables / name, index_col=0) for name in pipeline.FIG7_FILES.values()}
    for name, irf in frames.items():
        assert list(irf.columns) == ["cum_return", "net_position"] and list(irf.index) == list(range(37)), name
        assert irf.notna().all().all(), name
    assert not frames["fig7_irf_futures.csv"].equals(frames["fig7_irf_spot.csv"])
    assert not frames["fig7_irf_spot.csv"].equals(frames["fig7_irf_roll.csv"])
    assert not (tables / "fig7_irf_panel.csv").exists()                     # the old name all three panels overwrote
    assert not list(tables.glob("table2_kh_*.csv"))                         # files the code stopped producing
    assert len(list(tables.glob("*.csv"))) == 49
