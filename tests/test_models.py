"""Regression helpers on simulated panels with a known answer (statsmodels required)."""
import numpy as np
import pandas as pd
import pytest

pytest.importorskip("statsmodels.api")
models = pytest.importorskip("tsmom.models")

MONTHS = pd.date_range("1990-01-31", periods=240, freq="ME")


def _ar1_panel(phi: float, n: int = 10, seed: int = 4576) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    out = {}
    for i in range(n):
        e = rng.normal(size=len(MONTHS))
        x = np.zeros(len(MONTHS))
        for t in range(1, len(MONTHS)):
            x[t] = phi * x[t - 1] + e[t]
        out[f"I{i}"] = x
    return pd.DataFrame(out, index=MONTHS)


def test_pooled_lag_regression_recovers_persistence():
    panel = _ar1_panel(0.3)
    r = models.pooled_lag_regression(panel, h=1)
    assert r["beta"] == pytest.approx(0.3, abs=0.06)
    assert r["t"] > 5
    s = models.pooled_lag_regression(panel, h=1, use_sign=True)
    assert s["beta"] > 0 and s["t"] > 3


def test_pooled_lag_regression_no_persistence():
    panel = _ar1_panel(0.0)
    r = models.pooled_lag_regression(panel, h=12)
    assert abs(r["t"]) < 2.5


def test_lag_table_panels():
    panel = _ar1_panel(0.2, n=6)
    groups = pd.Series(["bond"] * 3 + ["equity"] * 3, index=panel.columns)
    tab = models.lag_regression_table(panel, range(1, 4), groups)
    assert set(tab["panel"]) == {"ALL", "bond", "equity"}
    assert set(tab["spec"]) == {"size", "sign"}
    assert len(tab) == 3 * 2 * 3


def test_factor_regression_alpha():
    rng = np.random.default_rng(1)
    f = pd.DataFrame({"MKT": rng.normal(0, 0.04, len(MONTHS))}, index=MONTHS)
    y = 0.01 + 0.5 * f["MKT"] + rng.normal(0, 0.01, len(MONTHS))
    r = models.factor_regression(y, f, nw_lags=2)
    assert r["alpha"] == pytest.approx(0.01, abs=0.003)
    assert r["b_MKT"] == pytest.approx(0.5, abs=0.1)
    assert r["t_alpha_nw"] > 3


def test_smile_regression_finds_convexity():
    rng = np.random.default_rng(2)
    mkt = pd.Series(rng.normal(0, 0.08, 100), index=pd.date_range("1990-03-31", periods=100, freq="QE"))
    y = 0.02 + 2.0 * mkt ** 2 + rng.normal(0, 0.01, 100)
    r = models.smile_regression(y, mkt)
    assert r["b_mkt2"] == pytest.approx(2.0, abs=0.3)
    assert r["t_mkt2"] > 5
