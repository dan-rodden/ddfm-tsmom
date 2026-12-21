"""Extension transaction costs: Baltas and Kosowski, "Demystifying Time-Series Momentum
Strategies", Section 6, equations 30-33 and Table V.

Two costs per instrument, both proportional to the share of portfolio value held:

    roll-over     theta_i / 12 * |e_{i,t}|                 theta: basis points per year for
                                                           holding 100% gross exposure
    rebalancing   eta_i * |e_{i,t} - e_{i,t-1}|            eta: basis points per 100% change
                                                           in gross exposure

e_{i,t} is the allocated weight decided at the end of month t (after the division by S_t),
zero when no position is held.  theta and eta depend only on the asset class (Table V).
The annual roll-over rate already stands for the cost of rolling contracts, so no roll event,
commission, bid-ask spread or tick is charged on top.

Two conventions are ours and are documented in the README:
  - the paper quotes theta per year; we charge theta / 12 each month;
  - the paper charges the trade made at the end of month t+1 against the month t -> t+1
    return; we charge the trade INTO a position against the month it is held, so the cost of
    the trade at the end of month t comes out of the month t+1 return.

Australian 3- and 10-year bond futures are quoted as 100 minus yield.  The build measures
their return on that quoted price, which moves far less than the contract's value, so their
weights are several times their true notional.  Costs are charged on true notional: the
weight is divided by `yield_quote_factor`, from the exchange's own pricing formula.
"""
from __future__ import annotations

import pandas as pd

BASIS_POINT = 1e-4


# ------------------------------------------------------ Australian bond futures ----
def asx_bond_value(quote, years: int, coupon: float = 6.0, face: float = 100_000.0):
    """Contract value in A$ at a quoted price (ASX Interest Rate Derivatives Price and
    Valuation Guide):  P = 1000 * [c (1 - v^n) / i + 100 v^n],  with yield = 100 - quote,
    i = yield / 200, v = 1 / (1 + i), n = 2 * years half-yearly coupons, c = coupon / 2."""
    i = (100.0 - quote) / 200.0
    v = 1.0 / (1.0 + i)
    n = 2 * years
    return face / 100.0 * (coupon / 2.0 * (1.0 - v**n) / i + 100.0 * v**n)


def yield_quote_factor(quote, years: int, step: float = 0.01):
    """How many times larger the return on contract value is than the return on the quoted
    price:  (dP/dquote) * quote / P.  A weight sized on quoted-price volatility is this many
    times the true notional weight."""
    slope = (asx_bond_value(quote + step / 2, years) - asx_bond_value(quote - step / 2, years)) / step
    return slope * quote / asx_bond_value(quote, years)


# ------------------------------------------------------------------- exposures ----
def cost_exposure(allocated: pd.DataFrame, month_end_quote: pd.DataFrame | None = None,
                  quoted_as_yield: dict | None = None, fixed_divisors: dict | None = None) -> pd.DataFrame:
    """The exposure costs are charged on: the allocated weight, zero where no position is
    held.  Instruments in quoted_as_yield (instrument -> bond term in years) are divided by
    the factor at that month's quote; fixed_divisors (instrument -> number) divides by a
    constant instead and is used only for the sensitivity comparison."""
    exposure = allocated.fillna(0.0)
    for inst, years in (quoted_as_yield or {}).items():
        if inst in exposure:
            factor = yield_quote_factor(month_end_quote[inst].reindex(exposure.index).ffill(), years)
            exposure[inst] = (exposure[inst] / factor).fillna(0.0)
    for inst, divisor in (fixed_divisors or {}).items():
        if inst in exposure:
            exposure[inst] = exposure[inst] / divisor
    return exposure


def rates_by_instrument(bp_by_class: dict, groups: pd.Series) -> pd.Series:
    """Table V rate of each instrument's asset class, converted from basis points to a decimal."""
    return groups.map(bp_by_class).astype(float) * BASIS_POINT


# ----------------------------------------------------------------------- costs ----
def rollover_cost(exposure: pd.DataFrame, annual_rate: pd.Series) -> pd.DataFrame:
    """Eq. 30, per month: one twelfth of the annual rate on the gross exposure held."""
    return exposure.abs() * annual_rate / 12.0


def rebalancing_cost(exposure: pd.DataFrame, rate: pd.Series) -> pd.DataFrame:
    """Eq. 31: the rate on the absolute change in exposure.  Entries, exits, resizing and sign
    reversals are all changes; the first month is an entry from zero."""
    return (exposure - exposure.shift(1, fill_value=0.0)).abs() * rate


def charged_to_holding_month(cost: pd.DataFrame) -> pd.DataFrame:
    """Move a cost from the decision month t to the return month t+1, the month the position
    is held, so it lines up with `features.strategy_returns`."""
    return cost.shift(1).fillna(0.0)


def net_returns(gross: pd.Series, monthly_cost: pd.Series, multiple: float = 1.0) -> pd.Series:
    """Eq. 32 with a scenario multiple on the published costs (0 = gross)."""
    return gross - multiple * monthly_cost
