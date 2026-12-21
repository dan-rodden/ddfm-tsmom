"""Step 2a (diagnostic, offline): what each filter removes, per instrument, from the cached bars.

Run after make data; prints one row per instrument and writes data/interim/bar_diagnostics.csv:
  bars            raw rows in data/raw/datastream/prices_<code>.parquet (all segments)
  no_settle       rows with a null settlement
  oi_null         rows with no open-interest value at all
  oi_zero         rows reporting zero OI (why OI is not used as a screen: see futures.clean_bars)
  first/last      first and last bar with a settlement
  first_oi        first bar with a positive OI
Neither OI column affects the build; they document why OI is not a usable screen here.

Usage:  uv run scripts/02a_diagnose_bars.py
"""
import pandas as pd

from tsmom.config import load_contrcodes, load_instrument_config
from tsmom.data import prices_path
from tsmom.paths import INTERIM_DATA_DIR


def main() -> None:
    codes = load_contrcodes().dropna(subset=["ContrCode"])
    rows = []
    for name in load_instrument_config().index:
        frames = [pd.read_parquet(prices_path(int(c))) for c in codes.loc[codes["Instrument"] == name, "ContrCode"]
                  if prices_path(int(c)).exists()]
        if not frames:
            continue
        px = pd.concat(frames, ignore_index=True)
        has_px = px["settlement"].notna()
        oi = px["oi"] if "oi" in px else pd.Series(pd.NA, index=px.index)
        rows.append({"Instrument": name, "bars": len(px), "no_settle": int((~has_px).sum()),
                     "oi_null": int(oi.isna().sum()), "oi_zero": int((oi.fillna(1) <= 0).sum()),
                     "first": px.loc[has_px, "date"].min(), "last": px.loc[has_px, "date"].max(),
                     "first_oi": px.loc[oi.fillna(0) > 0, "date"].min()})
    out = pd.DataFrame(rows).set_index("Instrument")
    out["oi_null_share"] = (out["oi_null"] / out["bars"]).round(3)
    pd.set_option("display.width", 200)
    print(out.to_string())
    INTERIM_DATA_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(INTERIM_DATA_DIR / "bar_diagnostics.csv")


if __name__ == "__main__":
    main()
