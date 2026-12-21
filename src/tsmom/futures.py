"""Step 2: individual contracts -> one continuous daily-return series per instrument.

This is the course's HW2/HW3 `continuous_returns()` rule, generalised per instrument with a
pysystemtrade-style config (rollconfig.csv):

  * keep only delivery months in HoldRollCycle (HW3: futspread.liquid_months);
  * a contract's roll date is last trading day - RollOffsetDays (HW3: ltd - ROLL_DAYS), or
    first notice day - 3 business days when that is earlier;
  * every return is a settlement-to-settlement change WITHIN one contract, so a roll never
    creates a price jump (HW3: "no calendar spread leaks in");
  * the schedule is fixed by the roll dates: each contract is held until its roll date, then
    the next delivery month in the cycle.  If the held contract has no price on a day there
    is no return that day; no other delivery month is substituted;
  * a roll is decided on the day, from that day's data only (handoff_day): on the scheduled
    roll day the position moves to the next contract if that contract settles; if it does
    not, on the next day it does.  A return counts only when the contract was already held
    at its start, so nothing is counted twice and no later price can change an earlier day.

Segments: an instrument whose history sits under several WRDS contrcodes (pit + electronic,
exchange moves, contract renames) lists them in contrcodes.csv with Segment = 1, 2, ...
The second code is used from the delivery month in its SwitchMonth column, the first before
it (and no later than its LastMonth, if one is given).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from tsmom.config import load_config, load_contrcodes, load_lasttrddate_overrides, load_roll_config
from tsmom.data import load_contract_info, load_contract_prices

MONTH_CODES = {1: "F", 2: "G", 3: "H", 4: "J", 5: "K", 6: "M",
               7: "N", 8: "Q", 9: "U", 10: "V", 11: "X", 12: "Z"}
YEAR_PIVOT = 70                       # contrdate is MMYY; YY < 70 -> 20YY, else 19YY


# ---------------------------------------------------------------- contracts ----
def parse_contrdate(contrdate) -> tuple[int, int]:
    """Datastream contrdate 'MMYY' (stored as int, so 'Jan-99' is 199) -> (year, month)."""
    s = f"{int(contrdate):04d}"
    month, yy = int(s[:2]), int(s[2:])
    if not 1 <= month <= 12:
        raise ValueError(f"contrdate {contrdate!r} is not MMYY")
    return (2000 + yy if yy < YEAR_PIVOT else 1900 + yy), month


def roll_dates(info: pd.DataFrame, offset_days: int, notice_days: int = 3) -> pd.Series:
    """Last date each contract is scheduled to be held: LTD - offset calendar days, or FND -
    notice_days business days if that is earlier.  The buffer before first notice day is 3
    business days, not 1, because a roll can slip by up to two trading days when the scheduled
    day is a holiday (handoff_day); with 3 the position is always out before first notice."""
    by_ltd = info["lasttrddate"] - pd.DateOffset(days=int(offset_days))   # DateOffset: no numpy timedelta
    if "firstnoticedate" in info and info["firstnoticedate"].notna().any():
        by_fnd = info["firstnoticedate"] - pd.offsets.BDay(int(notice_days))
        return by_fnd.where(by_fnd < by_ltd, by_ltd)                      # a missing FND compares False -> by_ltd
    return by_ltd


def instrument_contracts(instrument: str, cfg: dict | None = None) -> pd.DataFrame:
    """All deliverable contracts of an instrument across its segments, one row each, in delivery
    order, with year, month, month_code, segment, roll_date.  Nothing here looks at prices.

    * A second contract code is used from its SwitchMonth (contrcodes.csv) and the first code
      before it, so every delivery month comes from exactly one code, fixed in advance.  A
      code with a LastMonth supplies no delivery month after it (Brent's old code).
    * A lasttrddate listed in lasttrddate_overrides.csv replaces the WRDS one (seven contracts
      whose WRDS date is one to four weeks after the contract stopped trading: four CAD, two
      sugar, one FTSE 100; each row states the exchange rule it restores).
    * A missing lasttrddate (Datastream leaves it blank on some composite series, e.g. lean
      hogs and wheat before ~2000) is set from the delivery month and the code's usual expiry
      day: the median, over its contracts that have one, of lasttrddate - first of the month.
    """
    cfg = cfg or load_config()
    roll = load_roll_config(cfg).loc[instrument]
    rows = load_contrcodes(cfg)
    rows = rows[(rows["Instrument"] == instrument) & rows["ContrCode"].notna()]
    first = rows["SwitchMonth"].fillna(0).astype(int).tolist()      # first delivery month (yyyymm) taken from each code
    last = rows["LastMonth"].fillna(999999).astype(int).tolist()    # last delivery month taken from it, if limited
    fixes = load_lasttrddate_overrides(cfg)
    frames = []
    for r, lo, hi, end in zip(rows.itertuples(index=False), first, first[1:] + [999999], last):
        info = load_contract_info(int(r.ContrCode)).copy()
        info["futcode"] = info["futcode"].astype(int)
        info["lasttrddate"] = info["futcode"].map(fixes).fillna(info["lasttrddate"])
        info["firstnoticedate"] = pd.to_datetime(info.get("firstnoticedate"))    # all-NaT stays datetime
        ym = info["contrdate"].map(parse_contrdate)
        info["year"], info["month"] = [y for y, _ in ym], [m for _, m in ym]
        month_start = pd.to_datetime({"year": info["year"], "month": info["month"], "day": 1})
        usual = (info["lasttrddate"] - month_start).median().floor("D")
        info["lasttrddate"] = info["lasttrddate"].fillna(month_start + usual)
        info = info.dropna(subset=["lasttrddate"])
        info = info[(info["year"] * 100 + info["month"]).between(lo, min(hi - 1, end))].copy()
        info["month_code"] = info["month"].map(MONTH_CODES)
        info["segment"] = int(r.Segment)
        info["roll_date"] = roll_dates(info, int(roll["RollOffsetDays"]), cfg["roll"].get("first_notice_buffer_days", 3))
        frames.append(info)
    if not frames:
        return pd.DataFrame()
    contracts = pd.concat(frames, ignore_index=True)
    contracts = contracts[contracts["month_code"].isin(set(roll["HoldRollCycle"]))]
    return contracts.sort_values(["year", "month"]).reset_index(drop=True)


# --------------------------------------------------------------- bar filters ----
def clean_bars(bars: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Drop bars the proposal's filtering rules exclude: no settlement, and stale prints
    (settlement unchanged for > gap_log_days with zero volume).

    Open interest is deliberately NOT a filter: Datastream reports a literal 0 for exchanges
    that do not publish it (88% of JGB bars, 54% of Canada 10Y, 58% of CME AUD pit), so the
    HW3 `oi > 0` rule would delete whole markets.  Liquidity comes from HoldRollCycle and the
    roll calendar instead (pysystemtrade never screens on OI either).
    """
    b = bars.dropna(subset=["settlement"]).sort_values("date")
    b = b.drop_duplicates("date", keep="last")              # WRDS occasionally repeats a date within a futcode
    if {"volume", "settlement"} <= set(b.columns):
        stale_run = cfg["universe_rules"]["gap_log_days"]
        unchanged = b["settlement"].diff().eq(0) & b["volume"].fillna(0).eq(0)
        run = unchanged.groupby((~unchanged).cumsum()).cumsum()
        b = b[run <= stale_run]
    return b


# ------------------------------------------------------- continuous returns ----
def _priced_bars(contrcodes, cfg: dict) -> dict[int, pd.DataFrame]:
    """Cleaned bars per futcode for every contract of the instrument (one groupby per contrcode)."""
    out = {}
    for code in contrcodes:
        for futcode, b in load_contract_prices(int(code)).groupby("futcode"):
            out[int(futcode)] = clean_bars(b, cfg).set_index("date")
    return out


COLUMNS = ["ret", "futcode", "roll_date", "settlement", "volume", "nearest_settlement"]
NO_BARS = pd.DataFrame({"settlement": pd.Series(dtype=float)}, index=pd.DatetimeIndex([]))


def handoff_day(new: pd.DataFrame, roll_date: pd.Timestamp, expiry: pd.Timestamp) -> pd.Timestamp:
    """Day on whose close the position moves from the held contract to the incoming one, `new`.

    The scheduled roll day is the roll date, or the Friday before when the roll date falls on
    a weekend (the calendar is known in advance).  If the incoming contract settles that day
    the position moves then.  If it does not (holiday, market closure, missing price), the
    held contract is kept and the position moves on the next day the incoming one settles.
    If that never happens, the held contract is kept until its own last trading day, `expiry`.

    This is a forward-only rule: on each day the only question is "has the scheduled day
    arrived, and does the incoming contract have a price today?".  A roll is never moved
    EARLIER because of something that happens later, and prices are never looked at."""
    scheduled = pd.offsets.BDay().rollback(roll_date)
    settles = new.index[new.index >= scheduled]
    return settles[0] if len(settles) else expiry


def continuous_returns(instrument: str, cfg: dict | None = None) -> pd.DataFrame:
    """Daily return of the contract held under the HW3 roll rule, plus which contract.

    Returns a frame indexed by date with columns ret, futcode, roll_date, settlement, volume
    (all of the held contract) and nearest_settlement, the settlement of the nearest-to-expiry
    contract whatever is held (MOP Section 6.3 uses it for the spot-price change).  Each
    contract's returns are computed within that contract only; on a roll day the return is
    the incoming contract's own settlement change (HW3 continuous_returns).

    The schedule is fixed: a contract is held from the hand-off into it to the hand-off out
    of it (handoff_day), and never past its last trading day.  A day on which the held
    contract has no settlement has no return; no other delivery month is substituted.
    Nothing dated after day t is used for day t: which contract is held, and its return.
    """
    cfg = cfg or load_config()
    empty = pd.DataFrame(columns=COLUMNS)
    codes = load_contrcodes(cfg).query("Instrument == @instrument")["ContrCode"].dropna()
    bars = _priced_bars(codes, cfg)
    contracts = instrument_contracts(instrument, cfg)
    if contracts.empty:
        return empty
    nearest = [pd.DataFrame({"lasttrddate": c.lasttrddate,
                             "nearest_settlement": bars[c.futcode]["settlement"][:c.lasttrddate]})
               for c in contracts.itertuples() if c.futcode in bars]
    earlier = contracts["roll_date"].cummax().shift(1, fill_value=pd.Timestamp("1900-01-01"))
    schedule = list(contracts[contracts["roll_date"] > earlier].itertuples())     # a roll date out of order is never held
    priced = [bars.get(c.futcode, NO_BARS)[:c.lasttrddate] for c in schedule]
    rows = []
    start = pd.Timestamp("1900-01-01")                                    # day the position moved into the contract
    for c, b, nxt in zip(schedule, priced, priced[1:] + [NO_BARS]):
        end = handoff_day(nxt, c.roll_date, c.lasttrddate)
        held = pd.DataFrame({"futcode": int(c.futcode), "roll_date": c.roll_date,
                             "ret": b["settlement"].pct_change(), "settlement": b["settlement"],
                             "volume": b.get("volume", np.nan), "from": b.index.to_series().shift()})
        # a return counts if the contract was held at its start ("from") and still held at its end
        held = held[(held["from"] >= start) & (held.index <= end)]
        if len(held):
            rows.append(held)
        start = max(start, end)
    if not rows:
        return empty
    front = pd.concat(rows)                                               # one contract per date: the windows do not overlap
    front.index.name = "date"
    n = pd.concat(nearest)
    n.index.name = "date"
    n = n.sort_index().reset_index().sort_values(["date", "lasttrddate"]).groupby("date").first()
    front["nearest_settlement"] = n["nearest_settlement"].reindex(front.index)
    return front[COLUMNS]


# ------------------------------------------------------------- diagnostics ----
def gap_log(ret: pd.Series, max_gap_days: int) -> pd.DataFrame:
    """Calendar gaps between consecutive observations longer than max_gap_days (trading days
    approximated as calendar days * 5/7)."""
    idx = ret.dropna().index
    gaps = pd.Series(idx[1:], index=idx[:-1]) - pd.Series(idx[:-1], index=idx[:-1])
    gaps = gaps[gaps > pd.Timedelta(days=round(max_gap_days * 7 / 5))]
    return pd.DataFrame({"from": gaps.index, "to": gaps.index + gaps, "calendar_days": gaps.dt.days})


def outlier_flags(ret: pd.Series, sigma_mult: float, com_days: int) -> pd.DataFrame:
    """Daily moves larger than sigma_mult x the PRIOR day's EWMA daily vol: flagged for review,
    never dropped (proposal Sec. 2)."""
    r = ret.dropna()
    sigma = np.sqrt((r ** 2).ewm(com=com_days, adjust=False).mean()).shift(1)
    flagged = r[(r.abs() > sigma_mult * sigma) & sigma.notna()]
    return pd.DataFrame({"ret": flagged, "prior_daily_vol": sigma.loc[flagged.index],
                         "multiple": (flagged / sigma.loc[flagged.index]).abs()})


def monthly_from_daily(daily: pd.DataFrame) -> pd.DataFrame:
    """Compound daily returns into calendar-month returns; a month with no daily data is NaN
    (never zero-filled)."""
    level = (1 + daily.fillna(0)).cumprod()           # missing days contribute nothing
    monthly = level.resample("ME").last().pct_change()
    has_data = daily.notna().resample("ME").sum() > 0
    return monthly.where(has_data)
