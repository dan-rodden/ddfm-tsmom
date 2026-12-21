"""report/paper_vs_replication: published numbers come from configs/paper_reference.csv,
replicated numbers from the result files, and a key that cannot be found is an error."""
import pandas as pd
import pytest

from tsmom import comparison as cp
from tsmom.paths import REPLICATION_TABLES

built = pytest.mark.skipif(not (REPLICATION_TABLES / "table2_ALL_long.csv").exists(), reason="run `make replicate` first")
REF = pd.read_csv(cp.REFERENCE, keep_default_na=False)


def test_reference_file_gives_exhibit_panel_and_page_for_every_published_number():
    assert list(REF.columns) == ["exhibit", "panel", "page", "metric", "published_value", "units", "replication_key", "qualification"]
    assert (REF[["exhibit", "panel", "page", "metric", "units"]] != "").all().all()
    assert pd.to_numeric(REF["published_value"]).notna().all()
    keys = REF.loc[REF["replication_key"] != "", "replication_key"]
    assert keys.is_unique
    assert (REF.loc[REF["replication_key"] == "", "qualification"].str.startswith("Not replicated")).all()


def test_reference_covers_figure_2_and_tables_2_to_5_panel_by_panel():
    panels = REF.groupby("exhibit")["panel"].apply(lambda s: sorted({p[0] for p in s}))
    assert panels["Figure 2"] == ["b", "t"]                                 # bottom and top
    assert panels["Table 2"] == list("ABCDE")
    assert panels["Table 3"] == list("ABC") and panels["Table 4"] == list("AB") and panels["Table 5"] == list("ABC")
    # every number printed in these tables is in the file: 5 x 64 cells in Table 2; Table 3 A 22, B 18, C 24;
    # Table 4 A 8, B 12; Table 5 A 10 regressions = 90, B 5 x 7 = 35, C 10 x 5 = 50 (counted on the article's pages)
    cells = REF.groupby(["exhibit", REF["panel"].str[0]]).size()
    assert cells["Table 2"].tolist() == [64] * 5
    assert cells["Table 3"].tolist() == [22, 18, 24] and cells["Table 4"].tolist() == [8, 12] and cells["Table 5"].tolist() == [90, 35, 50]
    grid = REF[REF["exhibit"] == "Table 2"]
    assert not grid.duplicated(["panel", "metric"]).any() and (grid["replication_key"] != "").all()      # all 320 cells are replicated
    not_replicated = REF[REF["replication_key"] == ""]
    assert not_replicated["qualification"].str.startswith("Not replicated:").all()                         # each with its reason
    t2 = REF[(REF["exhibit"] == "Table 2") & REF["panel"].str.startswith("A")]
    assert len(t2) == 64
    assert float(t2.loc[t2["replication_key"] == "t2.ALL.12.1", "published_value"].iloc[0]) == 6.61


def test_published_values_spot_checks_against_the_paper():
    pub = REF.set_index("replication_key")["published_value"].astype(float)
    assert pub["t3A.m.alpha"] == 1.58 and pub["t3A.m.t_alpha"] == 7.99 and pub["t3A.m.b_UMD"] == 0.28 and pub["t3A.m.r2"] == 14
    assert pub["t3B.m.alpha"] == 1.09 and pub["t3C.smile.b_mkt2"] == 1.99
    assert pub["t5A.ALL.b"] == 0.66 and pub["t5A.ALL.alpha"] == 0.76 and pub["t5C.UMD.b"] == 0.49
    assert pub["fig2.positive"] == 58 and pub["fig2.significant"] == 52 and pub["fig2.illiq_corr"] == -0.16
    for cls in ("ALL", "COM", "EQ", "FI", "FX"):                            # Table 5B rows add up as printed
        code = "CM" if cls == "COM" else cls
        parts = pub[[f"t5B.{code}.xs_auto", f"t5B.{code}.xs_cross", f"t5B.{code}.xs_mean"]].sum()
        assert parts == pytest.approx(pub[f"t5B.{code}.xs_total"], abs=0.011)


@built
def test_replicated_values_are_read_from_the_result_files():
    table = cp.build(REPLICATION_TABLES).set_index("replication_key")
    t3 = pd.read_csv(REPLICATION_TABLES / "table3_factor_regressions.csv", float_precision="round_trip")
    a = t3[(t3["strategy"] == "TSMOM_ALL") & (t3["freq"] == "monthly") & t3["panel"].str.startswith("A")].iloc[0]
    assert table.loc["t3A.m.alpha", "replicated_value"] == pytest.approx(100 * a["alpha"], abs=1e-12)
    assert table.loc["t3A.m.b_UMD", "replicated_value"] == a["b_UMD"]
    grid = pd.read_csv(REPLICATION_TABLES / "table2_ALL_long.csv", float_precision="round_trip").set_index(["k", "h"])
    assert table.loc["t2.ALL.12.1", "replicated_value"] == grid.loc[(12, 1), "t_alpha"]
    assert table.loc["fig2.n", "replicated_value"] == 54 and table.loc["fig2.positive", "replicated_value"] == 54
    compared = table.dropna(subset=["replicated_value"])
    assert ((compared["replicated_value"] - compared["published_value"]).abs() == compared["absolute_difference"]).all()
    assert table["published_value"].tolist() == REF["published_value"].astype(float).tolist()     # never overwritten


@built
def test_an_unknown_key_is_an_error_not_a_blank(tmp_path):
    bad = REF.copy()
    bad.loc[0, "replication_key"] = "fig2.no_such_statistic"
    bad.to_csv(tmp_path / "ref.csv", index=False)
    with pytest.raises(KeyError, match="no replication value for key 'fig2.no_such_statistic'"):
        cp.build(REPLICATION_TABLES, tmp_path / "ref.csv")


@built
def test_written_files_match_the_tables_and_keep_aqr_apart(tmp_path):
    table = cp.write(REPLICATION_TABLES, tmp_path)
    csv = pd.read_csv(tmp_path / cp.CSV_NAME)
    assert list(csv.columns) == cp.COLUMNS and len(csv) == len(REF) == len(table)
    text = (tmp_path / cp.MD_NAME).read_text()
    for heading in ("## Figure 2", "## Table 2", "## Table 3", "## Table 4", "## Table 5", "### Figure 2", "### Table 6",
                    "### Figure 7, Panels B and C", "## AQR series (not published paper values)"):
        assert heading in text
    assert "Verified" in text and "Plausible, not tested" in text
    assert not REF["metric"].str.contains("AQR").any()                      # no AQR statistic stands in for a published one
    committed = cp.REPORT_DIR / cp.CSV_NAME
    if committed.exists():                                                  # the copy in report/ is the current one
        pd.testing.assert_frame_equal(pd.read_csv(committed), csv)
