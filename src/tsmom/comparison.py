"""Paper versus replication (MOP 2012, Journal of Financial Economics 104, 228-250).

configs/paper_reference.csv holds the published numbers, each with its exhibit, panel and page
and the key of the replication value it is compared with.  The replication values are read
from results/replication/tables, never typed in.  write() produces report/paper_vs_replication.csv
(one row per published number) and report/paper_vs_replication.md (the same numbers arranged
for reading, with the technical notes on the partial matches).

Four sources are kept apart throughout:
  published paper          numbers printed in the JFE article (the only 'published_value' here)
  AQR original paper data  the factor series AQR distributes with the paper, 1985-2009
  AQR updated factors      AQR's monthly-updated TSMOM factor file
  our replication          results/replication, built from futures data by this repository
Statistics we compute from either AQR file are never entered as published values.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from tsmom.paths import CONFIG_DIR, ROOT

REFERENCE = CONFIG_DIR / "paper_reference.csv"
REPORT_DIR = ROOT / "report"
CSV_NAME, MD_NAME = "paper_vs_replication.csv", "paper_vs_replication.md"
COLUMNS = ["exhibit", "panel", "page", "metric", "published_value", "replicated_value", "absolute_difference",
           "units", "qualification"]
CLASSES = {"commodity": "CM", "equity": "EQ", "bond": "FI", "currency": "FX"}
T6_SPECS = ["full_tsmom", "spot_mom", "roll_mom", "chg_net_spec", "net_spec", "full_tsmom + chg_net_spec",
            "full_tsmom + net_spec", "spot_mom + roll_mom", "spot_mom + roll_mom + chg_net_spec",
            "spot_mom + roll_mom + chg_net_spec + spot_x_chg + roll_x_chg"]


def _read(tables: Path, name: str, **kw) -> pd.DataFrame:
    path = tables / name
    if not path.exists():
        raise FileNotFoundError(f"paper-vs-replication comparison needs {path}")
    return pd.read_csv(path, float_precision="round_trip", **kw)


def _one(df: pd.DataFrame, what: str) -> pd.Series:
    if len(df) != 1:
        raise ValueError(f"paper-vs-replication: expected one row for {what}, found {len(df)}")
    return df.iloc[0]


def _regression(vals: dict, key: str, row: pd.Series, per_cent: tuple = ("alpha", "r2")) -> None:
    for col, v in row.items():
        if isinstance(v, (int, float, np.floating)) and pd.notna(v):
            vals[f"{key}.{col}"] = 100 * v if col in per_cent else v


def replication_values(tables: Path) -> dict:
    """Every replication number the reference file can ask for, keyed like its replication_key."""
    v: dict = {}
    # Figure 2
    tests = _read(tables, "fig2_instrument_tests.csv", index_col=0)
    pos = tests["alpha_vs_long"] > 0
    v["fig2.n"] = len(tests)
    v["fig2.positive"] = int((tests["sharpe"] > 0).sum())
    v["fig2.significant"] = int((tests["t_mean"] > 1.96).sum())
    v["fig2.alpha_positive_share"] = 100 * pos.mean()
    v["fig2.alpha_significant_share"] = 100 * (pos & (tests["t_alpha_vs_long"] > 1.96)).sum() / pos.sum()
    v["fig2.alpha_negative_significant"] = int((~pos & (tests["t_alpha_vs_long"] < -1.96)).sum())
    illiq = _read(tables, "fig2_illiquidity.csv", index_col=0)["illiquidity"]
    v["fig2.illiq_corr"] = illiq.corr(tests["sharpe"].reindex(illiq.index))
    v["fig2.illiq_n"] = int(illiq.notna().sum())
    # Table 2
    for panel in ["ALL", *CLASSES]:
        grid = _read(tables, f"table2_{panel}_long.csv")
        for r in grid.itertuples():
            v[f"t2.{panel}.{int(r.k)}.{int(r.h)}"] = r.t_alpha
    # Table 3
    t3 = _read(tables, "table3_factor_regressions.csv")
    own = t3[t3["strategy"].isna() | (t3["strategy"] == "TSMOM_ALL")]
    for panel, code in (("A:", "t3A"), ("B:", "t3B")):
        for freq, f in (("monthly", "m"), ("quarterly", "q")):
            row = _one(own[own["panel"].str.startswith(panel) & (own["freq"] == freq)], f"Table 3 {panel} {freq}")
            _regression(v, f"{code}.{f}", row)
    for label, code in (("C1: smile vs MKT", "smile"), ("C: TED", "TED"), ("C: VIX", "VIX"), ("C: sentiment level", "SENT")):
        row = _one(own[own["panel"].str.startswith(label)], f"Table 3 {label}")
        _regression(v, f"t3C.{code}", row)
    # Table 4
    within = _read(tables, "table4_within_class.csv", index_col=0)
    for cls in CLASSES:
        v[f"t4A.tsmom.{cls}"] = within.loc["TSMOM strategies", cls]
        v[f"t4A.passive.{cls}"] = within.loc["Passive long positions", cls]
    for name, prefix in (("tsmom", "TSMOM"), ("passive", "LONG")):
        corr = _read(tables, f"table4_corr_{name}.csv", index_col=0)
        for a in CLASSES.values():
            for b in CLASSES.values():
                if a != b:
                    v[f"t4B.{name}.{a}.{b}"] = corr.loc[f"{prefix}_{a}", f"{prefix}_{b}"]
    # Table 5
    t5a = _read(tables, "table5a_tsmom_on_xsmom.csv")
    for code in ["ALL", *CLASSES.values()]:
        row = _one(t5a[(t5a["dependent"] == f"TSMOM_{code}") & (t5a["regressors"] == f"XSMOM_{code}")], f"Table 5A {code}")
        v.update({f"t5A.{code}.b": row[f"b_XSMOM_{code}"], f"t5A.{code}.t": row[f"t_XSMOM_{code}"],
                  f"t5A.{code}.alpha": 100 * row["alpha"], f"t5A.{code}.t_alpha": row["t_alpha"], f"t5A.{code}.r2": 100 * row["r2"]})
    _regression(v, "t5A.multi", _one(t5a[t5a["regressors"].str.contains("XSMOM_STOCKS")], "Table 5A all five"))
    t5b = _read(tables, "table5b_decomposition.csv").set_index("panel")
    for code in t5b.index:
        for col in ("xs_auto", "xs_cross", "xs_mean", "xs_total", "ts_auto", "ts_mean2", "ts_total"):
            v[f"t5B.{code}.{col}"] = 100 * t5b.loc[code, col]
    t5c = _read(tables, "table5c_factors_on_tsmom.csv").set_index("dependent")
    for dep, row in t5c.iterrows():
        v.update({f"t5C.{dep}.b": row["b_TSMOM_ALL"], f"t5C.{dep}.t": row["t_TSMOM_ALL"], f"t5C.{dep}.alpha": 100 * row["alpha"],
                  f"t5C.{dep}.t_alpha": row["t_alpha"], f"t5C.{dep}.r2": 100 * row["r2"]})
    # Table 6 (supporting: the partial match)
    for spec, name in (("raw", "table6_predictors.csv"), ("scaled", "table6_predictors_scaled.csv")):
        t6 = _read(tables, name).set_index("regressors")
        for i, regs in enumerate(T6_SPECS, 1):
            if regs not in t6.index:
                raise ValueError(f"paper-vs-replication: Table 6 ({spec}) has no row '{regs}'")
            _regression(v, f"t6.{spec}.{i}", t6.loc[regs])
    return v


def build(tables: Path, reference: Path = REFERENCE) -> pd.DataFrame:
    """One row per published number.  A row whose replication_key is empty is a number we do not
    replicate; a key that cannot be resolved is an error, not a blank."""
    ref = pd.read_csv(reference, keep_default_na=False)
    vals = replication_values(tables)
    rep = []
    for key in ref["replication_key"]:
        if key == "":
            rep.append(np.nan)
        elif key in vals:
            rep.append(float(vals[key]))
        else:
            raise KeyError(f"paper-vs-replication: no replication value for key '{key}'")
    out = ref.assign(published_value=pd.to_numeric(ref["published_value"]), replicated_value=rep)
    out["absolute_difference"] = (out["replicated_value"] - out["published_value"]).abs()
    return out[COLUMNS + ["replication_key"]]


# ------------------------------------------------------------------ markdown ----
def _fmt(x, digits: int = 2) -> str:
    return "n/a" if pd.isna(x) else f"{x:.{digits}f}"


def _rows(df: pd.DataFrame, digits: int = 2) -> list[str]:
    out = ["| Panel | Metric | Published | Replicated | Abs. diff. | Units | Qualification |", "|---|---|---:|---:|---:|---|---|"]
    for r in df.itertuples():
        d = 0 if r.units == "count" else 3 if r.units == "coefficient" and abs(r.published_value) < 0.1 else digits
        out.append(f"| {r.panel} | {r.metric} | {_fmt(r.published_value, d)} | {_fmt(r.replicated_value, d)} | "
                   f"{_fmt(r.absolute_difference, d)} | {r.units} | {r.qualification} |")
    return out


def _grid(df: pd.DataFrame, column: str) -> list[str]:
    cells = df.assign(k=df["replication_key"].str.split(".").str[2].astype(int), h=df["replication_key"].str.split(".").str[3].astype(int))
    wide = cells.pivot(index="k", columns="h", values=column)
    out = ["| Lookback \\ holding | " + " | ".join(str(h) for h in wide.columns) + " |", "|---:|" + "---:|" * wide.shape[1]]
    out += [f"| {k} | " + " | ".join(_fmt(x) for x in wide.loc[k]) + " |" for k in wide.index]
    return out


def _irf(tables: Path, name: str) -> dict:
    irf = _read(tables, name, index_col=0)
    c, p = irf["cum_return"], irf["net_position"]
    return {"r0": 100 * c.iloc[0], "r12": 100 * c.loc[12], "r36": 100 * c.loc[36], "peak": int(c.idxmax()), "rpeak": 100 * c.max(),
            "p0": 100 * p.iloc[0], "p12": 100 * p.loc[12], "p36": 100 * p.loc[36], "pmax": 100 * p.abs().max()}


def markdown(table: pd.DataFrame, tables: Path) -> str:
    vals = replication_values(tables)
    t1 = _read(tables, "table1_instruments.csv", index_col=0)
    early = int((pd.to_datetime(t1["start"]) <= "1985-01-31").sum())
    by_class = t1["AssetClass"].value_counts()
    aqr = _read(tables, "aqr_comparison.csv")
    aqr = aqr[aqr["series"] == "ALL"].set_index("dataset")
    f, s, r = (_irf(tables, f"fig7_irf_{n}.csv") for n in ("futures", "spot", "roll"))
    t6 = {spec: _read(tables, name).set_index("regressors") for spec, name in (("raw", "table6_predictors.csv"), ("scaled", "table6_predictors_scaled.csv"))}
    compared = table.dropna(subset=["replicated_value"])
    L: list[str] = []
    add = L.append
    add("# Paper versus replication, 1985-2009")
    add("")
    add("Generated by `src/tsmom/comparison.py` from `configs/paper_reference.csv` and `results/replication/tables` "
        "each time `scripts/03_replicate.py` runs. Do not edit by hand. The same rows, one per published number, are in "
        "`report/paper_vs_replication.csv`.")
    add("")
    add("**Published values** are read from the tables and text of Moskowitz, Ooi and Pedersen (2012), \"Time series momentum\", "
        "*Journal of Financial Economics* 104, 228-250; the page of each number is in the CSV. Values the paper shows only as "
        "bars or lines in a graph (the individual Sharpe ratios of Figure 2, the impulse responses of Figure 7) are not read off "
        "the graph and are not compared numerically. **Replicated values** are read from the regenerated result files.")
    add("")
    add("Four sources are kept apart: (1) the published paper; (2) the factor series AQR distributes with the paper "
        "(\"original paper data\"); (3) AQR's monthly-updated TSMOM factor file; (4) our replication from futures data. "
        "Only (1) appears in the *Published* column. Statistics computed from (2) or (3) are in the last section, labelled as such. "
        "This document covers 1985-2009 only; the comparison of 1985-2009 with 2010-2024 is in `results/extension`.")
    add("")
    add("Units: alphas and decomposition terms are in per cent per month (or per quarter where stated), not annualised; "
        "R-squared in per cent; t-statistics, loadings and correlations as reported.")
    add("")
    add(f"Rows: {len(table)} published numbers, of which {len(compared)} have a replicated counterpart and "
        f"{len(table) - len(compared)} are not replicated (reason in the qualification column).")
    add("")
    add("## Figure 2: Sharpe ratio by instrument, and illiquidity")
    add("")
    L.extend(_rows(table[table["exhibit"] == "Figure 2"]))
    add("")
    add("## Table 2: t-statistics of alphas by look-back and holding period")
    add("")
    t2 = table[(table["exhibit"] == "Table 2") & table["panel"].str.startswith("A")]
    add(f"Panel A, all assets. The (12, 1) strategy used in the rest of the paper: published {_fmt(t2[t2['replication_key'] == 't2.ALL.12.1']['published_value'].iloc[0])}, "
        f"replicated {_fmt(vals['t2.ALL.12.1'])}. Mean absolute difference over the 64 cells: {_fmt(t2['absolute_difference'].mean())}.")
    add("")
    add("Published:")
    add("")
    L.extend(_grid(t2, "published_value"))
    add("")
    add("Replicated:")
    add("")
    L.extend(_grid(t2, "replicated_value"))
    add("")
    for panel in sorted(set(table.loc[table["exhibit"] == "Table 2", "panel"]) - set(t2["panel"])):      # Panels B to E, one asset class each
        tp = table[(table["exhibit"] == "Table 2") & (table["panel"] == panel)]
        cell = tp[tp["replication_key"].str.endswith(".12.1")].iloc[0]
        note = f" {cell['qualification']}." if cell["qualification"] else ""
        add(f"Panel {panel}. The (12, 1) cell: published {_fmt(cell['published_value'])}, replicated {_fmt(cell['replicated_value'])}. "
            f"Mean absolute difference over the {len(tp)} cells: {_fmt(tp['absolute_difference'].mean())}.{note}")
        add("")
        add("Published:")
        add("")
        L.extend(_grid(tp, "published_value"))
        add("")
        add("Replicated:")
        add("")
        L.extend(_grid(tp, "replicated_value"))
        add("")
    for exhibit, title in (("Table 3", "Table 3: factor regressions of the diversified strategy"),
                           ("Table 4", "Table 4: correlations within and across asset classes"),
                           ("Table 5", "Table 5: time series and cross-sectional momentum")):
        add(f"## {title}")
        add("")
        L.extend(_rows(table[table["exhibit"] == exhibit]))
        add("")
    add("## Partial matches")
    add("")
    add("Each note separates what was checked in this repository (\"verified\") from explanations that are consistent with the "
        "evidence but were not tested (\"plausible, not tested\"). No part of the model was changed to move a number closer to the paper.")
    add("")
    add("### Figure 2")
    add("")
    add(f"- Reproduced: every instrument has a positive Sharpe ratio ({vals['fig2.positive']} of {vals['fig2.n']}; paper 58 of 58), and "
        f"{vals['fig2.alpha_positive_share']:.0f}% have a positive alpha against the passive long position (paper 90%), with no significantly negative alpha.")
    add(f"- Not reproduced: {vals['fig2.significant']} of {vals['fig2.n']} Sharpe ratios are significant at 5% (paper 52 of 58), and the correlation "
        f"between Sharpe ratio and illiquidity is {vals['fig2.illiq_corr']:.2f} (paper -0.16).")
    add(f"- Verified, coverage: the paper has 58 instruments (24 commodities, 9 equity indexes, 13 bonds, 12 cross-currency pairs from nine underlying currencies); "
        f" ours has {vals['fig2.n']} ({by_class.get('commodity', 0)} commodities, {by_class.get('equity', 0)} equity indexes, "
        f"{by_class.get('bond', 0)} bonds, {by_class.get('currency', 0)} currencies against the dollar; the Norwegian krone is excluded).")
    add(f"- Verified, availability: the paper extends futures histories backwards with MSCI country indexes, JP Morgan bond indexes and spot rates with "
        f"interbank rates (its Appendix A), and 41 of the 55 series listed in its Table 1 start by January 1985 (that table lists the nine currencies, not the 12 pairs). Ours uses futures only, and "
        f"{early} of {vals['fig2.n']} series start by January 1985. A shorter history gives a smaller t-statistic for the same Sharpe ratio.")
    add("- Verified, currencies: the paper uses forwards (spot and forward interest rates); ours uses CME currency futures.")
    add(f"- Verified, liquidity measure: the paper ranks contracts on a June 2010 snapshot of daily dollar volume from Reuters and broker feeds. "
        f"Ours ranks, for the same month, on Datastream contract volume x settlement price x point value in local currency for {vals['fig2.illiq_n']} instruments; "
        "the three LME metals have no volume in our source and the Swedish krona future has zero recorded volume.")
    add("- Plausible, not tested: that the shorter histories account for most of the gap in the number of significant Sharpe ratios; that the different "
        "volume source and the missing instruments account for the sign of the illiquidity correlation. The paper does not state the test behind \"52 are statistically different from zero\"; "
        "ours is the t-statistic of the mean monthly return.")
    add("")
    add("### Table 6")
    add("")
    add("Published specification: a pooled regression of each contract's monthly futures return on its past 12-month futures return, the spot and roll parts of "
        "that return, and the 12-month change and average level of net speculator positions. The paper's description does not say that returns are scaled by volatility. "
        "We run it two ways, and both are written out.")
    add("")
    add("| Univariate predictor | Published coef. (t) | Ours, raw returns: coef. (t) | Ours, volatility-scaled: coef. (t) |")
    add("|---|---:|---:|---:|")
    for i, (name, label) in enumerate((("full_tsmom", "Past 12-month futures return"), ("spot_mom", "Past 12-month spot price change"), ("roll_mom", "Past 12-month roll return"),
                                       ("chg_net_spec", "12-month change in net speculator position"), ("net_spec", "Net speculator position")), 1):
        pub_b = table[table["replication_key"] == f"t6.raw.{i}.b_{name}"]["published_value"].iloc[0]
        pub_t = table[table["replication_key"] == f"t6.raw.{i}.t_{name}"]["published_value"].iloc[0]
        add(f"| {label} | {pub_b:.3f} ({pub_t:.2f}) | {t6['raw'].loc[name, f'b_{name}']:.3f} ({t6['raw'].loc[name, f't_{name}']:.2f}) | "
            f"{t6['scaled'].loc[name, f'b_{name}']:.3f} ({t6['scaled'].loc[name, f't_{name}']:.2f}) |")
    add("")
    raw_sig = int(sum(t6["raw"].loc[n, f"t_{n}"] > 1.96 for n in T6_SPECS[:5]))
    sc_sig = int(sum(t6["scaled"].loc[n, f"t_{n}"] > 1.96 for n in T6_SPECS[:5]))
    add(f"- Raw returns (`table6_predictors.csv`), which is the published specification as we read it: all five univariate coefficients are positive, as in the paper, "
        f"but {raw_sig} of the 5 t-statistics exceed 1.96 (paper 5 of 5) and the coefficient on the past 12-month return is {t6['raw'].loc['full_tsmom', 'b_full_tsmom']:.3f} against 0.019.")
    add(f"- Volatility-scaled returns (`table6_predictors_scaled.csv`): {sc_sig} of the 5 univariate t-statistics exceed 1.96. This is our variant, not the published regression. "
        "Both sides are divided by ex ante volatility, which weights instruments differently; coefficients on positions and intercepts are in volatility units and cannot be set against the published ones. "
        "Its agreement with the paper should not be read as a replication of Table 6.")
    row6, row10 = T6_SPECS[5], T6_SPECS[9]
    add(f"- With the past 12-month futures return included (row 6), the t-statistic on the change in net speculator positions is "
        f"{t6['raw'].loc[row6, 't_chg_net_spec']:.2f} with raw returns and {t6['scaled'].loc[row6, 't_chg_net_spec']:.2f} scaled (paper 1.65). "
        f"The interaction terms (row 10) have t-statistics of {t6['raw'].loc[row10, 't_spot_x_chg']:.2f} and {t6['raw'].loc[row10, 't_roll_x_chg']:.2f} raw, "
        f"{t6['scaled'].loc[row10, 't_spot_x_chg']:.2f} and {t6['scaled'].loc[row10, 't_roll_x_chg']:.2f} scaled (paper 1.38 and 0.49).")
    add("- Verified, data: the regression uses the 29 contracts with CFTC positions, the same 29 that carry positions in the paper's Table 1. Spot change is the change in the nearest-to-expiry settlement price less the risk-free rate, "
        "and roll return is the futures return less the spot change, as in the paper's Section 6.3. Instrument-months in which the nearest contract changes quotation units between Datastream segments are dropped (the count is printed at run time).")
    add("- Plausible, not tested: that a few high-volatility contracts dominate the unscaled pooled regression in our data; that the paper's nearest-contract prices, back-filled histories or weighting differ from ours.")
    add("- What remains: the raw-return version of Table 6 is not reproduced in significance.")
    add("")
    add("### Figure 7, Panels B and C")
    add("")
    add("The paper shows Figure 7 only as graphs, so no published numbers are compared. Our impulse responses are in `fig7_irf_futures.csv`, `fig7_irf_spot.csv` and `fig7_irf_roll.csv` "
        "(cumulative return and net speculator position, months 0 to 36, after a one-standard-deviation return shock).")
    add("")
    add("| Panel | Cum. return, month 0 | month 12 | month 36 | Month of peak | Net position, month 0 | month 12 | month 36 |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|")
    for name, d in (("A: futures return", f), ("B: spot return", s), ("C: roll return", r)):
        add(f"| {name} | {d['r0']:.2f}% | {d['r12']:.2f}% | {d['r36']:.2f}% | {d['peak']} | {d['p0']:.2f}% | {d['p12']:.2f}% | {d['p36']:.2f}% |")
    add("")
    add("- Paper, Panel A: returns keep rising for about a year and then partly reverse; positions rise with the shock and return towards zero at about a year. "
        f"Ours: the cumulative response is highest in month {f['peak']} ({f['rpeak']:.2f}%) and is {f['r36']:.2f}% at month 36; the position response is {f['p0']:.2f}% at month 0 and {f['p12']:.2f}% at month 12.")
    add(f"- Paper, Panel B: the spot response matches the total-return response. Ours: the cumulative spot response is highest in month {s['peak']} ({s['rpeak']:.2f}%), "
        f"is {s['r12']:.2f}% at month 12 and {s['r36']:.2f}% at month 36." + (" The later decline is present; the continuation over the first year is not." if s['peak'] < 6 else ""))
    add(f"- Paper, Panel C: a roll-return shock is followed by a continued upward trend and a small effect on positions. Ours: the cumulative roll response rises from {r['r0']:.2f}% to {r['r36']:.2f}% and the position response stays within {r['pmax']:.2f}% of open interest in every month.")
    add("- Verified, construction: spot change and roll return are built as for Table 6 from the nearest-to-expiry contract, while the futures return follows our roll rule (the next contract of each instrument's roll cycle, held until its roll date, forward-only rolls), so the two can refer to different delivery months; the paper notes the same about its own series.")
    add("- Verified, specification: one bivariate VAR of the monthly return and the change in net speculator position, 24 lags, coefficients common to all contracts, instrument fixed effects, Cholesky ordering with the return first. The paper states 24 lags, common coefficients and the Cholesky ordering; it does not state whether intercepts are common, whether returns are scaled, or how confidence bands would be computed. Ours uses unscaled returns and reports point estimates only.")
    add("- Plausible, not tested: that noise in the nearest-contract price around contract changes moves return from the spot part to the roll part month by month and removes the short-run continuation in Panel B; that different contract coverage or price sources matter.")
    add("")
    add("## AQR series (not published paper values)")
    add("")
    add("These statistics are computed by us from AQR's files for January 1985 to December 2009. They are a check on the return series, not numbers printed in the paper.")
    add("")
    add("| Series | Monthly correlation with ours | Months | Annualised Sharpe ratio | Ours |")
    add("|---|---:|---:|---:|---:|")
    for dataset, label in (("original paper data", "AQR original paper data, TSMOM"), ("updated monthly factors", "AQR updated monthly factors, TSMOM")):
        if dataset in aqr.index:
            a = aqr.loc[dataset]
            add(f"| {label} | {a['corr']:.3f} | {int(a['n_months'])} | {a['aqr_sharpe']:.3f} | {a['ours_sharpe']:.3f} |")
    add("")
    return "\n".join(L)


def write(tables: Path, report_dir: Path = REPORT_DIR, reference: Path = REFERENCE) -> pd.DataFrame:
    table = build(tables, reference)
    report_dir.mkdir(parents=True, exist_ok=True)
    table[COLUMNS].to_csv(report_dir / CSV_NAME, index=False, float_format="%.6g")
    (report_dir / MD_NAME).write_text(markdown(table, tables) + "\n")
    print(f"  paper vs replication: {len(table)} published numbers, {int(table['replicated_value'].notna().sum())} compared "
          f"-> {report_dir / CSV_NAME}, {report_dir / MD_NAME}")
    return table
