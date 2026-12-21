"""Step 2: roll the raw contracts into continuous daily returns -> data/processed/.

  data/processed/daily_returns.parquet     date x instrument, within-contract daily returns
  data/processed/held_contract.parquet     date x instrument, futcode held (for roll counts / costs)
  data/processed/daily_settlement.parquet  date x instrument, settlement of the held contract
  data/processed/daily_volume.parquet      date x instrument, volume of the held contract (Fig. 2 illiquidity)
  data/processed/nearest_settlement.parquet  date x instrument, nearest-to-expiry settlement (spot vs roll, Sec. 6.3)
  data/processed/monthly_returns.parquet   calendar-month compounded returns
  data/processed/coverage_by_month.csv     instruments with a monthly return, by month and asset class
  data/interim/roll_calendar.csv           every change of held contract: Instrument, DATE_TIME (first day
                                           of the new contract), from/to futcode and delivery month (yyyymm)
  data/interim/gap_log.csv                 gaps > universe_rules.gap_log_days (proposal: logged, not filled)
  data/interim/outlier_flags.csv           |daily move| > outlier_sigma_flag x prior vol (flagged, not dropped)

Instruments whose Status is to_decide / if_available are built too; dropping them is a
config change in instrumentconfig.csv, not a code change.

The step reads data/raw only.  If a contract table is missing it stops and says so; it does
not connect to WRDS (`make data` does the download, with one login).

Usage:  uv run scripts/02_build_dataset.py
        uv run scripts/02_build_dataset.py --check    # only check that the raw contract tables are there
"""
import sys

import pandas as pd

from tsmom.config import load_config, load_instrument_config
from tsmom.data import RAW_CONTRACTS_DIR, missing_raw_files
from tsmom.futures import (
    continuous_returns,
    gap_log,
    instrument_contracts,
    monthly_from_daily,
    outlier_flags,
)
from tsmom.paths import INTERIM_DATA_DIR, PROCESSED_DATA_DIR, ensure_dirs


def require_raw_data() -> None:
    """Stop before anything is built or deleted if the contract tables are not in data/raw."""
    missing = missing_raw_files()
    contracts = [p for p in missing if p.parent == RAW_CONTRACTS_DIR]
    if contracts:
        raise SystemExit(f"The raw data are not complete: {len(contracts)} contract files are missing from data/raw/datastream "
                         f"(the first is {contracts[0].name}).\nRun `make data` first. It downloads them from WRDS with one login "
                         "(see README, \"Get the raw data\"). Nothing was built or deleted.")
    print("raw contract tables: all present in data/raw/datastream")
    if missing:                 # the build does not need these; the exhibits that do are left out and `make verify` reports it
        print(f"other raw inputs missing ({len(missing)}): " + ", ".join(p.name for p in missing)
              + "\n  `make data` fetches them, except the two FRED files, which are saved by hand (see README, \"Get the raw data\").")


def main() -> None:
    require_raw_data()
    if "--check" in sys.argv:
        return
    ensure_dirs()
    cfg = load_config()
    inst = load_instrument_config(cfg)
    rules, vol = cfg["universe_rules"], cfg["volatility"]

    rets, held, settle, volume, nearest = {}, {}, {}, {}, {}
    calendars, gaps, outliers = [], [], []
    for name in inst.index:
        cr = continuous_returns(name, cfg)
        if cr.empty:
            print(f"{name:14s} no data")
            continue
        rets[name], held[name] = cr["ret"], cr["futcode"]
        settle[name], volume[name], nearest[name] = cr["settlement"], cr["volume"], cr["nearest_settlement"]
        contracts = instrument_contracts(name, cfg).set_index("futcode")
        yyyymm = (contracts["year"] * 100 + contracts["month"]).astype(int)
        switch = cr["futcode"] != cr["futcode"].shift()
        cal = pd.DataFrame({"Instrument": name, "DATE_TIME": cr.index[switch],
                            "from_contract": cr["futcode"].shift()[switch].values,
                            "to_contract": cr["futcode"][switch].values})
        cal["from_yyyymm"] = cal["from_contract"].map(yyyymm)
        cal["to_yyyymm"] = cal["to_contract"].map(yyyymm)
        calendars.append(cal)
        g = gap_log(cr["ret"], rules["gap_log_days"]).assign(Instrument=name)
        o = outlier_flags(cr["ret"], rules["outlier_sigma_flag"], vol["ewma_com_days"]).assign(Instrument=name)
        gaps.append(g); outliers.append(o)
        print(f"{name:14s} {cr.index[0].date()} .. {cr.index[-1].date()}  {len(cr):6d} days  "
              f"{cr['futcode'].nunique():4d} contracts held  {len(cal) - 1:4d} switches  "
              f"{len(g):3d} gaps  {len(o):3d} flags")

    daily = pd.DataFrame(rets).sort_index()
    daily.index.name = "date"
    monthly = monthly_from_daily(daily)
    daily.to_parquet(PROCESSED_DATA_DIR / "daily_returns.parquet")
    pd.DataFrame(held).sort_index().to_parquet(PROCESSED_DATA_DIR / "held_contract.parquet")
    pd.DataFrame(settle).sort_index().to_parquet(PROCESSED_DATA_DIR / "daily_settlement.parquet")
    pd.DataFrame(volume).sort_index().astype(float).to_parquet(PROCESSED_DATA_DIR / "daily_volume.parquet")
    pd.DataFrame(nearest).sort_index().to_parquet(PROCESSED_DATA_DIR / "nearest_settlement.parquet")
    monthly.to_parquet(PROCESSED_DATA_DIR / "monthly_returns.parquet")

    cover = monthly.notna().T.groupby(inst["AssetClass"]).sum().T
    cover["total"] = cover.sum(axis=1)
    cover.to_csv(PROCESSED_DATA_DIR / "coverage_by_month.csv")
    pd.concat(calendars).to_csv(INTERIM_DATA_DIR / "roll_calendar.csv", index=False)
    pd.concat(gaps).to_csv(INTERIM_DATA_DIR / "gap_log.csv", index=False)
    pd.concat(outliers).to_csv(INTERIM_DATA_DIR / "outlier_flags.csv")

    s = cfg["sample"]
    print(f"\n{daily.shape[1]} instruments, {daily.index[0].date()} .. {daily.index[-1].date()}")
    print("instruments with a monthly return at:")
    for d in (s["replication_start"], "1990-01-31", "1995-01-31", s["replication_end"],
              s["extension_start"], s["extension_end"]):
        d = pd.Timestamp(d) + pd.offsets.MonthEnd(0)
        if d in cover.index:
            print(f"  {d.date()}  " + "  ".join(f"{k}={int(v)}" for k, v in cover.loc[d].items()))


if __name__ == "__main__":
    main()
