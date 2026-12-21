"""Step 6: every number, table and figure of the presentation, traced to a result file
-> results/presentation/ and report/checkpoint1_evolution.md.

Nothing is computed from market data here.  Each presentation value is read from a result
file that an earlier step wrote (one row and one column of one CSV), or is simple arithmetic
on such values (a difference, a count), and is written with:

  unrounded_value   the number exactly as it stands in the result file
  scaled_value      the same in display units (for example x 100 for per cent)
  display           the rounded text for a slide, with its unit sign; minus is U+2212
  source_file, source_row, source_column, calculation      where it comes from

  slide_values.csv              one row per value and slide
  tables/<name>.csv             each presentation table as display text
  tables/<name>_unrounded.csv   the same cells, unrounded, in display units
  figure_map.csv                slide -> figure file (PNG, PDF) and the data behind it
  checkpoint1_before_after.csv  key statistics of the Checkpoint 1 submission and of this build
  equations.csv                 each equation in LaTeX with its source (also report/presentation_equations.tex)

configs/presentation_deck_values.csv records what the presentation file of 15 December 2026
showed for a value; `deck_value` and `status` in slide_values.csv compare the two.  The final
deck (17 slides, in report/) is traced number by number by `tsmom.guide`
(report/deck_number_trace.csv); the `slide` column here follows the final deck's numbering.
configs/checkpoint1_reference.csv holds the Checkpoint 1 statistics, read from the result
files of that submission.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from tsmom.config import load_config
from tsmom.paths import CONFIG_DIR, RESULTS_DIR, ROOT

OUT = RESULTS_DIR / "presentation"
DECK_VALUES = CONFIG_DIR / "presentation_deck_values.csv"
CHECKPOINT1 = CONFIG_DIR / "checkpoint1_reference.csv"
EVOLUTION = ROOT / "report" / "checkpoint1_evolution.md"

REP, EXT = "results/replication/tables/", "results/extension/"
STR, ROB, SUP, XH = EXT + "strategies/tables/", EXT + "robustness/", EXT + "supplementary/", EXT + "exhibits/"
P1, P2 = "1985-2009", "2010-2024"
STRATEGIES = {"A": "A  12-month sign", "B": "B  12-month strength, cap ±1", "C": "C  12-month strength, cap ±2",
              "D": "D  five-horizon strength, cap ±2"}
SERIES = {"tsmom": "TSMOM (strategy A)", "xsmom": "XSMOM, same instruments", "passive": "passive long"}
SERIES_LABEL = {"tsmom": "Time series momentum", "xsmom": "Cross-sectional momentum", "passive": "Passive long"}
MODELS = {"3A": "Market, size, value, momentum", "3B": "Global market, value, momentum", "5A": "Cross-sectional momentum"}
CLASSES = {"commodity": "Commodities", "equity": "Equity indices", "bond": "Government bonds", "currency": "Currencies"}
MULTIPLES = {0: "No costs", 0.5: "Half cost", 1: "Base cost", 2: "Double cost"}
GRID = (1, 3, 6, 9, 12)
NOT_SHOWN = "not in the final deck"                  # values kept for the documents, not shown on a slide
MINUS = "−"


# --------------------------------------------------------------- reading ----
class Book:
    """The result files, read once each.  A first column without a name is called `row`."""

    def __init__(self, root: Path = ROOT):
        self.root, self.frames = root, {}

    def frame(self, file: str) -> pd.DataFrame:
        if file not in self.frames:
            df = pd.read_csv(self.root / file, float_precision="round_trip")
            if str(df.columns[0]).startswith("Unnamed"):
                df = df.rename(columns={df.columns[0]: "row"})
            self.frames[file] = df
        return self.frames[file]

    def rows(self, file: str, where: dict) -> pd.DataFrame:
        df = self.frame(file)
        keep = np.ones(len(df), dtype=bool)
        for col, value in where.items():
            keep &= (df[col] == value).to_numpy()
        return df[keep]

    def cell(self, file: str, where: dict, column: str):
        hit = self.rows(file, where)
        if len(hit) != 1:
            raise ValueError(f"presentation: {file} has {len(hit)} rows for {where}, expected exactly one")
        return hit[column].iloc[0]


def show(value, fmt) -> str:
    text = fmt(value) if callable(fmt) else fmt.format(value)
    return text.replace("-", MINUS)


def month(value) -> str:
    return "" if pd.isna(value) else pd.Timestamp(value).strftime("%b %Y")


class Values:
    """Collects the presentation values in order.  `add` reads one cell; `calc` combines
    values already collected; `count` counts the rows of a file that match."""

    def __init__(self, book: Book):
        self.book, self.records, self.value = book, [], {}

    def _put(self, slide, key, label, value, scale, fmt, units, file, row, column, calculation):
        if key in self.value:
            raise ValueError(f"presentation: value key '{key}' is defined twice")
        numeric = isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(value, bool) and not pd.isna(value)
        scaled = value * scale if numeric else value
        self.value[key] = scaled
        missing = not numeric and not callable(fmt) and not isinstance(value, str) and pd.isna(value)      # no comparable value exists
        self.records.append({"slide": slide, "key": key, "label": label, "unrounded_value": value, "scale": scale if numeric else "",
                             "scaled_value": scaled, "display": "unavailable" if missing else show(scaled, fmt), "units": units, "source_file": file,
                             "source_row": row, "source_column": column, "calculation": calculation})

    def add(self, slide, key, label, file, where, column, scale=1.0, fmt="{:.2f}", units=""):
        row = "; ".join(f"{k} = {v}" for k, v in where.items())
        note = "" if scale == 1 else f"x {scale:g}"
        self._put(slide, key, label, self.book.cell(file, where, column), scale, fmt, units, file, row, column, note)

    def count(self, slide, key, label, file, where, units="count"):
        row = "; ".join(f"{k} = {v}" for k, v in where.items()) or "all rows"
        self._put(slide, key, label, len(self.book.rows(file, where)), 1, "{:.0f}", units, file, row, "", "number of rows")

    def calc(self, slide, key, label, inputs, fn, fmt, units, calculation):
        value = fn(*[self.value[k] for k in inputs])
        files = sorted({r["source_file"] for r in self.records if r["key"] in inputs and r["source_file"]})
        self._put(slide, key, label, value, 1, fmt, units, "; ".join(files), "values: " + ", ".join(inputs), "", calculation)

    def d(self, key: str) -> str:
        return next(r["display"] for r in self.records if r["key"] == key)


# ---------------------------------------------------------------- values ----
def collect(book: Book, cfg: dict) -> Values:
    v = Values(book)
    pct, pct1, num2, num3, whole = "{:.2f}%", "{:.1f}%", "{:.2f}", "{:.3f}", "{:.0f}"

    # Slide 2: original TSMOM and the passive long, 1985-2009, before costs
    for s, name in SERIES.items():
        if s == "xsmom":
            continue
        where = {"period": P1, "series": name}
        v.add("2; 12", f"s02_sharpe_{s}", f"{SERIES_LABEL[s]}: gross Sharpe ratio, {P1}", ROB + "tsmom_vs_xsmom.csv", where, "sharpe", fmt=num2, units="ratio")
        v.add("2", f"s02_return_{s}", f"{SERIES_LABEL[s]}: gross return, {P1}", ROB + "tsmom_vs_xsmom.csv", where, "ann_return", 100, pct, "% a year")
        v.add("2", f"s02_vol_{s}", f"{SERIES_LABEL[s]}: volatility, {P1}", ROB + "tsmom_vs_xsmom.csv", where, "ann_vol", 100, pct, "% a year")
        v.add("2", f"s02_maxdd_{s}", f"{SERIES_LABEL[s]}: maximum drawdown, {P1}", ROB + "tsmom_vs_xsmom.csv", where, "max_drawdown", 100, pct1, "%")
        v.add("2", f"s02_wealth_{s}", f"{SERIES_LABEL[s]}: value of $1 at the end of December 2009",
              SUP + "replication_cumulative_wealth.csv", {"month": "2009-12-31"}, "tsmom_wealth" if s == "tsmom" else "passive_long_wealth", fmt="${:.2f}", units="dollars")

    # Slide 3: universe and periods
    v.count("3", "s03_instruments", "Instruments", REP + "table1_instruments.csv", {})
    for c, name in CLASSES.items():
        v.count("3", f"s03_n_{c}", name, REP + "table1_instruments.csv", {"AssetClass": c})
    for p in (P1, P2):
        v.add("3", f"s03_months_{p}", f"Months, {p}", STR + "comparison.csv", {"period": p, "strategy": "A", "cost_multiple": 0}, "months", fmt=whole, units="months")

    # Slide 4: paper against replication
    pvr = "report/paper_vs_replication.csv"
    aqr = {"dataset": "original paper data", "series": "ALL"}
    v.add("4; 10", "s04_sharpe_aqr_original", "Gross Sharpe ratio of AQR's original paper data (our calculation, not printed in the paper)",
          REP + "aqr_comparison.csv", aqr, "aqr_sharpe", fmt=num3, units="ratio")
    v.add("4; 10", "s04_sharpe_replication", "Gross Sharpe ratio of the replication", REP + "aqr_comparison.csv", aqr, "ours_sharpe", fmt=num3, units="ratio")
    v.add("4", "s04_corr_aqr_original", "Monthly correlation with AQR's original paper data", REP + "aqr_comparison.csv", aqr, "corr", fmt=num3, units="correlation")
    t3a = {"panel": "A: MKT + SMB, HML, UMD", "freq": "monthly", "strategy": "TSMOM_ALL"}
    full = {"t2": (REP + "table2_ALL_t_alpha.csv", {"k": 12}, "1", 1), "alpha3a": (REP + "table3_factor_regressions.csv", t3a, "alpha", 100),
            "t_alpha3a": (REP + "table3_factor_regressions.csv", t3a, "t_alpha", 1)}
    for key, label, where, fmt, units in (
            ("t2", "Table 2 Panel A, alpha t-statistic, 12-month signal held one month", {"exhibit": "Table 2", "panel": "A: all assets", "metric": "alpha t-statistic, lookback 12, holding 1"}, num2, "t-statistic"),
            ("alpha3a", "Table 3 Panel A, monthly four-factor alpha", {"exhibit": "Table 3", "panel": "A: Fama-French factors", "metric": "monthly: intercept (alpha)"}, pct, "% a month"),
            ("t_alpha3a", "Table 3 Panel A, alpha t-statistic", {"exhibit": "Table 3", "panel": "A: Fama-French factors", "metric": "monthly: intercept t-statistic"}, num2, "t-statistic"),
            ("universe", "Figure 2, instruments", {"exhibit": "Figure 2", "metric": "instruments in the universe"}, whole, "count"),
            ("positive", "Figure 2, instruments with a positive Sharpe ratio", {"exhibit": "Figure 2", "metric": "instruments with a positive Sharpe ratio"}, whole, "count"),
            ("significant", "Figure 2, instruments with a Sharpe ratio significant at 5%", {"exhibit": "Figure 2", "metric": "instruments with a Sharpe ratio significant at 5%"}, whole, "count")):
        v.add("4", f"s04_{key}_published", f"{label}: published", pvr, where, "published_value", fmt=fmt, units=units)
        if key in full:                                              # the result table, at full precision
            file, row, column, scale = full[key]
            v.add("4", f"s04_{key}_replicated", f"{label}: replication", file, row, column, scale, fmt, units)
        else:
            v.add("4", f"s04_{key}_replicated", f"{label}: replication", pvr, where, "replicated_value", fmt=fmt, units=units)
        v.calc("4", f"s04_{key}_difference", f"{label}: replication minus published", [f"s04_{key}_replicated", f"s04_{key}_published"],
               lambda a, b: a - b, fmt.replace("%", "") if "%" in fmt else fmt, "percentage points" if "%" in fmt else units, "replication - published")

    # Compact paper-versus-replication table: further rows of report/paper_vs_replication.csv (published and replicated side by side)
    t2 = "alpha t-statistic, lookback 12, holding 1"
    for key, label, where, fmt, units in (
            *[(f"t2{p[0].lower()}", f"Table 2 Panel {p[0]}, {name}, (12,1) alpha t-statistic", {"exhibit": "Table 2", "panel": p, "metric": t2}, num2, "t-statistic")
              for p, name in (("B: commodity futures", "commodities"), ("C: equity index futures", "equity indices"), ("D: bond futures", "government bonds"), ("E: currency forwards", "currencies"))],
            ("umd3a", "Table 3 Panel A, loading on UMD", {"exhibit": "Table 3", "panel": "A: Fama-French factors", "metric": "monthly: loading on UMD"}, num2, "coefficient"),
            ("r23a", "Table 3 Panel A, R-squared", {"exhibit": "Table 3", "panel": "A: Fama-French factors", "metric": "monthly: R-squared"}, pct1, "%"),
            ("alpha3b", "Table 3 Panel B, monthly alpha (market, value and momentum everywhere)", {"exhibit": "Table 3", "panel": "B: value and momentum everywhere", "metric": "monthly: intercept (alpha)"}, pct, "% a month"),
            *[(f"t4a_{c}", f"Table 4 Panel A, average pairwise correlation of TSMOM within {name.lower()}", {"exhibit": "Table 4", "panel": "A: average pairwise correlation within asset class",
                                                                                                   "metric": f"TSMOM strategies: {c}"}, num2, "correlation") for c, name in CLASSES.items()],
            ("t5a_b", "Table 5 Panel A, TSMOM on XSMOM (all assets), loading", {"exhibit": "Table 5", "panel": "A: TSMOM on XSMOM", "metric": "TSMOM ALL on XSMOM ALL: loading"}, num2, "coefficient"),
            ("t5a_alpha", "Table 5 Panel A, TSMOM on XSMOM (all assets), monthly intercept", {"exhibit": "Table 5", "panel": "A: TSMOM on XSMOM", "metric": "TSMOM ALL on XSMOM ALL: intercept"}, pct, "% a month")):
        v.add(NOT_SHOWN, f"m_{key}_published", f"{label}: published", pvr, where, "published_value", fmt=fmt, units=units)
        v.add(NOT_SHOWN, f"m_{key}_replicated", f"{label}: replication", pvr, where, "replicated_value", fmt=fmt, units=units)
        v.calc(NOT_SHOWN, f"m_{key}_difference", f"{label}: replication minus published", [f"m_{key}_replicated", f"m_{key}_published"],
               lambda a, b: a - b, fmt.replace("%", "") if "%" in fmt else fmt, "percentage points" if "%" in fmt else units, "replication - published")
    v.count("4", "s04_published_numbers", "Published numbers compared with the replication (Fig. 2, Tables 2 to 6)", pvr, {})

    # Slide 5: strategy A and AQR's updated factor
    for p in (P1, P2):
        for who, name in (("ours", "strategy A, gross (ours)"), ("aqr", "AQR updated monthly TSMOM factor")):
            where = {"period": p, "series": name}
            v.add("5; 8; 10; 12" if (who, p) == ("ours", P2) else "5", f"s05_sharpe_{who}_{p}", f"Gross Sharpe ratio, {name}, {p}", ROB + "aqr_benchmark_by_period.csv", where, "sharpe", fmt=num2, units="ratio")
            v.add("5", f"s05_return_{who}_{p}", f"Gross return, {name}, {p}", ROB + "aqr_benchmark_by_period.csv", where, "ann_return", 100, pct, "% a year")
            v.add("5", f"s05_vol_{who}_{p}", f"Volatility, {name}, {p}", ROB + "aqr_benchmark_by_period.csv", where, "ann_vol", 100, pct, "% a year")
        ours = {"period": p, "series": "strategy A, gross (ours)"}
        v.add("5", f"s05_corr_{p}", f"Monthly correlation of the two series, {p}", ROB + "aqr_benchmark_by_period.csv", ours, "monthly_correlation", fmt=num3, units="correlation")
        v.add("5", f"s05_months_{p}", f"Matched months, {p}", ROB + "aqr_benchmark_by_period.csv", ours, "matched_months", fmt=whole, units="months")
    for who in ("ours", "aqr"):
        v.calc("5", f"s05_sharpe_change_{who}", f"Change in gross Sharpe ratio, {who}, {P1} to {P2}", [f"s05_sharpe_{who}_{P2}", f"s05_sharpe_{who}_{P1}"],
               lambda a, b: a - b, num2, "ratio", f"{P2} - {P1}")
    for end in ("1989-12-31", "2009-12-31", "2014-12-31", "2024-12-31"):
        for who, col in (("ours", "strategy_A_gross"), ("aqr", "aqr_updated_tsmom")):
            v.add("5", f"s05_rolling_{who}_{end[:7]}", f"Rolling 60-month Sharpe ratio, {who}, window ending {end[:7]}", ROB + "aqr_rolling_sharpe.csv", {"window_end_month": end}, col, fmt=num2, units="ratio")

    # Slides 7 and 14: costs
    for c, name in CLASSES.items():
        for kind, label in (("rollover_bp_per_year", "roll-over cost"), ("rebalancing_bp", "rebalancing cost")):
            value = cfg["costs"][kind][c]
            v._put("7; 14", f"s07_rate_{kind.split('_')[0]}_{c}", f"{name}: {label}", value, 1, "{:.0f} bp", "basis points a year" if "year" in kind else "basis points per trade",
                   "configs/config.defaults.yaml", f"costs: {kind}: {c}", "", "Baltas and Kosowski, Table V")
    for p in (P1, P2):
        for s in STRATEGIES:
            where = {"period": p, "strategy": s, "cost_multiple": 1}
            for col, label in (("rollover_ann", "roll-over cost"), ("rebalancing_ann", "rebalancing cost"), ("total_ann", "total cost")):
                v.add("7" if p == P2 else "Supporting", f"s07_{col.split('_')[0]}_{s}_{p}", f"Strategy {s}: {label} at 1x, {p}", STR + "costs.csv", where, col, 100, pct, "% a year")

    # Slides 8, 9, 14: strategies A to D
    for p in (P1, P2):
        for s in STRATEGIES:
            for m, level in MULTIPLES.items():
                where = {"period": p, "strategy": s, "cost_multiple": m}
                tag = f"{s}_x{m:g}_{p}"
                slide = ("8; 14" if m in (0, 1) else "14") if p == P2 else ("8" if m in (0, 1) else "Supporting")
                v.add(slide, f"s08_sharpe_{tag}", f"Strategy {s}: Sharpe ratio, {level.lower()}, {p}", STR + "comparison.csv", where, "sharpe", fmt=num2, units="ratio")
                if m in (0, 1):
                    slide = "9" if (p, m) == (P2, 1) else "Supporting"
                    v.add(slide, f"s09_return_{tag}", f"Strategy {s}: return, {level.lower()}, {p}", STR + "comparison.csv", where, "ann_return", 100, pct, "% a year")
                    v.add(slide, f"s09_vol_{tag}", f"Strategy {s}: volatility, {level.lower()}, {p}", STR + "comparison.csv", where, "ann_vol", 100, pct, "% a year")
                    v.add(slide, f"s09_maxdd_{tag}", f"Strategy {s}: maximum drawdown, {level.lower()}, {p}", STR + "comparison.csv", where, "max_drawdown", 100, pct1, "%")
    for p in (P1, P2):
        slide = "9" if p == P2 else "Supporting"
        for s in STRATEGIES:
            where = {"period": p, "strategy": s}
            for col, key, label, scale, fmt, units in (
                    ("mean_monthly", "mean", "mean monthly net return", 100, "{:.3f}%", "% a month"), ("nw_se_monthly", "se", "Newey-West standard error", 100, "{:.3f}%", "% a month"),
                    ("t_nw", "t", "t-statistic of the mean net return", 1, num2, "t-statistic"), ("p_value", "p", "two-sided p-value", 1, num2, "probability"),
                    ("ci_low_annualized", "ci_low", "95% interval, lower bound", 100, pct, "% a year"), ("ci_high_annualized", "ci_high", "95% interval, upper bound", 100, pct, "% a year"),
                    ("n", "n", "observations", 1, whole, "months")):
                v.add(slide, f"s09_{key}_{s}_{p}", f"Strategy {s}: {label}, net 1x, {p}", SUP + "mean_return_tests.csv", where, col, scale, fmt, units)
            v.add(slide, f"s09_stress_{s}_{p}", f"Strategy {s}: mean monthly net return in equity stress months, {p}", STR + "stress.csv", {"period": p, "state": "stress"}, f"{s}_net_mean_monthly", 100, pct, "% a month")
        v.add(slide, f"s09_stress_months_{p}", f"Equity stress months, {p}", STR + "stress.csv", {"period": p, "state": "stress"}, "months", fmt=whole, units="months")
    v.add("9", "s09_stress_threshold", "Stress threshold: monthly global equity excess return at or below", STR + "stress.csv", {"period": P2, "state": "stress"}, "threshold", 100, pct, "% a month")
    v.calc("9", "s09_stress_loss", "Stress threshold as a loss", ["s09_stress_threshold"], lambda a: -a, pct, "% a month", "minus the threshold")
    primary = {"primary_test": True}
    for col, key, label, scale, fmt, units in (
            ("alpha_annualized", "alpha", "annualised alpha", 100, pct, "% a year"), ("alpha_monthly", "alpha_monthly", "monthly alpha", 100, "{:.3f}%", "% a month"),
            ("t_alpha_nw", "t", "Newey-West t-statistic of alpha", 1, num2, "t-statistic"), ("p_alpha", "p", "two-sided p-value", 1, num2, "probability"),
            ("alpha_ci_low_annualized", "ci_low", "95% interval, lower bound", 100, pct, "% a year"), ("alpha_ci_high_annualized", "ci_high", "95% interval, upper bound", 100, pct, "% a year"),
            ("beta", "beta", "slope on net A", 1, num2, "coefficient"), ("r2", "r2", "R-squared", 1, num2, "ratio"), ("n", "n", "observations", 1, whole, "months")):
        v.add("9", f"s09_primary_{key}", f"Primary test, net D on net A, {P2}: {label}", STR + "regressions.csv", primary, col, scale, fmt, units)

    # Slide 11: look-back and holding periods
    for p in (P1, P2):
        for k in GRID:
            for h in GRID:
                v.add("11", f"s11_t_{p}_{k}_{h}", f"Alpha t-statistic, look-back {k}, holding {h}, {p}", XH + "data/fig03_lookback_holding_tstats.csv", {"period": p, "k": k, "h": h}, "t_alpha", fmt=num2, units="t-statistic")
        cells = [f"s11_t_{p}_{k}_{h}" for k in GRID for h in GRID]
        v.calc("11", f"s11_above_{p}", f"Rules with a t-statistic above 1.96, {p}", cells, lambda *t: int(sum(x > 1.96 for x in t)), whole, "count of 25", "number of the 25 t-statistics above 1.96")
        v.calc("11", f"s11_max_{p}", f"Largest t-statistic of the 25, {p}", cells, lambda *t: max(t), num2, "t-statistic", "maximum of the 25 t-statistics")

    # Slide 12: benchmarks, before costs
    for p in (P1, P2):
        for s, name in SERIES.items():
            where = {"period": p, "series": name}
            if not (s != "xsmom" and p == P1):                       # 1985-2009 TSMOM and passive long are slide 2's values
                v.add("12", f"s12_sharpe_{s}_{p}", f"{SERIES_LABEL[s]}: gross Sharpe ratio, {p}", ROB + "tsmom_vs_xsmom.csv", where, "sharpe", fmt=num2, units="ratio")
                v.add("12", f"s12_return_{s}_{p}", f"{SERIES_LABEL[s]}: gross return, {p}", ROB + "tsmom_vs_xsmom.csv", where, "ann_return", 100, pct, "% a year")
                v.add("12", f"s12_vol_{s}_{p}", f"{SERIES_LABEL[s]}: volatility, {p}", ROB + "tsmom_vs_xsmom.csv", where, "ann_vol", 100, pct, "% a year")
                v.add("12", f"s12_maxdd_{s}_{p}", f"{SERIES_LABEL[s]}: maximum drawdown, {p}", ROB + "tsmom_vs_xsmom.csv", where, "max_drawdown", 100, pct1, "%")

    # Slide 13: drawdowns
    for p in (P1, P2):
        slide = "13" if p == P2 else "Supporting"
        for s in STRATEGIES:
            where = {"period": p, "strategy": s}
            v.add(slide, f"s13_maxdd_{s}_{p}", f"Strategy {s}: maximum drawdown, net 1x, {p}", SUP + "drawdown_summary.csv", where, "max_drawdown", 100, pct1, "%")
            v.calc(slide, f"s13_fall_{s}_{p}", f"Strategy {s}: fall from peak, net 1x, {p}", [f"s13_maxdd_{s}_{p}"], lambda a: -a, pct1, "%", "minus the maximum drawdown")
            for col, label in (("peak_month", "peak"), ("trough_month", "trough"), ("recovery_month", "recovery")):
                empty = f"not by Dec {p[-4:]}" if col == "recovery_month" else ""
                v.add(slide, f"s13_{label}_{s}_{p}", f"Strategy {s}: {label} month of the maximum drawdown, {p}", SUP + "drawdown_summary.csv", where, col,
                      fmt=lambda x, empty=empty: month(x) or empty, units="month")

    # Slide 15: factor regressions, gross
    for model, factors in MODELS.items():
        for p in (P1, P2):
            for s in STRATEGIES:
                where = {"period": p, "strategy": s, "model": model}
                tag = f"{model}_{s}_{p}"
                v.add("15", f"s15_alpha_{tag}", f"{factors}: annualised alpha, strategy {s}, {p}", ROB + "factor_exposures.csv", where, "alpha_annualized", 100, pct1, "% a year")
                v.add("15", f"s15_t_{tag}", f"{factors}: Newey-West t-statistic, strategy {s}, {p}", ROB + "factor_exposures.csv", where, "t_alpha_nw", fmt=num2, units="t-statistic")
                v.add("15", f"s15_p_{tag}", f"{factors}: two-sided p-value, strategy {s}, {p}", ROB + "factor_exposures.csv", where, "p_alpha_nw", fmt=num2, units="probability")
    late = [f"s15_t_{model}_{s}_{P2}" for model in MODELS for s in STRATEGIES]
    v.calc("15", "s15_max_abs_t", f"Largest absolute alpha t-statistic, {P2}", late, lambda *t: max(abs(x) for x in t), num2, "t-statistic", "maximum absolute value of the 12 t-statistics")

    # Slide 16: speculator positions
    for p, folder in ((P1, REP), (P2, EXT + "tables/")):
        where = {"period": p}
        for col, key, label in (("instruments_with_both_groups", "n", "Instruments with both groups"), ("higher_after_positive", "higher", "Higher average position after positive 12-month returns"),
                                ("higher_after_negative", "lower", "Higher after negative returns"), ("ties", "ties", "Ties"), ("cftc_months", "months", "Months of CFTC data")):
            v.add("16", f"s16_{key}_{p}", f"{label}, {p}", SUP + "speculator_positions_summary.csv", where, col, fmt=whole, units="count")
        v.add("16", f"s16_pct_{p}", f"Share higher after positive returns, {p}", SUP + "speculator_positions_summary.csv", where, "pct_higher_after_positive", fmt=pct1, units="%")
        for col, key in (("cftc_first_month", "first"), ("cftc_last_month", "last")):
            v.add("16", f"s16_{key}_{p}", f"{key.capitalize()} month of CFTC data, {p}", SUP + "speculator_positions_summary.csv", where, col, fmt=lambda x: month(f"{x}-01"), units="month")
        v.add("16", f"s16_exceptions_{p}", f"Exceptions, {p}", SUP + "speculator_positions_summary.csv", where, "exceptions", fmt=lambda x: "none" if pd.isna(x) else str(x), units="instruments")
        for col in ("positive", "negative"):
            v.add("16", f"s16_event0_{col}_{p}", f"Average net speculator position at month 0 after a {col} 12-month return, {p}", folder + "fig6b_event_positions.csv", {"row": 0}, col, 100, pct1, "% of open interest")

    # New slide: asset-class contributions of strategy A before costs
    contributions = SUP + "asset_class_contributions.csv"
    for c, name in {**CLASSES, "total": "Total portfolio"}.items():
        where = {"key": c}
        for p in (P1, P2):
            v.add("5; 17", f"n1_contribution_{c}_{p}", f"{name}: contribution to the gross return of strategy A, {p}", contributions, where, f"contribution_{p}_pct", fmt=pct, units="% a year")
            v.add("5; 17", f"n1_share_{c}_{p}", f"{name}: share of the portfolio's gross return, {p}", contributions, where, f"share_of_return_{p}_pct", fmt=pct1, units="%")
        v.add("5; 17", f"n1_change_{c}", f"{name}: change in contribution, {P1} to {P2}", contributions, where, "change_pp", fmt="{:.2f} pp", units="percentage points")
        v.add("5; 17", f"n1_decline_{c}", f"{name}: share of the decline in the portfolio's gross return", contributions, where, "share_of_decline_pct", fmt=pct1, units="%")
    for p in (P1, P2):
        v.add("5; 17", f"n1_error_{p}", f"Largest monthly difference between the sum of the classes and the portfolio return, {p}",
              SUP + "asset_class_contributions_reconciliation.csv", {"period": p}, "max_abs_monthly_error", fmt="{:.1e}", units="decimal return")

    # New slide: Checkpoint 1 and this build.  Checkpoint 1 values come from configs/checkpoint1_reference.csv
    # (written by scripts/09_checkpoint1_audit.py from the submission's own files); final values from this build.
    perf, tests_file, t3file = REP + "performance_summary.csv", REP + "fig2_instrument_tests.csv", REP + "table3_factor_regressions.csv"
    ref = pd.read_csv(CHECKPOINT1, keep_default_na=False).set_index("key")
    lowest = ref.loc["fig2_lowest_sharpe", "metric"].split("(")[1].rstrip(")")
    final = {  # key: (format, scale, where the final value comes from)
        "instruments": (whole, 1, ("same", "s03_instruments")), "tsmom_sharpe": (num3, 1, ("cell", perf, {"row": "TSMOM_ALL"}, "sharpe")),
        "tsmom_ann_return": (pct, 100, ("cell", perf, {"row": "TSMOM_ALL"}, "ann_return")), "tsmom_ann_vol": (pct, 100, ("cell", perf, {"row": "TSMOM_ALL"}, "ann_vol")),
        "tsmom_max_drawdown": (pct1, 100, ("cell", perf, {"row": "TSMOM_ALL"}, "max_drawdown")),
        "tsmom_max_drawdown_final_definition": (pct1, 100, ("cell", perf, {"row": "TSMOM_ALL"}, "max_drawdown")),
        "passive_sharpe": (num3, 1, ("cell", perf, {"row": "LONG_ALL"}, "sharpe")),
        **{f"sharpe_{c}": (num3, 1, ("cell", perf, {"row": f"TSMOM_{c}"}, "sharpe")) for c in CLASSES},
        "aqr_updated_corr": (num3, 1, ("cell", REP + "aqr_comparison.csv", {"dataset": "updated monthly factors", "series": "ALL"}, "corr")),
        "aqr_original_corr": (num3, 1, ("same", "s04_corr_aqr_original")), "table2_12_1_t": (num2, 1, ("same", "s04_t2_replicated")),
        "table3a_alpha": ("{:.2f}%", 100, ("same", "s04_alpha3a_replicated")), "table3a_t_alpha": (num2, 1, ("same", "s04_t_alpha3a_replicated")),
        "table3a_umd": (num3, 1, ("cell", t3file, t3a, "b_UMD")), "table3a_r2": (pct1, 100, ("cell", t3file, t3a, "r2")),
        "fig2_positive": (whole, 1, ("same", "s04_positive_replicated")), "fig2_lowest_sharpe": ("{:.4f}", 1, ("cell", tests_file, {"row": lowest}, "sharpe")),
        "fig2_significant": (whole, 1, ("same", "s04_significant_replicated")),
        **{k: ("{:,.0f}", 1, ("reference",)) for k in ("return_days", "instrument_months", "rolls", "rolls_backward", "one_day_substitutions", "rolls_over_12_months",
                                                    "returns_at_or_below_minus_50pct", "contracts_on_first_notice", "contracts_past_last_trading_day")},
        "rolls_uncaptured_move": (whole, 1, ("count", "report/roll_gaps.csv", {"sample": P1})),
        "result_tables": (whole, 1, ("files", "results/replication/tables", "*.csv")), "stale_tables": (whole, 1, ("files", "results/replication/tables", "table2_kh_*.csv")),
        "test_files": (whole, 1, ("files", "tests", "test_*.py")), "test_functions": (whole, 1, ("text", "tests", "test_*.py", "\ndef test_")),
        "verification_checks": (whole, 1, ("report",)),
    }
    if list(final) != list(ref.index):
        raise KeyError(f"presentation: checkpoint1_reference.csv and the final sources differ: {sorted(set(final) ^ set(ref.index))}")
    for key, (fmt, scale, source) in final.items():
        label, units = ref.loc[key, "metric"], ref.loc[key, "units"]
        v.add(NOT_SHOWN, f"n2_checkpoint1_{key}", f"{label}: Checkpoint 1 submission", "configs/checkpoint1_reference.csv", {"key": key}, "checkpoint1_value", scale, fmt, units)
        name = f"n2_final_{key}"
        if source[0] == "same":                                    # already collected above, in display units
            v.calc(NOT_SHOWN, name, f"{label}: final", [source[1]], lambda a: a, fmt, units, f"same value as {source[1]}")
        elif source[0] == "cell":
            v.add(NOT_SHOWN, name, f"{label}: final", source[1], source[2], source[3], scale, fmt, units)
        elif source[0] == "reference":                             # measured on the built data by scripts/09_checkpoint1_audit.py
            v.add(NOT_SHOWN, name, f"{label}: final", "configs/checkpoint1_reference.csv", {"key": key}, "final_value", scale, fmt, units)
        elif source[0] == "count":
            v.count(NOT_SHOWN, name, f"{label}: final", source[1], source[2])
        elif source[0] == "report":                                # the count the last `make verify` wrote; verify fails if it has since changed
            text = (book.root / "report" / "final_verification_report.txt").read_text(encoding="utf-8")
            v._put(NOT_SHOWN, name, f"{label}: final", int(re.search(r"of (\d+) checks passed", text).group(1)), 1, whole, "count",
                   "report/final_verification_report.txt", "last line but one", "", "number of checks in the last verification run")
        else:
            paths = sorted((book.root / source[1]).glob(source[2]))
            n = len(paths) if source[0] == "files" else sum(p.read_text(encoding="utf-8").count(source[3]) for p in paths)
            how = "number of files" if source[0] == "files" else f"occurrences of {source[3].strip()!r}"
            v._put(NOT_SHOWN, name, f"{label}: final", n, 1, whole, "count", source[1], f"files matching {source[2]}", "", how)
        v.calc(NOT_SHOWN, f"n2_change_{key}", f"{label}: final minus Checkpoint 1", [name, f"n2_checkpoint1_{key}"], lambda a, b: a - b,
               fmt.replace("%", "") if "%" in fmt else fmt, "percentage points" if "%" in fmt else units, "final - Checkpoint 1 (display units)")
    return v


# ---------------------------------------------------------------- tables ----
def tables(v: Values) -> dict:
    """Each presentation table as (title, display frame, unrounded frame).  Every cell is a key
    of slide_values.csv, so the two frames cannot disagree with it."""
    out = {}

    def grid(name, title, rows, cols, key):
        """rows and cols are {id: label}; key(row id, col id) names the value of a cell."""
        keys = pd.DataFrame([[key(r, c) for c in cols] for r in rows], index=list(rows.values()), columns=list(cols.values()))
        out[name] = (title, keys.map(v.d), keys.map(lambda k: v.value[k]))

    grid("slide02_tsmom_vs_passive", f"Original TSMOM and passive long, before costs, {P1}", {"tsmom": "Time series momentum", "passive": "Passive long"},
         {"return": "Annual return", "vol": "Volatility", "sharpe": "Sharpe ratio", "maxdd": "Max drawdown", "wealth": "Value of $1, Dec 2009"}, lambda r, c: f"s02_{c}_{r}")
    grid("slide04_paper_vs_replication", f"Paper and replication, {P1}",
         {"t2": "Alpha t-statistic, 12-month signal held one month (Table 2A)", "alpha3a": "Monthly four-factor alpha (Table 3A)", "t_alpha3a": "t-statistic of that alpha (Table 3A)",
          "universe": "Instruments (Fig. 2)", "positive": "Instruments with a positive Sharpe ratio (Fig. 2)", "significant": "Instruments with a Sharpe ratio significant at 5% (Fig. 2)"},
         {"published": "Published", "replicated": "Replication", "difference": "Replication minus published"}, lambda r, c: f"s04_{r}_{c}")
    compact = {"s04_universe": "Instruments (Fig. 2)", "s04_positive": "Instruments with a positive Sharpe ratio (Fig. 2)", "s04_significant": "Instruments with a Sharpe ratio significant at 5% (Fig. 2)",
               "s04_t2": "Alpha t-statistic, (12,1), all assets (Table 2A)", "m_t2b": "Alpha t-statistic, (12,1), commodities (Table 2B)", "m_t2c": "Alpha t-statistic, (12,1), equity indices (Table 2C)",
               "m_t2d": "Alpha t-statistic, (12,1), government bonds (Table 2D)", "m_t2e": "Alpha t-statistic, (12,1), currencies (Table 2E)", "s04_alpha3a": "Monthly alpha (Table 3A)",
               "s04_t_alpha3a": "t-statistic of that alpha (Table 3A)", "m_umd3a": "Loading on UMD (Table 3A)", "m_r23a": "R-squared (Table 3A)", "m_alpha3b": "Monthly alpha (Table 3B)",
               **{f"m_t4a_{c}": f"Average pairwise TSMOM correlation within {name.lower()} (Table 4A)" for c, name in CLASSES.items()},
               "m_t5a_b": "Loading of TSMOM on XSMOM, all assets (Table 5A)", "m_t5a_alpha": "Monthly intercept of TSMOM on XSMOM, all assets (Table 5A)"}
    grid("new_moskowitz_vs_replication", f"Moskowitz, Ooi and Pedersen (2012) and the final replication, {P1}", compact,
         {"published": "Published", "replicated": "Final replication", "difference": "Replication minus published"}, lambda r, c: f"{r}_{c}")
    grid("slide04_aqr_original", f"Replication and AQR's original paper data, {P1} (our calculations from AQR's file)", {"x": "Gross, monthly"},
         {"s04_sharpe_aqr_original": "Sharpe ratio, AQR original paper data", "s04_sharpe_replication": "Sharpe ratio, replication", "s04_corr_aqr_original": "Monthly correlation"}, lambda r, c: c)
    grid("slide05_aqr_updated", "Strategy A and AQR's updated TSMOM factor, before costs",
         {(w, p): f"{'Strategy A' if w == 'ours' else 'AQR updated factor'}, {p}" for p in (P1, P2) for w in ("ours", "aqr")},
         {"return": "Annual return", "vol": "Volatility", "sharpe": "Sharpe ratio"}, lambda r, c: f"s05_{c}_{r[0]}_{r[1]}")
    grid("slide05_correlation", "Monthly correlation of strategy A with AQR's updated factor", {P1: P1, P2: P2}, {"corr": "Correlation", "months": "Matched months"}, lambda r, c: f"s05_{c}_{r}")
    grid("slide07_cost_rates", "Cost rates (Baltas and Kosowski, Table V)", CLASSES, {"rollover": "Roll-over, bp a year", "rebalancing": "Rebalancing, bp per trade"}, lambda r, c: f"s07_rate_{c}_{r}")
    for p in (P1, P2):
        grid(f"slide07_costs_{p}", f"Annual cost at 1x as a share of portfolio value, {p}", STRATEGIES, {"rollover": "Roll-over", "rebalancing": "Rebalancing", "total": "Total"}, lambda r, c, p=p: f"s07_{c}_{r}_{p}")
        grid(f"slide08_14_sharpe_by_cost_{p}", f"Annualised Sharpe ratio by cost level, {p}", STRATEGIES, MULTIPLES, lambda r, c, p=p: f"s08_sharpe_{r}_x{c:g}_{p}")
        for m, word in ((0, "gross"), (1, "net")):
            grid(f"performance_{word}_{p}", f"Strategies A to D, {'before costs' if m == 0 else 'net of 1x costs'}, {p}", STRATEGIES,
                 {"return": "Annual return", "vol": "Volatility", "sharpe": "Sharpe ratio", "maxdd": "Max drawdown"},
                 lambda r, c, p=p, m=m: f"s08_sharpe_{r}_x{m}_{p}" if c == "sharpe" else f"s09_{c}_{r}_x{m}_{p}")
        grid(f"slide09_net_performance_and_tests_{p}", f"Net of 1x costs, {p}: performance and test of a zero mean monthly net return (Newey-West, 4 lags)", STRATEGIES,
             {"return": "Annual return", "t": "t-statistic", "p": "p-value", "ci_low": "95% interval, low", "ci_high": "95% interval, high", "vol": "Volatility", "maxdd": "Max drawdown",
              "stress": "Stress return (monthly)", "n": "Months"},
             lambda r, c, p=p: f"s09_{c}_{r}_x1_{p}" if c in ("return", "vol", "maxdd") else f"s09_{c}_{r}_{p}")
        grid(f"slide11_lookback_holding_{p}", f"Alpha t-statistics, rows = look-back months, columns = holding months, {p}", {k: str(k) for k in GRID}, {h: str(h) for h in GRID},
             lambda r, c, p=p: f"s11_t_{p}_{r}_{c}")
        grid(f"slide13_drawdowns_{p}", f"Maximum drawdown net of 1x costs, {p}", STRATEGIES, {"maxdd": "Max drawdown", "peak": "Peak", "trough": "Trough", "recovery": "Recovery"},
             lambda r, c, p=p: f"s13_{c}_{r}_{p}")
    grid("slide09_primary_test", f"Primary test: net D on net A, {P2}, Newey-West, 4 lags", {"x": "Net D on net A"},
         {"alpha": "Alpha, annualised", "t": "t-statistic", "p": "p-value", "ci_low": "95% interval, low", "ci_high": "95% interval, high", "beta": "Slope", "r2": "R-squared", "n": "Months"},
         lambda r, c: f"s09_primary_{c}")
    grid("slide11_counts", "Look-back and holding grid: rules with a t-statistic above 1.96", {P1: P1, P2: P2}, {"above": "Above 1.96 (of 25)", "max": "Largest t-statistic"}, lambda r, c: f"s11_{c}_{r}")
    grid("slide12_benchmarks", "Time series momentum, cross-sectional momentum and passive long, before costs", SERIES_LABEL,
         {("sharpe", P1): f"{P1} Sharpe", ("sharpe", P2): f"{P2} Sharpe", ("return", P2): f"{P2} return", ("vol", P2): f"{P2} volatility", ("maxdd", P2): f"{P2} max drawdown"},
         lambda r, c: f"s02_sharpe_{r}" if (c == ("sharpe", P1) and r != "xsmom") else f"s12_{c[0]}_{r}_{c[1]}")
    for stat, word in (("alpha", "Annualised alpha, before costs"), ("t", "Newey-West t-statistic of alpha"), ("p", "Two-sided p-value of alpha")):
        grid(f"slide15_factor_{stat}", f"{word} (4 lags)", {(m, p): f"{MODELS[m]}, {p}" for m in MODELS for p in (P1, P2)}, {s: s for s in STRATEGIES},
             lambda r, c, stat=stat: f"s15_{stat}_{r[0]}_{c}_{r[1]}")
    grid("slide16_speculators", "Net speculator positions after positive and after negative 12-month returns (Fig. 5 counted)", {P1: P1, P2: P2},
         {"n": "Instruments", "higher": "Higher after positive", "lower": "Higher after negative", "ties": "Ties", "pct": "Share higher after positive", "exceptions": "Exceptions",
          "first": "CFTC data from", "last": "to", "months": "Months"}, lambda r, c: f"s16_{c}_{r}")
    rows = {**CLASSES, "total": "Total portfolio"}
    grid("new_asset_class_contributions", "Strategy A before costs: contribution of each asset class to the portfolio return", rows,
         {("contribution", P1): f"{P1} contribution", ("contribution", P2): f"{P2} contribution", ("change", ""): "Change", ("decline", ""): "Share of the decline",
          ("share", P1): f"Share of {P1} return", ("share", P2): f"Share of {P2} return"},
         lambda r, c: f"n1_{c[0]}_{r}_{c[1]}" if c[1] else f"n1_{c[0]}_{r}")
    ref = pd.read_csv(CHECKPOINT1, keep_default_na=False).set_index("key")
    grid("new_checkpoint1_before_after", "Checkpoint 1 submission and final build, 1985-2009", ref["metric"].to_dict(),
         {"checkpoint1": "Checkpoint 1", "final": "Final", "change": "Final minus Checkpoint 1"}, lambda r, c: f"n2_{c}_{r}")
    return out


FIGURES = [  # slide, name in the package, figure stem in the repository, data behind it, what it shows
    ("2", "growth_of_1_tsmom_vs_passive", SUP + "figS5_growth_of_1_1985-2009", SUP + "replication_cumulative_wealth.csv", "Growth of 1 before costs, 1985-2009, log scale"),
    ("4", "sharpe_by_instrument", XH + "fig02_instrument_sharpe", XH + "data/fig02_instrument_sharpe.csv", "Sharpe ratio of the 12-month strategy by instrument, both periods"),
    ("5", "rolling_60_month_sharpe", XH + "figS2_rolling_sharpe_aqr", ROB + "aqr_rolling_sharpe.csv", "Rolling 60-month Sharpe ratio, strategy A and AQR's updated factor, before costs"),
    ("7", "cost_decomposition", XH + "fig07_cost_decomposition", STR + "costs.csv", "Roll-over and rebalancing cost at 1x, A to D, both periods"),
    ("8", "sharpe_gross_and_net", XH + "fig05_sharpe_gross_net", STR + "comparison.csv", "Sharpe ratio before and after costs, A to D, both periods"),
    ("9", "cumulative_net_2010-2024", XH + "fig06_cumulative_net_2010-2024", XH + "data/fig06_cumulative_net_2010-2024.csv", "Cumulative net return and drawdown, A to D, 2010-2024"),
    ("11", "lookback_holding_tstats", XH + "fig03_lookback_holding_tstats", XH + "data/fig03_lookback_holding_tstats.csv", "Alpha t-statistics by look-back and holding period, both periods"),
    ("12", "tsmom_xsmom_passive", XH + "fig04_tsmom_xsmom_passive", ROB + "tsmom_vs_xsmom.csv", "TSMOM, XSMOM and passive long, both periods, before costs"),
    ("13", "drawdowns_net_2010-2024", SUP + "figS4_drawdowns_net_2010-2024", SUP + "drawdowns_net_2010-2024.csv", "Monthly drawdown net of 1x costs, A to D, 2010-2024"),
    ("13", "drawdowns_net_1985-2009", SUP + "figS4_drawdowns_net_1985-2009", SUP + "drawdowns_net_1985-2009.csv", "Monthly drawdown net of 1x costs, A to D, 1985-2009"),
    ("14", "cost_sensitivity", XH + "fig08_cost_sensitivity", STR + "comparison.csv", "Sharpe ratio at 0, 0.5, 1 and 2 times the published costs"),
    ("15", "factor_alphas", XH + "fig09_factor_alphas", ROB + "factor_exposures.csv", "Annualised alpha and 95% interval against each factor set, A to D, both periods"),
    ("16", "speculator_positions", SUP + "figS6_speculator_positions", REP + "fig6b_event_positions.csv; " + EXT + "tables/fig6b_event_positions.csv", "Average net speculator position in event time, both periods"),
    ("5; 17", "asset_class_contributions", SUP + "figS3_asset_class_contributions", SUP + "asset_class_contributions.csv", "Contribution of each asset class to strategy A's gross return, both periods"),
    ("Supporting", "cumulative_net_1985-2009", XH + "fig06_cumulative_net_1985-2009", XH + "data/fig06_cumulative_net_1985-2009.csv", "Cumulative net return and drawdown, A to D, 1985-2009"),
    ("Supporting", "asset_class_sharpe_standalone", XH + "fig10_asset_class_sharpe", STR + "by_asset_class.csv", "Sharpe ratio of each asset class traded on its own (not a contribution)"),
    ("Supporting", "cost_by_asset_class", XH + "figS1_cost_by_asset_class", STR + "cost_by_class.csv", "Cost by asset class"),
]


def figure_map(root: Path = ROOT) -> pd.DataFrame:
    rows = []
    for slide, name, stem, data, what in FIGURES:
        for ext in (".png", ".pdf"):
            if not (root / f"{stem}{ext}").exists():
                raise FileNotFoundError(f"presentation: figure {stem}{ext} is missing")
        rows.append({"slide": slide, "name": name, "png": f"{stem}.png", "pdf": f"{stem}.pdf", "data": data, "shows": what})
    return pd.DataFrame(rows)


# ------------------------------------------------- Checkpoint 1 document ----
CHANGES = CONFIG_DIR / "checkpoint1_changes.csv"            # every substantive change, by category (written by hand, checked by tests)
BUILDS = CONFIG_DIR / "checkpoint1_intermediate_builds.csv"  # headline numbers of the intermediate builds, as recorded in the development notes
BASELINE = CONFIG_DIR / "checkpoint1_baseline_files.csv"     # the files of the Checkpoint 1 submission with their Git blob hashes
ARCHIVES = CONFIG_DIR / "checkpoint1_baseline_archives.csv"   # the ZIP file(s) the submission was delivered as
INVENTORY = ROOT / "report" / "checkpoint1_file_inventory.csv"
CATEGORIES = {"A": "Data acquisition and cleaning", "B": "Futures contract construction and rolling methodology", "C": "Missing observations and historical data corrections",
              "D": "Instrument selection and exclusions", "E": "Look-ahead bias prevention", "F": "Volatility estimation and portfolio construction",
              "G": "Regression methodology and statistical inference", "H": "Benchmark selection and AQR comparisons", "I": "Replication exhibits and corrections",
              "J": "Out-of-sample analysis", "K": "Alternative momentum strategies", "L": "Transaction cost methodology", "M": "Robustness and supplementary analyses",
              "N": "Automated testing and validation", "O": "Repository structure and reproducibility", "P": "Documentation, figures and presentation materials"}
GROUPS = {"src": "source code", "scripts": "scripts", "tests": "tests", "configs": "settings and reference data", "report": "documents", "results": "generated results",
          "notebooks": "other", "": "repository root"}


def file_inventory(root: Path = ROOT) -> pd.DataFrame:
    """Every file of the Checkpoint 1 submission and of this tree, outside data/: added, modified,
    unchanged or deleted, by comparing Git blob hashes with configs/checkpoint1_baseline_files.csv."""
    from tsmom import audit  # needs nothing but the standard library and the tree

    base = pd.read_csv(BASELINE).set_index("path")
    base = base[~base.index.str.startswith("data/")]
    now = {rel.as_posix() for rel in audit.listed(root) if rel.parts[0] != "data" and rel.parts[:2] != ("results", "guide")}   # results/guide: page source of the guide, rebuilt by `make guide`
    now |= {INVENTORY.relative_to(ROOT).as_posix()}
    rows = []
    for path in sorted(now | set(base.index)):
        old = base["git_blob_sha1"].get(path)
        if path not in now:
            status = "deleted"
        elif old is None:
            status = "added"
        else:
            status = "unchanged" if path != INVENTORY.relative_to(ROOT).as_posix() and audit.git_blob_sha1((root / path).read_bytes()) == old else "modified"
        top = path.split("/")[0] if "/" in path else ""
        rows.append({"path": path, "group": GROUPS.get(top, "other"), "status": status, "ignored_by_gitignore": audit.ignored_by_gitignore(path),
                     "checkpoint1_bytes": "" if old is None else int(base.loc[path, "bytes"]), "checkpoint1_git_blob_sha1": old or ""})
    return pd.DataFrame(rows)


def evolution_markdown(v: Values, inventory: pd.DataFrame) -> str:
    d = v.d
    ref = pd.read_csv(CHECKPOINT1, keep_default_na=False).set_index("key")
    fill = {f"c_{k}": d(f"n2_checkpoint1_{k}") for k in ref.index} | {f"f_{k}": d(f"n2_final_{k}") for k in ref.index}
    fill |= {"n_published": d("s04_published_numbers"), "c_mdd_same": d("n2_checkpoint1_tsmom_max_drawdown_final_definition")}
    changes = pd.read_csv(CHANGES, keep_default_na=False)
    builds = pd.read_csv(BUILDS, keep_default_na=False, dtype=str)
    base = pd.read_csv(BASELINE)
    arch = pd.read_csv(ARCHIVES, dtype=str)
    f = fill
    L = ["# From Checkpoint 1 to the final submission", "", "Written by `src/tsmom/presentation.py` (`make presentation`). Do not edit by hand.", "",
         "## 1. Baseline", "",
         (f"The baseline is the Checkpoint 1 (midterm) code submission, which was delivered as a ZIP file: {len(base)} files dated {arch['earliest_file_date'].min()} to "
          f"{arch['latest_file_date'].max()}. There is no Git repository, so there are no commit hashes; the submission is identified by the SHA-256 of the ZIP and of "
          "each file in it (`configs/checkpoint1_baseline_archives.csv`, `configs/checkpoint1_baseline_files.csv`)."), "",
         "| ZIP file | Bytes | SHA-256 | Files | Identical to the baseline | Not in the baseline | File dates |", "|---|---:|---|---:|---:|---:|---|",
         *[f"| `{a.archive}` | {int(a.bytes):,} | `{a.sha256}` | {a.files} | {a.files_identical_to_baseline} | {a.files_not_in_baseline} | {a.earliest_file_date} to {a.latest_file_date} |"
           for a in arch.itertuples()], "",
         ("The two copies differ only in macOS archive metadata and the name of the top folder; their files are the same. The submission also agrees with every point of the "
          "professor's feedback that can be checked against files (Table 3A alpha 1.24%, t = 6.3, UMD 0.26, R-squared 13%; five stale `table2_kh_*.csv` files; no `tests/`; no "
          "`report/`; a helper that catches any exception and continues). The final version is this repository, identified by `report/final_submission_manifest.txt`."), "",
         ("Checkpoint 1 values below are read from that submission's own result files, or, where marked, computed for this audit from its saved series and "
         "built data with the final build's definitions (`configs/checkpoint1_reference.csv`, column `basis`). Nothing is estimated."), "",
         "## 2. For a main slide: the five most consequential changes", "",
         "Selected by the authors' audit by two criteria: effect on the reported replication numbers, and effect on whether the results can be relied on.", "",
         (f"- Contract rolling was rebuilt on a fixed schedule with no substitution of other delivery months: rolls back to an earlier contract fell from {f['c_rolls_backward']} to "
         f"{f['f_rolls_backward']} and one-day substitutions from {f['c_one_day_substitutions']} to {f['f_one_day_substitutions']} (1985-2009, 54 instruments)."),
         ("- Look-ahead was removed from the construction of the return series (vendor code chosen by bar count, expiry filled with the last price, roll placed using later "
         "settlements) and its absence is now tested by deleting and changing future prices."),
         (f"- Data corrections: the Norwegian krone excluded ({f['c_instruments']} to {f['f_instruments']} instruments), seven last trading days corrected to the exchange rule, "
         "Brent restarted with the November 2003 contract. With all replication corrections the 1985-2009 gross Sharpe ratio moved from "
         f"{f['c_tsmom_sharpe']} to {f['f_tsmom_sharpe']}."),
         (f"- The replication is compared with the article number by number ({f['n_published']} published values of Fig. 2 and Tables 2 to 6) and with AQR's original paper "
         f"data (correlation {f['f_aqr_original_corr']}); partial matches are explained."),
         (f"- Tests and verification: from no tests and {f['c_verification_checks']} file-count checks to {f['f_test_files']} test files ({f['f_test_functions']} test functions) and "
         f"{f['f_verification_checks']} verification checks; a failed exhibit stops the run; a fresh unzip rebuilds byte-identical results."), "",
         "The 2010-2024 analysis, strategies B to D and transaction costs are additional research for the extension and did not change the replication.", "",
         "## 3. Before and after, 1985-2009", "",
         "| Metric | Checkpoint 1 | Final | Change | Basis of the Checkpoint 1 value | Explanation |", "|---|---:|---:|---:|---|---|"]
    for key in ref.index:
        basis = "reported" if ref.loc[key, "basis"].startswith("read from") else "unavailable" if ref.loc[key, "basis"].startswith("unavailable") else "computed for this audit"
        L.append(f"| {ref.loc[key, 'metric']} | {d(f'n2_checkpoint1_{key}')} | {d(f'n2_final_{key}')} | {d(f'n2_change_{key}')} | {basis} | {ref.loc[key, 'explanation']} |")
    L += ["", ("Changes in rows shown in per cent are in percentage points. 'Reported' values are read from the Checkpoint 1 result files. 'Computed for this audit' values "
          "apply the final build's code to the Checkpoint 1 submission's own saved series or built data (`scripts/09_checkpoint1_audit.py`); the Checkpoint 1 code was not "
          "rerun. Both builds use the same definitions for returns, volatility, Sharpe ratios, the regressions and the AQR benchmark named in each row."), "",
          "## 4. Intermediate builds", "",
          ("The corrections were made in four builds on 14 December 2026. Their headline numbers are copied from the development notes written at the time; those builds "
          "were not regenerated for this audit, so the rows between the first and the last are a record, not a recomputation. The last row equals the final build."), "",
          ("| Build | Date | Instruments | Return | Volatility | Sharpe | Max drawdown | (12,1) t | Corr. AQR original | Corr. AQR updated | Rolls | Backward rolls | One-day substitutions | "
          "Rolls with an uncaptured move | Contracts held on first notice day, 1985-2024 | Tests passing | What changed |"),
          "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    L += ["| " + " | ".join(r) + " |" for r in builds.itertuples(index=False)]
    L += ["", "Effects on the gross Sharpe ratio that were isolated at the time (each change applied alone to the build before it):", "",
          "- Excluding the krone alone, on the Checkpoint 1 build: 1.365 (no change).",
          "- First roll corrections: 1.365 to 1.331.",
          ("- From 1.331 to 1.358: Canadian dollar expiry corrections +0.009; hand-off rule on the LME metals +0.011; hand-off rule on the other instruments +0.003; "
          "Brent restart -0.006; S&P 500 and the re-entry rule 0.000."),
          "- From 1.358 to 1.349: the forward-only roll rule; the zero return for a decided position moved it by 0.0001.",
          "- First-notice buffer of three business days and three more expiry corrections: 1.349 (no change).", "",
          ("The notes counted rolls as rows of `roll_calendar.csv`; the audit counts changes of contract between consecutive returns, which gives the same number for "
          f"Checkpoint 1 and {f['f_rolls']} instead of 6,921 for the final build."), "",
          "## 5. Changes by category", "",
          ("Net differences between the Checkpoint 1 submission and the final build, and (marked 'intermediate') corrections that were made and then replaced. "
          "'No change' rows record areas that were audited and found identical."), ""]
    for code, title in CATEGORIES.items():
        part = changes[changes["category"] == code]
        L += [f"### {code}. {title}", "", "| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |",
              "|---|---|---|---|---|---|---|---|"]
        for r in part.itertuples():
            cls = r.classification + ("" if r.scope == "net" else f"; {r.scope}")
            code_cells = [re.sub(r"(?:src|tests|configs|scripts|report|results)/(?:[\w./:*-]*[\w*])?|(?<![\w/])(?:Makefile|README\.md|\.gitignore)", lambda m: f"`{m.group()}`", cell)
                          for cell in (r.files, r.verification)]
            L.append(f"| {r.area} | {r.original.format(**f)} | {r.final.format(**f)} | {r.reason} | {r.effect.format(**f)} | {code_cells[0]} | {code_cells[1]} | {cls} |")
        L.append("")
    counts = inventory.groupby(["group", "status"]).size().unstack(fill_value=0).reindex(columns=["added", "modified", "unchanged", "deleted"], fill_value=0)
    L += ["## 6. File-level inventory", "",
          ("`report/checkpoint1_file_inventory.csv` lists every file of the Checkpoint 1 submission and of this repository outside `data/`, with its status. "
          "No file was renamed. The 182 raw data files are byte-identical in the two versions."), "",
          "| Group | Added | Modified | Unchanged | Deleted |", "|---|---:|---:|---:|---:|"]
    L += [f"| {g} | {r['added']} | {r['modified']} | {r['unchanged']} | {r['deleted']} |" for g, r in counts.iterrows()]
    L += [f"| Total | {counts['added'].sum()} | {counts['modified'].sum()} | {counts['unchanged'].sum()} | {counts['deleted'].sum()} |", "",
          (f"{int(inventory['ignored_by_gitignore'].sum())} of these paths are under `results/`, which `.gitignore` lists at Checkpoint 1 and now. The project is submitted "
           "as a ZIP, which includes them."), ""]
    modified = inventory[(inventory["status"] == "modified") & (inventory["group"] != "generated results")]["path"].tolist()
    deleted = inventory[inventory["status"] == "deleted"]["path"].tolist()
    L += ["Modified files outside `results/`: " + ", ".join(f"`{m}`" for m in modified) + ".", "",
          "Deleted files: " + (", ".join(f"`{m}`" for m in deleted) if deleted else "none") + ".", ""]
    return "\n".join(L)


# ------------------------------------------------------------- equations ----
MOP = "Moskowitz, Ooi and Pedersen (2012), Journal of Financial Economics 104"
BK = "Baltas and Kosowski, Demystifying Time-Series Momentum Strategies (8 May 2017, copy hosted by CME Group)"
SPEC = "report/extension_specification.md"
EQUATIONS = [  # id, slide, title, LaTeX, origin, source, note
    ("mop_volatility", "3", "Ex ante volatility",
     r"\sigma_t^2 = 261 \sum_{i=0}^{\infty} (1-\delta)\,\delta^{i}\,\left(r_{t-1-i} - \bar{r}_t\right)^2",
     "Published", f"{MOP}, Section 2.4, p. 233, Eq. (1)",
     r"The weights $(1-\delta)\delta^i$ sum to one; $\delta$ is set so that the centre of mass $\delta/(1-\delta)$ is 60 days; $\bar{r}_t$ is the exponentially weighted average return."),
    ("mop_instrument", "3", "Time series momentum return of one instrument",
     r"r_{t,t+1}^{\mathrm{TSMOM},s} = \operatorname{sign}\!\left(r_{t-12,t}^{s}\right) \frac{40\%}{\sigma_t^{s}}\, r_{t,t+1}^{s}",
     "Published", f"{MOP}, Section 4.1, p. 236, Eq. (5)", ""),
    ("mop_portfolio", "3", "Diversified portfolio",
     r"r_{t,t+1}^{\mathrm{TSMOM}} = \frac{1}{S_t} \sum_{s=1}^{S_t} \operatorname{sign}\!\left(r_{t-12,t}^{s}\right) \frac{40\%}{\sigma_t^{s}}\, r_{t,t+1}^{s}",
     "Published", f"{MOP}, Section 4.1, p. 236, the equation after Eq. (5); it has no number in the paper",
     r"$S_t$ is the number of securities available at time $t$."),
    ("mop_alpha", "11", "Alpha regression of a (k, h) strategy (Table 2)",
     r"r_t^{\mathrm{TSMOM}(k,h)} = \alpha + \beta_1 \mathrm{MKT}_t + \beta_2 \mathrm{BOND}_t + \beta_3 \mathrm{GSCI}_t + s\,\mathrm{SMB}_t + h\,\mathrm{HML}_t + m\,\mathrm{UMD}_t + \varepsilon_t",
     "Published", f"{MOP}, Section 3.2, pp. 234-235, Eq. (4)",
     "In our regressions AQR's global equity market and the CRSP 10-year Treasury return stand in for MSCI World and the bond index."),
    ("mop_net_speculator", "16", "Net speculator position",
     r"\text{Net speculator position} = \frac{\text{Speculator long positions} - \text{Speculator short positions}}{\text{Open interest}}",
     "Published", f"{MOP}, Section 2.2, p. 231; the equation has no number in the paper", ""),
    ("ours_trend_score", "6", "Trend score",
     r"X_t^{s}(k) = \frac{r_{t-k,t}^{s}}{\sigma_t^{s}\sqrt{k/12}}",
     "Ours", f"{SPEC}, Section 3", r"The past $k$-month return divided by the volatility expected over $k$ months. $r$ and $\sigma$ are the paper's."),
    ("ours_clip", "6", "Cap",
     r"\operatorname{clip}_b(x) = \max\{-b,\ \min(b,\ x)\}",
     "Ours", f"{SPEC}, Section 3", ""),
    ("ours_signals", "6", "Trading signals of strategies A to C",
     r"f_t^{A,s} = \operatorname{sign}\!\left(r_{t-12,t}^{s}\right), \qquad f_t^{B,s} = \operatorname{clip}_1\!\left(X_t^{s}(12)\right), \qquad f_t^{C,s} = \operatorname{clip}_2\!\left(X_t^{s}(12)\right)",
     "Ours (A is the published rule)", f"A: {MOP}, Eq. (5), p. 236. B and C: {SPEC}, Section 3", ""),
    ("ours_combined", "6", "Trading signal of strategy D",
     r"f_t^{D,s} = \operatorname{clip}_2\!\left(\frac{1.25}{5} \sum_{k \in K} \operatorname{clip}_2\!\left(X_t^{s}(k)\right)\right), \qquad K = \{1, 3, 6, 9, 12\}",
     "Ours", f"{SPEC}, Section 3. The multiplier 1.25 is from Carver (2023), Advanced Futures Trading Strategies, Table 52, as cited there", ""),
    ("ours_portfolio", "6", "Portfolio return of strategy j",
     r"r_{p,t+1}^{j,\mathrm{gross}} = \frac{1}{S_t} \sum_{s=1}^{S_t} f_t^{j,s}\, \frac{40\%}{\sigma_t^{s}}\, r_{t,t+1}^{s}",
     "Adapted", f"The published portfolio equation ({MOP}, p. 236) with the sign replaced by the signal $f$; {SPEC}, Section 3", ""),
    ("bk_rollover", "7", "Roll-over cost",
     r"RO_{t,t+1} = \sum_{i=1}^{N_t} \left| w_t^{i} \right| \theta_i",
     "Published", f"{BK}, Section 6, p. 34, Eq. (30)",
     r"$w_t^i$ is the net weight of asset $i$; $\theta_i$ its roll-over cost, in basis points a year for 100\% gross exposure (Table V)."),
    ("bk_rebalancing", "7", "Rebalancing cost",
     r"RB_{t,t+1} = \sum_{i=1}^{N_t} \left| w_{t+1}^{i} - w_t^{i} \right| \eta_i",
     "Published", f"{BK}, Section 6, p. 35, Eq. (31)", r"$\eta_i$ is the rebalancing cost, in basis points for a 100\% change in gross position (Table V)."),
    ("bk_after_costs", "7", "Return after costs",
     r"r_{t,t+1}^{\mathrm{TSMOM,\,after\ costs}} = r_{t,t+1}^{\mathrm{TSMOM}} - RO_{t,t+1} - RB_{t,t+1}",
     "Published", f"{BK}, Section 6, p. 35, Eq. (32); Eq. (33) writes the same sum out asset by asset",
     "Equations (30) to (33) were typeset from the text extracted from the PDF, in which operators and absolute-value bars are not legible. Check the typography against the PDF before use."),
    ("ours_cost", "7", "Monthly cost of the decision at t",
     r"\mathrm{TC}_t = \sum_{i} \left( \frac{\theta_i}{12} \left| e_{i,t} \right| + \eta_i \left| e_{i,t} - e_{i,t-1} \right| \right)",
     "Adapted", f"{SPEC}, Section 4, from Baltas and Kosowski Eqs. (30) and (31)",
     r"Our changes: the annual rate $\theta_i$ is charged one twelfth a month; $e_{i,t}$ is the allocated weight decided at the end of month $t$ (zero when no position is held), on true notional for the two Australian bond futures; the change is measured back from $t$ and the cost is deducted from the return of month $t+1$."),
    ("ours_net", "14", "Net return at cost multiple $\\lambda$",
     r"r_{p,t+1}^{\mathrm{net}}(\lambda) = r_{p,t+1}^{\mathrm{gross}} - \lambda\, \mathrm{TC}_t, \qquad \lambda \in \{0,\ 0.5,\ 1,\ 2\}",
     "Ours", f"{SPEC}, Section 4", ""),
    ("ours_primary", "9", "Primary test",
     r"r_{p,t}^{D,\mathrm{net}} = \alpha + \beta\, r_{p,t}^{A,\mathrm{net}} + \varepsilon_t, \qquad H_0\colon \alpha = 0",
     "Ours", f"{SPEC}, Section 5",
     "Monthly returns net of 1x costs, January 2010 to December 2024; ordinary least squares with Newey-West standard errors, 4 lags, Bartlett kernel, normal critical values; two-sided."),
    ("ours_mean_test", "9", "Supplementary test of a zero mean net return",
     r"r_{p,t}^{j,\mathrm{net}} = \mu_j + \varepsilon_t, \qquad H_0\colon \mu_j = 0, \qquad j \in \{A, B, C, D\}",
     "Ours (post hoc)", f"{SPEC}, Section 9.3", "The same Newey-West conventions as the primary test. Post hoc; not the pre-specified test."),
    ("ours_contribution", "5; 17", "Contribution of asset class g to the return of strategy A",
     r"c_{t,t+1}^{g} = \sum_{s \in g} \frac{1}{S_t}\, \operatorname{sign}\!\left(r_{t-12,t}^{s}\right) \frac{40\%}{\sigma_t^{s}}\, r_{t,t+1}^{s}, \qquad \sum_{g} c_{t,t+1}^{g} = r_{t,t+1}^{\mathrm{TSMOM}}",
     "Adapted", f"The terms of the published portfolio equation ({MOP}, p. 236) grouped by asset class; {SPEC}, Section 9.3",
     r"$S_t$ counts the instruments of the whole portfolio, not of the class. Annualised contribution is 12 times the mean of $c^g$."),
]


def equations_tex() -> str:
    intro = ("Written by \\texttt{src/tsmom/presentation.py} (\\texttt{make presentation}). ``Published'' equations keep the notation of the "
             "paper they come from. ``Ours'' are introduced by the extension; ``Adapted'' are published equations that we changed, with the "
             "change stated.")
    L = [r"\documentclass[11pt]{article}", r"\usepackage[margin=1in]{geometry}", r"\usepackage{amsmath,amssymb}", r"\usepackage[T1]{fontenc}", r"\usepackage{lmodern}",
         r"\setlength{\parindent}{0pt}", r"\setlength{\parskip}{6pt}", r"\begin{document}", r"\section*{Equations for the presentation}",
         intro, ""]
    for key, slide, title, latex, origin, source, note in EQUATIONS:
        safe = source.replace("_", r"\_").replace("%", r"\%").replace("&", r"\&")
        L += [rf"\subsection*{{{title}}}", rf"\textbf{{{origin}.}} Slide: {slide}. Source: {safe}.", r"\[", f"% id: {key}", latex, r"\]"]
        if note:
            L.append(note)
        L.append("")
    L.append(r"\end{document}")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- driver ----
def slide_values(v: Values, deck: Path = DECK_VALUES) -> pd.DataFrame:
    out = pd.DataFrame(v.records)
    shown = pd.read_csv(deck, dtype=str, keep_default_na=False).set_index("key")["deck_value"] if deck.exists() else pd.Series(dtype=str)
    unknown = sorted(set(shown.index) - set(out["key"]))
    if unknown:
        raise KeyError(f"presentation: {deck.name} names values that do not exist: {unknown}")
    out["deck_value"] = out["key"].map(shown).fillna("")

    def status(row) -> str:
        if row["deck_value"] == "":
            return "not in the deck"
        if row["deck_value"].replace("-", MINUS) == row["display"]:
            return "matches"
        try:                                                          # chart data are stored unrounded in the deck
            if abs(float(row["deck_value"]) - float(row["scaled_value"])) < 1e-9:
                return "matches (chart data)"
        except (TypeError, ValueError):
            pass
        return "DIFFERS"
    out["status"] = out.apply(status, axis=1)
    return out


def run_presentation(cfg: dict | None = None) -> pd.DataFrame:
    cfg = cfg or load_config()
    v = collect(Book(), cfg)
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    values = slide_values(v)
    values.to_csv(OUT / "slide_values.csv", index=False)
    index = []
    for name, (title, display, unrounded) in tables(v).items():
        display.to_csv(OUT / "tables" / f"{name}.csv")
        unrounded.to_csv(OUT / "tables" / f"{name}_unrounded.csv")
        index.append({"table": name, "title": title, "rows": len(display), "columns": display.shape[1]})
    pd.DataFrame(index).to_csv(OUT / "table_index.csv", index=False)
    figure_map().to_csv(OUT / "figure_map.csv", index=False)
    ref = pd.read_csv(CHECKPOINT1, float_precision="round_trip", keep_default_na=False)
    before_after = ref.assign(checkpoint1_display=[v.d(f"n2_checkpoint1_{k}") for k in ref["key"]], final_value=[v.value[f"n2_final_{k}"] for k in ref["key"]],
                              final_display=[v.d(f"n2_final_{k}") for k in ref["key"]], change_display=[v.d(f"n2_change_{k}") for k in ref["key"]])
    before_after.to_csv(OUT / "checkpoint1_before_after.csv", index=False)
    (ROOT / "report" / "presentation_equations.tex").write_text(equations_tex(), encoding="utf-8")
    pd.DataFrame(EQUATIONS, columns=["id", "slide", "title", "latex", "origin", "source", "note"]).to_csv(OUT / "equations.csv", index=False)
    EVOLUTION.touch()                                               # the inventory lists both files, so both exist before it is taken
    inventory = file_inventory()                                    # last: every other output of this step is on disk
    inventory.to_csv(INVENTORY, index=False)
    EVOLUTION.write_text(evolution_markdown(v, inventory), encoding="utf-8")
    counts = values["status"].value_counts().to_dict()
    print(f"--- presentation values -> {OUT}: {len(values)} values, {len(index)} tables, {len(FIGURES)} figures; deck comparison {counts}")
    differs = values[values["status"] == "DIFFERS"]
    if len(differs):
        print(differs[["slide", "key", "display", "deck_value"]].to_string(index=False))
    return values
