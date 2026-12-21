"""Checkpoint 1 audit: read the Checkpoint 1 submission and write the files the comparison rests on.

  configs/checkpoint1_baseline_files.csv   every file of the submission with its size, Git blob hash and SHA-256
  configs/checkpoint1_reference.csv        its statistics, each with where it comes from and how it is explained
  configs/checkpoint1_baseline_archives.csv  the ZIP file(s) it was delivered as: size, SHA-256, file count, dates

Not part of `make reproduce`: it needs the Checkpoint 1 tree (kept outside this repository) and,
for the roll and data diagnostics, the built data of both versions.  Run it once when the
baseline or the final build changes; `make presentation` then writes the comparison.

Usage:  uv run scripts/09_checkpoint1_audit.py <folder of the unzipped Checkpoint 1 submission> [<submission.zip> ...]
"""
import sys
from pathlib import Path

import pandas as pd

from tsmom import audit
from tsmom import evaluation as ev
from tsmom.paths import CONFIG_DIR, PROCESSED_DATA_DIR, RAW_BENCHMARKS_DIR

T = "results/replication/tables/"
REPORTED = "read from the Checkpoint 1 result file"
COMPUTED = "computed for this audit from the Checkpoint 1 submission's own files, with the final build's definition"
NOT_ISOLATED = "Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time."
SAME_CODE = "The regression code and the benchmark stand-ins are the same in both builds, so the change comes from the return series. " + NOT_ISOLATED


