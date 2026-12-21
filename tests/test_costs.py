"""Transaction costs (Baltas-Kosowski, Table V) on small hand-made exposures, and the
Australian bond formula against the exchange's own worked examples."""
import numpy as np
import pandas as pd
import pytest

from tsmom import costs
from tsmom import forecasts as fc

MONTHS = pd.date_range("2009-11-30", periods=4, freq="ME")              # Nov 2009, Dec 2009, Jan 2010, Feb 2010
GROUPS = pd.Series({"EQ": "equity", "CM": "commodity"})
ROLL = costs.rates_by_instrument({"equity": 10, "commodity": 20}, GROUPS)        # basis points per year
REBALANCE = costs.rates_by_instrument({"equity": 5, "commodity": 6}, GROUPS)     # basis points per 100% traded


def total_cost(exposure: pd.DataFrame) -> pd.Series:
    """Roll-over plus rebalancing, charged to the month the position is held."""
    return (costs.charged_to_holding_month(costs.rollover_cost(exposure, ROLL)).sum(axis=1)
            + costs.charged_to_holding_month(costs.rebalancing_cost(exposure, REBALANCE)).sum(axis=1))


def test_rates_are_converted_from_basis_points_to_decimals():
    assert ROLL.to_dict() == pytest.approx({"EQ": 0.0010, "CM": 0.0020})
    assert REBALANCE.to_dict() == pytest.approx({"EQ": 0.0005, "CM": 0.0006})


def test_annual_rollover_rate_is_charged_one_twelfth_a_month():
    exposure = pd.DataFrame({"EQ": 1.0}, index=pd.date_range("2000-01-31", periods=12, freq="ME"))
    monthly = costs.rollover_cost(exposure, ROLL)["EQ"]
    assert monthly.iloc[0] == pytest.approx(0.0010 / 12)
    assert monthly.sum() == pytest.approx(0.0010)                       # a year at 100% exposure costs the annual rate


def test_unchanged_exposure_pays_rollover_only():
    exposure = pd.DataFrame({"EQ": [0.3, 0.3, 0.3, 0.3]}, index=MONTHS)
    rebalancing = costs.rebalancing_cost(exposure, REBALANCE)["EQ"]
    assert rebalancing.iloc[0] == pytest.approx(0.3 * 0.0005)           # the entry
    assert (rebalancing.iloc[1:] == 0).all()
    assert costs.rollover_cost(exposure, ROLL)["EQ"].tolist() == pytest.approx([0.3 * 0.0010 / 12] * 4)


def test_entries_resizing_reversals_and_exits_are_all_charged_on_the_change():
    allocated = pd.DataFrame({"EQ": [0.10, 0.16, -0.06, np.nan]}, index=MONTHS)     # enter, add, reverse, exit
    traded = costs.rebalancing_cost(costs.cost_exposure(allocated), REBALANCE)["EQ"] / 0.0005
    assert traded.tolist() == pytest.approx([0.10, 0.06, 0.22, 0.06])                # reversal: 0.16 sold + 0.06 sold short


def test_a_change_in_the_number_of_instruments_is_a_trade_for_everyone():
    """Two instruments at weight 1 each hold 1/2 of the portfolio.  When a third becomes
    eligible each holds 1/3: the first two sell 1/6 each and the third buys 1/3."""
    weights = pd.DataFrame({"A": [1.0, 1.0], "B": [1.0, 1.0], "C": [np.nan, 1.0]}, index=MONTHS[:2])
    exposure = costs.cost_exposure(fc.allocated(weights))
    change = (exposure - exposure.shift(1, fill_value=0.0)).abs().loc[MONTHS[1]]
    assert change.tolist() == pytest.approx([1 / 6, 1 / 6, 1 / 3])


def test_costs_use_allocated_weights_and_are_not_divided_by_the_count_again():
    """Four instruments, each at twice notional before allocation: each holds 0.5 of the
    portfolio, so the entry trades 200% of portfolio value in total, not 200% / 4."""
    groups = pd.Series("equity", index=list("ABCD"))
    rate = costs.rates_by_instrument({"equity": 5}, groups)
    weights = pd.DataFrame(2.0, index=MONTHS[:1], columns=list("ABCD"))
    entry = costs.rebalancing_cost(costs.cost_exposure(fc.allocated(weights)), rate).sum(axis=1).iloc[0]
    assert entry == pytest.approx(2.0 * 0.0005)


def test_hand_calculated_example_with_timing_and_the_sample_boundary():
    """Two instruments, decisions at the end of Nov 2009, Dec 2009 and Jan 2010 (allocated weights).

                     equity (10 / 5 bp)    commodity (20 / 6 bp)
        Nov 2009        +0.10                 -0.20          entry
        Dec 2009        -0.06                 -0.20          equity reverses
        Jan 2010        exit                  -0.30          equity exits, commodity adds

    Nov decision: roll (0.10*0.0010 + 0.20*0.0020)/12 = 0.0000416667, trade 0.10*0.0005 + 0.20*0.0006 = 0.00017
    Dec decision: roll (0.06*0.0010 + 0.20*0.0020)/12 = 0.0000383333, trade 0.16*0.0005              = 0.00008
    Jan decision: roll (0.30*0.0020)/12               = 0.00005,      trade 0.06*0.0005 + 0.10*0.0006 = 0.00009
    Each is charged to the following month, so the December trade is a January 2010 cost."""
    allocated = pd.DataFrame({"EQ": [0.10, -0.06, np.nan, np.nan], "CM": [-0.20, -0.20, -0.30, np.nan]}, index=MONTHS)
    cost = total_cost(costs.cost_exposure(allocated))
    assert cost.loc["2009-11-30"] == 0.0                                # nothing is held before the first decision
    assert cost.loc["2009-12-31"] == pytest.approx(0.0002116667, abs=1e-10)
    assert cost.loc["2010-01-31"] == pytest.approx(0.0001183333, abs=1e-10)
    assert cost.loc["2010-02-28"] == pytest.approx(0.00014, abs=1e-10)
    gross = pd.Series([0.0, 0.010, -0.004, 0.002], index=MONTHS)
    assert costs.net_returns(gross, cost, 1).tolist() == pytest.approx([0.0, 0.0097883333, -0.0041183333, 0.00186], abs=1e-10)
    assert costs.net_returns(gross, cost, 2).loc["2010-01-31"] == pytest.approx(-0.0042366667, abs=1e-10)


