"""Offline tests of the data layer: column mapping, the cache contract and the WRDS login
(one connection per run, user name from ~/.pgpass, no download during the build)."""
import importlib.util
import re
import sys
import types

import pandas as pd
import pytest

from tsmom import data
from tsmom.paths import ROOT


def test_select_clause_maps_wrds_names_to_hw_names():
    select, chosen = data._select_clause(["futcode", "date_", "settlement", "open_", "high", "low",
                                          "volume", "openinterest"])
    assert chosen == {"date": "date_", "settlement": "settlement", "open": "open_", "high": "high",
                      "low": "low", "volume": "volume", "oi": "openinterest"}
    assert "date_ AS date" in select and "openinterest AS oi" in select and "high" in select


def test_select_clause_requires_date_and_settlement():
    with pytest.raises(RuntimeError):
        data._select_clause(["futcode", "open_", "high"])


@pytest.mark.skipif(pytest.importorskip("pyarrow", reason="parquet engine") is None, reason="")
def test_cache_is_read_without_a_connection(tmp_path, monkeypatch):
    """A cached contrcode must load with no WRDS connection at all."""
    monkeypatch.setattr(data, "RAW_CONTRACTS_DIR", tmp_path)
    px = pd.DataFrame({"futcode": [1, 1], "date": pd.to_datetime(["2020-01-02", "2020-01-03"]),
                       "settlement": [100.0, 101.0]})
    px.to_parquet(data.prices_path(999))
    out = data.load_contract_prices(999, conn=None)
    pd.testing.assert_frame_equal(out, px)


# ------------------------------------------------------------ WRDS login ----
CONFIG = data.load_config()


def _config_with_user(username: str) -> dict:
    """The project's settings with this WRDS user name (the working copy's own is not used)."""
    return {**CONFIG, "wrds": {**CONFIG["wrds"], "username": username}}


@pytest.fixture
def wrds_calls(monkeypatch, tmp_path):
    """A stand-in for the wrds package that records each connection it is asked to open.
    The config has the placeholder user name, and there is no ~/.pgpass and no WRDS_USERNAME."""
    opened = []

    def connection(**kwargs):
        opened.append(kwargs.get("wrds_username"))
        return types.SimpleNamespace(engine=object())

    fake = types.ModuleType("wrds")
    fake.Connection = connection
    monkeypatch.setitem(sys.modules, "wrds", fake)
    monkeypatch.setattr(data, "_connection", None)
    monkeypatch.setattr(data, "load_config", lambda: _config_with_user("YOUR_WRDS_USERNAME"))
    monkeypatch.setenv("PGPASSFILE", str(tmp_path / "pgpass"))
    monkeypatch.delenv("WRDS_USERNAME", raising=False)
    return opened


def test_one_wrds_connection_serves_every_call_of_a_run(wrds_calls):
    """However many tables a run pulls, it logs in once; the placeholder is never sent as a user name."""
    first = data.connect()
    assert all(data.connect() is first for _ in range(5))
    assert wrds_calls == [None]                               # one connection; wrds asks for the user name itself


def test_wrds_user_name_comes_from_pgpass_when_there_is_one(wrds_calls, tmp_path, monkeypatch):
    (tmp_path / "pgpass").write_text("otherhost:5432:db:someone:secret\n"
                                     "wrds-pgdata.wharton.upenn.edu:9737:wrds:prof123:pa\\:ss\n", encoding="utf-8")
    assert data.pgpass_username() == "prof123"
    data.connect()
    assert wrds_calls == ["prof123"]                          # libpq then finds the password in the same file: nothing is asked
    monkeypatch.setattr(data, "_connection", None)            # a new run with the environment variable set
    monkeypatch.setenv("WRDS_USERNAME", "fromenv")
    data.connect()
    monkeypatch.setattr(data, "_connection", None)            # a new run with a user name written in the config
    monkeypatch.delenv("WRDS_USERNAME")
    monkeypatch.setattr(data, "load_config", lambda: _config_with_user("inconfig"))
    data.connect()
    assert wrds_calls == ["prof123", "fromenv", "inconfig"]


