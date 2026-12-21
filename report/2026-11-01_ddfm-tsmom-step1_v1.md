# ddfm-tsmom — Step 1 (data acquisition) — flags and next steps

**Date:** 2026-11-01 · **Version:** v1 · **Step:** 1 of 4 (get data) · **Status:** universe resolved, `make data` running; Step 2 code delivered

This note lists everything from Step 1 that you should know about before Step 2 starts. Items marked **ACTION** need something from you; items marked **FLAG** are decisions or facts to carry into the write-up ("Differences vs. original" table, limitations) or to keep in mind.

---

## 1. Where things stand

| Piece | State |
| --- | --- |
| Repo skeleton (`repo_hierarchy.txt` layout, `src/tsmom/`, `configs/`, `scripts/`, `tests/`, `Makefile`) | Done, 8 offline tests pass |
| Environment | Done after pinning `wrds>=3.5`, `pandas 2.2.x`, `sqlalchemy 2.0.x` (see §3.1) |
| WRDS access (`~/.pgpass`, `configs/config.yaml` username) | Done |
| `configs/contrcodes.csv` | All 63 rows filled and verified with `make inspect` (§2.1) |
| Raw download (`make data`) | Running (started 17:44) |
| Benchmarks (AQR, Ken French) | Downloaded |
| Step 2 code (`src/tsmom/futures.py`, `scripts/02_build_dataset.py`, 6 synthetic-contract tests) | Delivered, 14 tests pass |

---

## 2. ACTION items (in order)

1. When `make data` finishes, open `data/interim/download_summary.csv`: every row should say `ok`. Send me any that don't.
2. **`make build`** (Step 2). It prints one line per instrument (date range, days, contracts held, gaps, outlier flags) and the instrument count by asset class at Jan-1985 / 1990 / 1995 / Dec-2009 / Jan-2010 / Mar-2026. Send the printout.
3. Look at `data/interim/outlier_flags.csv` — anything with `multiple` > 20 is worth a glance at the raw bars (a bad print vs. a real crash day such as 2020-04-20 crude).
4. Decide NZD / NOK / SEK (§3.2) and set `Status` in `instrumentconfig.csv`; rerun `make build` (fast, no WRDS).

### 2.1 Picks confirmed by `make inspect` (exchange ticker + currency columns)
| Instrument | Code | Confirmed by |
| --- | --- | --- |
| COCOA | 1980 | ticker `CC`, USD (ICE US; 1471 is London) |
| PLAT | 2074 | ticker `PL`, USD, prices from 1973 (NYMEX; 2976 is TOCOM) |
| SP500 | 3251 + 1381 | big contract `SP` ends 2021-09-17; e-mini `ES` added as segment 2 |
| GOLD | 2020 | `GC`, 1976– |
| US2 / US30 | 3377 / 3271 | one composite code each (148 / 204 quarterly contracts) |
| US5 | 334 + 452 | pit 1988–2016 + electronic 1998–2025 |
| US10 | 417 + 458 | pit 1982–2015 + electronic 1998–2025 |
| MIB | 1926 only | MIB30 (1994–2004) is not in WRDS; MIB starts 2004-03 |
| AUD | 1321 + 130 | pit `AD` ends 2015-07; 130 (`dsmnem BAU`, monthly) is **not confirmed as CME** — flag in write-up |

---

## 3. FLAGS — things that changed or that you should know

### 3.0 Two date facts from the inspect pass
- **The WRDS copy of the CME Group feed ends 2026-04-03** (CL, NG, HO, RB, ZC, ZS, ZW, LE, HE, SI, HG, PL, 6C, 6S, 6J, 6B, 6E), while ICE/Eurex/ASX/LIFFE run to 2026-10-27. `extension_end` is now **2026-03-31** so the out-of-sample window is balanced. Write "2010 – March 2026".
- **Pit series stop 2015-07-10**, not 2020: AUD 1321, NZD 1366, US10 417. That is why the composite codes matter and why AUD needs the flagged second series.

### 3.1 Environment
- The unpinned first `pyproject.toml` resolved to `wrds 3.1.6` + SQLAlchemy 1.4 + pandas 2.3, which breaks `raw_sql`. Now pinned exactly as in your `env/pyproject.toml`. Never loosen those three lines.
- `uv run` picks the nearest `pyproject.toml`. Your project sits at `~/fddm-tsmom/ddfm-tsmom/`; if the outer folder is also a uv project, always run from the inner one.

