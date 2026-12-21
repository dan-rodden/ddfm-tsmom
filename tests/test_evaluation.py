"""Performance statistics: the drawdown is measured from initial wealth of 1."""
import pandas as pd
import pytest

from tsmom import evaluation as ev

MONTHS = pd.date_range("2010-01-31", periods=3, freq="ME")


def test_a_loss_in_the_first_month_is_a_drawdown():
    """-10%, +4%, +5%: wealth goes 1 -> 0.90 -> 0.936 -> 0.9828 and never regains 1."""
    r = pd.Series([-0.10, 0.04, 0.05], index=MONTHS)
    assert ev.drawdowns(r).tolist() == pytest.approx([-0.10, -0.064, -0.0172])
    assert ev.performance(r)["max_drawdown"] == pytest.approx(-0.10)


def test_drawdown_is_measured_from_the_highest_wealth_so_far():
    r = pd.Series([0.10, -0.05, 0.02], index=MONTHS)                    # peak 1.10, then 1.045
    assert ev.drawdowns(r).tolist() == pytest.approx([0.0, -0.05, 1.10 * 0.95 * 1.02 / 1.10 - 1])
    assert ev.performance(pd.Series([0.01, 0.02, 0.03], index=MONTHS))["max_drawdown"] == 0.0
