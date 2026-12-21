"""Presentation values (tsmom.presentation): every number shown on a slide must be the number
in a result file, rounded once.  Tests on synthetic inputs run anywhere; tests on built files are
skipped until `make replicate`, `make extend` and `make presentation` have run.  The checks on
built files recompute the value by a different route from the one presentation.py takes."""
import re

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from tsmom import evaluation as ev
from tsmom import extension as ex
from tsmom import presentation as pr
from tsmom.config import load_config
from tsmom.paths import ROOT

built = pytest.mark.skipif(not (pr.OUT / "slide_values.csv").exists(), reason="run `make presentation` first")
CFG = load_config()


def values() -> pd.DataFrame:
    return pd.read_csv(pr.OUT / "slide_values.csv", dtype=str, keep_default_na=False).set_index("key")


def number(text: str) -> float:
    """The number in a display string: '−33.8%' -> -33.8, '$49.85' -> 49.85, '8 bp' -> 8."""
    return float(re.search(r"-?\d+(\.\d+)?(e-?\d+)?", text.replace(pr.MINUS, "-").replace(",", "")).group())


def returns(period: str) -> pd.DataFrame:
    r = pd.read_csv(ex.OUT / "series" / "returns.csv", index_col=0, parse_dates=True, float_precision="round_trip")
    start, end = period.split("-")
    return r.loc[start:end]


# ------------------------------------------------------------- mechanics ----
def toy_book(tmp_path) -> pr.Book:
    pd.DataFrame({"period": ["a", "a", "b"], "strategy": ["A", "B", "A"], "sharpe": [0.2744, -0.005, 1.5]}).to_csv(tmp_path / "t.csv", index=False)
    return pr.Book(tmp_path)


def test_a_value_must_come_from_exactly_one_row(tmp_path):
    book = toy_book(tmp_path)
    assert book.cell("t.csv", {"period": "a", "strategy": "B"}, "sharpe") == -0.005
    with pytest.raises(ValueError, match="2 rows"):
        book.cell("t.csv", {"period": "a"}, "sharpe")
    with pytest.raises(ValueError, match="0 rows"):
        book.cell("t.csv", {"period": "c"}, "sharpe")
    with pytest.raises(KeyError):
        book.cell("t.csv", {"period": "b"}, "no_such_column")


def test_display_is_rounded_once_from_the_unrounded_value_and_keeps_its_unit(tmp_path):
    v = pr.Values(toy_book(tmp_path))
    v.add("1", "x", "Sharpe", "t.csv", {"period": "a", "strategy": "A"}, "sharpe", fmt="{:.2f}", units="ratio")
    v.add("1", "y", "as per cent", "t.csv", {"period": "a", "strategy": "B"}, "sharpe", 100, "{:.1f}%", "%")
    v.calc("1", "z", "difference", ["x", "y"], lambda a, b: a - b, "{:.3f}", "mixed", "x - y")
    rec = {r["key"]: r for r in v.records}
    assert rec["x"]["unrounded_value"] == 0.2744 and rec["x"]["display"] == "0.27"
    assert rec["y"]["unrounded_value"] == -0.005 and rec["y"]["scaled_value"] == -0.5
    assert rec["y"]["display"] == "−0.5%"                       # a real minus sign, and the per cent sign
    assert rec["z"]["display"] == "0.774" and rec["z"]["unrounded_value"] == pytest.approx(0.2744 + 0.5)   # from unrounded inputs
    assert rec["x"]["source_file"] == "t.csv" and rec["x"]["source_row"] == "period = a; strategy = A" and rec["x"]["source_column"] == "sharpe"
    with pytest.raises(ValueError, match="defined twice"):
        v.add("1", "x", "again", "t.csv", {"period": "b"}, "sharpe")


