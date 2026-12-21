"""Roll and splice logic on synthetic contracts (no WRDS).  Mirrors the course's
simulated_futures_*.py idea: known prices, known roll date, check the continuous series."""
import numpy as np
import pandas as pd
import pytest

from tsmom import futures

BDAYS = pd.bdate_range("2020-01-01", "2020-06-30")


def _bars(futcode, dates, start_price, step, oi=100, volume=10):
    px = start_price + step * np.arange(len(dates))
    return pd.DataFrame({"futcode": futcode, "date": dates, "settlement": px,
                         "volume": volume, "oi": oi})


@pytest.fixture
def synthetic(monkeypatch):
    """Instrument TEST with two segments:
      seg 1: contract 1 (Mar-20, LTD 2020-03-20) and contract 2 (Jun-20, LTD 2020-06-19)
      seg 2: a second Jun-20 contract (futcode 3), used from SwitchMonth 2020-06 instead of futcode 2.
    Contract 2 trades at a constant +10 premium to contract 1, so a return computed
    ACROSS the roll would show a jump; within-contract returns must not."""
    info1 = pd.DataFrame({"futcode": [1, 2], "contrcode": [10, 10], "contrname": "T",
                          "contrdate": [320, 620],
                          "lasttrddate": pd.to_datetime(["2020-03-20", "2020-06-19"]),
                          "firstnoticedate": pd.NaT, "startdate": pd.Timestamp("2019-01-01")})
    info2 = pd.DataFrame({"futcode": [3], "contrcode": [11], "contrname": "T", "contrdate": [620],
                          "lasttrddate": pd.to_datetime(["2020-06-19"]),
                          "firstnoticedate": pd.to_datetime(["2020-06-01"]),
                          "startdate": pd.Timestamp("2019-01-01")})
    px1 = pd.concat([_bars(1, BDAYS[BDAYS <= "2020-03-20"], 100.0, 0.5),
                     _bars(2, BDAYS, 110.0, 0.5)])
    px2 = _bars(3, BDAYS, 200.0, 1.0)

    cfg = {"roll": {"default_offset_days": 5},
           "universe_rules": {"gap_log_days": 5, "outlier_sigma_flag": 10},
           "universe": {}}
    roll = pd.DataFrame({"HoldRollCycle": ["HMUZ"], "RollOffsetDays": [5]}, index=pd.Index(["TEST"], name="Instrument"))
    codes = pd.DataFrame({"Instrument": ["TEST", "TEST"], "Segment": [1, 2],
                          "ContrCode": pd.array([10, 11], dtype="Int64"),
                          "SwitchMonth": pd.array([pd.NA, 202006], dtype="Int64"),
                          "LastMonth": pd.array([pd.NA, pd.NA], dtype="Int64")})
    monkeypatch.setattr(futures, "load_roll_config", lambda cfg=None: roll)
    monkeypatch.setattr(futures, "load_contrcodes", lambda cfg=None: codes)
    monkeypatch.setattr(futures, "load_lasttrddate_overrides", lambda cfg=None: pd.Series(dtype="datetime64[ns]"))
    monkeypatch.setattr(futures, "load_contract_info", lambda code: {10: info1, 11: info2}[int(code)])
    prices = {10: px1, 11: px2}
    monkeypatch.setattr(futures, "load_contract_prices", lambda code: prices[int(code)])
    cfg["_prices"] = prices                     # test handle for mutating bars
    return cfg


def test_parse_contrdate():
    assert futures.parse_contrdate(1299) == (1999, 12)
    assert futures.parse_contrdate(1227) == (2027, 12)
    assert futures.parse_contrdate(199) == (1999, 1)


def test_second_code_is_used_from_its_switch_month(synthetic):
    c = futures.instrument_contracts("TEST", synthetic)
    jun = c[(c["year"] == 2020) & (c["month"] == 6)]
    assert len(jun) == 1 and jun["futcode"].item() == 3 and jun["segment"].item() == 2


