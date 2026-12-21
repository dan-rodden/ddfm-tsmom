"""Extension forecasts: trend strength and combined lookbacks.

In pysystemtrade terms a forecast is the multiple of the volatility-targeted position that
an instrument holds.  MOP's forecast is the sign of the past 12-month return, +1 or -1.  The
extension replaces it with the trend measured in units of risk (Carver 2023, strategies 7
and 9), keeping everything else: the same instruments, the same 40%/sigma sizing, the same
equal allocation, the same one-month delay between decision and return.

    X(k) = r_{t-k,t} / (sigma_t * sqrt(k / 12))        trend score for a k-month lookback

    A  12-month sign                 sign(r_{t-12,t})                     (MOP, the baseline)
    B  12-month strength, cap 1      clip(X(12), -1, +1)
    C  12-month strength, cap 2      clip(X(12), -2, +2)
    D  five-horizon strength, cap 2  clip(1.25 * mean_k clip(X(k), -2, +2), -2, +2)

sigma_t is the same month-end volatility that sizes the position, so the position of B, C
and D is proportional to r / sigma^2 until a cap binds.  Nothing here is fitted: the caps,
the five lookbacks (MOP Table 2) and the multiplier 1.25 (Carver 2023, Table 52, five
trading rules) are set in configs/config.defaults.yaml.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from tsmom import features as ft

LABELS = {"A": "12-month sign", "B": "12-month strength, cap ±1",
          "C": "12-month strength, cap ±2", "D": "five-horizon strength, cap ±2"}


def trend_score(monthly: pd.DataFrame, sigma_m: pd.DataFrame, k: int) -> pd.DataFrame:
    """X(k): the past k-month return divided by the volatility expected over k months.
    sigma_m is annual, so sigma * sqrt(k / 12) is its k-month equivalent.  NaN unless all k
    monthly returns and sigma are present."""
    return ft.trailing_return(monthly, k) / (sigma_m.reindex(monthly.index) * np.sqrt(k / 12))


def blend(scores: list, cap: float, multiplier: float):
    """Strategy D's order of operations: cap each score, average them with equal weights,
    multiply by the forecast diversification multiplier, cap again.  The average of several
    overlapping lookbacks moves less than any one of them; the multiplier restores its scale."""
    capped = [np.clip(x, -cap, cap) for x in scores]
    return np.clip(multiplier * sum(capped) / len(capped), -cap, cap)


def build_forecasts(monthly: pd.DataFrame, sigma_m: pd.DataFrame, ext: dict) -> dict[str, pd.DataFrame]:
    """The four forecasts, indexed by the decision month t (they size the month t+1 position)."""
    k = ext["lookback_months"]
    x12 = trend_score(monthly, sigma_m, k)
    scores = [trend_score(monthly, sigma_m, h) for h in ext["horizons"]]
    return {"A": ft.momentum_sign(monthly, k),
            "B": x12.clip(-ext["cap_low"], ext["cap_low"]),
            "C": x12.clip(-ext["cap_high"], ext["cap_high"]),
            "D": blend(scores, ext["cap_high"], ext["diversification_multiplier"])}


def decided_positions(monthly: pd.DataFrame, sigma_m: pd.DataFrame, eligible: pd.DataFrame,
                      k: int = 12) -> pd.DataFrame:
    """True where the baseline takes a position: the instrument is eligible and has a
    volatility estimate and a 12-month return.  All four strategies use this one set, so
    they hold the same instruments and share the same S_t every month."""
    return eligible & sigma_m.reindex(monthly.index).notna() & ft.trailing_return(monthly, k).notna()


def forecast_weights(forecast: pd.DataFrame, sigma_m: pd.DataFrame, target_vol: float,
                     decided: pd.DataFrame) -> pd.DataFrame:
    """Position in month t+1 as a multiple of notional, before the equal allocation:
    forecast * target_vol / sigma.  NaN where no position is decided (not in S_t); a forecast
    of exactly zero is a decided position of size zero and stays in S_t."""
    weights = (forecast * target_vol / sigma_m.reindex(forecast.index)).where(decided)
    if not weights.notna().equals(decided):
        raise ValueError("a decided position has no forecast: the strategies would not share S_t")
    return weights


def allocated(weights: pd.DataFrame) -> pd.DataFrame:
    """Share of portfolio value in each instrument: the weight divided by S_t, the number of
    decided positions that month.  Summing allocated weight times next month's return gives
    the diversified strategy return, so the division by S_t happens exactly once."""
    return weights.div(weights.notna().sum(axis=1).replace(0, np.nan), axis=0)
