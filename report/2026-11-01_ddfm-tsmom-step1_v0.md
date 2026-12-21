# ddfm-tsmom — Step 1 (data acquisition) — flags and next steps

**Date:** 2026-11-01 · **Version:** v0 · **Step:** 1 of 4 (get data) · **Status:** code done, WRDS pulls in progress

This note lists everything from Step 1 that you should know about before Step 2 starts. Items marked **ACTION** need something from you; items marked **FLAG** are decisions or facts to carry into the write-up ("Differences vs. original" table, limitations) or to keep in mind.

---

## 1. Where things stand

| Piece | State |
| --- | --- |
| Repo skeleton (`repo_hierarchy.txt` layout, `src/tsmom/`, `configs/`, `scripts/`, `tests/`, `Makefile`) | Done, 8 offline tests pass |
| Environment | Done after pinning `wrds>=3.5`, `pandas 2.2.x`, `sqlalchemy 2.0.x` (see §3.1) |
| WRDS access (`~/.pgpass`, `configs/config.yaml` username) | Done |
| `configs/contrcodes.csv` | 55 of 60 rows filled; 5 blank; ~6 picks need confirmation (§2) |
| Raw download (`make data`) | Not run yet |
| Benchmarks (AQR, Ken French) | Not run yet (part of `make data`) |

---

## 2. ACTION items (in order)

1. **`make resolve`** — searches only the 5 rows still blank: GOLD, US2, US5, US30, MIB segment 1. Paste the printout back.
2. **`make inspect`** — writes `data/interim/contrcode_check.csv` with every column WRDS holds for one contract per picked code. Send that file. It settles the four ambiguous picks:

   | Instrument | Picked | Alternative | What decides it |
   | --- | --- | --- | --- |
   | COCOA | 1980 | 1471 | currency USD (ICE US) vs GBP (London) |
   | PLAT | 2074 | 2976 | currency USD (NYMEX) vs JPY (TOCOM) |
   | SP500 | 3251 | 1382 | which one is the full-history big contract |
   | AUD seg 2 | 130 | 3909 | 262 contracts in 23 yrs is monthly — may not be CME |

   Also check NOK 1367 vs 252 and SEK 1377 vs 255 (same monthly-vs-quarterly question).
3. **`make data`** — only after 1–2. First run takes a while (60 products back to 1980). Use `caffeinate -i make data`.
4. **`git init && git add -A && git status`** — confirm `data/` and `results/` are absent, then commit.

---

## 3. FLAGS — things that changed or that you should know

### 3.1 Environment
- The unpinned first `pyproject.toml` resolved to `wrds 3.1.6` + SQLAlchemy 1.4 + pandas 2.3, which breaks `raw_sql`. Now pinned exactly as in your `env/pyproject.toml`. Never loosen those three lines.
- `uv run` picks the nearest `pyproject.toml`. Your project sits at `~/fddm-tsmom/ddfm-tsmom/`; if the outer folder is also a uv project, always run from the inner one.

### 3.2 Universe decisions applied from the proposal (differ from my first draft)
- **No DEM→EUR splice**: EUR starts 1999 (CME euro FX composite, code 2683). Your Oct draft had kept the splice; the submitted proposal dropped it, so the code follows the proposal. One row restores it if you ever want it as a robustness variant.
- **Copper is COMEX** (code 2026), not LME. Datastream's COMEX copper starts **Oct 1985**, not 1977 as in the paper.
- **LME aluminium / nickel / zinc** exist as individual monthly prompts in Datastream (1993–). Status `if_available`; keep them, but they only start in 1993 (paper: 1979/1993/1991).
- **NOK/SEK** (CME) start **2002**. They add nothing to 1985–2001. Status `to_decide`.
- **NZD**: the only series found is the CME pit contract, **1997–2015**. No post-2015 series matched. Likely drop, or keep as a 1997–2015-only instrument and say so.

### 3.3 Series that start later than the paper's Table 1 (futures-only rule)
Carry these into the "Differences vs. original" table and the S_t-by-month chart:

