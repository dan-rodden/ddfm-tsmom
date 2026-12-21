# ddfm-tsmom — Step 2 (build dataset) — flags and next steps

**Date:** 2026-11-01 · **Version:** v0 · **Step:** 2 of 4 (roll contracts into returns) · **Status:** done; 55 instruments, 1980-01 .. 2026-10

## 1. Where things stand

`make build` produces `data/processed/daily_returns.parquet` (date x 55 instruments), `monthly_returns.parquet`, `held_contract.parquet`, `coverage_by_month.csv`, plus `data/interim/roll_calendar.csv`, `gap_log.csv`, `outlier_flags.csv`. 20 tests pass.

| Date | bonds | commodities | currencies | equities | total |
| --- | --- | --- | --- | --- | --- |
| 1985-01 | 4 | 18 | 4 | 2 | 28 |
| 1990-01 | 8 | 20 | 5 | 4 | 37 |
| 1995-01 | 9 | 24 | 5 | 6 | 44 |
| 2009-12 | 13 | 24 | 9 | 9 | 55 |
| 2026-03 | 13 | 24 | 9 | 9 | 55 (CME feed ends 2026-04-03) |

## 2. FLAGS

### 2.1 The roll rule that shipped (after two detours)
The course's HW2/HW3 `continuous_returns()` rule, per instrument: liquid months from `HoldRollCycle`; a contract's bars kept to its roll date (FND − 1 business day where WRDS has it, else LTD − `RollOffsetDays`); returns within one contract; each day hold the eligible contract with the nearest roll date. Two detours were tried and reverted: a pysystemtrade-style explicit roll calendar (truncated series wherever the next contract started after the current one expired — big S&P → e-mini 1997, pit → electronic Treasuries 1998, IBEX 1992), and an open-interest screen (see 2.2). Write-up line: "roll logic follows the course convention; roll offsets per instrument follow pysystemtrade's config layout."

### 2.2 Open interest is not a usable screen on this data
Datastream stores a literal 0 for exchanges that do not publish OI: 88% of JGB bars, 54% of Canada 10Y, 58% of the CME AUD pit. The HW3 `oi > 0` test deleted JGB after 2014 and most of AUD. Dropped entirely; liquidity is the hold cycle. Put this in Differences vs. original / limitations.

### 2.3 Data repairs made in code (all documented in `futures.py`)
- `contrdate` is an `MMYY` integer, not a date (first build parsed it as a date and crashed).
- Duplicate (futcode, date) rows exist in WRDS; the last print is kept.
- `lasttrddate` is blank on the lean-hog and wheat composite series before ~2000; filled with the contract's last print (otherwise both started in 2005/2000).
- Two WRDS codes listing the same delivery month (US 5Y/10Y pit vs electronic, S&P big vs e-mini): the contract with more price bars is kept.

### 2.4 Series that end early / are thin
- US 5Y and 10Y electronic series end **2025-04-25** → those two leave the OOS panel 11 months early. A code `1398` ("10 YEAR TREASURY BOND", 1986–2027) may be a composite; untested.
- NZD ends 2015-07. NOK: 6 gaps, 6 outlier flags (thinnest series). SEK from 2002. All kept; S_t is reported monthly.
- SPI 200 from 2000-05, MIB from 2004-03, Bund/Bobl/Schatz from 1998-10, Buxl from 2005-09, CAC 1997-04, DAX 1990-11, IBEX 1992-02, AEX 1988-10, TOPIX 1988-09.

### 2.5 Outlier flags
`data/interim/outlier_flags.csv` lists every |daily move| > 10 x prior-day EWMA vol (37 across the universe). Proposal rule: review, never auto-drop. Worth 10 minutes before the presentation: anything with `multiple` > 20 is either a bad print or a famous day.

## 3. Recommended next steps
1. **Step 3, `make replicate`**: `features.py` (EWMA vol com=60 / 261 days, 12-month signal, 40%/σ sizing, 12-month + 60-day entry rule), `models.py` (Fig. 1 pooled lag regressions with month-clustered SEs; TSMOM(k,h) grid with the Jegadeesh–Titman overlap average; six-factor alphas), `evaluation.py`, `plotting.py`, writing to `results/replication/`.
2. Regressor data for Table 2/3 is the one open data item: MSCI World, S&P GSCI (excess), Bloomberg US Aggregate from Datastream on WRDS; SMB/HML/UMD/RF already downloaded from Ken French; AQR factors downloaded. Fig. 1, Fig. 2, Fig. 3 (vs. the diversified passive long) and Table 4 need none of these, so they come first.
3. Skim `outlier_flags.csv` (2.5).