def test_deck_comparison_flags_a_different_value_and_accepts_unrounded_chart_data(tmp_path):
    v = pr.Values(toy_book(tmp_path))
    v.add("1", "x", "Sharpe", "t.csv", {"period": "a", "strategy": "A"}, "sharpe", fmt="{:.2f}")
    v.add("1", "y", "Sharpe", "t.csv", {"period": "a", "strategy": "B"}, "sharpe", 100, "{:.1f}%")
    v.add("1", "w", "Sharpe", "t.csv", {"period": "b"}, "sharpe", fmt="{:.2f}")
    v.calc("1", "u", "copy", ["w"], lambda a: a, "{:.1f}", "", "")
    deck = tmp_path / "deck.csv"
    pd.DataFrame({"key": ["x", "y", "w"], "deck_value": ["0.2744", "-0.5%", "1.49"]}).to_csv(deck, index=False)
    status = pr.slide_values(v, deck).set_index("key")["status"]
    assert status.to_dict() == {"x": "matches (chart data)", "y": "matches", "w": "DIFFERS", "u": "not in the deck"}
    pd.DataFrame({"key": ["nope"], "deck_value": ["1"]}).to_csv(deck, index=False)
    with pytest.raises(KeyError, match="nope"):
        pr.slide_values(v, deck)


def test_equations_are_unique_balanced_and_sourced():
    ids = [e[0] for e in pr.EQUATIONS]
    assert len(ids) == len(set(ids))
    for key, slide, title, latex, origin, source, _note in pr.EQUATIONS:
        assert latex.count("{") == latex.count("}") and latex.count(r"\left") == latex.count(r"\right"), key
        assert slide and title and source
        assert origin.split(" ")[0] in ("Published", "Ours", "Adapted"), key
        if origin == "Published":                                  # a published equation names its page
            assert re.search(r"p\. \d+|pp\. \d+", source), key
        else:                                                      # ours and adapted ones name the specification
            assert "extension_specification.md" in source, key
    tex = pr.equations_tex()
    assert tex.count(r"\[") == tex.count(r"\]") == len(pr.EQUATIONS)


def test_the_paper_equations_keep_the_papers_constants():
    eq = {e[0]: e[3] for e in pr.EQUATIONS}
    assert "261" in eq["mop_volatility"] and r"(1-\delta)" in eq["mop_volatility"] and r"r_{t-1-i}" in eq["mop_volatility"]
    assert r"40\%" in eq["mop_instrument"] and r"r_{t-12,t}^{s}" in eq["mop_instrument"] and r"\frac{1}{S_t}" in eq["mop_portfolio"]
    assert r"w_{t+1}^{i} - w_t^{i}" in eq["bk_rebalancing"] and r"\theta_i" in eq["bk_rollover"]          # forward change, as published
    assert r"e_{i,t} - e_{i,t-1}" in eq["ours_cost"] and r"\frac{\theta_i}{12}" in eq["ours_cost"]          # ours: backward change, monthly rate
    assert "1.25" in eq["ours_combined"] and r"\{1, 3, 6, 9, 12\}" in eq["ours_combined"]
    assert tuple(CFG["extension"]["horizons"]) == (1, 3, 6, 9, 12) if "horizons" in CFG["extension"] else True


# ----------------------------------------------------------- built files ----
@built
def test_the_saved_values_are_what_the_result_files_give_now():
    fresh = pr.slide_values(pr.collect(pr.Book(), CFG)).astype(str).set_index("key")
    saved = values()
    assert list(fresh.index) == list(saved.index) and fresh.index.is_unique
    for col in ("display", "source_file", "source_row", "source_column", "status"):
        assert (fresh[col].replace("nan", "") == saved[col]).all(), col


