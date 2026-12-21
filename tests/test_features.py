"""Signal / sizing logic on synthetic returns (no data files).  The checks are the
proposal's look-ahead rule and the paper's definitions, on series where the answer is known."""
import numpy as np
import pandas as pd
import pytest

from tsmom import evaluation as ev
from tsmom import features as ft
from tsmom.futures import monthly_from_daily

MONTHS = pd.date_range("2000-01-31", periods=36, freq="ME")


@pytest.fixture
def synthetic():
    """Two instruments: UP has a constant +1% monthly return, DOWN a constant -1%."""
    rng = np.random.default_rng(4576)
    days = pd.bdate_range("1999-01-01", "2002-12-31")
    daily = pd.DataFrame({"UP": rng.normal(0, 0.01, len(days)), "DOWN": rng.normal(0, 0.01, len(days))},
                         index=days)
    monthly = pd.DataFrame({"UP": 0.01, "DOWN": -0.01}, index=MONTHS)
    return daily, monthly


def test_ex_ante_vol_is_annualised_and_causal(synthetic):
    daily, _ = synthetic
    vol = ft.ex_ante_vol(daily, 60)
    assert vol.iloc[0].isna().all() or (vol.iloc[0] == 0).all()        # nothing before the first return
    assert 0.10 < vol.iloc[-1]["UP"] < 0.22                            # ~ sqrt(261) * 1%
    # changing the last day cannot change earlier estimates (no look-ahead)
    bumped = daily.copy()
    bumped.iloc[-1] = 0.5
    assert np.allclose(ft.ex_ante_vol(bumped, 60).iloc[:-1], vol.iloc[:-1], equal_nan=True)


def test_trailing_return_needs_full_window(synthetic):
    _, monthly = synthetic
    tr = ft.trailing_return(monthly, 12)
    assert tr.iloc[:11].isna().all().all()
    assert tr.iloc[11]["UP"] == pytest.approx(1.01 ** 12 - 1)
    assert ft.momentum_sign(monthly, 12).iloc[11].tolist() == [1.0, -1.0]


def test_weights_are_sign_times_target_over_sigma(synthetic):
    daily, monthly = synthetic
    sigma = ft.month_end_vol(daily, 60).reindex(monthly.index)
    w = ft.tsmom_weights(monthly, sigma, k=12, h=1, target_vol=0.40)
    t = monthly.index[20]
    assert w.loc[t, "UP"] == pytest.approx(0.40 / sigma.loc[t, "UP"])
    assert w.loc[t, "DOWN"] == pytest.approx(-0.40 / sigma.loc[t, "DOWN"])


def test_strategy_return_uses_previous_month_weight(synthetic):
    daily, monthly = synthetic
    sigma = ft.month_end_vol(daily, 60).reindex(monthly.index)
    w = ft.tsmom_weights(monthly, sigma, 12, 1, 0.40)
    r = ft.strategy_returns(w, monthly)
    t, prev = monthly.index[20], monthly.index[19]
    assert r.loc[t, "UP"] == pytest.approx(w.loc[prev, "UP"] * 0.01)
    assert (r["DOWN"].dropna() > 0).all()                               # shorting a faller makes money


def test_overlapping_holding_averages_signs(synthetic):
    daily, monthly = synthetic
    m = monthly.copy()
    m.loc[m.index[12:], "UP"] = -0.05                                   # sign flips once the window turns
    sigma = ft.month_end_vol(daily, 60).reindex(m.index)
    w1 = ft.tsmom_weights(m, sigma, 12, 1, 0.40)
    w3 = ft.tsmom_weights(m, sigma, 12, 3, 0.40)
    s1 = np.sign(w1["UP"])
    flip = s1.index[(s1 != s1.shift()) & s1.shift().notna()][0]
    # one month after the flip the 3-month strategy still carries two old-sign portfolios
    i = m.index.get_loc(flip)
    assert np.sign(w3["UP"].iloc[i]) == -np.sign(w1["UP"].iloc[i]) or abs(w3["UP"].iloc[i]) < abs(w1["UP"].iloc[i])


def test_eligibility_entry_rule(synthetic):
    daily, monthly = synthetic
    e = ft.eligibility(daily, monthly, min_monthly=12, min_daily=60)
    assert not e.iloc[:11].any().any()
    assert e.iloc[11:].all().all()