def test_roll_date_is_the_earlier_of_ltd_offset_and_fnd(synthetic):
    c = futures.instrument_contracts("TEST", synthetic).set_index("futcode")
    assert c.loc[1, "roll_date"] == pd.Timestamp("2020-03-15")            # LTD - 5 calendar days
    assert c.loc[3, "roll_date"] == pd.Timestamp("2020-05-27")            # FND 2020-06-01 (Mon) - 3 business days
    # a first notice day AFTER the last trading day (NYMEX energy) must not push the roll to expiry
    late = pd.DataFrame({"lasttrddate": pd.to_datetime(["2020-04-21"]), "firstnoticedate": pd.to_datetime(["2020-04-23"])})
    assert futures.roll_dates(late, 5).item() == pd.Timestamp("2020-04-16")


def test_no_return_across_the_roll(synthetic):
    """HW3 rule: contract 1 is held through its roll date (LTD - 5 = 2020-03-15, a Sunday, so
    its last return is Friday 03-13), then contract 3 takes over with its own within-contract
    return and no business day is missing."""
    cr = futures.continuous_returns("TEST", synthetic)
    assert cr.index.equals(pd.bdate_range(cr.index[0], cr.index[-1]))
    assert cr.loc[:"2020-03-13", "futcode"].eq(1).all()
    assert cr.loc["2020-03-16":, "futcode"].eq(3).all()
    # every return is a within-contract step: 0.5/price for contract 1, 1.0/price for contract 3
    assert (cr["ret"] > 0).all() and cr["ret"].max() < 0.01
    # the +100 price gap between contracts never appears
    assert not (cr["ret"].abs() > 0.05).any()


def test_open_interest_is_ignored(synthetic):
    """Zero or missing OI must not remove bars (Datastream reports 0 where OI is unpublished)."""
    px = synthetic["_prices"][11]
    px.loc[px["date"] == "2020-04-15", "oi"] = 0
    px.loc[px["date"] == "2020-04-16", "oi"] = np.nan
    cr = futures.continuous_returns("TEST", synthetic)
    assert {pd.Timestamp("2020-04-15"), pd.Timestamp("2020-04-16")} <= set(cr.index)


def test_duplicate_dates_within_a_contract_are_collapsed(synthetic):
    """WRDS sometimes repeats a (futcode, date) row; keep the last print, never a duplicate index."""
    px = synthetic["_prices"][11]
    dup = px[px["date"] == "2020-04-15"].copy()
    synthetic["_prices"][11] = pd.concat([px, dup], ignore_index=True)
    cr = futures.continuous_returns("TEST", synthetic)
    assert cr.index.is_unique and pd.Timestamp("2020-04-15") in cr.index


def test_no_truncation_when_next_contract_starts_after_current_expires(synthetic):
    """The next contract's first price comes after the current one has expired: the current
    contract is kept until its last trading day (2020-03-20), then there is no return until the
    scheduled contract has prices."""
    px = synthetic["_prices"]
    px[10] = px[10][px[10]["futcode"] != 2]
    px[11] = px[11][px[11]["date"] >= "2020-04-01"]
    cr = futures.continuous_returns("TEST", synthetic)
    assert cr.loc[:"2020-03-20", "futcode"].eq(1).all() and pd.Timestamp("2020-03-20") in cr.index
    assert cr.loc["2020-04-02":, "futcode"].eq(3).all() and len(cr.loc["2020-04-02":]) > 40
    assert cr.loc["2020-03-23":"2020-04-01"].empty
    assert cr["ret"].abs().max() < 0.05


def test_no_substitution_when_the_scheduled_contract_has_no_price(synthetic):
    """Contract 1 misses a day while contract 2 trades: that day has no return, and contract 1's
    next return covers both days (two 0.5 steps), so nothing is lost or counted twice."""
    px = synthetic["_prices"]
    px[10] = px[10][~((px[10]["futcode"] == 1) & (px[10]["date"] == "2020-02-12"))]
    cr = futures.continuous_returns("TEST", synthetic)
    assert pd.Timestamp("2020-02-12") not in cr.index
    nxt = cr.loc["2020-02-13"]
    assert nxt["futcode"] == 1 and nxt["ret"] == pytest.approx(1.0 / (nxt["settlement"] - 1.0))


def test_never_rolls_back_to_an_earlier_contract(synthetic):
    """Contract 1 still prints after its roll date and contract 3 misses a day: the series must
    not go back to contract 1 for that day."""
    px = synthetic["_prices"]
    px[11] = px[11][px[11]["date"] != "2020-03-17"]
    cr = futures.continuous_returns("TEST", synthetic)
    assert pd.Timestamp("2020-03-17") not in cr.index
    assert cr.loc["2020-03-16":, "futcode"].eq(3).all() and cr.index.is_unique
    assert cr["futcode"].is_monotonic_increasing                     # futcodes 1 -> 3 are in delivery order