@built
def test_every_display_is_its_own_unrounded_value_rounded():
    v = values()
    numeric = v[v["scale"] != ""]
    assert len(numeric) > 450
    for key, row in numeric.iterrows():
        shown, exact = number(row["display"]), float(row["scaled_value"])
        text = row["display"].replace(pr.MINUS, "-").replace(",", "")
        digits = re.search(r"-?\d+(?:\.(\d+))?(e-?\d+)?", text)
        if digits.group(2):                                         # scientific notation: compare relatively
            assert shown == pytest.approx(exact, rel=0.06), key
            continue
        places = len(digits.group(1) or "")
        assert abs(shown - exact) <= 0.5 * 10 ** -places + 1e-12, (key, row["display"], exact)
        assert float(row["scaled_value"]) == pytest.approx(float(row["unrounded_value"]) * float(row["scale"]), rel=1e-12, abs=1e-15), key


@built
def test_every_source_file_exists_and_no_value_is_typed_in():
    v = values()
    for files in set(v["source_file"]):
        for f in files.split("; "):
            assert (ROOT / f).exists(), f
    assert (v["source_file"] != "").all()


@built
def test_strategy_numbers_recomputed_from_the_monthly_return_series():
    v = values()
    for period in (pr.P1, pr.P2):
        r = returns(period)
        for s in "ABCD":
            net, gross = r[f"{s}_x1"], r[f"{s}_x0"]
            assert float(v.loc[f"s09_return_{s}_x1_{period}", "scaled_value"]) == pytest.approx(1200 * net.mean(), abs=1e-9)
            assert float(v.loc[f"s09_vol_{s}_x1_{period}", "scaled_value"]) == pytest.approx(100 * np.sqrt(12) * net.std(ddof=1), abs=1e-9)
            assert float(v.loc[f"s08_sharpe_{s}_x0_{period}", "scaled_value"]) == pytest.approx(np.sqrt(12) * gross.mean() / gross.std(ddof=1), abs=1e-9)
            assert float(v.loc[f"s13_maxdd_{s}_{period}", "scaled_value"]) == pytest.approx(100 * ev.drawdowns(net).min(), abs=1e-9)
            fit = sm.OLS(net.to_numpy(), np.ones(len(net))).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
            assert float(v.loc[f"s09_t_{s}_{period}", "scaled_value"]) == pytest.approx(fit.tvalues[0], abs=1e-9)
            assert float(v.loc[f"s09_p_{s}_{period}", "scaled_value"]) == pytest.approx(fit.pvalues[0], abs=1e-9)
            cost = 1200 * (gross - net).mean()                     # the cost at 1x is the gap between gross and net
            assert float(v.loc[f"s07_total_{s}_{period}", "scaled_value"]) == pytest.approx(cost, abs=1e-9)
            parts = float(v.loc[f"s07_rollover_{s}_{period}", "scaled_value"]) + float(v.loc[f"s07_rebalancing_{s}_{period}", "scaled_value"])
            assert parts == pytest.approx(cost, abs=1e-9)


@built
def test_the_primary_test_recomputed_from_the_monthly_return_series():
    v, r = values(), returns(pr.P2)
    fit = sm.OLS(r["D_x1"].to_numpy(), sm.add_constant(r["A_x1"].to_numpy())).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    low, high = fit.conf_int()[0]
    for key, expected in (("alpha", 1200 * fit.params[0]), ("t", fit.tvalues[0]), ("p", fit.pvalues[0]), ("beta", fit.params[1]),
                          ("ci_low", 1200 * low), ("ci_high", 1200 * high), ("n", len(r))):
        assert float(v.loc[f"s09_primary_{key}", "scaled_value"]) == pytest.approx(expected, abs=1e-9), key


