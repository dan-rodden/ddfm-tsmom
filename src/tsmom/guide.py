"""Step 10: the repository guide for the grader -> report/.

Everything here is read from files that earlier steps wrote; nothing is computed from market
data.  The step writes four companion tables that stay in the repository when `results/` is
ignored by Git, and the page source of the guide:

  report/chart_inventory.csv     every chart of the build (one row per distinct chart): path, generating
                                 script, data behind it, period, slide, and the figure, panel and journal
                                 page of Moskowitz, Ooi and Pedersen (2012) it reproduces, if any
  report/deck_number_trace.csv   every number written in the final slides and their notes: the saved
                                 presentation value it is, the unrounded value, the file, row and column
                                 it is read from, and whether the deck agrees at its own rounding
  report/deck_chart_data.csv     every point stored in the deck's native charts beside the repository value
  report/slide_values.csv        copy of results/presentation/slide_values.csv
  report/dashboard.html          copy of results/extension/dashboard.html
  results/guide/repository_guide.html, repository_guide_appendix.html
                                 page sources of the six-page guide and of its appendix (`make guide-pdf`
                                 prints them to report/TSMOM_Repository_Guide.pdf and
                                 report/TSMOM_Repository_Guide_Appendix.pdf with Chrome)

Hand-written inputs, both checked against what is on disk every run:
  configs/chart_inventory.csv    the registry of charts (the run stops if a PNG under results/ is
                                 not listed, or a listed one is missing)
  configs/deck_number_map.csv    which saved value each number of the deck is (the run stops if the
                                 deck's numbers and the map are not the same list)
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import pandas as pd

from tsmom import presentation as pr
from tsmom.deck import MINUS, context, numbers, read_deck
from tsmom.paths import CONFIG_DIR, RESULTS_DIR, ROOT

REPORT = ROOT / "report"
DECK = REPORT / "Time_Series_Momentum_Replication_and_Extension.pptx"
GUIDE_PDF = REPORT / "TSMOM_Repository_Guide.pdf"                      # six pages
APPENDIX_PDF = REPORT / "TSMOM_Repository_Guide_Appendix.pdf"         # every chart, published value and traced number
BUILD = RESULTS_DIR / "guide"
CHARTS = CONFIG_DIR / "chart_inventory.csv"
NUMBER_MAP = CONFIG_DIR / "deck_number_map.csv"
PAPER_URL = "https://pages.stern.nyu.edu/~lpederse/papers/TimeSeriesMomentum.pdf"   # the article as its author hosts it
FIRST_PAGE = 228                                                                    # journal page of the first PDF page

P1, P2 = pr.P1, pr.P2
REP, EXT, STR, ROB, SUP = pr.REP, pr.EXT, pr.STR, pr.ROB, pr.SUP
STRATEGY_BARS = {"A  Direction": "A", "B  Cap ±1": "B", "C  Cap ±2": "C", "D  Combined": "D"}


def paper_link(page: str) -> str:
    """Link to a journal page of the article ('239', or the first of '242-243; 239')."""
    first = re.match(r"\d+", str(page))
    return f"{PAPER_URL}#page={int(first.group()) - FIRST_PAGE + 1}" if first else ""


# ----------------------------------------------------------------- charts ----
def chart_inventory(root: Path = ROOT) -> pd.DataFrame:
    """The registry of charts, checked against the PNG files of the build."""
    inv = pd.read_csv(CHARTS, keep_default_na=False, dtype=str)
    disk = sorted(p.relative_to(root).as_posix() for p in (root / "results").rglob("*.png") if BUILD not in p.parents)
    if sorted(inv["png"]) != disk:
        raise ValueError(f"guide: configs/chart_inventory.csv and the PNG files under results/ differ: "
                         f"not listed {sorted(set(disk) - set(inv['png']))}, listed but missing {sorted(set(inv['png']) - set(disk))}")
    mapped = set(pd.read_csv(pr.OUT / "figure_map.csv", dtype=str)["png"])
    inv.insert(0, "chart", [f"C{i:02d}" for i in range(1, len(inv) + 1)])
    inv["pdf_copy"] = [p[:-4] + ".pdf" if (root / (p[:-4] + ".pdf")).exists() else "" for p in inv["png"]]
    inv["in_figure_map"] = ["yes" if p in mapped else "no" for p in inv["png"]]
    inv["paper_link"] = [paper_link(p) for p in inv["mop_page"]]
    return inv


# ------------------------------------------------------- the deck's charts ----
DECK_CHARTS = [  # slide, chart, series in the deck, result file, column, rows, column with the category, chart of the repository on the same data
    (2, 1, "Time series momentum", SUP + "replication_cumulative_wealth.csv", "tsmom_wealth", {}, "month", SUP + "figS5_growth_of_1_1985-2009.png"),
    (2, 1, "Passive long", SUP + "replication_cumulative_wealth.csv", "passive_long_wealth", {}, "month", SUP + "figS5_growth_of_1_1985-2009.png"),
    (5, 1, "Our 12-month strategy", ROB + "aqr_rolling_sharpe.csv", "strategy_A_gross", {}, "window_end_month", EXT + "exhibits/figS2_rolling_sharpe_aqr.png"),
    (5, 1, "Updated AQR factor", ROB + "aqr_rolling_sharpe.csv", "aqr_updated_tsmom", {}, "window_end_month", EXT + "exhibits/figS2_rolling_sharpe_aqr.png"),
    (7, 1, "Rollover", STR + "costs.csv", "rollover_ann", {"period": P2, "cost_multiple": 1}, "strategy", EXT + "exhibits/fig07_cost_decomposition.png"),
    (7, 1, "Rebalancing", STR + "costs.csv", "rebalancing_ann", {"period": P2, "cost_multiple": 1}, "strategy", EXT + "exhibits/fig07_cost_decomposition.png"),
    (8, 1, "Gross", STR + "comparison.csv", "sharpe", {"period": P1, "cost_multiple": 0}, "strategy", EXT + "exhibits/fig05_sharpe_gross_net.png"),
    (8, 1, "Net of costs", STR + "comparison.csv", "sharpe", {"period": P1, "cost_multiple": 1}, "strategy", EXT + "exhibits/fig05_sharpe_gross_net.png"),
    (8, 2, "Gross", STR + "comparison.csv", "sharpe", {"period": P2, "cost_multiple": 0}, "strategy", EXT + "exhibits/fig05_sharpe_gross_net.png"),
    (8, 2, "Net of costs", STR + "comparison.csv", "sharpe", {"period": P2, "cost_multiple": 1}, "strategy", EXT + "exhibits/fig05_sharpe_gross_net.png"),
    *[(13, 1, name, SUP + f"drawdowns_net_{P2}.csv", s, {}, "month", SUP + f"figS4_drawdowns_net_{P2}.png") for name, s in STRATEGY_BARS.items()],
    (16, 1, "Positive signal", REP + "fig6b_event_positions.csv", "positive", {}, "row", SUP + "figS6_speculator_positions.png"),
    (16, 1, "Negative signal", REP + "fig6b_event_positions.csv", "negative", {}, "row", SUP + "figS6_speculator_positions.png"),
    (16, 2, "Positive signal", EXT + "tables/fig6b_event_positions.csv", "positive", {}, "row", SUP + "figS6_speculator_positions.png"),
    (16, 2, "Negative signal", EXT + "tables/fig6b_event_positions.csv", "negative", {}, "row", SUP + "figS6_speculator_positions.png"),
]


def _category(x) -> str:
    if isinstance(x, float) and x == int(x):
        return str(int(x))
    return str(x).strip()


def _same_category(deck: str, repo: str) -> bool:
    """'1985-01' and '1985-01-31', 'A  Direction' and 'A', '-12' and '-12' name the same point."""
    return deck == repo or repo.startswith(deck) or deck.startswith(repo + " ")


def deck_chart_data(slides: list, book: pr.Book | None = None) -> pd.DataFrame:
    """One row per point stored in a native chart of the deck, beside the value of the result file."""
    book = book or pr.Book()
    series = {(c.slide, c.chart, c.name): c for s in slides for c in s.charts}
    known = {(slide, chart, name) for slide, chart, name, *_ in DECK_CHARTS}
    if set(series) != known:
        raise ValueError(f"guide: the deck's chart series and guide.DECK_CHARTS differ: in the deck only {sorted(set(series) - known)}, "
                         f"in the list only {sorted(known - set(series))}")
    rows = []
    for slide, chart, name, file, column, where, by, figure in DECK_CHARTS:
        s, frame = series[(slide, chart, name)], book.rows(file, where)
        if len(frame) != len(s.values):
            raise ValueError(f"guide: slide {slide}, series '{name}' has {len(s.values)} points, {file} has {len(frame)} rows for {where}")
        selection = "; ".join(f"{k} = {v}" for k, v in where.items())
        for i, (cat, value, repo_cat, repo) in enumerate(zip(s.categories, s.values, frame[by], frame[column]), 1):
            cat, repo_cat = _category(cat), _category(repo_cat)
            rows.append({"slide": slide, "chart": chart, "series": name, "point": i, "category": cat, "deck_value": value, "repository_value": repo,
                         "abs_difference": abs(value - repo), "category_agrees": _same_category(cat, repo_cat), "source_file": file,
                         "source_row": "; ".join(x for x in (selection, f"{by} = {repo_cat}") if x), "source_column": column, "repository_chart": figure})
    return pd.DataFrame(rows)


def deck_chart_series(points: pd.DataFrame) -> pd.DataFrame:
    """The chart points summarised by series."""
    g = points.groupby(["slide", "chart", "series"], sort=False)
    out = g.agg(points=("point", "size"), first_category=("category", "first"), last_category=("category", "last"), first_value=("deck_value", "first"),
                last_value=("deck_value", "last"), max_abs_difference=("abs_difference", "max"), categories_agree=("category_agrees", "all"),
                source_file=("source_file", "first"), source_column=("source_column", "first"), repository_chart=("repository_chart", "first")).reset_index()
    out["status"] = ["matches" if d < 1e-12 and c else "DIFFERS" for d, c in zip(out["max_abs_difference"], out["categories_agree"])]
    return out


# ------------------------------------------------------ the deck's numbers ----
def _plain(token: str) -> tuple[str, int]:
    """A number of the deck without its signs for dollars and per cent, and its number of decimals."""
    t = token.replace(MINUS, "-").replace("$", "").replace(",", "").rstrip("%")
    return t, len(t.split(".")[1]) if "." in t else 0


def agreement(token: str, scaled, display: str, kind: str) -> str:
    """Does a number of the deck equal the saved value at the deck's own rounding?"""
    if kind == "result (month)":
        return "matches (month of the saved value)" if token in str(display) else "DIFFERS"
    t, decimals = _plain(token)
    try:
        shown = f"{float(scaled):.{decimals}f}"
    except (TypeError, ValueError):
        return "DIFFERS"
    if float(shown) == 0:
        shown = shown.lstrip("-")
    if shown == t:
        same_text = token.replace("-", MINUS) == str(display) or token == str(display)
        return "matches" if same_text else "matches at the deck's rounding"
    if shown.lstrip("-") == t.lstrip("-"):
        return "matches in size (the sentence gives the direction in words)"
    return "DIFFERS"


