# DDFM TSMOM — Step 3 paper re-read and fidelity fixes, v3 — 2026-11-02

Dan asked for a front-to-back re-read of Moskowitz, Ooi and Pedersen (2012) against the
code, listing every methodological difference that is not one of the data decisions already
made in the proposal. Result: four places where the implementation had drifted from the
paper's text (all fixed in this bundle), plus a short list of declared choices that are
ours and should be stated in the write-up.

## Fixed in this bundle

| exhibit | paper | what we had | now |
| --- | --- | --- | --- |
| Table 1 | means / vols over each instrument's full history (1965–2009) | 1985–2009 window only | full history to the sample end (1980–2009 for us) |
| Fig. 3 | growth of $100, both portfolios at the same *ex ante* vol (40%/σ sizing), no ex-post rescaling | both rescaled to 10% ex-post vol | as the paper; the 10% version kept as `fig3_cumulative_10pct.png` |
| Table 3 Panel B | AQR "VAL Everywhere" and "MOM Everywhere" (stock selection + asset allocation combined) | VAL^AA / MOM^AA (asset-allocation half only) | VAL^EVERYWHERE / MOM^EVERYWHERE |
| Table 5A, individual-stock XSMOM | AMP's global stock-selection momentum | AQR's US-only column | MOM^SS |
| Table 6 | raw monthly return on raw 12-month return (coefficient 0.019 is in raw units); footnote 7 says raw ≈ scaled for them | raw only; our full-TSMOM t = 1.0 vs their 3.6 | raw table kept as the paper's; a second table divides every return variable by the instrument's ex ante vol (Section 3.1's GLS-like treatment) |

## Declared choices that are not literally the paper's (state these)

- XSMOM (Table 5A), the eq. (6)–(7) decomposition (Table 5B) and the event study (Fig. 6A)
  run on 40%-vol-scaled returns; the paper's text implies raw returns. The proposal
  appendix declared vol-scaled returns for Ω. A raw-return Fig. 6A is written to
  `fig6a_event_returns_raw.csv` for comparison.
- The pooled VAR (Fig. 7) has instrument fixed effects (proposal appendix); the paper
  pools with common coefficients and does not mention intercepts.
- Entry rule (12 monthly and 60 daily returns before an instrument counts) and the CFTC
  release-date alignment are the proposal's.
- Newey–West t-stats for the (k,h) grid are reported beside the OLS ones; the paper does
  not say which it uses.

## Verified line by line against the paper (no change)

EWMA vol (eq. 1: com 60, ×261, about the EWMA mean, σ at t−1 applied to month t); Fig. 1
regressions eqs. (2)–(3) pooled with month-clustered SEs, lags 1–60, Panel C by class;
Table 2 Jegadeesh–Titman overlap (no overlapping observations), 1/σ sizing each month;
eq. (5) 40%/σ_t with the 1/S_t average; Fig. 2 Sharpe 1985–2009 and the alpha-vs-passive-
long test; Table 3 monthly and non-overlapping quarterly rows; Panel C smile (market and
market²) and the TED / VIX / sentiment rows with top-20% dummies; Table 4 Panels A–B
construction; Fig. 5 de-meaning per instrument; Fig. 6 window −12..+36 and normalisation at
the event; VAR(24) bivariate, pooled, Cholesky with the return first, one-s.d. shock; Table 6
regressor set including the two interactions; spot change from the nearest contract less
the risk-free rate, roll = futures − spot.

## Still data decisions (unchanged, in the README differences table)

Futures-only universe with later starts; Ken French MKT-RF instead of MSCI World, and no
GSCI / bond index in Tables 2–3; S&P 500 futures in place of the index in Fig. 4 / Table 3C
row 1; CME currency futures (no cross pairs); no duration rescaling; course roll rule;
Credit Suisse hedge-fund indexes unavailable.

## Recommended next steps

1. `unzip` v7, `make replicate`; paste the console and
   `cat results/replication/tables/table6_predictors_scaled.csv`; attach
   `fig3_cumulative.png` and `fig7_impulse_responses.png`.
2. Write-up: the differences in this note plus the README table are the "Differences vs.
   original" section; the step-3 v1 note has the headline numbers.
