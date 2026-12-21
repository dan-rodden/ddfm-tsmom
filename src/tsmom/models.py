"""Step 3 estimation: the regressions behind MOP Fig. 1, Table 2, Table 3 and the smile.

All regressions are statsmodels OLS (course statsmodel_primer).  Standard errors follow the
paper where it says (clustered by month for the pooled panel) and the proposal where it
does not (Newey-West beside plain OLS for the overlapping-holding-period alphas).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm


# ------------------------------------------------------------- Fig. 1 panels ----
def pooled_lag_regression(scaled: pd.DataFrame, h: int, use_sign: bool = False,
                          x_source: pd.DataFrame | None = None) -> dict:
    """MOP eq. (2) (size) or (3) (sign) for one lag h, pooled across instruments and months,
    standard errors clustered by month.

        r^s_t / sigma^s_{t-1} = alpha + beta_h * X^s_{t-h} + eps,
        X = r^s_{t-h} / sigma^s_{t-h-1}   or   sign(r^s_{t-h})

    `scaled` supplies the left-hand side (NaN outside the sample window); `x_source`, when
    given, supplies the lagged regressor from the full history so a 1985 observation can
    use its 1984 lag.
    """
    lagged = (scaled if x_source is None else x_source.reindex(scaled.index)).shift(h)
    if use_sign:
        lagged = np.sign(lagged)
    panel = pd.concat({"y": scaled.stack(), "x": lagged.stack()}, axis=1).dropna()
    months = panel.index.get_level_values(0)
    X = sm.add_constant(panel["x"].values)
    fit = sm.OLS(panel["y"].values, X).fit(cov_type="cluster",
                                           cov_kwds={"groups": pd.factorize(months)[0]})
    return {"h": h, "beta": fit.params[1], "t": fit.tvalues[1], "n": int(fit.nobs),
            "alpha": fit.params[0]}


def lag_regression_table(scaled: pd.DataFrame, lags: range = range(1, 61),
                         groups: pd.Series | None = None,
                         x_source: pd.DataFrame | None = None) -> pd.DataFrame:
    """t-statistics of beta_h for h in lags, size and sign versions, for ALL instruments and
    for each asset class (MOP Fig. 1 panels A-E)."""
    rows = []
    blocks = {"ALL": list(scaled.columns)}
    if groups is not None:
        for g, cols in groups.groupby(groups).groups.items():
            blocks[g] = [c for c in cols if c in scaled]
    for name, cols in blocks.items():
        block = scaled[cols]
        xs = None if x_source is None else x_source[cols]
        for h in lags:
            for use_sign, label in ((False, "size"), (True, "sign")):
                try:
                    r = pooled_lag_regression(block, h, use_sign, xs)
                except Exception as err:                        # never dropped silently: say which regression
                    raise RuntimeError(f"Fig. 1 lag regression failed (panel {name}, {label} specification, "
                                       f"lag {h}): {type(err).__name__}: {err}") from err
                rows.append({"panel": name, "spec": label, **r})
    return pd.DataFrame(rows)


# ----------------------------------------------------------- factor alphas ----
def factor_regression(y: pd.Series, factors: pd.DataFrame, nw_lags: int | None = None) -> dict:
    """OLS of a strategy return on factor returns.  Returns alpha (per period), its OLS and
    (optionally) Newey-West t-stats, the loadings, R^2 and the sample size.  Factors missing
    from `factors` are simply not included, so the caller labels what was used."""
    df = pd.concat([y.rename("y"), factors], axis=1).dropna()
    X = sm.add_constant(df.drop(columns="y"))
    fit = sm.OLS(df["y"], X).fit()
    out = {"alpha": fit.params["const"], "t_alpha": fit.tvalues["const"], "r2": fit.rsquared,
           "n": int(fit.nobs)}
    if nw_lags:
        nw = sm.OLS(df["y"], X).fit(cov_type="HAC", cov_kwds={"maxlags": nw_lags})
        out["t_alpha_nw"] = nw.tvalues["const"]
    for c in factors.columns:
        if c in fit.params:
            out[f"b_{c}"], out[f"t_{c}"] = fit.params[c], fit.tvalues[c]
    return out


def kh_grid_alphas(tsmom_kh: dict[tuple[int, int], pd.Series], factors: pd.DataFrame) -> pd.DataFrame:
    """MOP Table 2: alpha t-stat for every (lookback k, holding h) strategy, OLS and
    Newey-West with h-1 lags (overlapping holdings make neighbouring months share
    positions).  Also the raw mean t-stat (no factors) for the thin-factor case."""
    rows = []
    for (k, h), r in tsmom_kh.items():
        fr = factor_regression(r, factors, nw_lags=max(h - 1, 0) or None)
        raw = r.dropna()
        rows.append({"k": k, "h": h, "t_alpha": fr["t_alpha"], "t_alpha_nw": fr.get("t_alpha_nw", np.nan),
                     "alpha_ann": 12 * fr["alpha"], "t_mean": raw.mean() / raw.std() * np.sqrt(len(raw)),
                     "sharpe": raw.mean() / raw.std() * np.sqrt(12), "n": fr["n"]})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------- the smile ----
def smile_regression(tsmom_q: pd.Series, market_q: pd.Series) -> dict:
    """MOP Table 3 Panel C row 1: quarterly TSMOM on the market return and its square."""
    df = pd.concat([tsmom_q.rename("y"), market_q.rename("mkt")], axis=1).dropna()
    df["mkt2"] = df["mkt"] ** 2
    fit = sm.OLS(df["y"], sm.add_constant(df[["mkt", "mkt2"]])).fit()
    return {"alpha": fit.params["const"], "t_alpha": fit.tvalues["const"],
            "b_mkt": fit.params["mkt"], "t_mkt": fit.tvalues["mkt"],
            "b_mkt2": fit.params["mkt2"], "t_mkt2": fit.tvalues["mkt2"], "r2": fit.rsquared, "n": int(fit.nobs)}


# ------------------------------------------- Table 3 Panel C rows 2-5: extremes ----
def extremes_regression(y: pd.Series, x: pd.Series, name: str, top: bool = True,
                        bottom: bool = False, q: float = 0.2) -> dict:
    """MOP Table 3 Panel C rows 2-5: y on a state variable and dummies for its top (and/or
    bottom) q share of observations (the paper's "top 20%").  Extremes are defined within the
    regression sample."""
    df = pd.concat([y.rename("y"), x.rename(name)], axis=1).dropna()
    cols = [name]
    if top:
        df[f"{name}_top"] = (df[name] >= df[name].quantile(1 - q)).astype(float)
        cols.append(f"{name}_top")
    if bottom:
        df[f"{name}_bottom"] = (df[name] <= df[name].quantile(q)).astype(float)
        cols.append(f"{name}_bottom")
    fit = sm.OLS(df["y"], sm.add_constant(df[cols])).fit()
    out = {"variable": name, "alpha": fit.params["const"], "t_alpha": fit.tvalues["const"],
           "r2": fit.rsquared, "n": int(fit.nobs)}
    for c in cols:
        out[f"b_{c}"], out[f"t_{c}"] = fit.params[c], fit.tvalues[c]
    return out


# ------------------------------------------------- Table 6: pooled predictive ----
def pooled_regression(y: pd.DataFrame, xs: dict[str, pd.DataFrame]) -> dict:
    """Pooled OLS of a date x instrument panel y on panels xs (same shape), standard errors
    clustered by month (MOP Table 6).  Each regressor is lagged by the caller."""
    frames = {"y": y.stack()}
    frames.update({k: v.stack() for k, v in xs.items()})
    panel = pd.concat(frames, axis=1).dropna()
    months = pd.factorize(panel.index.get_level_values(0))[0]
    X = sm.add_constant(panel[list(xs)])
    fit = sm.OLS(panel["y"], X).fit(cov_type="cluster", cov_kwds={"groups": months})
    out = {"alpha": fit.params["const"], "t_alpha": fit.tvalues["const"], "r2": fit.rsquared,
           "n": int(fit.nobs)}
    for k in xs:
        out[f"b_{k}"], out[f"t_{k}"] = fit.params[k], fit.tvalues[k]
    return out
