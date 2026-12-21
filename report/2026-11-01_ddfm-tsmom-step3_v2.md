# DDFM TSMOM — Step 3 complete exhibit coverage, v2 — 2026-11-01

Dan asked for every table and figure in the paper. This bundle adds everything that can be
built from data we already have, plus downloaders and code for the exhibits that need
outside data. Status per exhibit after this bundle:

| exhibit | status | depends on |
| --- | --- | --- |
| Table 1 cols 1–3 | done | — |
| Table 1 cols 4–5 (net speculator mean / std) | code done | CFTC files (`make data`) |
| Fig. 1 A/B/C | done | — |
| Fig. 2 top | done | — |
| Fig. 2 bottom (illiquidity) | code done | rerun `make build` (writes daily_volume.parquet) |
| Sec. 4.1 claims (52/58 significant, 90% positive alpha vs long) | code done | — |
| Fig. 3, Fig. 4 | done | — |
| Table 2 Panels A–E | code done | — (regressors: Ken French; MSCI/GSCI/Agg pending) |
| Table 3 A, B monthly + quarterly | code done | AQR VME file parsed |
| Table 3 C row 1 (smile) | done | — |
| Table 3 C rows 2–5 (TED, VIX, sentiment) | code done | FRED + Wurgler downloads (`make data`) |
| Table 4 A, B | code done | — |
| Table 5 A, B, C | code done | — (Credit Suisse hedge-fund rows: not available) |
| Table 6 | code done | CFTC files + rerun `make build` (nearest_settlement.parquet) |
| Fig. 5, Fig. 6B, Fig. 7 | code done | CFTC files (+ `make build` for Fig. 7 B/C) |
| Fig. 6A | code done | — |

"code done" = runs end to end on synthetic data in my sandbox; the first run on the real
data is yours.

## Flags

0. **New config sections** (`state_variables`, `cftc`, `illiquidity_snapshot`) live in
   `configs/config.defaults.yaml`, which ships with every bundle; `load_config` fills any
   section missing from your `config.yaml` from it, so your file (with the WRDS username)
   needs no edit. If you want to change a default, copy the section into config.yaml.
1. **Order of commands matters**: `make data` (new downloads only, WRDS part skips what is
   present), `make build` (adds three parquet panels), `make replicate`.
2. **CFTC codes are from memory** (`configs/cftc_codes.csv`). Run `make inspect-cftc` after
   `make data` and look for an instrument whose `code` rows and `keyword` rows disagree;
   fix the code column by hand. Unleaded → RBOB changed code in 2006 (111651 → 111659);
   the file carries RBOB only, so unleaded-era positions are missing unless you add a
   second row. Live hogs → lean hogs share 054642.
3. **Downloads may fail** (FRED, NYU, CFTC are new hosts for this pipeline). Each prints
   `FAILED` and the replication still runs; the dependent exhibits are skipped with a
   `[skip]` line. Tell me which failed and I'll give you the manual download path.
4. **Table 2–3 regressors**: still Ken French (MKT-RF, SMB, HML, UMD) rather than MSCI
   World / GSCI / bond index. `scripts/00c_find_datastream_indices.py` lists the WRDS
   Datastream libraries and index-looking tables so we can find them; paste its output.
5. **Table 5 scale**: XSMOM and the decomposition use returns scaled to 40% ex-ante vol
   (same units as TSMOM), with pairwise-complete moments (proposal appendix: "volatility-
   scaled returns"). The paper does not state its scale; compare the relative sizes of
   the auto / cross / mean pieces, not the levels.
6. **Table 6 / Fig. 7 units**: returns are raw monthly excess returns (paper's
   coefficients ~0.02 are on raw returns); positions are shares of open interest. The VAR
   has instrument fixed effects (proposal appendix) and 24 lags; it needs ~290 months × ~25
   instruments, so it only runs on the replication window with CFTC coverage from 1986.
7. **Sentiment**: the Wurgler workbook ends in 2018, so the extension's Table 3C sentiment
   rows stop there.
8. **Tests**: expect 38 (34 before + 4 for the stretch helpers).

## Recommended next steps

1. `unzip` the v2 bundle; `uv run pytest -q`; `make data`; `make inspect-cftc` (fix codes if
   needed); `make build`; `make replicate`. Paste the console block and attach the new
   figures (fig2_illiquidity, fig5, fig6, fig7).
2. Run `uv run scripts/00c_find_datastream_indices.py` and paste the output so Tables 2–3
   can use the paper's regressors.
3. Step 4 (`make extend`) is one call to `run_sample` on 2010–2026 plus transaction costs.
