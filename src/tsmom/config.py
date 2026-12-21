"""Read configs/config.yaml and the universe CSVs.

The three CSVs mirror pysystemtrade's csvconfig folder:
  instrumentconfig.csv  one row per instrument: description, asset class, currency, pointsize
  rollconfig.csv        one row per instrument: which delivery months to hold, roll offset
  contrcodes.csv        one row per (instrument, segment): the WRDS Datastream contrcode(s)
                        that make up the series; segments are spliced in order in step 02
plus lasttrddate_overrides.csv: corrected last trading days for individual contracts.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from tsmom.paths import CONFIG_FILE, ROOT

ASSET_CLASSES = ("commodity", "equity", "bond", "currency")


def load_config(path=CONFIG_FILE) -> dict:
    """Parsed config.yaml as a nested dict.  Top-level sections missing from config.yaml are
    filled from config.defaults.yaml next to it, so a local config.yaml (which holds the WRDS
    username and is never overwritten by a code update) keeps working when new sections
    are added."""
    with open(path) as fh:
        cfg = yaml.safe_load(fh)
    defaults = Path(path).with_name("config.defaults.yaml")
    if defaults.exists():
        with open(defaults) as fh:
            for key, value in (yaml.safe_load(fh) or {}).items():
                cfg.setdefault(key, value)
    return cfg


def load_instrument_config(cfg: dict | None = None) -> pd.DataFrame:
    """instrumentconfig.csv indexed by Instrument.  Rows with Status = excluded (NOK) are dropped
    here, so they are never built, traded or reported; their raw data stays in data/raw."""
    cfg = cfg or load_config()
    df = pd.read_csv(ROOT / cfg["universe"]["instrument_config"]).set_index("Instrument")
    df = df[df["Status"] != "excluded"]
    bad = set(df["AssetClass"]) - set(ASSET_CLASSES)
    if bad:
        raise ValueError(f"unknown AssetClass values in instrumentconfig.csv: {bad}")
    return df


def load_roll_config(cfg: dict | None = None) -> pd.DataFrame:
    """rollconfig.csv indexed by Instrument; RollOffsetDays filled from config.yaml default."""
    cfg = cfg or load_config()
    df = pd.read_csv(ROOT / cfg["universe"]["roll_config"]).set_index("Instrument")
    df["RollOffsetDays"] = df["RollOffsetDays"].fillna(cfg["roll"]["default_offset_days"]).astype(int)
    return df


def load_contrcodes(cfg: dict | None = None) -> pd.DataFrame:
    """contrcodes.csv with ContrCode as nullable int; rows without a code are not downloadable yet.
    SwitchMonth (yyyymm) on a second code is the first delivery month taken from that code;
    LastMonth, where given, is the last delivery month taken from a code."""
    cfg = cfg or load_config()
    df = pd.read_csv(ROOT / cfg["universe"]["contrcodes"],
                     dtype={"ContrCode": "Int64", "SwitchMonth": "Int64", "LastMonth": "Int64"})
    return df.sort_values(["Instrument", "Segment"]).reset_index(drop=True)


def load_lasttrddate_overrides(cfg: dict | None = None) -> pd.Series:
    """lasttrddate_overrides.csv as a Series FutCode -> corrected last trading day, for the few
    contracts whose WRDS lasttrddate is wrong (the Reason column says how each was checked)."""
    cfg = cfg or load_config()
    path = ROOT / cfg["universe"].get("lasttrddate_overrides", "configs/lasttrddate_overrides.csv")
    return pd.read_csv(path, parse_dates=["LastTrdDate"]).set_index("FutCode")["LastTrdDate"]


def universe(cfg: dict | None = None) -> pd.DataFrame:
    """Instrument config joined with roll config, one row per instrument."""
    cfg = cfg or load_config()
    return load_instrument_config(cfg).join(load_roll_config(cfg), how="left")