def test_zero_cost_scenario_is_the_gross_return_and_costs_scale_exactly():
    rng = np.random.default_rng(4576)
    idx = pd.date_range("2000-01-31", periods=60, freq="ME")
    gross = pd.Series(rng.normal(0.01, 0.03, 60), index=idx)
    cost = total_cost(pd.DataFrame(rng.normal(0, 0.5, (60, 2)), index=idx, columns=["EQ", "CM"]))
    pd.testing.assert_series_equal(costs.net_returns(gross, cost, 0), gross)          # exactly, not approximately
    for multiple in (0.5, 1, 2):                                        # gross minus net is the multiple times ONE cost series
        np.testing.assert_allclose(gross - costs.net_returns(gross, cost, multiple), multiple * cost, rtol=0, atol=1e-16)
    assert ((costs.net_returns(gross, cost, 2) - gross) <= 0).all() and cost.iloc[0] == 0.0


# ------------------------------------------------------ Australian bond futures ----
def test_asx_contract_value_matches_the_exchange_worked_examples():
    """ASX Interest Rate Derivatives Price and Valuation Guide: 3-year at 95.505 = $104,180.10,
    10-year at 95.500 = $111,972.78, and both are worth their face value at a 6% yield."""
    assert costs.asx_bond_value(95.505, 3) == pytest.approx(104_180.10, abs=0.02)
    assert costs.asx_bond_value(95.500, 10) == pytest.approx(111_972.78, abs=0.01)
    assert costs.asx_bond_value(94.0, 3) == pytest.approx(100_000) and costs.asx_bond_value(94.0, 10) == pytest.approx(100_000)
    # the guide's 0.01 tick examples: $27.77 (3-year, 94.76 -> 94.75) and $76.87 (10-year, 94.36 -> 94.35)
    assert costs.asx_bond_value(94.76, 3) - costs.asx_bond_value(94.75, 3) == pytest.approx(27.77, abs=0.01)
    assert costs.asx_bond_value(94.36, 10) - costs.asx_bond_value(94.35, 10) == pytest.approx(76.87, abs=0.01)


def test_yield_quote_factor_is_modified_duration_times_the_quote():
    """At a 6% yield the bond is at par, modified duration is (1 - v^n) / 0.06, and the factor
    is that times quote / 100: 2.55 for the 3-year and 6.99 for the 10-year."""
    for years, expected in ((3, 2.546), (10, 6.992)):
        duration = (1 - 1.03 ** (-2 * years)) / 0.06
        assert costs.yield_quote_factor(94.0, years) == pytest.approx(duration * 0.94, rel=1e-5)
        assert costs.yield_quote_factor(94.0, years) == pytest.approx(expected, abs=0.001)
    assert costs.yield_quote_factor(87.0, 10) < costs.yield_quote_factor(94.0, 10) < costs.yield_quote_factor(98.0, 10)


def test_australian_bond_adjustment_scales_cost_exposure_only_and_both_costs_alike():
    groups = pd.Series({"AUS10": "bond", "US10": "bond"})
    roll, rebalance = costs.rates_by_instrument({"bond": 8}, groups), costs.rates_by_instrument({"bond": 4}, groups)
    allocated = pd.DataFrame({"AUS10": [0.70, -0.70], "US10": [0.10, -0.10]}, index=MONTHS[:2])
    quote = pd.DataFrame({"AUS10": [94.0, 94.0], "US10": [110.0, 110.0]}, index=MONTHS[:2])
    plain = costs.cost_exposure(allocated)
    adjusted = costs.cost_exposure(allocated, quote, {"AUS10": 10})
    factor = costs.yield_quote_factor(94.0, 10)
    assert plain.equals(allocated)                                      # no adjustment: the allocated weights themselves
    assert adjusted["US10"].equals(allocated["US10"])                   # other instruments untouched
    assert adjusted["AUS10"].tolist() == pytest.approx([0.70 / factor, -0.70 / factor])
    for cost, rate in ((costs.rollover_cost, roll), (costs.rebalancing_cost, rebalance)):
        ratio = cost(plain, rate)["AUS10"] / cost(adjusted, rate)["AUS10"]
        assert ratio.tolist() == pytest.approx([factor, factor])
    assert allocated["AUS10"].tolist() == [0.70, -0.70]                 # the weights themselves are not changed
    fixed = costs.cost_exposure(allocated, fixed_divisors={"AUS10": 8.5})
    assert fixed["AUS10"].tolist() == pytest.approx([0.70 / 8.5, -0.70 / 8.5])