@built
def test_counts_and_differences_are_recomputed_not_copied():
    v = values()
    grid = pd.read_csv(ex.OUT.parent / "exhibits" / "data" / "fig03_lookback_holding_tstats.csv")
    for period in (pr.P1, pr.P2):
        t = grid.loc[(grid["period"] == period) & grid["k"].isin(pr.GRID) & grid["h"].isin(pr.GRID), "t_alpha"]
        assert len(t) == 25 and int(v.loc[f"s11_above_{period}", "display"]) == int((t > 1.96).sum())
    for who in ("ours", "aqr"):
        change = float(v.loc[f"s05_sharpe_{who}_{pr.P2}", "scaled_value"]) - float(v.loc[f"s05_sharpe_{who}_{pr.P1}", "scaled_value"])
        assert float(v.loc[f"s05_sharpe_change_{who}", "scaled_value"]) == pytest.approx(change, abs=1e-12)
    ref = pd.read_csv(pr.CHECKPOINT1).set_index("key")
    for key in ref.index:
        if v.loc[f"n2_checkpoint1_{key}", "display"] == "unavailable":       # no comparable Checkpoint 1 value: no difference either
            assert v.loc[f"n2_change_{key}", "display"] == "unavailable" and ref.loc[key, "basis"].startswith("unavailable")
            continue
        before, after = float(v.loc[f"n2_checkpoint1_{key}", "scaled_value"]), float(v.loc[f"n2_final_{key}", "scaled_value"])
        assert float(v.loc[f"n2_change_{key}", "scaled_value"]) == pytest.approx(after - before, abs=1e-12), key
    classes = [float(v.loc[f"n1_contribution_{c}_{pr.P2}", "scaled_value"]) for c in pr.CLASSES]
    assert sum(classes) == pytest.approx(float(v.loc[f"n1_contribution_total_{pr.P2}", "scaled_value"]), abs=1e-9)
    assert sum(classes) == pytest.approx(float(v.loc[f"s05_return_ours_{pr.P2}", "scaled_value"]), abs=1e-9)   # the classes add to the portfolio


@built
def test_checkpoint1_reference_is_not_the_final_build():
    """The 'before' column must be the Checkpoint 1 submission: 55 instruments, no tests, stale files."""
    ref = pd.read_csv(pr.CHECKPOINT1).set_index("key")["checkpoint1_value"]
    assert ref["instruments"] == 55 and ref["test_files"] == 0 and ref["stale_tables"] == 5 and ref["rolls_backward"] == 125
    v = values()
    assert v.loc["n2_final_instruments", "display"] == "54" and v.loc["n2_final_stale_tables", "display"] == "0"
    assert int(v.loc["n2_final_test_files", "display"]) == len(list((ROOT / "tests").glob("test_*.py")))


@built
def test_tables_show_the_same_text_as_the_value_list_and_figures_exist():
    v = values()
    shown = set(v["display"])
    index = pd.read_csv(pr.OUT / "table_index.csv")
    assert len(index) >= 30
    for name in index["table"]:
        display = pd.read_csv(pr.OUT / "tables" / f"{name}.csv", index_col=0, dtype=str, keep_default_na=False)
        unrounded = pd.read_csv(pr.OUT / "tables" / f"{name}_unrounded.csv", index_col=0)
        assert display.shape == unrounded.shape and display.size > 0
        assert set(display.to_numpy().ravel()) <= shown, name
    figures = pd.read_csv(pr.OUT / "figure_map.csv")
    assert len(figures) == len(pr.FIGURES) and figures["name"].is_unique
    for _, row in figures.iterrows():
        assert (ROOT / row["png"]).stat().st_size > 10_000 and (ROOT / row["pdf"]).stat().st_size > 5_000
        for data in row["data"].split("; "):
            assert (ROOT / data).exists(), data


@built
def test_the_evolution_document_uses_the_computed_values_and_cites_things_that_exist():
    text, v = pr.EVOLUTION.read_text(encoding="utf-8"), values()
    for key in ("n2_checkpoint1_tsmom_sharpe", "n2_final_tsmom_sharpe", "n2_checkpoint1_aqr_original_corr", "n2_change_fig2_significant", "n2_checkpoint1_rolls_backward"):
        assert v.loc[key, "display"] in text, key
    main = text.split("## 2.")[1].split("## 3.")[0]
    assert len([line for line in main.splitlines() if line.startswith("- ")]) == 5
    for title in pr.CATEGORIES.values():
        assert f". {title}" in text, title
    for support in re.findall(r"`((?:src|tests|configs|scripts|report|results)/[^`:*]+)`", text.split("Deleted files:")[0]):   # deleted files no longer exist
        assert (ROOT / support.rstrip("/")).exists(), support
    for file, test in re.findall(r"`(tests/\w+\.py)::(\w+)`", text):
        assert f"def {test}(" in (ROOT / file).read_text(encoding="utf-8"), (file, test)