def test_contract_with_an_out_of_order_roll_date_is_never_held(synthetic):
    """A later delivery month whose roll date falls BEFORE the previous contract's (bad metadata)
    would mean rolling back in time: it is left out of the schedule."""
    info2 = futures.load_contract_info(11)
    info2["lasttrddate"], info2["firstnoticedate"] = pd.Timestamp("2020-03-10"), pd.NaT   # roll date 03-05 < 03-15
    cr = futures.continuous_returns("TEST", synthetic)
    assert cr["futcode"].eq(1).all() and cr.index.is_monotonic_increasing


def test_contract_without_prices_is_not_replaced_by_a_later_one(synthetic, monkeypatch):
    """Three contracts in the schedule (Mar, Jun, Sep) and the middle one has no prices at all:
    its slot stays empty.  The Sep contract is not held early in its place."""
    info1 = futures.load_contract_info(10)
    info2 = pd.concat([futures.load_contract_info(11),
                       pd.DataFrame({"futcode": [4], "contrcode": [11], "contrname": "T", "contrdate": [920],
                                     "lasttrddate": pd.to_datetime(["2020-09-18"]), "firstnoticedate": pd.NaT,
                                     "startdate": pd.Timestamp("2019-01-01")})], ignore_index=True)
    monkeypatch.setattr(futures, "load_contract_info", lambda code: {10: info1, 11: info2}[int(code)])
    synthetic["_prices"][11] = _bars(4, BDAYS, 300.0, 1.0)            # the Jun contract (futcode 3) never prints
    cr = futures.continuous_returns("TEST", synthetic)
    assert cr.loc[:"2020-03-20", "futcode"].eq(1).all()               # kept until it expires: nothing to roll into
    assert cr.loc["2020-03-23":"2020-05-27"].empty                    # the rest of Jun's slot (its roll date is 05-27)
    assert cr.loc["2020-05-28":, "futcode"].eq(4).all() and len(cr.loc["2020-05-28":]) == 24


# ------------------------------------------- missing observations around a roll date ----
def _growth(px, futcode, start, end):
    """Settlement of one synthetic contract at `end` over its settlement at `start`."""
    s = px[px["futcode"] == futcode].set_index("date")["settlement"]
    return s[pd.Timestamp(end)] / s[pd.Timestamp(start)]


def test_handoff_day_is_the_scheduled_day_or_the_next_day_with_a_price():
    days = pd.bdate_range("2020-03-02", "2020-03-31")
    new = pd.DataFrame({"settlement": 1.0}, index=days)
    sunday, friday, expiry = pd.Timestamp("2020-03-15"), pd.Timestamp("2020-03-13"), pd.Timestamp("2020-03-20")
    assert futures.handoff_day(new, sunday, expiry) == friday                  # a weekend date is known in advance
    assert futures.handoff_day(new, pd.Timestamp("2020-03-11"), expiry) == pd.Timestamp("2020-03-11")
    # no price on the scheduled day: the NEXT day with one, never an earlier day
    assert futures.handoff_day(new.drop(friday), sunday, expiry) == pd.Timestamp("2020-03-16")
    assert futures.handoff_day(new[new.index >= "2020-03-18"], sunday, expiry) == pd.Timestamp("2020-03-18")
    assert futures.handoff_day(new[new.index < "2020-03-10"], sunday, expiry) == expiry   # no later price: kept to expiry


def test_incoming_contract_missing_on_the_roll_day_counts_each_return_once(synthetic):
    """The S&P 500 case (September 2001): on the scheduled roll day the incoming contract has
    no price.  The outgoing contract is kept one more day and the position moves on the next
    day the incoming contract settles.  Every day's move is counted once."""
    px = synthetic["_prices"]
    px[11] = px[11][px[11]["date"] != "2020-03-13"]
    cr = futures.continuous_returns("TEST", synthetic)
    assert cr.loc[:"2020-03-16", "futcode"].eq(1).all() and cr.loc["2020-03-17":, "futcode"].eq(3).all()
    assert cr.index.equals(pd.bdate_range(cr.index[0], cr.index[-1]))                    # no business day missing
    total = _growth(px[10], 1, BDAYS[0], "2020-03-16") * _growth(px[11], 3, "2020-03-16", cr.index[-1])
    assert (1 + cr["ret"]).prod() == pytest.approx(total)


