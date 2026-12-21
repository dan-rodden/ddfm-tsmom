"""Sanity checks on the universe configs; these need no network and no WRDS."""
import pandas as pd

from tsmom.config import (
    load_config,
    load_contrcodes,
    load_instrument_config,
    load_lasttrddate_overrides,
    load_roll_config,
    universe,
)
from tsmom.paths import RAW_DATA_DIR, ROOT

MONTH_CODES = set("FGHJKMNQUVXZ")
PAPER_COUNTS = {"commodity": 24, "equity": 9, "bond": 13, "currency": 8}   # Table 1 of the paper, less NOK (excluded)


def test_universe_matches_table_1():
    inst = load_instrument_config()
    assert inst["AssetClass"].value_counts().to_dict() == PAPER_COUNTS
    assert inst.index.is_unique


def test_roll_config_covers_every_instrument():
    inst, roll = load_instrument_config(), load_roll_config()
    assert set(inst.index) <= set(roll.index)          # the excluded NOK keeps its config rows
    for cycle in roll["HoldRollCycle"]:
        assert cycle and set(cycle) <= MONTH_CODES, cycle
    assert (roll["RollOffsetDays"] > 0).all()


def test_contrcodes_cover_every_instrument_in_order():
    inst, codes = load_instrument_config(), load_contrcodes()
    assert set(inst.index) <= set(codes["Instrument"])  # NOK stays here so its raw data can be re-downloaded
    for _, g in codes.groupby("Instrument"):
        assert list(g["Segment"]) == list(range(1, len(g) + 1)), g
    assigned = codes["ContrCode"].dropna()
    assert assigned.is_unique                      # one product can't belong to two instruments


def test_status_column_matches_proposal():
    """Proposal Sec. 2: LME metals only if Datastream has individual contracts; NZD to decide.
    SEK is kept (its settlements pass the data checks); NOK is excluded (unreliable WRDS
    history), so it never reaches the universe."""
    inst = load_instrument_config()
    assert set(inst["Status"]) <= {"core", "if_available", "to_decide"}
    assert set(inst.index[inst["Status"] == "if_available"]) == {"ALUMINIUM_LME", "NICKEL_LME", "ZINC_LME"}
    assert set(inst.index[inst["Status"] == "to_decide"]) == {"NZD"}
    assert inst.loc["SEK", "Status"] == "core"
    assert "NOK" not in inst.index
    assert inst.loc["COPPER", "Exchange"] == "COMEX"


def test_nok_is_excluded_and_its_raw_data_is_kept():
    """NOK is in no table the code trades from, but its config rows and raw WRDS files stay, so
    the exclusion is a one-word change in instrumentconfig.csv and can be audited."""
    assert "NOK" not in load_instrument_config().index and "NOK" not in universe().index
    rows = pd.read_csv(ROOT / load_config()["universe"]["instrument_config"]).set_index("Instrument")
    assert rows.loc["NOK", "Status"] == "excluded" and (rows["Status"] == "excluded").sum() == 1
    codes = load_contrcodes()
    assert "NOK" in load_roll_config().index and "NOK" in set(codes["Instrument"])
    code = int(codes.loc[codes["Instrument"] == "NOK", "ContrCode"].item())
    raw = RAW_DATA_DIR / "datastream" / f"prices_{code}.parquet"
    assert raw.exists() or not raw.parent.exists()                    # kept whenever the raw data is present at all


def test_no_dem_splice_and_listed_contract_switches():
    """Proposal Sec. 2: EUR starts 1999 (no DEM); unleaded->RBOB, HO->ULSD, gasoil->LSGO,
    All Ords->SPI 200, MIB30->S&P/MIB->FTSE MIB are ordinary rolls between real contracts."""
    codes = load_contrcodes().groupby("Instrument").size()
    assert codes["EUR"] == 1
    assert codes["GASOILINE"] == 2 and codes["GASOIL"] == 2 and codes["SP500"] == 2


def test_second_codes_have_a_switch_month():
    """Every second contract code states the first delivery month (yyyymm) taken from it."""
    codes = load_contrcodes()
    assert codes.loc[codes["Segment"] == 2, "SwitchMonth"].between(198001, 203012).all()
    assert codes.loc[codes["Segment"] == 1, "SwitchMonth"].isna().all()


def test_last_month_closes_only_brents_old_code():
    """LastMonth is the last delivery month taken from a code; only Brent's old code has one,
    and it ends before the new code's SwitchMonth (the years in between are not used)."""
    codes = load_contrcodes()
    closed = codes[codes["LastMonth"].notna()]
    assert closed["Instrument"].tolist() == ["BRENT"] and closed["Segment"].tolist() == [1]
    brent = codes[codes["Instrument"] == "BRENT"].set_index("Segment")
    assert brent.loc[1, "LastMonth"] == 199806 and brent.loc[2, "SwitchMonth"] == 200311


def test_lasttrddate_overrides_are_documented():
    """Every corrected last trading day names one contract once and says why."""
    fixes = load_lasttrddate_overrides()
    assert fixes.index.is_unique and fixes.notna().all() and len(fixes) == 7
    assert {148263, 211481, 202397, 94201} <= set(fixes.index)         # CAD Dec-85, sugar May-85 and Oct-87, FTSE Jun-92
    rows = pd.read_csv(ROOT / "configs" / "lasttrddate_overrides.csv")
    assert rows["Reason"].str.len().gt(20).all() and set(rows["Instrument"]) <= set(load_instrument_config().index)


def test_bond_duration_targets():
    inst = load_instrument_config()
    bonds = inst[inst["AssetClass"] == "bond"]
    assert bonds["DurationTarget"].notna().all()
    assert set(bonds["DurationTarget"]) <= {2, 4, 7, 20}
    assert inst.loc[inst["AssetClass"] != "bond", "DurationTarget"].isna().all()


def test_config_dates_are_ordered():
    s = load_config()["sample"]
    d = {k: pd.Timestamp(v) for k, v in s.items()}
    assert d["download_start"] < d["replication_start"] < d["replication_end"] < d["extension_start"] < d["extension_end"]


def test_universe_join():
    assert len(universe()) == 54