def deck_number_trace(slides: list, values: pd.DataFrame) -> pd.DataFrame:
    """Every number of the deck (slide text, table cells, speaker notes) traced to a saved value."""
    plan = pd.read_csv(NUMBER_MAP, dtype=str, keep_default_na=False)
    saved = values.set_index("key")
    found = []
    for s in slides:
        n = 0
        for b in s.blocks:
            for token, position in numbers(b.text):
                n += 1
                if b.kind == "table":
                    where = f"table {b.table}, row {b.row}" + (f" ({b.row_label})" if b.row_label else "") + f", column {b.column}" + (f" ({b.column_label})" if b.column_label else "")
                else:
                    where = "slide text" if b.part == "slide" else "speaker notes"
                found.append({"slide": s.number, "slide_title": s.title, "part": b.part, "n": n, "number": token, "where": where, "context": context(b.text, position, token)})
    found = pd.DataFrame(found)
    same = len(found) == len(plan) and (found["slide"].astype(str) == plan["slide"]).all() and (found["n"].astype(str) == plan["n"]).all() \
        and (found["number"] == plan["number"]).all() and (found["part"] == plan["part"]).all()
    if not same:
        raise ValueError("guide: the numbers of the deck are not the list in configs/deck_number_map.csv; the deck in report/ is not the one the map was written for")
    unknown = sorted(set(plan.loc[plan["key"] != "", "key"]) - set(saved.index))
    if unknown:
        raise KeyError(f"guide: configs/deck_number_map.csv names values that do not exist: {unknown}")
    out = found.assign(kind=plan["kind"].to_numpy(), key=plan["key"].to_numpy(), note=plan["note"].to_numpy())
    columns = ["label", "unrounded_value", "scale", "scaled_value", "display", "units", "source_file", "source_row", "source_column", "calculation"]
    for c in columns:
        out[c] = [saved.at[k, c] if k else "" for k in out["key"]]
    out["status"] = [agreement(t, sv, d, kind) if key else "not a result: " + kind for t, sv, d, kind, key in zip(out["number"], out["scaled_value"], out["display"], out["kind"], out["key"])]
    return out[["slide", "slide_title", "part", "n", "number", "where", "context", "kind", "key", "label", "unrounded_value", "scale", "scaled_value", "display",
                "units", "status", "source_file", "source_row", "source_column", "calculation", "note"]]