def main(cp1: Path, archives: list[Path]) -> None:
    files = audit.baseline_files(cp1)
    files.to_csv(CONFIG_DIR / "checkpoint1_baseline_files.csv", index=False)
    if archives:
        pd.DataFrame([audit.archive_record(a, files) for a in archives]).to_csv(CONFIG_DIR / "checkpoint1_baseline_archives.csv", index=False)

    read = lambda name, **kw: pd.read_csv(cp1 / T / name, float_precision="round_trip", **kw)
    perf, aqr = read("performance_summary.csv", index_col=0), read("aqr_comparison.csv").set_index("series")
    t3 = read("table3_factor_regressions.csv")
    t3a = t3[t3["panel"].str.startswith("A") & (t3["freq"] == "monthly") & (t3["strategy"].isna() | (t3["strategy"] == "TSMOM_ALL"))].iloc[0]
    tests = read("fig2_instrument_tests.csv", index_col=0)
    series = read("tsmom_returns.csv", index_col=0, parse_dates=True)["TSMOM_ALL"].dropna()
    original = ev.load_aqr_tsmom(RAW_BENCHMARKS_DIR / "Time-Series-Momentum-Original-Paper-Data.xlsx")["TSMOM"]
    both = pd.concat({"ours": series, "aqr": original}, axis=1).dropna().loc["1985":"2009"]
    worst = tests["sharpe"].idxmin()
    tables = sorted(p.name for p in (cp1 / T).glob("*.csv"))

    dates = audit.wrds_contract_dates()
    common = list(pd.read_parquet(PROCESSED_DATA_DIR / "daily_returns.parquet").columns)
    d1 = audit.build_diagnostics(cp1 / "data" / "processed", dates, common=common)
    d2 = audit.build_diagnostics(PROCESSED_DATA_DIR, dates, common=common)
    n1 = audit.build_diagnostics(cp1 / "data" / "processed", dates, end="2024-12-31", common=common)
    n2 = audit.build_diagnostics(PROCESSED_DATA_DIR, dates, end="2024-12-31", common=common)

    P, D = T + "performance_summary.csv", "data/processed/held_contract.parquet, daily_returns.parquet, monthly_returns.parquet"
    rows = [  # key, metric, Checkpoint 1 value, units, source in the submission, basis, final value where no result file holds it, explanation
        ("instruments", "Instruments in the universe", len(tests), "count", T + "fig2_instrument_tests.csv (rows)", REPORTED, "",
         "The Norwegian krone is excluded in the final build (bars dated before their contract, a different price scale, three one-day returns of -99.9%)."),
        ("tsmom_sharpe", "TSMOM gross Sharpe ratio, 1985-2009", perf.loc["TSMOM_ALL", "sharpe"], "ratio", P, REPORTED, "", NOT_ISOLATED),
        ("tsmom_ann_return", "TSMOM gross annualised return", perf.loc["TSMOM_ALL", "ann_return"], "decimal", P, REPORTED, "", NOT_ISOLATED),
        ("tsmom_ann_vol", "TSMOM annualised volatility", perf.loc["TSMOM_ALL", "ann_vol"], "decimal", P, REPORTED, "", NOT_ISOLATED),
        ("tsmom_max_drawdown", "TSMOM maximum drawdown", perf.loc["TSMOM_ALL", "max_drawdown"], "decimal", P, REPORTED, "",
         "The final build measures drawdown from wealth of 1 before the first month; on this series both definitions give the same number at Checkpoint 1 "
         "(see the next row). " + NOT_ISOLATED),
        ("tsmom_max_drawdown_final_definition", "TSMOM maximum drawdown, Checkpoint 1 series under the final definition", ev.drawdowns(series.loc["1985":"2009"]).min(),
         "decimal", T + "tsmom_returns.csv (TSMOM_ALL)", COMPUTED, "", "Shown to confirm the two drawdown definitions agree on the Checkpoint 1 series."),
        ("passive_sharpe", "Passive long gross Sharpe ratio", perf.loc["LONG_ALL", "sharpe"], "ratio", P, REPORTED, "", NOT_ISOLATED),
        *[(f"sharpe_{c}", f"TSMOM gross Sharpe ratio, {label}", perf.loc[f"TSMOM_{c}", "sharpe"], "ratio", P, REPORTED, "", NOT_ISOLATED)
          for c, label in (("commodity", "commodities"), ("equity", "equity indices"), ("bond", "government bonds"), ("currency", "currencies"))],
        ("aqr_updated_corr", "Monthly correlation with AQR's updated TSMOM factor", aqr.loc["ALL", "corr"], "correlation", T + "aqr_comparison.csv", REPORTED, "",
         "Same benchmark file in both builds (AQR's monthly-updated factor). " + NOT_ISOLATED),
        ("aqr_original_corr", "Monthly correlation with AQR's original paper data", both["ours"].corr(both["aqr"]), "correlation", T + "tsmom_returns.csv (TSMOM_ALL)", COMPUTED, "",
         "Checkpoint 1 did not compare with this file; the value is the correlation of its saved monthly series with it. " + NOT_ISOLATED),
        ("table2_12_1_t", "Table 2 Panel A, (12,1) alpha t-statistic", read("table2_ALL_t_alpha.csv", index_col=0).loc[12, "1"], "t-statistic", T + "table2_ALL_t_alpha.csv", REPORTED, "", SAME_CODE),
        ("table3a_alpha", "Table 3 Panel A, monthly alpha", t3a["alpha"], "decimal per month", T + "table3_factor_regressions.csv", REPORTED, "", SAME_CODE),
        ("table3a_t_alpha", "Table 3 Panel A, alpha t-statistic", t3a["t_alpha"], "t-statistic", T + "table3_factor_regressions.csv", REPORTED, "", SAME_CODE),
        ("table3a_umd", "Table 3 Panel A, UMD loading", t3a["b_UMD"], "coefficient", T + "table3_factor_regressions.csv", REPORTED, "", SAME_CODE),
        ("table3a_r2", "Table 3 Panel A, R-squared", t3a["r2"], "decimal", T + "table3_factor_regressions.csv", REPORTED, "", SAME_CODE),
        ("fig2_positive", "Instruments with a positive Sharpe ratio", int((tests["sharpe"] > 0).sum()), "count", T + "fig2_instrument_tests.csv", REPORTED, "",
         (f"At Checkpoint 1 one instrument of 55 was not positive ({worst}, Sharpe ratio {tests.loc[worst, 'sharpe']:.4f}) and the krone, since excluded, was positive. "
         f"In the final build all 54 are positive; the smallest is {worst} (see the next row).")),
        ("fig2_lowest_sharpe", f"Lowest instrument Sharpe ratio ({worst})", tests["sharpe"].min(), "ratio", T + "fig2_instrument_tests.csv", REPORTED, "",
         "The count of positive Sharpe ratios rests on this instrument, whose final Sharpe ratio is zero to four decimals."),
        ("fig2_significant", "Instruments with a Sharpe ratio significant at 5%", int((tests["t_mean"] > 1.96).sum()), "count", T + "fig2_instrument_tests.csv", REPORTED, "",
         ("Soybean meal and LME nickel were above 1.96 at Checkpoint 1 (t = 2.17 and 1.98) and are below it in the final build; the same 25 others are significant in both. "
         "Which correction moved them was not isolated.")),
        ("return_days", "Instrument-days with a return, the 54 final instruments", d1["return_days"], "count", D, COMPUTED, d2["return_days"],
         "Counted on both builds with src/tsmom/audit.py. Returns from substituted or out-of-schedule contracts are no longer produced; the count by cause is in the development notes, not re-derived here."),
        ("instrument_months", "Instrument-months with a return, the 54 final instruments", d1["instrument_months"], "count", D, COMPUTED, d2["instrument_months"], "Counted on both builds with src/tsmom/audit.py."),
        ("rolls", "Contract rolls, the 54 final instruments", d1["rolls"], "count", D, COMPUTED, d2["rolls"], "A roll is two consecutive returns of an instrument from different contracts."),
        ("rolls_backward", "Rolls back to an earlier delivery month", d1["rolls_backward"], "count", D, COMPUTED, d2["rolls_backward"],
         "At Checkpoint 1 each day's return came from the eligible contract with the nearest roll date that had a price change that day; the final build follows a fixed schedule."),
        ("one_day_substitutions", "One-day substitutions of another delivery month", d1["one_day_substitutions"], "count", D, COMPUTED, d2["one_day_substitutions"],
         "A contract that supplies one return between two returns of the same other contract. The final build never substitutes another delivery month."),
        ("rolls_over_12_months", "Rolls to a contract more than 12 delivery months later", d1["rolls_over_12_months"], "count", D, COMPUTED, d2["rolls_over_12_months"],
         "The one remaining case is Brent, across the gap in the vendor data (June 1998 contract to November 2003 contract)."),
        ("returns_at_or_below_minus_50pct", "Daily returns at or below -50%, all instruments of each build", d1["returns_at_or_below_minus_50pct"], "count", D, COMPUTED,
         d2["returns_at_or_below_minus_50pct"], "The three at Checkpoint 1 are the krone's; it is excluded in the final build."),
        ("contracts_on_first_notice", "Contracts held on or after first notice day, 1985-2024", n1["contracts_held_on_or_after_first_notice"], "count", D, COMPUTED,
         n2["contracts_held_on_or_after_first_notice"],
         "Zero in both builds. An intermediate build of 14 December 2026 (one-business-day buffer, forward-only rule) had 25; the three-business-day buffer removed them."),
        ("contracts_past_last_trading_day", "Contracts earning a return after their WRDS last trading day, 1985-2024", n1["contracts_held_past_wrds_last_trading_day"], "count", D, COMPUTED,
         n2["contracts_held_past_wrds_last_trading_day"], "Zero in both builds."),
        ("rolls_uncaptured_move", "Rolls with a move not captured, 1985-2009", "", "count", "unavailable", "unavailable: not measured at Checkpoint 1", "",
         "The final build lists every such roll with its cause in report/roll_gaps.csv. No comparable Checkpoint 1 figure exists."),
        ("result_tables", "CSV files in results/replication/tables", len(tables), "count", "results/replication/tables", REPORTED, "", "Five stale files removed and Fig. 7 written as three files instead of one (52 - 5 + 2 = 49)."),
        ("stale_tables", "table2_kh_*.csv files no longer written by the code", len([t for t in tables if t.startswith("table2_kh_")]), "count", "results/replication/tables", REPORTED, "",
         "Deleted. None is in the final working, submission or results ZIP."),
        ("test_files", "Test files (tests/test_*.py)", len(list((cp1 / "tests").glob("test_*.py"))), "count", "tests/", REPORTED, "", "The submission has no tests/ folder."),
        ("test_functions", "Test functions (def test_ in tests/)", sum(p.read_text().count("\ndef test_") for p in (cp1 / "tests").glob("test_*.py")), "count", "tests/", REPORTED, "",
         "pytest runs more cases than functions because some tests are parametrised."),
        ("verification_checks", "Checks in scripts/05_verify.py", 2, "count", "scripts/05_verify.py", REPORTED, "",
         "The Checkpoint 1 script compared two file counts with expected minimums and printed five numbers without testing them."),
    ]
    out = pd.DataFrame(rows, columns=["key", "metric", "checkpoint1_value", "units", "source_in_checkpoint1", "basis", "final_value", "explanation"])
    out.to_csv(CONFIG_DIR / "checkpoint1_reference.csv", index=False)
    print(f"{len(files)} baseline files, {len(out)} reference rows written to {CONFIG_DIR}")
    print(out[["key", "checkpoint1_value", "final_value"]].to_string(index=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), [Path(a).resolve() for a in sys.argv[2:]])