def test_outgoing_contract_that_stops_early_is_not_rolled_early(synthetic):
    """The SPI 200 / LME case: the outgoing contract's prices end two weeks before its roll
    date.  Nobody could know that on its last day, so the roll stays on the scheduled day:
    there is no return in between (the cost of not looking ahead), and nothing is counted twice."""
    px = synthetic["_prices"]
    px[10] = px[10][~((px[10]["futcode"] == 1) & (px[10]["date"] > "2020-02-28"))]
    cr = futures.continuous_returns("TEST", synthetic)
    assert cr.loc[:"2020-02-28", "futcode"].eq(1).all()
    assert cr.loc["2020-03-02":"2020-03-13"].empty                    # contract 3 is NOT held before the roll day
    assert cr.loc["2020-03-16":, "futcode"].eq(3).all()
    assert cr.loc["2020-03-16", "ret"] == pytest.approx(_growth(px[11], 3, "2020-03-13", "2020-03-16") - 1)


def test_incoming_contract_that_starts_late_is_met_before_expiry(synthetic):
    """The incoming contract's first price comes after the roll date but before the outgoing
    contract's last trading day: the outgoing contract is kept until that day, so there is no
    hole in the series."""
    px = synthetic["_prices"]
    px[11] = px[11][px[11]["date"] >= "2020-03-18"]
    cr = futures.continuous_returns("TEST", synthetic)
    assert cr.loc[:"2020-03-18", "futcode"].eq(1).all() and cr.loc["2020-03-19":, "futcode"].eq(3).all()
    assert cr.index.equals(pd.bdate_range(cr.index[0], cr.index[-1]))


def test_position_is_out_before_first_notice_day_even_when_the_roll_slips(synthetic, monkeypatch):
    """Contract 3 has a first notice day on Monday 2020-06-01, so its roll date is three business
    days earlier, Wednesday 05-27.  The next contract has no price on 05-27 and 05-28 (a two-day
    closure, the longest slip in the real data): the roll happens on Friday 05-29, still before
    first notice day."""
    info1 = futures.load_contract_info(10)
    info2 = pd.concat([futures.load_contract_info(11),
                       pd.DataFrame({"futcode": [4], "contrcode": [11], "contrname": "T", "contrdate": [920],
                                     "lasttrddate": pd.to_datetime(["2020-09-18"]), "firstnoticedate": pd.NaT,
                                     "startdate": pd.Timestamp("2019-01-01")})], ignore_index=True)
    monkeypatch.setattr(futures, "load_contract_info", lambda code: {10: info1, 11: info2}[int(code)])
    px = synthetic["_prices"]
    px[11] = pd.concat([px[11], _bars(4, BDAYS[~BDAYS.isin(pd.to_datetime(["2020-05-27", "2020-05-28"]))], 300.0, 1.0)])
    cr = futures.continuous_returns("TEST", synthetic)
    last_day_held = cr.index[cr["futcode"] == 3].max()
    assert last_day_held == pd.Timestamp("2020-05-29") < pd.Timestamp("2020-06-01")
    assert cr.loc["2020-06-01":, "futcode"].eq(4).all()


# --------------------------------------------------------------------- no look-ahead ----
def _after(prices, cutoff, drop=(), scale=1.0):
    """The synthetic prices with everything dated AFTER `cutoff` changed: settlements multiplied
    by `scale`, and the bars of the futcodes in `drop` removed."""
    out = {}
    for code, px in prices.items():
        late = px["date"] > cutoff
        px = px[~(late & px["futcode"].isin(drop))].copy()
        px.loc[px["date"] > cutoff, "settlement"] *= scale
        out[code] = px
    return out


SCENARIOS = {"complete prices": lambda px: px,
             "incoming contract misses 2020-03-11": lambda px: {10: px[10], 11: px[11][px[11]["date"] != "2020-03-11"]},
             "incoming contract misses the roll day": lambda px: {10: px[10], 11: px[11][px[11]["date"] != "2020-03-13"]},
             "outgoing contract stops on 2020-02-28":
                 lambda px: {10: px[10][~((px[10]["futcode"] == 1) & (px[10]["date"] > "2020-02-28"))], 11: px[11]}}