# ---------------------------------------------------------------- driver ----
def run_guide(html: bool = True) -> dict:
    """Write the companion tables and the page source of the guide; return the tables."""
    if not DECK.exists():
        raise FileNotFoundError(f"guide: {DECK.relative_to(ROOT)} is missing")
    if not (pr.OUT / "slide_values.csv").exists():
        raise FileNotFoundError("guide: results/presentation/slide_values.csv is missing; run `make reproduce` first (a Git clone has no results/ until then)")
    slides = read_deck(DECK)
    values = pd.read_csv(pr.OUT / "slide_values.csv", dtype=str, keep_default_na=False)
    inventory = chart_inventory()
    points = deck_chart_data(slides)
    series = deck_chart_series(points)
    trace = deck_number_trace(slides, values)
    inventory.to_csv(REPORT / "chart_inventory.csv", index=False)
    trace.to_csv(REPORT / "deck_number_trace.csv", index=False)
    points.to_csv(REPORT / "deck_chart_data.csv", index=False)
    shutil.copyfile(pr.OUT / "slide_values.csv", REPORT / "slide_values.csv")
    shutil.copyfile(RESULTS_DIR / "extension" / "dashboard.html", REPORT / "dashboard.html")
    results = trace[trace["key"] != ""]
    print(f"--- guide -> report/: {len(inventory)} charts ({(inventory['in_figure_map'] == 'no').sum()} not in figure_map.csv); "
          f"{len(trace)} numbers in {len(slides)} slides, {len(results)} of them results, {(results['status'] == 'DIFFERS').sum()} differ; "
          f"{len(points)} chart points in {len(series)} series, {(series['status'] != 'matches').sum()} series differ")
    tables = {"slides": slides, "values": values, "inventory": inventory, "points": points, "series": series, "trace": trace}
    if html:
        from tsmom import guide_html
        page = guide_html.build(tables)
        guide_html.build(tables, part="appendix")
        print(f"--- guide page sources -> {page.parent.relative_to(ROOT)}/; `make guide-pdf` prints them to {GUIDE_PDF.relative_to(ROOT)} and {APPENDIX_PDF.name}")
    return tables