def test_eligibility_starts_again_after_a_gap(synthetic):
    """The Brent case: a series that stops for six months and resumes is not eligible, and so
    has no TSMOM or passive position, until it has twelve new monthly returns in a row."""
    daily, monthly = synthetic
    m = monthly.copy()
    m.loc[m.index[14:20], "UP"] = np.nan                               # months 15-20 missing
    e = ft.eligibility(daily, m, min_monthly=12, min_daily=60)
    assert e["UP"].iloc[11:14].all() and not e["UP"].iloc[14:31].any() and e["UP"].iloc[31:].all()
    assert e["DOWN"].iloc[11:].all()                                   # the other instrument is untouched
    sigma = ft.month_end_vol(daily, 60).reindex(m.index)
    assert ft.tsmom_weights(m, sigma, 12, 1, 0.40, e)["UP"].iloc[14:31].isna().all()
    assert ft.passive_long_weights(m, sigma, 0.40, e)["UP"].iloc[14:31].isna().all()


def test_future_returns_cannot_change_past_signals_weights_or_the_instrument_count():
    """No look-ahead in the portfolio: sigma, eligibility, signals, weights and the number of
    instruments S_t at month t are the same whatever happens after month t, and so is every
    portfolio return up to t."""
    rng = np.random.default_rng(4576)
    days = pd.bdate_range("1999-01-01", "2002-12-31")
    daily = pd.DataFrame(rng.normal(0.0003, 0.01, (len(days), 4)), index=days, columns=list("ABCD"))
    daily.loc[:"1999-08-31", "D"] = np.nan                             # D starts later: S_t grows

    def build(d):
        m = monthly_from_daily(d)
        sigma = ft.month_end_vol(d, 60).reindex(m.index)
        elig = ft.eligibility(d, m, 12, 60)
        w = ft.tsmom_weights(m, sigma, 12, 1, 0.40, elig)
        return {"sigma": sigma, "eligible": elig, "sign": ft.momentum_sign(m, 12), "weights": w,
                "S_t": w.notna().sum(axis=1), "portfolio": ft.diversified(ft.strategy_returns(w, m))["ALL"]}

    full = build(daily)
    for t in full["weights"].index[14:-2:3]:
        future = daily.index > t
        changed = daily.copy()
        changed.loc[future] = rng.normal(0.01, 0.05, (future.sum(), 4))            # different future
        changed.loc[future & (daily.index <= t + pd.offsets.MonthEnd(1)), "A"] = np.nan   # and A has no return in t+1
        for name, a in build(changed).items():
            same = pd.testing.assert_frame_equal if isinstance(a, pd.DataFrame) else pd.testing.assert_series_equal
            same(a.loc[:t], full[name].loc[:t], obj=f"{name} up to {t.date()}")


def test_a_missing_return_after_the_decision_does_not_reweight_the_others():
    """Three instruments hold a position decided at t; one has no return in t+1.  The portfolio
    return is still the sum over the three divided by S_t = 3 (the missing one earns 0), not
    the average of the two that reported."""
    idx = MONTHS[:2]
    weights = pd.DataFrame({"A": [1.0, 1.0], "B": [1.0, 1.0], "C": [-1.0, -1.0]}, index=idx)
    monthly = pd.DataFrame({"A": [0.0, 0.06], "B": [0.0, 0.03], "C": [0.0, np.nan]}, index=idx)
    strat = ft.strategy_returns(weights, monthly)
    assert strat.loc[idx[1]].tolist() == pytest.approx([0.06, 0.03, 0.0])
    assert ft.diversified(strat)["ALL"].loc[idx[1]] == pytest.approx(0.03)          # (0.06 + 0.03 + 0) / 3, not 0.045
    never = ft.strategy_returns(weights.assign(C=np.nan), monthly)                  # no position decided: stays out
    assert np.isnan(never.loc[idx[1], "C"]) and ft.diversified(never)["ALL"].loc[idx[1]] == pytest.approx(0.045)


def test_diversified_ignores_inactive_instruments():
    idx = MONTHS[:3]
    strat = pd.DataFrame({"A": [0.02, np.nan, np.nan], "B": [0.04, 0.01, np.nan]}, index=idx)
    d = ft.diversified(strat, pd.Series({"A": "bond", "B": "equity"}))
    assert d["ALL"].tolist()[:2] == pytest.approx([0.03, 0.01])
    assert np.isnan(d["ALL"].iloc[2])
    assert d["bond"].iloc[0] == pytest.approx(0.02)


def test_quarterly_requires_three_months():
    r = pd.Series([0.01, 0.01, np.nan, 0.01, 0.01, 0.01], index=MONTHS[:6])
    q = ev.quarterly(r)
    assert np.isnan(q.iloc[0])
    assert q.iloc[1] == pytest.approx(1.01 ** 3 - 1)


def test_performance_metrics():
    r = pd.Series([0.01] * 24, index=pd.date_range("2000-01-31", periods=24, freq="ME"))
    p = ev.performance(r)
    assert p["ann_return"] == pytest.approx(0.12)
    assert p["max_drawdown"] == 0
    assert p["hit_rate"] == 1