def test_a_closed_wrds_connection_is_opened_again(wrds_calls):
    data.connect().engine = None                              # what wrds.Connection.close() leaves behind
    data.connect()
    assert len(wrds_calls) == 2


def test_the_build_stops_with_a_message_and_no_login_when_raw_contract_tables_are_missing(wrds_calls, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(data, "RAW_CONTRACTS_DIR", tmp_path / "datastream")
    monkeypatch.setattr(data, "RAW_BENCHMARKS_DIR", tmp_path / "benchmarks")
    missing = data.missing_raw_files()
    contracts = [p for p in missing if p.parent == tmp_path / "datastream"]
    assert len(contracts) == 2 * data.load_contrcodes()["ContrCode"].notna().sum()
    names = {p.name for p in missing}                         # named as the downloads and the loaders name them
    assert {"FRED_VIXCLS.csv", "FRED_TEDRATE.csv", "index_sp500.parquet", "index_gsci_excess.parquet", "index_bond.parquet",
            "Time-Series-Momentum-Original-Paper-Data.xlsx", "F-F_Research_Data_Factors_CSV.zip", "deacot1986.zip"} <= names
    spec = importlib.util.spec_from_file_location("build_dataset", ROOT / "scripts" / "02_build_dataset.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    monkeypatch.setattr(build, "RAW_CONTRACTS_DIR", tmp_path / "datastream")
    with pytest.raises(SystemExit, match="make data"):
        build.main()
    assert wrds_calls == []                                   # the build never opens a WRDS connection
    for p in contracts:                                       # with the contract tables there the build may start;
        p.parent.mkdir(exist_ok=True)                         # the other missing inputs are listed, not fatal
        p.touch()
    build.require_raw_data()
    out = capsys.readouterr().out
    assert "all present" in out and "FRED_VIXCLS.csv" in out
    for p in data.missing_raw_files():
        p.parent.mkdir(exist_ok=True)
        p.touch()
    assert data.missing_raw_files() == []


def test_the_download_covers_every_contract_code_including_the_excluded_instrument(tmp_path, monkeypatch):
    """`make data` from an empty data/raw: every code of contrcodes.csv is pulled over the one connection it is
    given, NOK included (its raw data are kept although the instrument is excluded from the universe)."""
    class Conn:
        def list_libraries(self):
            return ["trdstrm"]

        def describe_table(self, library, table):
            return pd.DataFrame({"name": ["futcode", "date_", "settlement"]})

        def raw_sql(self, sql):
            if "wrds_contract_info" in sql:
                code = int(re.search(r"contrcode = (\d+)", sql).group(1))
                row = {c: [None] for c in data.CONTRACT_INFO_COLUMNS} | {"futcode": [code * 10], "contrcode": [float(code)], "contrname": ["x"], "contrdate": ["0125"]}
                return pd.DataFrame(row)
            return pd.DataFrame({"futcode": [int(re.search(r"IN \((\d+)", sql).group(1))], "date": ["2020-01-02"], "settlement": [1.0]})

    monkeypatch.setattr(data, "RAW_CONTRACTS_DIR", tmp_path / "datastream")
    monkeypatch.setattr(data, "INTERIM_DATA_DIR", tmp_path / "interim")
    monkeypatch.setattr(data, "connect", lambda *a, **k: pytest.fail("a second connection was opened"))
    summary = data.download_universe(Conn())
    codes = data.load_contrcodes()
    assert len(summary) == len(codes) and (summary["status"] == "ok").sum() == codes["ContrCode"].notna().sum()
    assert summary.set_index("Instrument").loc["NOK", "universe_status"] == "excluded"
    assert not [p for p in data.missing_raw_files() if p.parent == tmp_path / "datastream"]
