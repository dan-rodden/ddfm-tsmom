"""Step 3 inputs: ex-ante volatility, momentum signals, volatility-scaled positions.

Everything here is MOP Section 2.4 and eq. (5), in pysystemtrade terms: the signal is the
forecast (sign of the past k-month return), 40%/sigma is the volatility-targeted position,
and the diversified strategy is the equal-weighted average of per-instrument strategies.

Timing convention (the proposal's look-ahead rule): sigma measured on the last trading day
of month t and the signal computed from returns through month t size the position held in
month t+1.  Nothing dated t+1 touches the month-t decision.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 261


# ----------------------------------------------------------------- volatility ----
def ex_ante_vol(daily: pd.DataFrame, com_days: int = 60, min_periods: int = 60,
                trading_days: int = TRADING_DAYS) -> pd.DataFrame:
    """MOP eq. (1): annualised EWMA standard deviation of daily returns, centre of mass com_days
    (delta = com/(com+1)), weighted about the EWMA mean, computed from returns up to and
    including day t.  Each instrument runs on its own trading calendar (NaN days are skipped,
    never treated as zero returns).  NaN until min_periods daily returns have been seen
    (proposal entry rule; the first few days would otherwise give a near-zero sigma)."""
    var = daily.ewm(com=com_days, min_periods=min_periods, adjust=False, ignore_na=True).var(bias=True)
    return np.sqrt(trading_days * var).replace(0.0, np.nan)


def month_end_vol(daily: pd.DataFrame, com_days: int = 60, min_periods: int = 60) -> pd.DataFrame:
    """sigma_t sampled on the last trading day of each calendar month (per instrument)."""
    vol = ex_ante_vol(daily, com_days, min_periods)
    return vol.resample("ME").last()


# -------------------------------------------------------------------- signals ----
def trailing_return(monthly: pd.DataFrame, k: int) -> pd.DataFrame:
    """Compounded return over the past k months ending at month t: r_{t-k,t}.  NaN unless all
    k monthly returns are present (no forward-filling)."""
    return (1 + monthly).rolling(k, min_periods=k).apply(np.prod, raw=True) - 1


def momentum_sign(monthly: pd.DataFrame, k: int) -> pd.DataFrame:
    """The TSMOM forecast: +1 / -1 by the sign of the past k-month return (0 stays 0)."""
    return np.sign(trailing_return(monthly, k))


# ------------------------------------------------------------ eligibility ----
def eligibility(daily: pd.DataFrame, monthly: pd.DataFrame, min_monthly: int = 12,
                min_daily: int = 60) -> pd.DataFrame:
    """True at month t if the instrument has a return in each of the last min_monthly months
    and at least min_daily daily returns so far (the proposal's entry rule; MOP state none).
    An instrument that is True can take a position in month t+1.  The months must be the most
    recent ones, so a series that stops and starts again (Brent, 1998-2003) re-enters only
    once it has a full year of new returns."""
    n_month = monthly.notna().rolling(min_monthly).sum()
    n_day = daily.notna().resample("ME").sum().cumsum().reindex(monthly.index).ffill()
    return (n_month >= min_monthly) & (n_day >= min_daily) & monthly.notna()


# ------------------------------------------------------------------ positions ----
def tsmom_weights(monthly: pd.DataFrame, sigma_m: pd.DataFrame, k: int = 12, h: int = 1,
                  target_vol: float = 0.40, eligible: pd.DataFrame | None = None) -> pd.DataFrame:
    """Position in month t+1 as a multiple of notional, indexed by the DECISION month t:

        w^s_t = (1/h) sum_{j=0}^{h-1} sign(r^s_{t-j-k, t-j}) * target_vol / sigma^s_t

    h=1 is MOP eq. (5).  For h>1 the h overlapping portfolios formed in months t, t-1, ...,
    t-h+1 are averaged (Jegadeesh-Titman), each keeping its formation-month sign and resized
    to the latest sigma (the proposal's reading of MOP Section 3.2).  Months where the
    instrument is not eligible, or sigma / signal is missing, are NaN (excluded from S_t)."""
    signs = momentum_sign(monthly, k)
    avg_sign = sum(signs.shift(j) for j in range(h)) / h
    w = avg_sign * target_vol / sigma_m.reindex(monthly.index)
    if eligible is not None:
        w = w.where(eligible)
    return w


def strategy_returns(weights: pd.DataFrame, monthly: pd.DataFrame) -> pd.DataFrame:
    """Per-instrument strategy return in month t+1: w_t * r_{t+1}, indexed by the RETURN month
    t+1.  The one-month shift is the whole look-ahead protection.

    A position decided at t whose instrument then has no return in t+1 (its data stop or have
    a hole) earns 0 that month instead of dropping out.  It was part of S_t when the weights
    were set, so it stays in the 1/S_t average; otherwise a return that goes missing AFTER the
    decision would reweight the other instruments."""
    return weights.shift(1) * monthly.fillna(0.0)


def diversified(strategy: pd.DataFrame, groups: pd.Series | None = None) -> pd.DataFrame:
    """Average across the S_t instruments active in each month: the diversified TSMOM factor
    (eq. 5), and the same by asset class when groups (Instrument -> class) is given.  Months
    with no active instrument are NaN."""
    out = {"ALL": strategy.mean(axis=1, skipna=True).where(strategy.notna().any(axis=1))}
    if groups is not None:
        for g, cols in groups.groupby(groups).groups.items():
            cols = [c for c in cols if c in strategy]
            if cols:
                sub = strategy[cols]
                out[g] = sub.mean(axis=1, skipna=True).where(sub.notna().any(axis=1))
    return pd.DataFrame(out)


def passive_long_weights(monthly: pd.DataFrame, sigma_m: pd.DataFrame, target_vol: float = 0.40,
                         eligible: pd.DataFrame | None = None) -> pd.DataFrame:
    """The benchmark of MOP Fig. 3 / Table 4: sign fixed at +1, same 40%/sigma sizing."""
    w = (target_vol / sigma_m.reindex(monthly.index)).where(monthly.notna())
    if eligible is not None:
        w = w.where(eligible)
    return w


def scaled_returns(monthly: pd.DataFrame, sigma_m: pd.DataFrame) -> pd.DataFrame:
    """r^s_t / sigma^s_{t-1}: the dependent variable of MOP eqs. (2)-(3) (Fig. 1)."""
    return (monthly / sigma_m.reindex(monthly.index).shift(1)).replace([np.inf, -np.inf], np.nan)


# ------------------------------------------------- Section 5: cross-sectional momentum ----
def xsmom_weights(monthly: pd.DataFrame, k: int = 12, skip_last: bool = True,
                  eligible: pd.DataFrame | None = None) -> pd.DataFrame:
    """Asness-Moskowitz-Pedersen cross-sectional momentum on the same assets (MOP Table 5):
    rank the instruments on their past k-month return (skipping the most recent month, MOP
    footnote 10) and weight each by (rank - average rank), scaled so the portfolio is one
    dollar long and one dollar short.  Weights are indexed by the decision month t."""
    past = trailing_return(monthly.shift(1) if skip_last else monthly, k)
    if eligible is not None:
        past = past.where(eligible)
    rank = past.rank(axis=1)
    centred = rank.sub(rank.mean(axis=1), axis=0)
    long_side = centred.clip(lower=0).sum(axis=1)
    return centred.div(long_side.replace(0, np.nan), axis=0)


def momentum_decomposition(monthly: pd.DataFrame, k: int = 12) -> dict:
    """MOP eqs. (6)-(7), estimated on the given (volatility-scaled) monthly returns.

    Omega_ij = Cov(r^i_{t-k,t}, r^j_{t,t+1}) with k-month returns summed so mu_i(k) = k mu_i
    exactly (MOP footnote 11); pairwise-complete moments because start dates differ.
      XSMOM:  Auto = (N-1)/N^2 tr(Omega),  Cross = -(1/N^2)(1'Omega 1 - tr(Omega)),  Mean = k var(mu)
      TSMOM:  Auto = tr(Omega)/N,           Mean^2 = k mu'mu / N
    Returned values are per-month expected returns of the (1/N) r_{t-k,t} strategies."""
    past = monthly.rolling(k, min_periods=k).sum().shift(1)        # r_{t-k,t} known at t, applied to r_{t,t+1}
    mu = monthly.mean()
    n = monthly.shape[1]
    x = past.sub(k * mu, axis=1)
    y = monthly.sub(mu, axis=1)
    omega = pd.DataFrame({j: {i: (x[i] * y[j]).mean() for i in monthly} for j in monthly})
    tr = np.trace(omega.values)
    total = np.nansum(omega.values)
    xs_auto, xs_cross, xs_mean = (n - 1) / n**2 * tr, -(total - tr) / n**2, k * mu.var(ddof=0)
    ts_auto, ts_mean2 = tr / n, k * (mu**2).mean()
    return {"N": n, "xs_auto": xs_auto, "xs_cross": xs_cross, "xs_mean": xs_mean,
            "xs_total": xs_auto + xs_cross + xs_mean,
            "ts_auto": ts_auto, "ts_mean2": ts_mean2, "ts_total": ts_auto + ts_mean2}


# ---------------------------------------------------- Section 6.1: event study ----
def event_study(monthly: pd.DataFrame, k: int = 12, pre: int = 12, post: int = 36) -> pd.DataFrame:
    """MOP Fig. 6 Panel A: average return in event time (-pre .. +post) around months where
    the past k-month return is positive / negative, returns de-meaned per instrument, then
    cumulated and normalised to 1 at the event month.  Columns positive, negative.  The
    pipeline passes 40%-vol-scaled returns so every instrument carries the same weight."""
    demeaned = monthly - monthly.mean()
    signal = np.sign(trailing_return(monthly, k))
    out = {}
    for label, value in (("positive", 1), ("negative", -1)):
        sums = pd.Series(0.0, index=range(-pre, post + 1))
        counts = pd.Series(0.0, index=range(-pre, post + 1))
        for j in sums.index:
            r = demeaned.shift(-j).where(signal == value)             # return j months after the event
            sums[j], counts[j] = r.stack().sum(), r.stack().count()
        avg = sums / counts.replace(0, np.nan)
        level = (1 + avg).cumprod()
        out[label] = level / level.loc[0]
    return pd.DataFrame(out)
