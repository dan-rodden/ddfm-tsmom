# DDFM TSMOM — Step 3 flags (replication code), v0 — 2026-11-01

Step 2 ended with all 55 instruments built (1980-01 .. 2026-10; 28 instruments with a
monthly return in Jan-1985, 55 by Dec-2009). This note covers the Step 3 code
(`make replicate`), what it reproduces, and what to check in the output before writing it up.

## What was added

| file | role |
| --- | --- |
| `src/tsmom/features.py` | σ (EWMA com=60, ×261, sampled at month end), 12-month sign signal, 40%/σ positions, (k,h) overlap, diversified average, passive long, `r/σ_{t−1}` |
| `src/tsmom/models.py` | Fig. 1 pooled regressions (month-clustered SEs), factor alphas (OLS + Newey–West), (k,h) grid, smile regression |
| `src/tsmom/evaluation.py` | performance metrics (proposal §5), quarterly compounding, loaders for Ken French and AQR files |
| `src/tsmom/plotting.py` | Figs. 1–4 |
| `src/tsmom/pipeline.py` | `run_sample(start, end, ...)` — one driver for replication and extension |
| `scripts/03_replicate.py` | `make replicate` → `results/replication/{tables,figures}` |
| `tests/test_features.py`, `tests/test_models.py` | 14 tests on synthetic series with known answers |

README "Results map" now lists every paper exhibit → output file.

## Flags

1. **Table 2 / Table 3 factors are Ken French's, not the paper's.** MOP regress on MSCI
   World, S&P GSCI, a bond index, SMB, HML, UMD. We have MKT‑RF, SMB, HML, UMD (Ken
   French) and AQR's VAL/MOM everywhere; the Datastream index mnemonics in `config.yaml`
   (`datastream_indices`) are still unverified and not pulled. Alpha t-stats will differ
   somewhat from the paper's for that reason alone. `table2_kh_t_mean.csv` (no factors)
   is the cleanest like-for-like number against the paper's Sharpe pattern.
2. **Fig. 4 / Table 3 Panel C use S&P 500 futures as the market.** The paper uses the
   S&P 500 index. Our futures excess return is the natural futures-only choice; the
   Ken French MKT-RF version is written as a second Panel C row for comparison.
3. **Benchmark loaders have been tested only on fake files with AQR's expected layout.**
   If `make replicate` prints `[skip] AQR ...` or `[skip] Ken French ...`, the layout
   differs from what `evaluation.py` expects; the run still completes (those panels are
   just empty) — send me the first 25 rows of the workbook and I'll adjust the reader.
4. **σ needs 60 daily returns** (`universe_rules.min_daily_returns`) before it exists,
   and the entry rule needs 12 monthly returns. This is the proposal's rule, not the
   paper's; it removes the first ~3 months of each instrument from everything.
5. **Fig. 1 uses lags from before 1985.** The dependent variable is restricted to the
   sample window, the lagged regressor is not (a Jan-1985 observation at h=12 uses
   Jan-1984). The paper does the same implicitly by starting its data in 1965–1985.
6. **Fig. 3 rescales both lines to 10% ex-post volatility** (`FIG3_TARGET_VOL`), the
   paper's convention; the unscaled series are in `tsmom_returns.csv`.
7. **Expectation for the AQR check.** AQR's factors include the paper's MSCI/JPM backfill
   and cash-currency forwards; our correlation with `TSMOM` should be high (≳0.8) after
   the mid-1990s and lower before. Low correlation across the board would point to a
   timing or sign bug, not a data difference — tell me the `aqr_comparison.csv` numbers.
8. **Runtime.** Fig. 1 is 600 clustered regressions on a ~15k-row panel; expect a minute
   or two. Nothing else is slow.
9. **No cost model yet** (step 4), and `results/` is git-ignored like `data/`.

## Recommended next steps

1. `unzip` the step-3 bundle (command in chat), `uv run pytest -q` (expect 34 passed),
   then `make replicate`.
2. Paste the console block (performance table, Table 2 grid, AQR comparison) and attach
   `results/replication/figures/*.png`; I'll check them against the paper's numbers
   (TSMOM Sharpe ≈ 1.2–1.3 at 1985–2009 on the paper's data, Fig. 1 positive t-stats for
   h ≤ 12 and negative around 12–24 and beyond).
3. Decide the index regressors: either confirm the Datastream mnemonics / WRDS table so
   step 3 can pull MSCI World, GSCI and the bond index, or state in the write-up that
   Ken French factors replace them (my recommendation given the deadline).
4. Step 4: `scripts/04_extend.py` is one call to `run_sample` on 2010–2026 plus the
   transaction-cost layer (roll counts are already in `data/interim/roll_calendar.csv`).