| Instrument | Paper start | Datastream start | Reason |
| --- | --- | --- | --- |
| CAC 40 | Jan-75 | 1997 | MSCI backfill in paper; Datastream has no MATIF 1988–97 series under "cac" |
| DAX | Jan-75 | 1990 | backfill |
| AEX | Jan-75 | 1988 | backfill |
| IBEX 35 | Jan-80 | 1992 | backfill |
| TOPIX | Jul-76 | 1988 | backfill |
| Euro-Bund | Dec-79 | 1998 | backfill; LIFFE Bund 1988–98 not found by keyword "bund" (try "german government bond" in `make resolve --all`) |
| Euro-Buxl | Dec-98 | 2005 | delisted/relaunched; gap documented |
| Canada 10Y | Dec-84 | 1989 | backfill |
| Copper | Jan-77 | Oct-85 | COMEX instead of LME |
| LME Al / Ni / Zn | 1979 / 1993 / 1991 | 1993 | Datastream coverage |

In **January 1985** the equity sleeve is S&P 500 + FTSE 100 + SPI only, and the bond sleeve is Gilt, US 10Y, Australia 10Y + 3Y (1986). Say this up front in the presentation; the 1985–90 numbers will not match the paper.

### 3.4 Split series (one product, two WRDS codes)
Datastream keeps the pit and electronic versions of some contracts under different codes with overlapping dates. Entered as two segments; Step 2 will union the contracts and, where the same delivery month appears in both, keep the higher segment:

- US 10Y note: 417 (pit, 1982–2016) + 458 (electronic, 1998–2025). **Expect the same for US 2Y/5Y/30Y** when you rerun `make resolve`.
- Brent: 2640 (1980–2004) + 1575 (2003–).
- Gasoil: 1582 (1979–2007) + 1576 (1985–).
- JGB: 1568 (TSE, 1987–2015) + 2359 (OSE, 2005–).
- AUD: 1321 (pit, 1987–2020) + 130 (2005–, to confirm).

Contract renames that Datastream carried under **one** code (no splice needed): heating oil→ULSD (2029), gasoil→low-sulphur (1576), S&P/MIB→FTSE MIB (1926), live→lean hogs (2676 composite from 1973), TSE→OSE TOPIX (1405), All Ords SPI→SPI 200 (4, from 1997; no pre-1997 All Ords series found).

### 3.5 Roll rule vs. the proposal
Proposal §2 says "before first notice day for physically delivered contracts"; §3.4 says "roll 5 days before expiry". WRDS has `lasttrddate` but no first-notice field, so `rollconfig.csv` approximates FND with larger `RollOffsetDays` (20–30 calendar days) for grains, softs, livestock, COMEX metals and US/Canada/UK bonds, and 5 for everything else. State this as the implementation of §2, with ±5-day sensitivity from §6.

### 3.6 Benchmarks still unverified
- AQR and Ken French URLs are in `config.yaml`; AQR occasionally moves files, so `download_benchmarks()` prints a warning instead of failing.
- MSCI World, S&P GSCI (excess), Bloomberg US Aggregate and S&P 500 index series: listed under `datastream_indices` with mnemonics **from memory, not checked**. Which WRDS table holds Datastream index series is an open question for Step 3.

### 3.7 Guideline check (Project_Guidelines.docx)
- "Clean data pipeline": satisfied by `scripts/01_get_data.py` + `src/tsmom/data.py` (idempotent, cached, no hand edits of raw data).
- "No lookahead bias": the roll rule is a fixed calendar known in advance (proposal §2); nothing in Step 1 uses future information.
- "Reproducibility": every pull is a function in `src/`, parameters in `config.yaml`, one-command rebuild via `make all`. The `make resolve → fill contrcodes.csv` step is manual by design; the filled CSV is committed, so a grader reruns from `make data`.

---

## 4. Recommended next steps

1. Finish the three ACTION commands above and send `contrcode_check.csv` + the resolve printout for the 5 blank rows.
2. While `make data` runs, read `data/interim/download_summary.csv` when it lands: any `no price rows` line means a wrong code.
3. **Step 2 (`02_build_dataset.py`)** — I will write it against the real column layout from `contrcode_check.csv`: liquid months from `HoldRollCycle`, roll `RollOffsetDays` before `lasttrddate`, returns within one contract only (HW3 `continuous_returns` pattern), segment union, 12-month/60-day entry rule, outlier flags, gap log, output `data/processed/daily_returns.parquet` + `monthly_returns.parquet` + `coverage_by_month.csv`.
4. Decide NZD (drop vs. 1997–2015 only) and NOK/SEK (keep as 2002– instruments) once you see their bar counts; record the decision in `instrumentconfig.csv` `Status`.
5. Start the "Differences vs. original" table in `report/` now from §3.2–3.4; it only grows from here.
