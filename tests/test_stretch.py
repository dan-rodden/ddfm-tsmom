"""Sections 5-6 helpers on synthetic inputs: cross-sectional momentum weights, the eq. (6)-(7)
decomposition, the event study, and the CFTC legacy-file reader."""
import io
import zipfile

import numpy as np
import pandas as pd
import pytest

from tsmom import features as ft
from tsmom import positions

MONTHS = pd.date_range("1990-01-31", periods=120, freq="ME")


def test_xsmom_weights_are_dollar_neutral():
    rng = np.random.default_rng(0)
    r = pd.DataFrame(rng.normal(0, 0.05, (120, 6)), index=MONTHS, columns=list("ABCDEF"))
    w = ft.xsmom_weights(r, k=12).dropna(how="all")
    assert np.allclose(w.sum(axis=1), 0)
    assert np.allclose(w.clip(lower=0).sum(axis=1), 1)
    assert w.index[0] == MONTHS[12]                    # 12 months plus the skipped month


def test_decomposition_iid_has_no_autocovariance():
    rng = np.random.default_rng(1)
    r = pd.DataFrame(rng.normal(0.01, 0.1, (2400, 5)), index=pd.date_range("1800-01-31", periods=2400, freq="ME"))
    d = ft.momentum_decomposition(r, 12)
    assert abs(d["ts_auto"]) < 0.01
    assert d["ts_mean2"] == pytest.approx(12 * (r.mean() ** 2).mean(), rel=1e-6)
    assert d["xs_total"] == pytest.approx(d["xs_auto"] + d["xs_cross"] + d["xs_mean"])


def test_event_study_normalised_at_event():
    rng = np.random.default_rng(2)
    r = pd.DataFrame(rng.normal(0.01, 0.05, (120, 4)), index=MONTHS)
    ev = ft.event_study(r, k=12, pre=6, post=6)
    assert ev.loc[0].tolist() == pytest.approx([1.0, 1.0])
    assert ev.loc[-1, "positive"] < 1 < ev.loc[-1, "negative"]      # by construction before the event


def test_cot_reader(tmp_path):
    header = ["Market and Exchange Names", "As of Date in Form YYMMDD", "As of Date in Form YYYY-MM-DD",
              "CFTC Contract Market Code", "Open Interest (All)", "Noncommercial Positions-Long (All)",
              "Noncommercial Positions-Short (All)", "Commercial Positions-Long (All)",
              "Commercial Positions-Short (All)"]
    rows = [["CORN - CHICAGO BOARD OF TRADE", "950103", "1995-01-03", "002602", 1000, 300, 100, 500, 650],
            ["CORN - CHICAGO BOARD OF TRADE", "950110", "1995-01-10", "002602", 1000, 200, 200, 600, 550]]
    buf = io.StringIO()
    pd.DataFrame(rows, columns=header).to_csv(buf, index=False)
    with zipfile.ZipFile(tmp_path / "deacot1995.zip", "w") as zf:
        zf.writestr("annual.txt", buf.getvalue())
    raw = positions.load_cot_raw(tmp_path)
    assert len(raw) == 2 and raw["code"].iloc[0] == "002602"
    net = (raw["spec_long"] - raw["spec_short"]) / raw["oi"]
    assert net.tolist() == pytest.approx([0.2, 0.0])