CUTOFFS = pd.bdate_range("2020-02-24", "2020-03-24")                   # every day around the Mar -> Jun roll


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_future_prices_cannot_change_what_was_held_or_earned(synthetic, monkeypatch, scenario):
    """No look-ahead in the roll: for every cutoff day T, changing or removing any price dated
    after T leaves (a) every row up to T and (b) the contract carried from T into the next day
    exactly as they were.  The scenarios are the ones where a backward-looking rule fails."""
    base = SCENARIOS[scenario](synthetic["_prices"])

    def build(prices):
        monkeypatch.setattr(futures, "load_contract_prices", lambda code: prices[int(code)])
        return futures.continuous_returns("TEST", synthetic)

    full = build(base)
    for T in CUTOFFS:
        past = full.loc[:T]
        carried = full.loc[full.index > T].iloc[0]                    # first return after T: earned by the contract held at T
        changed = {"prices after T removed": {k: v[v["date"] <= T] for k, v in base.items()},
                   "prices after T moved 50%": _after(base, T, scale=1.5),
                   "outgoing contract gone after T": _after(base, T, drop=[1]),
                   "incoming contract gone after T": _after(base, T, drop=[3])}
        for what, prices in changed.items():
            cr = build(prices)
            pd.testing.assert_frame_equal(cr.loc[:T], past, obj=f"{scenario}, {what}, rows up to {T.date()}")
            if carried.name in cr.index:                              # a return is still recorded that day:
                assert cr.loc[carried.name, "futcode"] == carried["futcode"], (scenario, what, T)   # same contract
            elif what != "prices after T removed":                    # or that contract lost its price
                assert carried["futcode"] in {"outgoing contract gone after T": [1],
                                              "incoming contract gone after T": [3]}.get(what, []), (scenario, what, T)


# --------------------------------------------------------------- config-driven rules ----
def test_code_supplies_nothing_after_its_last_month(synthetic):
    """LastMonth closes a code (Brent's old code after Jun 1998): no later delivery month comes
    from it, and the second code still starts at its own SwitchMonth."""
    codes = futures.load_contrcodes()
    codes.loc[0, "LastMonth"], codes.loc[1, "SwitchMonth"] = 202003, 202009
    c = futures.instrument_contracts("TEST", synthetic)
    assert c["futcode"].tolist() == [1]                               # Jun-20 comes from neither code


def test_lasttrddate_override_replaces_the_wrds_date(synthetic, monkeypatch):
    """The CAD Dec-1985 case: WRDS gives a last trading day after the contract stopped trading.
    The corrected date moves the roll earlier and the prints after it are never used."""
    fixes = pd.Series({1: pd.Timestamp("2020-03-10")})
    monkeypatch.setattr(futures, "load_lasttrddate_overrides", lambda cfg=None: fixes)
    c = futures.instrument_contracts("TEST", synthetic).set_index("futcode")
    assert c.loc[1, "lasttrddate"] == pd.Timestamp("2020-03-10") and c.loc[1, "roll_date"] == pd.Timestamp("2020-03-05")
    cr = futures.continuous_returns("TEST", synthetic)
    assert cr.loc[:"2020-03-05", "futcode"].eq(1).all() and cr.loc["2020-03-06":, "futcode"].eq(3).all()


def test_missing_lasttrddate_is_derived_from_the_delivery_month(synthetic):
    """No prices involved: the code's other contract expires 18 days after the 1st of its delivery
    month (2020-06-19), so the Mar-20 contract gets 2020-03-01 + 18 days."""
    info1 = futures.load_contract_info(10)
    info1.loc[info1["futcode"] == 1, "lasttrddate"] = pd.NaT
    c = futures.instrument_contracts("TEST", synthetic)
    assert c.set_index("futcode").loc[1, "lasttrddate"] == pd.Timestamp("2020-03-19")


def test_monthly_from_daily_never_zero_fills():
    idx = pd.bdate_range("2020-01-01", "2020-03-31")
    d = pd.DataFrame({"A": 0.01}, index=idx)
    d.loc["2020-02", "A"] = np.nan                                   # whole month missing
    m = futures.monthly_from_daily(d)
    assert np.isnan(m.loc["2020-02-29", "A"])
    assert m.loc["2020-03-31", "A"] == pytest.approx(1.01 ** d.loc["2020-03"].shape[0] - 1)
