"""Checks on the built series themselves (data/processed, data/interim): the universe and the
roll rule as they come out of `make build` on the real contracts.  Skipped until it has run."""
import pandas as pd
import pytest

from tsmom import futures
from tsmom.config import load_instrument_config
from tsmom.paths import INTERIM_DATA_DIR, PROCESSED_DATA_DIR

pytestmark = pytest.mark.skipif(not (PROCESSED_DATA_DIR / "daily_returns.parquet").exists(),
                                reason="run `make build` first")


@pytest.fixture(scope="module")
def daily():
    return pd.read_parquet(PROCESSED_DATA_DIR / "daily_returns.parquet")


def test_built_universe_is_54_instruments_without_nok(daily):
    assert daily.shape[1] == 54 and "NOK" not in daily.columns
    assert set(daily.columns) == set(load_instrument_config().index)
    assert daily.index.is_unique and daily.index.is_monotonic_increasing


def test_no_roll_goes_back_or_jumps_to_a_distant_contract():
    """Every change of held contract moves to a later delivery month, and by at most a year.
    The one exception is documented: Brent stops with the Jun 1998 contract and starts again
    with the Nov 2003 contract (nothing is held in between)."""
    cal = pd.read_csv(INTERIM_DATA_DIR / "roll_calendar.csv").dropna(subset=["from_yyyymm"])
    month_no = cal[["from_yyyymm", "to_yyyymm"]].astype(int).apply(lambda yyyymm: (yyyymm // 100) * 12 + yyyymm % 100)
    step = month_no["to_yyyymm"] - month_no["from_yyyymm"]
    assert (step > 0).all()
    assert cal.loc[step > 12, ["Instrument", "from_yyyymm", "to_yyyymm"]].values.tolist() == [["BRENT", 199806, 200311]]


def test_no_contract_is_held_on_or_after_first_notice_day_or_past_expiry():
    """Delivery deadlines on the real build: wherever WRDS gives a first notice day that comes
    before the last trading day (physically delivered contracts), the last day the contract
    earns a return is before first notice day.  No contract earns a return after its last
    trading day."""
    held = pd.read_parquet(PROCESSED_DATA_DIR / "held_contract.parquet")
    for name in held:
        h = held[name].dropna().astype(int)
        last_day = h.groupby(h).apply(lambda s: s.index.max())
        c = futures.instrument_contracts(name).set_index("futcode").loc[last_day.index]
        assert (last_day <= c["lasttrddate"]).all(), name
        deliverable = c["firstnoticedate"] < c["lasttrddate"]
        assert (last_day[deliverable] < c.loc[deliverable, "firstnoticedate"]).all(), name


def test_known_bad_observations_are_not_in_the_returns(daily):
    assert abs(daily.loc["1985-12-20", "CAD"]) < 0.01                    # was +4.6% from a print after expiry
    assert daily.loc["1998-05-15":"2003-09-08", "BRENT"].isna().all()    # the period after the data gap is not used
    # S&P 500, September 2001: the Sep contract is kept through the closure and the Dec contract
    # takes over the day after both settle again, so the move is counted once
    held = pd.read_parquet(PROCESSED_DATA_DIR / "held_contract.parquet")["SP500"]
    assert held["2001-09-10"] == held["2001-09-17"] != held["2001-09-18"]


@pytest.mark.parametrize("instrument, cutoff", [("SP500", "2001-09-10"), ("SP500", "2001-09-17"), ("SPI200", "2009-12-31"),
                                                ("NICKEL_LME", "1998-04-09"), ("CAD", "1985-12-13"), ("BRENT", "2003-10-10")])
def test_real_series_up_to_a_day_do_not_depend_on_later_prices(daily, monkeypatch, instrument, cutoff):
    """No look-ahead on the real contracts: rebuild an instrument with every price after the
    cutoff deleted, and the held contract and return on every day up to the cutoff are the ones
    in the full build.  The cutoffs sit just before the awkward rolls (a market closure, prices
    that stop early, a holiday, a corrected expiry, the Brent restart)."""
    load = futures.load_contract_prices
    monkeypatch.setattr(futures, "load_contract_prices", lambda code: load(code)[lambda px: px["date"] <= cutoff])
    cr = futures.continuous_returns(instrument)
    held = pd.read_parquet(PROCESSED_DATA_DIR / "held_contract.parquet")[instrument].loc[:cutoff].dropna()
    assert cr.index.max() <= pd.Timestamp(cutoff)
    pd.testing.assert_series_equal(cr["ret"], daily[instrument].loc[:cutoff].dropna(), check_names=False)
    assert (cr["futcode"] == held).all()
