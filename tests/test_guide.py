"""The repository guide (tsmom.deck, tsmom.guide): reading the deck, tracing its numbers and
listing the charts.  Tests on small inputs run anywhere; tests on built files are skipped until
`make presentation` has run, and tests on the deck are skipped if it is not in report/."""
import re

import pandas as pd
import pytest

from tsmom import deck, guide
from tsmom import presentation as pr
from tsmom.paths import ROOT

built = pytest.mark.skipif(not ((pr.OUT / "slide_values.csv").exists() and guide.DECK.exists()), reason="run `make presentation` first; the deck must be in report/")
M = deck.MINUS


# ------------------------------------------------------- numbers in text ----
def tokens(text: str) -> list[str]:
    return [t for t, _ in deck.numbers(text)]


def test_a_dash_between_two_years_is_not_a_minus_sign():
    assert tokens("Growth of $1 before costs, 1985–2009") == ["$1", "1985", "2009"]
    assert tokens("results for 2010-2024 at 1×") == ["2010", "2024", "1"]


def test_a_minus_sign_before_a_number_belongs_to_it():
    assert tokens(f"The 95% interval was {M}2.63% to 6.14%.") == ["95%", f"{M}2.63%", "6.14%"]
    assert tokens(f"change in exposure from t {M} 1 to t") == ["1"]            # a spaced minus is an operator


def test_file_names_and_paths_are_not_numbers_of_the_deck():
    assert tokens("results/extension/exhibits/data/fig06_cumulative_net_2010-2024.csv, 2010–2024 at 1×.") == ["2010", "2024", "1"]
    assert tokens("See report/extension_specification.md, section 9.3.") == ["9.3"]


def test_lists_and_trailing_commas_are_split_into_their_numbers():
    assert tokens("1, 3, 6, 9, 12") == ["1", "3", "6", "9", "12"]
    assert tokens("p-values are 0.51, 0.31, 0.21 and 0.31.") == ["0.51", "0.31", "0.21", "0.31"]
    assert tokens("(2,382 points)") == ["2,382"]


# --------------------------------------------------- agreement with a value ----
@pytest.mark.parametrize("token, scaled, display, kind, expected", [
    ("1.349", "1.3491309410555246", "1.349", "result", "matches"),
    (f"{M}33.8%", "-33.82", f"{M}33.8%", "result", "matches"),
    ("0.97", "0.9717", "0.972", "result", "matches at the deck's rounding"),
    ("22.0%", "-21.96", f"{M}22.0%", "result", "matches in size (the sentence gives the direction in words)"),
    ("0.0%", "-0.0258", f"{M}0.0%", "result", "matches at the deck's rounding"),
    ("0.67", "0.6649846", "0.66", "result", "DIFFERS"),
    ("2016", "Jan 2016", "Jan 2016", "result (month)", "matches (month of the saved value)"),
    ("2017", "Jan 2016", "Jan 2016", "result (month)", "DIFFERS"),
])
def test_a_number_agrees_only_if_the_unrounded_value_rounds_to_it(token, scaled, display, kind, expected):
    assert guide.agreement(token, scaled, display, kind) == expected


def test_paper_links_open_the_cited_journal_page():
    assert guide.paper_link("228").endswith("#page=1") and guide.paper_link("234").endswith("#page=7")
    assert guide.paper_link("242-243; 239").endswith("#page=15") and guide.paper_link("") == ""


# ------------------------------------------------------------ built files ----
@built
def test_the_registry_lists_exactly_the_charts_on_disk_and_maps_figures_1_to_7():
    inv = guide.chart_inventory()
    on_disk = {p.relative_to(ROOT).as_posix() for p in (ROOT / "results").rglob("*.png") if guide.BUILD not in p.parents}
    assert set(inv["png"]) == on_disk and inv["png"].is_unique and len(inv) == 36
    rep = inv[inv["png"].str.startswith("results/replication/")]
    figures = {int(m.group(1)) for m in (re.match(r"MOP Figure (\d)", x) for x in rep["mop_exhibit"]) if m}
    assert figures == set(range(1, 8)) and (rep["mop_page"] != "").all()
    assert (inv["note"].str.len() > 20).all() and (inv["script"].isin(["scripts/03_replicate.py", "scripts/04_extend.py"])).all()


@built
def test_every_number_of_the_deck_is_traced_and_no_result_differs():
    slides = deck.read_deck(guide.DECK)
    values = pd.read_csv(pr.OUT / "slide_values.csv", dtype=str, keep_default_na=False)
    trace = guide.deck_number_trace(slides, values)
    shown = sum(len(deck.numbers(b.text)) for s in slides for b in s.blocks)
    assert len(trace) == shown and len(slides) == 17
    results = trace[trace["key"] != ""]
    assert len(results) > 250 and not (results["status"] == "DIFFERS").any()
    assert (results["source_file"] != "").all() and (results.loc[results["kind"] == "result", "unrounded_value"] != "").all()


@built
def test_a_changed_number_in_the_deck_would_be_reported():
    """The trace is not a formality: moving a result by one unit of its last digit makes it differ."""
    values = pd.read_csv(pr.OUT / "slide_values.csv", dtype=str, keep_default_na=False).set_index("key")
    row = values.loc["s09_primary_t"]
    assert guide.agreement(row["display"], row["scaled_value"], row["display"], "result") == "matches"
    assert guide.agreement("0.80", row["scaled_value"], row["display"], "result") == "DIFFERS"


@built
def test_chart_points_stored_in_the_deck_equal_the_result_files():
    points = guide.deck_chart_data(deck.read_deck(guide.DECK))
    series = guide.deck_chart_series(points)
    assert len(series) == len(guide.DECK_CHARTS) == 18 and len(points) == 2382
    assert (series["status"] == "matches").all() and points["abs_difference"].max() < 1e-12 and points["category_agrees"].all()


@built
def test_the_deck_reader_finds_titles_tables_notes_and_charts():
    slides = deck.read_deck(guide.DECK)
    assert slides[0].title == "Time Series Momentum" and all(s.title for s in slides)
    assert any(b.kind == "table" and b.row_label for b in slides[8].blocks) and any(b.part == "notes" for b in slides[8].blocks)
    assert sum(len(s.charts) for s in slides) == 18
