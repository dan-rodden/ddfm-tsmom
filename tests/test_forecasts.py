"""Extension forecasts on synthetic returns (no data files): the trend score, the order of
operations of the combined forecast, the common set of positions and the look-ahead rule."""
import numpy as np
import pandas as pd
import pytest

from tsmom import costs
from tsmom import features as ft
from tsmom import forecasts as fc
from tsmom.futures import monthly_from_daily

EXT = {"lookback_months": 12, "horizons": [1, 3, 6, 9, 12], "cap_low": 1.0, "cap_high": 2.0,
       "diversification_multiplier": 1.25}
MONTHS = pd.date_range("2000-01-31", periods=24, freq="ME")


def build(daily: pd.DataFrame) -> dict:
    """The extension from daily returns: one frame per strategy and per quantity."""
    m = monthly_from_daily(daily)
    sigma = ft.month_end_vol(daily, 60).reindex(m.index)
    decided = fc.decided_positions(m, sigma, ft.eligibility(daily, m, 12, 60))
    out = {"decided": decided}
    for name, forecast in fc.build_forecasts(m, sigma, EXT).items():
        w = fc.forecast_weights(forecast, sigma, 0.40, decided)
        exposure = costs.cost_exposure(fc.allocated(w))
        out[f"forecast_{name}"] = forecast.where(decided)
        out[f"allocated_{name}"] = fc.allocated(w)
        out[f"return_{name}"] = ft.diversified(ft.strategy_returns(w, m))["ALL"]
        out[f"cost_{name}"] = costs.charged_to_holding_month(
            costs.rebalancing_cost(exposure, 0.0005) + costs.rollover_cost(exposure, 0.0010)).sum(axis=1)
    return out


@pytest.fixture(scope="module")
def daily():
    rng = np.random.default_rng(4576)
    days = pd.bdate_range("1999-01-01", "2002-12-31")
    d = pd.DataFrame(rng.normal(0.0003, 0.01, (len(days), 4)), index=days, columns=list("ABCD"))
    d.loc[:"1999-08-31", "D"] = np.nan                                 # D starts later: S_t grows
    d.loc["2001-03-01":"2001-04-30", "C"] = np.nan                     # C has a two-month hole: it leaves and re-enters
    return d


def test_trend_score_is_the_return_over_the_volatility_of_its_own_horizon():
    monthly = pd.DataFrame({"UP": 0.01}, index=MONTHS)
    sigma = pd.DataFrame({"UP": 0.20}, index=MONTHS)
    t = MONTHS[-1]
    assert fc.trend_score(monthly, sigma, 12).loc[t, "UP"] == pytest.approx((1.01**12 - 1) / 0.20)
    assert fc.trend_score(monthly, sigma, 3).loc[t, "UP"] == pytest.approx((1.01**3 - 1) / (0.20 * 0.5))    # sqrt(3/12) = 0.5
    assert fc.trend_score(monthly, sigma, 1).loc[t, "UP"] == pytest.approx(0.01 / (0.20 * np.sqrt(1 / 12)))
    assert fc.trend_score(monthly, sigma, 12).iloc[:11].isna().all().all()              # needs all 12 months


def test_blend_caps_each_score_then_averages_multiplies_and_caps_again():
    assert fc.blend([3, -1, 0, 0, 0], cap=2.0, multiplier=1.25) == pytest.approx(0.25)   # (2 - 1) / 5 * 1.25
    assert fc.blend([3, -1, 0, 0, 0], 2.0, 1.25) != pytest.approx((3 - 1) / 5 * 1.25)    # not capped after averaging only
    assert fc.blend([1, 1, 1, 1, 1], 2.0, 1.25) == pytest.approx(1.25)                   # the multiplier restores the scale
    assert fc.blend([2, 2, 2, 2, 2], 2.0, 1.25) == pytest.approx(2.0)                    # 2.5 is capped again
    assert fc.blend([-5, -5, -5, -5, -5], 2.0, 1.25) == pytest.approx(-2.0)