# -------------------------------------------------- the Checkpoint 1 audit ----
def test_git_blob_hash_is_gits_own():
    from tsmom import audit
    assert audit.git_blob_sha1(b"hello\n") == "ce013625030ba8dba906f756967f9e9ca394464a"      # `echo hello | git hash-object --stdin`
    assert audit.git_blob_sha1(b"") == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"             # the empty file
    assert audit.ignored_by_gitignore("results/replication/tables/x.csv") and audit.ignored_by_gitignore("data/raw/benchmarks/f.csv")
    assert not audit.ignored_by_gitignore("results/replication/tables/.gitkeep") and not audit.ignored_by_gitignore("report/paper_vs_replication.csv")
    assert not audit.ignored_by_gitignore("configs/paper_reference.csv") and not audit.ignored_by_gitignore("tests/test_comparison.py")


def test_roll_diagnostics_count_backward_rolls_substitutions_and_notice_days(tmp_path):
    """Contract 1 (Mar), 2 (Jun), 3 (Sep).  X: 1 1 2 1 1 2 3 = four rolls, one of them back, one one-day substitution.
    Y: 1 1 1 3 = one roll, a jump of 6 months (not more than 12).  Contract 2 is held on its first notice day."""
    from tsmom import audit
    days = pd.bdate_range("2000-01-03", periods=7)
    held = pd.DataFrame({"X": [1, 1, 2, 1, 1, 2, 3], "Y": [1, 1, 1, 3, np.nan, np.nan, np.nan]}, index=days)
    daily = pd.DataFrame({"X": 0.01, "Y": [0.01, np.nan, 0.01, -0.6, np.nan, np.nan, np.nan]}, index=days)
    held.to_parquet(tmp_path / "held_contract.parquet")
    daily.to_parquet(tmp_path / "daily_returns.parquet")
    daily.resample("ME").sum(min_count=1).to_parquet(tmp_path / "monthly_returns.parquet")
    dates = pd.DataFrame({"delivery": [2000 * 12 + 3, 2000 * 12 + 6, 2000 * 12 + 9], "lasttrddate": pd.to_datetime(["2000-03-20", "2000-06-20", "2000-09-20"]),
                          "firstnoticedate": pd.to_datetime([None, "2000-01-10", None])}, index=[1, 2, 3])
    d = audit.build_diagnostics(tmp_path, dates, start="2000-01-01", end="2000-12-31")
    assert (d["rolls"], d["rolls_backward"], d["one_day_substitutions"], d["rolls_over_12_months"]) == (5, 1, 1, 0)
    assert d["return_days"] == 10 and d["returns_at_or_below_minus_50pct"] == 1 and d["instruments"] == 2
    assert d["contracts_with_first_notice_day"] == 1 and d["contracts_held_on_or_after_first_notice"] == 1       # contract 2's last return is 10 January
    assert d["contracts_held_past_wrds_last_trading_day"] == 0
    assert audit.build_diagnostics(tmp_path, dates, start="2000-01-01", end="2000-12-31", common=["Y"])["rolls"] == 1