### 3.2 Universe decisions applied from the proposal (differ from my first draft)
- **No DEM→EUR splice**: EUR starts 1999 (CME euro FX composite, code 2683). Your Oct draft had kept the splice; the submitted proposal dropped it, so the code follows the proposal. One row restores it if you ever want it as a robustness variant.
- **Copper is COMEX** (code 2026), not LME. Datastream's COMEX copper starts **Oct 1985**, not 1977 as in the paper.
- **LME aluminium / nickel / zinc** exist as individual monthly prompts in Datastream (1993–). Status `if_available`; keep them, but they only start in 1993 (paper: 1979/1993/1991).
- **NOK/SEK** (CME) start **2002**. They add nothing to 1985–2001. Status `to_decide`.
- **NZD**: the only series is the CME pit contract, prices **1997-05 – 2015-07**. Status `to_decide`. Keeping it in-sample (1997–2009) is legitimate under "instruments enter and exit as data allows"; it simply leaves the panel in 2015.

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
| Copper | Jan-77 | Jul-88 | COMEX instead of LME (contract list says 1985, prices begin 1988-07-29) |
| SPI 200 | Jan-77 | May-00 | no All Ords SPI series in WRDS |
| Australia 3Y | Jan-92 | May-88 | earlier than the paper (no backfill needed) |
| Italy MIB | Jun-78 | Mar-04 | MIB30 not in WRDS |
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

### 3.5 Roll rule as implemented (Step 2)
`wrds_contract_info` does carry `firstnoticedate`, but it is populated only for Bund, Buxl and RBOB. The roll date is therefore **FND − 1 business day when present, else LTD − `RollOffsetDays`** (20–30 calendar days for physically delivered grains, softs, livestock, COMEX metals and US/Canada/UK bonds; 5 otherwise). Hold months come from `HoldRollCycle`; on each day the held contract is the eligible one with the nearest roll date; returns are settlement changes within one contract only (HW3 `continuous_returns`). Segments are pooled and a duplicated delivery month keeps the higher segment. All of this is in `src/tsmom/futures.py` with six synthetic-contract tests, including one that plants a +100 price gap between contracts and asserts it never appears in the return series.

Prices for coffee, cotton, corn, soybeans, soy oil, live cattle, lean hogs, sugar and JPY are in **cents** (`currunitcode = E-02`). Percent returns are unaffected; tick-size costs in Step 4 must use the scale.

### 3.6 Benchmarks still unverified
- AQR and Ken French URLs are in `config.yaml`; AQR occasionally moves files, so `download_benchmarks()` prints a warning instead of failing.
- MSCI World, S&P GSCI (excess), Bloomberg US Aggregate and S&P 500 index series: listed under `datastream_indices` with mnemonics **from memory, not checked**. Which WRDS table holds Datastream index series is an open question for Step 3.

### 3.7 Guideline check (Project_Guidelines.docx)
- "Clean data pipeline": satisfied by `scripts/01_get_data.py` + `src/tsmom/data.py` (idempotent, cached, no hand edits of raw data).
- "No lookahead bias": the roll rule is a fixed calendar known in advance (proposal §2); nothing in Step 1 uses future information.
- "Reproducibility": every pull is a function in `src/`, parameters in `config.yaml`, one-command rebuild via `make all`. The `make resolve → fill contrcodes.csv` step is manual by design; the filled CSV is committed, so a grader reruns from `make data`.

---

## 4. Recommended next steps

1. `make build`; send the printout and the Jan-1985 instrument counts. Expect roughly: commodities ~18, equities 3 (S&P, FTSE, nothing else yet), bonds 3–4, currencies 4–5.
2. Spot-check one instrument by eye: `data/interim/roll_calendar.csv` for CRUDE_W should show one held contract per calendar month with roll dates ~5 days before each LTD; for GOLD only G/J/M/Q/V/Z months.
3. **Step 3 (`03_replicate.py`)** — `features.py` (EWMA vol with com=60, 12-month signal, 40%/σ sizing, entry rule), `models.py` (pooled lag regressions with month-clustered SEs, TSMOM(k,h) grid, factor regressions), `evaluation.py` (Sharpe, drawdown, AQR correlation), `plotting.py` (Figs 1–4). Needs the Datastream index regressors (MSCI World, GSCI, US Agg) — the one open data question.
4. Start the "Differences vs. original" table in `report/` from §3.0–3.3; it only grows from here.
