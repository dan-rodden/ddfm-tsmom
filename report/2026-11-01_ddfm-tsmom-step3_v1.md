# DDFM TSMOM — Step 3 results (replication run), v1 — 2026-11-01

`make replicate` on the real data, 1985-01 .. 2009-12, 55 instruments, 300 months. The v0
note lists what the code does and the open flags; this note records the numbers.

## Headline numbers vs the paper

| | ours | MOP (2012) / AQR factor | note |
| --- | --- | --- | --- |
| Diversified TSMOM, ann. return / vol | 16.7% / 12.2% | — | 40%/σ sizing, equal-weighted |
| Diversified TSMOM Sharpe | **1.37** | AQR factor on the same months: **1.41** | paper reports ≈1.3 |
| Max drawdown (monthly) | −15.4% | — | 2009 give-back |
| Correlation with AQR TSMOM factor | **0.91** (all 300 months) | — | AQR's series includes index backfill and cash forwards |
| by class, corr with AQR / Sharpe ours vs AQR | CM 0.91 (1.03 vs 1.01), EQ 0.89 (0.65 vs 0.83), FI 0.89 (0.67 vs 0.71), FX 0.78 (0.72 vs 0.78) | | FX lowest: CME futures vs cash forwards, fewer currencies early |
| Passive long (same sizing), Sharpe | 0.91 | — | TSMOM beats it in every class except bonds (0.67 vs 0.73, the 1985-2009 bond bull market) |

## Table 2 — alpha t-stats net of Ken French MKT-RF, SMB, HML, UMD

```
h     1     3     6     9     12    24    36    48
k
1   3.98  3.61  3.26  4.06  5.18  2.48  1.43  1.15
3   4.31  2.89  2.81  4.01  3.75  1.30  0.30  0.52
6   3.78  3.47  4.08  4.49  3.39  1.55  0.44  0.88
9   5.18  5.47  5.14  4.11  3.13  1.25  0.34  0.87
12  6.34  5.34  3.96  3.17  2.27  0.40 -0.05  0.14
24  3.16  2.40  1.58  1.06  0.53 -0.50 -0.53 -0.28
36  1.60  0.90  0.06 -0.23 -0.37 -0.55 -0.20  0.46
48  1.27  0.79  0.54  0.52  0.37  0.15  0.66  1.55
```

Same shape as the paper's Table 2: significant for k ≤ 12 and h ≤ 12, peak at (12, 1),
insignificant once k or h reaches 24. Raw mean t-stats (no factors) are ~0.5 higher
(`table2_kh_t_mean.csv`); the paper's regressors are MSCI World / GSCI / bond index, ours
are the Ken French equity factors — state this in the write-up.

## Figures

- Fig. 1: t-stats positive at every lag 1–12 (peaks ≈3.7–4.0 at h=1 and h=12), negative
  through ~13–24, in both size and sign regressions. Per-class panels noisier; equities
  weakest (2 indices in 1985, 9 by 2000).
- Fig. 2: 54 of 55 instruments positive 12-1 Sharpe (natural gas −0.01, from 1990).
  Paper: 58 of 58.
- Fig. 3: at 10% ex-post vol, TSMOM ≈30× vs passive long ≈8× over 25 years.
- Fig. 4: convex in the S&P 500 futures quarterly return — the smile.

## Recommended next steps

1. Write-up of the reproduction (due): methods = README "Known differences" list + the
   roll rule; results = this note's tables and the four figures.
2. Step 4: `scripts/04_extend.py` = `run_sample` on 2010-01 .. 2026-03 plus the
   transaction-cost layer; sensitivity run with rolls ±5 days (`roll.sensitivity_shift_days`).
3. Optional, if time: pull MSCI World / GSCI / bond index from Datastream so Tables 2–3
   use the paper's regressors.