def test_change_audit_is_complete_and_names_real_files_and_tests():
    changes = pd.read_csv(pr.CHANGES, keep_default_na=False)
    assert sorted(set(changes["category"])) == list(pr.CATEGORIES)                      # every category A to P has at least one row
    allowed = {"replication correction", "extension", "robustness check", "documentation improvement", "testing and reproducibility", "no change"}
    assert set(changes["classification"]) <= allowed and set(changes["scope"]) == {"net", "intermediate (superseded)"}
    assert (changes[["area", "original", "final", "reason", "effect", "files", "verification"]] != "").all().all()
    rebuilt = (pr.OUT / "slide_values.csv").exists()            # a Git clone has no results/ until `make reproduce` (the folder is ignored)
    for cell in changes["files"]:
        for path in re.findall(r"(?:src|tests|configs|scripts|report|results)/[\w./-]+", cell):
            if path.startswith("results/") and not rebuilt:
                continue
            assert (ROOT / path.rstrip("./")).exists(), path
    for cell in changes["verification"]:
        for file, test in re.findall(r"(tests/\w+\.py)::(\w+)", cell):
            assert f"def {test}(" in (ROOT / file).read_text(encoding="utf-8"), (file, test)


def test_baseline_and_inventory_agree_with_the_tree():
    from tsmom import audit
    base = pd.read_csv(pr.BASELINE)
    assert len(base) == 302 and base["path"].is_unique and base["git_blob_sha1"].str.fullmatch(r"[0-9a-f]{40}").all()
    assert not (base["path"].str.startswith("tests/") | base["path"].str.startswith("report/")).any()      # Checkpoint 1 had neither folder
    assert base["path"].str.fullmatch(r"results/replication/tables/table2_kh_\w+\.csv").sum() == 5
    inventory = pr.file_inventory()
    assert set(inventory["status"]) <= {"added", "modified", "unchanged", "deleted"} and inventory["path"].is_unique
    for path in inventory.loc[inventory["status"] == "unchanged", "path"]:              # unchanged means the same Git object
        assert audit.git_blob_sha1((ROOT / path).read_bytes()) == base.set_index("path").loc[path, "git_blob_sha1"]
    for path in ("src/tsmom/plotting.py", "src/tsmom/positions.py", "uv.lock", ".gitignore"):
        assert inventory.set_index("path").loc[path, "status"] == "unchanged", path
    for path in ("src/tsmom/futures.py", "src/tsmom/features.py", "src/tsmom/pipeline.py", "scripts/05_verify.py",
                 "src/tsmom/data.py", "scripts/01_get_data.py", "scripts/02_build_dataset.py"):   # the last three: WRDS login and raw-data check only (21 December 2026)
        assert inventory.set_index("path").loc[path, "status"] == "modified", path
    gone = set(inventory.loc[inventory["status"] == "deleted", "path"])
    assert {f"results/replication/tables/table2_kh_{k}.csv" for k in ("long", "sharpe", "t_alpha", "t_alpha_nw", "t_mean")} <= gone
    assert not [p for p in gone if not p.startswith("results/")]                        # nothing outside the generated results was deleted


@pytest.mark.skipif(not (ROOT / "data" / "processed" / "held_contract.parquet").exists(), reason="run `make build` first")
def test_final_side_of_the_data_diagnostics_is_what_the_built_data_give():
    from tsmom import audit
    from tsmom.paths import PROCESSED_DATA_DIR
    ref = pd.read_csv(pr.CHECKPOINT1).set_index("key")["final_value"]
    dates = audit.wrds_contract_dates()
    d = audit.build_diagnostics(PROCESSED_DATA_DIR, dates)
    for key in ("return_days", "instrument_months", "rolls", "rolls_backward", "one_day_substitutions", "rolls_over_12_months", "returns_at_or_below_minus_50pct"):
        assert d[key] == ref[key], key
    long = audit.build_diagnostics(PROCESSED_DATA_DIR, dates, end="2024-12-31")
    assert long["contracts_held_on_or_after_first_notice"] == ref["contracts_on_first_notice"] == 0
    assert long["contracts_held_past_wrds_last_trading_day"] == ref["contracts_past_last_trading_day"] == 0
