# DDFM TSMOM — Step 3 with the paper's regressors, v4 — 2026-11-02

Bundles v8–v11 added the eq. (4) regressors. Lookups on Columbia's WRDS Datastream
(`scripts/00e`, `00f`) found the S&P 500 (`S&PCOMP`, 41620) and the S&P GSCI excess-return
index (`GSCIEXR`, comcode 1900) and established that MSCI World and the Barclays/Bloomberg
Aggregate are not in the licence (MSCI rows exist in the master with no data; no bond index
at all). Stand-ins: AQR's global equity market excess return (Betting-Against-Beta dataset,
MKT sheet, "Global") for MSCI World, and CRSP's 10-year Treasury index return less the
30-day bill (`crsp.mcti`) for the Aggregate. `make replicate` prints
`regressors for eq. (4): ['MKT', 'BOND', 'GSCI', 'SMB', 'HML', 'UMD']; MKT = AQR global market`.

## Numbers after the change (1985-01 .. 2009-12)

Unchanged by construction: TSMOM Sharpe 1.37, AQR correlation 0.91, Fig. 1, Fig. 2, Fig. 3,
Table 4, Table 5B/C, Table 6, Figs. 5–7.

**Table 2 Panel A** (alpha t-stats on the six regressors; paper's (12,1) = 6.61):
```
h     1     3     6     9     12    24    36    48
1   3.94  3.52  3.07  3.82  4.91  2.21  1.08  0.77
3   4.28  2.67  2.56  3.73  3.45  0.98 -0.07  0.14
6   3.55  3.18  3.81  4.20  2.99  1.11 -0.03  0.39
9   4.81  5.15  4.84  3.72  2.68  0.75 -0.26  0.28
12  5.89  4.94  3.53  2.69  1.76 -0.17 -0.70 -0.49
24  2.68  1.89  1.07  0.51 -0.04 -1.18 -1.25 -1.01
36  1.01  0.32 -0.59 -0.98 -1.13 -1.35 -1.09 -0.45
48  0.49 -0.03 -0.27 -0.31 -0.46 -0.75 -0.25  0.82
```
Same block of significance (k, h ≤ 12) and the same fade and sign change at long
horizons as the paper's Panel A. Panels B–E in `table2_<class>_t_alpha.csv`.

**Table 3**

| | ours | paper |
| --- | --- | --- |
| A monthly: alpha / t | 1.24% / 6.3 | 1.58% / 7.99 |
| A: MKT, SMB, HML (all insignificant) | 0.01, −0.07, −0.02 | 0.09, −0.05, −0.01 |
| A: UMD / t | 0.26 / 6.4 | 0.28 / 6.78 |
| A: R² | 13% | 14% |
| A quarterly: alpha / t / UMD / R² | 3.7% / 5.9 / 0.31 / 24% | 4.75% / 7.73 / 0.32 / 23% |
| B monthly: alpha / t | 0.80% / 4.0 | 1.09% / 5.40 |
| B: MKT, VAL, MOM everywhere | 0.05 (1.3), 0.48 (3.7), 1.19 (11.3) | 0.11 (2.67), 0.14 (2.02), 0.66 (9.74) |
| B: R² | 35% | 30% |
| B quarterly: alpha / t | 2.0% / 3.0 | 2.93% / 4.12 |
| C1 smile on MKT: MKT, MKT² | −0.14 (−2.1), 1.42 (2.9) | −0.01 (−0.17), 1.99 (3.88) |
| C1 smile on S&P 500 index: MKT, MKT² | −0.10 (−1.3), 1.60 (2.8) | — |

VME loadings exceed the paper's because AQR's published factors are scaled to a lower
volatility than the 2010 working-paper versions; compare t-stats and R².

**Table 5A, TSMOM-ALL on all five XSMOMs**: alpha 0.94%/month (t 5.4), R² 33%;
loadings CM 0.16 (7.4), EQ 0.04 (1.7), FI 0.02 (1.2), FX 0.04 (2.3), stocks (AQR MOM^SS)
0.28 (6.4). Paper: TSMOM keeps a significant alpha; stock momentum loads.

## For the differences table

- MKT = AQR global equity market (not MSCI World); BOND = CRSP 10-year Treasury index
  (not the Barclays Aggregate). Both because of the Datastream licence, both documented in
  README and `configs/config.defaults.yaml -> index_series`.
- S&P 500 and S&P GSCI (excess) are the paper's series, from Datastream on WRDS.
- VME "everywhere" factors are AQR's current published versions.

## Recommended next steps

1. Write-up: this note + `2026-11-01_ddfm-tsmom-step3_v1.md` + `2026-11-02_..._v3.md`
   carry every number and every difference.
2. Submission: README setup section for the professor, then zip or GitHub (Prof. Charles
   as collaborator).
3. Phase 2: `make extend` runs today on 2010–2026; costs, Huang tests, regime and roll
   sensitivity to follow.
