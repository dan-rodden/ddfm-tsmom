"""Step 0d: verify configs/cftc_codes.csv against the downloaded CFTC legacy files.

For every instrument prints the market names found under its CFTCCode and, separately, every
(name, code) pair whose name contains SearchKeyword, with first/last report dates.  Review by
hand and fix the code column where the two disagree (same pattern as 00b for Datastream).

Usage:  uv run scripts/00d_inspect_cftc.py      (after `make data`)
"""
import pandas as pd

from tsmom.config import load_config
from tsmom.paths import INTERIM_DATA_DIR, ROOT
from tsmom.positions import load_cot_raw


def main() -> None:
    cfg = load_config()
    codes = pd.read_csv(ROOT / cfg["cftc"]["codes"], dtype={"CFTCCode": str})
    raw = load_cot_raw()
    span = raw.groupby(["code", "market"])["date"].agg(["min", "max", "count"]).reset_index()
    rows = []
    for c in codes.itertuples():
        by_code = span[span["code"] == c.CFTCCode]
        by_name = span[span["market"].str.contains(c.SearchKeyword.split(" - ")[0], case=False, regex=False)]
        for src, df in (("code", by_code), ("keyword", by_name)):
            for r in df.itertuples():
                rows.append({"Instrument": c.Instrument, "match": src, "code": r.code, "market": r.market,
                             "first": r.min.date(), "last": r.max.date(), "weeks": r.count})
    out = pd.DataFrame(rows).drop_duplicates(["Instrument", "code", "market"])
    out.to_csv(INTERIM_DATA_DIR / "cftc_check.csv", index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