def test_the_four_forecasts_on_a_known_trend():
    """One instrument rising 1% a month, sigma 10%: X(12) = 1.27, so B is capped at 1, C is not
    capped, and every horizon of D is positive."""
    monthly = pd.DataFrame({"UP": 0.01, "DOWN": -0.03}, index=MONTHS)
    sigma = pd.DataFrame({"UP": 0.10, "DOWN": 0.10}, index=MONTHS)
    f = {name: frame.loc[MONTHS[-1]] for name, frame in fc.build_forecasts(monthly, sigma, EXT).items()}
    x12 = (1.01**12 - 1) / 0.10
    assert f["A"].tolist() == [1.0, -1.0]
    assert f["B"].tolist() == pytest.approx([1.0, -1.0])
    assert f["C"].tolist() == pytest.approx([x12, -2.0])                # DOWN: X(12) = -3.06, capped at -2
    scores = [(1.01**k - 1) / (0.10 * np.sqrt(k / 12)) for k in EXT["horizons"]]
    assert f["D"]["UP"] == pytest.approx(1.25 * np.mean(scores))
    assert all(abs(s) < 2 for s in scores) and f["D"]["DOWN"] == pytest.approx(-2.0)


def test_all_four_strategies_hold_the_same_instruments_every_month(daily):
    """Common membership: the set of positions (and so S_t) is the baseline's for A, B, C and D,
    including when an instrument starts late or leaves and re-enters."""
    b = build(daily)
    held = b["allocated_A"].notna()
    assert held.equals(b["decided"]) and 1 < held.sum(axis=1).max() == 4 and held.sum(axis=1).min() == 0
    for name in "BCD":
        assert b[f"allocated_{name}"].notna().equals(held)
    assert not held.loc["2001-04-30":"2001-10-31", "C"].any() and held.loc["2000-12-31", "C"]     # the hole takes C out


def test_a_decided_position_without_a_forecast_is_an_error_not_a_smaller_s_t():
    monthly = pd.DataFrame({"A": 0.01}, index=MONTHS)
    sigma = pd.DataFrame({"A": 0.10}, index=MONTHS)
    decided = pd.DataFrame({"A": True}, index=MONTHS)
    with pytest.raises(ValueError):                                     # the first 11 months have no 12-month return
        fc.forecast_weights(fc.build_forecasts(monthly, sigma, EXT)["C"], sigma, 0.40, decided)


def test_a_zero_forecast_is_a_position_of_size_zero_and_still_counts_in_s_t():
    idx = MONTHS[:1]
    weights = pd.DataFrame({"A": [2.0], "B": [0.0], "C": [np.nan]}, index=idx)      # B: forecast 0; C: no position
    assert fc.allocated(weights).loc[idx[0]].tolist() == pytest.approx([1.0, 0.0, np.nan], nan_ok=True)   # divided by 2, not 1 or 3


def test_allocated_weights_times_returns_are_the_diversified_return(daily):
    """The division by S_t happens once: sum_i allocated_i,t * r_i,t+1 is the portfolio return."""
    m = monthly_from_daily(daily)
    b = build(daily)
    for name in "ABCD":
        by_hand = (b[f"allocated_{name}"].shift(1) * m.fillna(0.0)).sum(axis=1, min_count=1)
        pd.testing.assert_series_equal(by_hand, b[f"return_{name}"], check_names=False, atol=1e-15, rtol=0)


def test_future_returns_cannot_change_past_forecasts_weights_returns_or_costs(daily):
    """No look-ahead in A-D: forecasts, allocated weights, portfolio returns and the costs
    charged up to month t are the same whatever happens after month t."""
    rng = np.random.default_rng(1)
    full = build(daily)
    for t in full["decided"].index[14:-2:4]:
        future = daily.index > t
        changed = daily.copy()
        changed.loc[future] = rng.normal(0.01, 0.05, (future.sum(), 4))
        changed.loc[future & (daily.index <= t + pd.offsets.MonthEnd(1)), "A"] = np.nan    # A has no return in t+1
        for name, a in build(changed).items():
            same = pd.testing.assert_frame_equal if isinstance(a, pd.DataFrame) else pd.testing.assert_series_equal
            same(a.loc[:t], full[name].loc[:t], obj=f"{name} up to {t.date()}")


def test_a_position_whose_return_goes_missing_earns_zero_and_keeps_its_place():
    idx = MONTHS[:2]
    weights = pd.DataFrame({"A": [1.5, 1.5], "B": [0.5, 0.5], "C": [-2.0, -2.0]}, index=idx)
    monthly = pd.DataFrame({"A": [0.0, 0.06], "B": [0.0, 0.03], "C": [0.0, np.nan]}, index=idx)
    portfolio = ft.diversified(ft.strategy_returns(weights, monthly))["ALL"]
    assert portfolio.loc[idx[1]] == pytest.approx((1.5 * 0.06 + 0.5 * 0.03 + 0.0) / 3)
