# Time Series Momentum — reproduction and extension of Moskowitz, Ooi & Pedersen (2012)

IEOR E4576, Columbia, Fall 2026.

**Team:** Daniel Rodden (dr3471) and Zoey Fan (zf3419)

**Start here:** [Repository guide (PDF, 6 pages)](report/TSMOM_Repository_Guide.pdf) ·
[Final slides (PowerPoint)](report/Time_Series_Momentum_Replication_and_Extension.pptx)

The guide states the headline results on its first page, sets each figure of the paper beside
ours with its journal page, and says what to run. A separate
[appendix](report/TSMOM_Repository_Guide_Appendix.pdf) is for reference: all 36 charts, all 682
published values beside ours, and every number in the slides traced to a result file. Git
ignores `data/` and `results/`, so these files carry the results in a clone.

**To run it:** `uv sync --extra dev`, `make data` (one WRDS login, about 30 minutes), then
`make reproduce` (about three minutes). The steps are in "Run the project".

Key documents:

- Companion tables of the guide, all in `report/`:
  [every number in the slides](report/deck_number_trace.csv) (544 numbers; source file, row,
  column, unrounded value), [the points of the deck's charts](report/deck_chart_data.csv),
  [every chart](report/chart_inventory.csv) (path, script, data, period, slide, page of the
  paper), [the values behind the slides](report/slide_values.csv), the
  [dashboard](report/dashboard.html) and [pictures of the slides](report/slides/).

- [Paper versus replication](report/paper_vs_replication.md): every published number of
  Figure 2 and Tables 2 to 5 (and Table 6) of Moskowitz, Ooi and Pedersen (2012) beside ours
  ([CSV](report/paper_vs_replication.csv)).
- [From Checkpoint 1 to the final submission](report/checkpoint1_evolution.md): what changed
  since the graded midterm submission, by category, with a before-and-after table
  ([file inventory](report/checkpoint1_file_inventory.csv)).
- [Response to the Checkpoint 1 feedback](report/checkpoint1_response.md): each point of the
  feedback, what was done, and what is left for the team to do in Git.
- [Extension specification](report/extension_specification.md).

## Run the project

Needs Python 3.12 or 3.13, [uv](https://docs.astral.sh/uv/)
(`curl -LsSf https://astral.sh/uv/install.sh | sh`) and a WRDS account with the Datastream
futures library (`trdstrm`) and CRSP. The futures prices are licensed, so the repository holds
no data; each user downloads them with their own WRDS account.

**From a fresh clone:**

```bash
git clone <this repository> && cd ddfm-tsmom
uv sync --extra dev      # 1. environment from uv.lock (about 1 min)
make data                # 2. download the raw data: one WRDS login (about 30 min)
                         # 3. save two FRED files by hand (links below)
make reproduce           # 4. rebuild everything and check it (about 3 min, no login, no internet)
```

### Get the raw data

**Step 2: `make data`.** It logs in to WRDS once, at the start, and uses that one connection for
the whole download (63 contract tables and 3 index series), then fetches the public files
(AQR, Ken French, Baker-Wurgler, CFTC) into `data/raw/`.

- If `~/.pgpass` already has a WRDS entry, nothing is asked.
- Otherwise it asks once for your WRDS user name and password, and offers to create
  `~/.pgpass`. Answer `y` and no later run asks again. WRDS also sends a Duo request to approve.
- No file needs editing and no user name is stored in the repository: `wrds: username:` in
  `configs/config.yaml` can stay `YOUR_WRDS_USERNAME`. To force a user name, set it there or in
  the environment variable `WRDS_USERNAME`.
- Files already downloaded are kept, so `make data` can be run again after an interruption. It
  ends with "The raw data are complete" or the list of files still missing.

**Step 3: two FRED files** (skip if `data/raw/benchmarks/` already has them). FRED blocks
scripted downloads. Save these two links from a browser into `data/raw/benchmarks/` under these
names (both download as `fredgraph.csv`, so rename each one before fetching the next):

- <https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS> as `FRED_VIXCLS.csv`
- <https://fred.stlouisfed.org/graph/fredgraph.csv?id=TEDRATE> as `FRED_TEDRATE.csv`

**Step 4: `make reproduce`.** It reads `data/raw/` only and never connects to WRDS. If the
contract tables are not there it stops at once, before deleting anything, and says to run
`make data`.

**A later download differs slightly, and four checks then fail.** WRDS and the public factor
files are revised over time; our data were downloaded in October 2026. With a download of
21 December 2026, `make verify` passed 49 of 53 checks and `make reproduce` stopped there. That
is expected: the four checks compare the rebuild with our October data and with the slides.
The differences were small: strategy A's Sharpe ratio 1.3491 to 1.3492, the growth of $1 from
$49.85 to $49.86, and some 2010-2024 t-statistics higher by up to 0.02. The Sharpe ratios of
A-D, the costs and the primary test were unchanged at the precision shown.

**Without WRDS access:** `uv sync --extra dev && make test` runs the tests that need no data
and skips the others; the results are in `report/` (guide, slides, companion tables).

The team's working copy already has `data/raw/` (WRDS contract tables, benchmark files, CFTC
files). The submission ZIP has no data but ships the results as built. Step by step,
`make reproduce` is:

```bash
uv sync              # environment
make check-data      # stop here, before anything is deleted, if the contract tables are not in data/raw
make clean           # remove data/processed, data/interim, results/ (keeps data/raw)
make build           # roll the raw contracts into return series   -> data/processed/      
make replicate       # paper tables and figures, 1985-2009          -> results/replication/
                     # and the paper-vs-replication table           -> report/paper_vs_replication.md, .csv
make extend          # 1985-2009 and 2010-2024: strategies A-D with costs, the paper's exhibits
                     # on 2010-2024, diagnostics, figures and dashboard -> results/extension/
make presentation    # every number, table and figure of the presentation, traced to a result file
                     #                                              -> results/presentation/
make guide           # every chart, every number of the final deck, chart data -> report/*.csv
make verify          # 53 checks on the result files                -> report/final_verification_report.txt
```

| Step | Command | Script | Writes | Time |
|---|---|---|---|---|
| 0 | `uv sync --extra dev` | | the environment from `uv.lock` | about 1 min |
| 1 | `make data` | `scripts/01_get_data.py` | `data/raw/`; one WRDS login for the whole download (see "Get the raw data"); skips files already there | about 30 min |
| 2 | `make build` | `scripts/02_build_dataset.py` | `data/processed/`: continuous return series of 54 instruments | 1 min 17 s |
| 3 | `make replicate` | `scripts/03_replicate.py` | `results/replication/` (49 tables, 9 figures); `report/paper_vs_replication.md`, `.csv` | 28 s |
| 4 | `make extend` | `scripts/04_extend.py` | `results/extension/`: strategies A-D with costs, the paper's exhibits on 2010-2024, robustness, 27 figures, `dashboard.html` | 53 s |
| 5 | `make presentation` | `scripts/08_presentation.py` | `results/presentation/`: every value, table and figure of the slides | 2 s |
| 6 | `make guide` | `scripts/10_guide.py` | `report/chart_inventory.csv`, `deck_number_trace.csv`, `deck_chart_data.csv`, copies of `slide_values.csv` and `dashboard.html`; `results/guide/` | 3 s |
| 7 | `make verify` | `scripts/05_verify.py` | `report/final_verification_report.txt` (53 checks) | 4 s |
| 8 | `make test` | `tests/` | pass or fail (199 tests) | 26 s |

Times were measured on a 2-core Linux machine (Intel Xeon 2.3 GHz, 8 GB) on 21 December 2026; `make reproduce` runs steps 2 to 8 after `make check-data` and `make clean` in
3 min 5 s. `make guide-pdf` prints `report/TSMOM_Repository_Guide.pdf` and its appendix from the
page sources in `results/guide/`; it needs Chrome and is not part of the rebuild.

**What a clone of the repository contains.** `.gitignore` excludes `data/raw`, `data/interim`,
`data/processed` and everything under `results/` (the data are licensed; the results are rebuilt).
A clone therefore has the code, settings, tests and `report/`. Without the raw data,
`uv sync --extra dev && make test` runs the tests that need no data and skips the others;
`make verify` needs the result files and so needs `make reproduce` first.

`report/presentation_sources.md` lists, for each exhibit of the presentation, the result file
and columns it comes from and the equation it rests on. `results/presentation/slide_values.csv`
goes one level further: one row per number shown on a slide, with the unrounded value, the
rounded text for the slide, and the file, row and column it is read from.
`report/checkpoint1_evolution.md` compares the Checkpoint 1 submission with this build, and
`report/presentation_equations.tex` (`.pdf`) gives each equation with its source.

Tests: `uv sync --extra dev`, then `make test` (the `tests/` folder is part of the repository).

One command for all of it, from the raw data to the checks: `uv sync --extra dev && make reproduce`
(clean, build, replicate, extend, presentation, guide, verify, test; about three minutes, no
internet needed).

## Where each exhibit of the paper is

`results/replication/tables/` (49 CSV files) and `results/replication/figures/` (9 PNG files).

**`report/paper_vs_replication.md`** sets every published number of Figure 2 and Tables 2 to 5
(and Table 6) beside ours, with the difference; `report/paper_vs_replication.csv` has the same
682 rows. Both are rewritten by `make replicate` from `configs/paper_reference.csv` (the
published numbers, each with its exhibit, panel and page) and the result tables.

| Paper | File | Published | Ours | Status |
| --- | --- | --- | --- | --- |
| Table 1 | `table1_instruments.csv` | 58 instruments | 54, futures only | universe differs |
| Fig. 1 | `fig1_lag_tstats.png`, `.csv` | positive t for lags 1-12, then mostly negative | same pattern | matches |
| Fig. 2 top | `fig2_sharpe_by_instrument.png`, `fig2_instrument_tests.csv` | 58 of 58 positive; 52 significant | 54 of 54 positive; 25 significant | partial |
| Fig. 2 bottom | `fig2_illiquidity.png`, `.csv` | correlation -0.16 | 0.04 (51 instruments) | partial |
| Fig. 3 | `fig3_cumulative.png` | volatility 12% | Sharpe 1.35, volatility 12.2% | matches |
| Fig. 4 | `fig4_smile.png` | smile | smile | matches |
| Table 2 | `table2_<panel>_t_alpha.csv`, `_long.csv` | (12,1) t 6.61 | 5.81; same pattern over the grid | close |
| Table 3 A | `table3_factor_regressions.csv` | alpha 1.58% a month (t 7.99); UMD 0.28; R² 14% | 1.22% (t 6.20); 0.26; 13.5% | close |
| Table 3 B | same file | alpha 1.09% (t 5.40); R² 30% | 0.73% (t 3.98); 36% | close |
| Table 3 C | same file | market squared 1.99 (t 3.88) | 1.40 (t 2.84) | close; change in sentiment not replicated |
| Table 4 A, B | `table4_within_class.csv`, `table4_corr_*.csv` | see the comparison file | currency correlations differ most | partial for currencies |
| Table 5 A, C | `table5a_*.csv`, `table5c_*.csv` | TSMOM on XSMOM: alpha 0.76% (t 5.90) | 0.68% (t 5.69) | close; hedge fund rows not available |
| Table 5 B | `table5b_decomposition.csv` | auto-covariance is the main term | same | close |
| Table 6 | `table6_predictors.csv` (raw), `table6_predictors_scaled.csv` | five significant predictors | raw: 1 of 5; scaled: 3 of 5 | partial |
| Fig. 5, 6 | `fig5_positions.png`, `fig6_event_study.png` | | | matches |
| Fig. 7 | `fig7_impulse_responses.png`; `fig7_irf_futures.csv`, `fig7_irf_spot.csv`, `fig7_irf_roll.csv` | graphs only | A and C same shape; B has no first-year rise | partial for B |
| AQR series | `aqr_comparison.csv` | not a paper value | correlation 0.886 with AQR's original paper data, 0.917 with AQR's updated factor | check |

**Why the partial matches differ.** Full notes, separating what was verified from what is only
plausible, are in `report/paper_vs_replication.md`. Nothing in the model was changed to move a
number closer to the paper.

- *Figure 2.* The paper has 58 instruments, 12 of them currency pairs built from forwards, and
  extends futures histories backwards with index, bond-index and spot data; 41 of the 55 series
  in its Table 1 start by January 1985. Ours has 54 futures-only series, 8 of them CME currency
  futures, and 28 start by January 1985. A shorter history gives a smaller t-statistic for the
  same Sharpe ratio. The paper does not state its significance test; ours is the t-statistic of
  the mean. The liquidity rank uses June 2010 Datastream volume in local currency in place of
  the paper's Reuters and broker dollar volume, and three LME metals have no volume.
- *Table 6.* The published regression uses raw returns. On raw returns our coefficients are
  positive but only the change in speculator positions is significant. Dividing returns by ex
  ante volatility gives results closer to the paper, but that is our variant and not the
  published specification, so it is not counted as a replication of Table 6.
- *Figure 7, Panels B and C.* Spot change is measured from the nearest-to-expiry contract and
  roll return is the futures return less the spot change, as in the paper. The futures-return
  and roll panels have the paper's shape. In the spot panel the later decline is there but the
  rise over the first year is not. The paper gives graphs only, so no numbers are compared.
- *Benchmarks.* AQR's global market and the CRSP 10-year Treasury return stand in for MSCI
  World and the Barclays Aggregate, which WRDS does not carry. The Dow Jones/Credit Suisse
  hedge fund indexes (Table 5C) are not available. The "change in sentiment" rows of Table 3C
  are not replicated: the Baker-Wurgler file states its level series must not be differenced.

## Universe and roll rule

**54 instruments**: 24 commodities, 9 equity indexes, 13 bonds, 8 currencies.

**Norwegian krone is excluded** from every table, figure, regression and portfolio
(`Status = excluded` in `configs/instrumentconfig.csv`; the raw data stays in `data/raw/`).
The WRDS series (contract code 1367) is not reliable: 675 bars are dated before their own
contract's start date and sit on a different price scale (about 95 instead of 0.14 USD per
NOK), which produced three one-day returns of -99.9% in 2002-03; the first eight contracts
have no last trading day; and most early bars show no volume. Each month the portfolio is
the equal-weighted average of the instruments that remain.

**Roll rule** (`src/tsmom/futures.py`):

- Returns are computed inside one contract and chained, as in Section 2.1 of the paper.
- A contract's roll date is its last trading day minus `RollOffsetDays` calendar days
  (5 by default, 20-30 for physically delivered contracts, see `configs/rollconfig.csv`),
  or first notice day minus three business days if that is earlier.
- The schedule is fixed by those dates: each contract is held until its roll date, then the
  next delivery month in the cycle. If the held contract has no settlement on a day, there
  is no return that day; no other delivery month is substituted.
- A roll is decided on the day, from that day's data only. The scheduled roll day is the
  roll date, or the Friday before when it falls on a weekend. If the next contract has a
  settlement that day the position moves to it at the close; if not (holiday, market closure,
  missing price) the current contract is kept and the position moves on the next day the
  next contract settles, or the current contract is kept until it expires. A return counts
  only when the contract was already held at its start, so nothing is counted twice.
- Eight instruments sit under two WRDS contract codes. The second code is used from the
  delivery month in the `SwitchMonth` column of `configs/contrcodes.csv` (the reason for
  each date is in the `Note` column).
- A contract with no last trading day in WRDS gets one from its delivery month and the
  usual expiry day of that product. Nothing in the schedule depends on prices.
- An instrument takes a position only after a return in each of the last 12 months, so a
  series that stops and starts again waits a full year before it is traded again.

**No look-ahead**: nothing dated after day t decides what is held or earned on day t, and
nothing dated after month t decides a signal, a weight or the number of instruments S_t.
A position decided at t whose instrument has no return in t+1 earns 0 and stays in the
1/S_t average, so a return that goes missing later cannot reweight the others (this happens
once in 1985-2009: Brent, June 1998). The tests delete and change future prices and check
that nothing earlier moves (`test_future_prices_cannot_change_what_was_held_or_earned`,
`test_future_returns_cannot_change_past_signals_weights_or_the_instrument_count`,
`test_real_series_up_to_a_day_do_not_depend_on_later_prices`). Three things are fixed with
hindsight and are data choices, not trading decisions: the universe (NOK), which WRDS code
supplies which delivery months (`SwitchMonth`, `LastMonth`), and the seven corrected last
trading days, each of which restores the exchange's rule of the time.

The two drivers enforce this differently. The replication (`pipeline.build_strategies`, run by
`make replicate`) builds every series on the whole history in `data/processed` and then selects
the reporting window. Later data are in memory; the results do not depend on them only because
the roll, signal and weight code is causal, which is what the tests above check. The extension
(`extension.build`) cuts the data at `extension.evaluate_through` before computing anything, and
its diagnostics call `build_strategies` on the cut data. Both give the same numbers up to any
month: tests rebuild with the data cut at December 2004 and at December 2009 and compare.

Without an exchange holiday calendar the roll cannot be placed before a holiday: when the
scheduled day is a holiday the roll happens on the next trading day, one day late in most
cases and two at most. That is why the roll is scheduled three business days before first
notice day and not one: with a one-day buffer, 25 rolls in 1985-2024 fell on first notice day
itself, all 25 with a position held (13 long, 12 short). With three, no contract earns a
return on or after its first notice day, and none after its last trading day
(`test_no_contract_is_held_on_or_after_first_notice_day_or_past_expiry` checks every held
contract). WRDS has a first notice day for 39 of the 54 instruments; for the others the
`RollOffsetDays` of 20-30 days in `configs/rollconfig.csv` is the only protection.

**Execution and accounting assumptions**:

- *Settlement prices.* Every trade is assumed to happen at the day's settlement price:
  monthly positions are set at the last settlement of the month, a roll sells the old
  contract and buys the new one at the settlements of the roll day, and returns run from
  settlement to settlement. There are no transaction costs, bid-ask spreads, slippage or
  roll costs in the replication.
- *A decided position with no realised return earns zero.* Four instrument-months in
  1985-2024: Brent June 1998, SPI 200 January 2010 and January 2017, NZD August 2015. In each
  the position was decided at the end of the month before and the instrument then has no
  return. The position stays in the 1/S_t average with a return of 0, so the other
  instruments are not reweighted after the fact. The true return of those months is unknown.

**Out-of-sample period**: January 2010 to December 2024 (`extension_end` in the config).
Every month has a position in 52 to 54 instruments. NZD ends in July 2015. SPI 200 is kept:
WRDS has no prices for its front contracts in early 2010 and early 2017, so it has no
position in 29 of the 180 months (February 2010-May 2011 and February 2017-February 2018)
under the same 12-month eligibility rule that every strategy uses. After 2024 the US 5- and 10-year
notes stop (April 2025) and the CME group series stop (April 2026).

**Data notes**:

- **Corrected last trading days.** For seven contracts the WRDS last trading day is one to
  four weeks after the contract stopped trading. `configs/lasttrddate_overrides.csv` replaces
  it with the date the exchange's rule gives, which is also where the contract's prices or
  volume end and what every neighbouring contract in WRDS shows. The raw data is unchanged.
  - *Canadian dollar*, Jun 1981, Jun 1984, Dec 1984, Dec 1985: two business days before the
    third Wednesday. The prints after the true expiry have little or no volume and are off
    the market (Dec 1985: 0.75 against 0.71, a +4.6% return on 1985-12-20 that never happened).
  - *Sugar No. 11*, May 1985 and Oct 1987: last business day of the month before delivery
    (WRDS: 14 and 30 days later). Uncorrected, the roll fell after expiry and moves of -14.1%
    and +10.6% were not captured.
  - *FTSE 100*, Jun 1992: third Friday of the delivery month, the rule LIFFE introduced with
    that contract (WRDS: the month-end of the old rule).
- **Brent.** The old WRDS code has every monthly contract up to June 1998 and then only two
  contracts for 2002-2003, each the single available price for a year. The series uses the
  old code up to the June 1998 contract (`LastMonth` in `configs/contrcodes.csv`), has no
  returns from 15 May 1998 to 8 September 2003, and resumes with the November 2003 contract
  of the new code. Brent is traded again from September 2004, after 12 new monthly returns.
- **Swedish krona** is kept. Its settlements pass the checks that failed for the krone: no
  bars before a contract's start date, one price scale (0.09-0.17 USD per SEK), about 251
  prices a year, calendar spreads within 0.75%, monthly correlation with the euro of 0.87.
  Limits: the history starts in May 2002; WRDS reports no volume before 2019, so its
  liquidity cannot be checked and the Fig. 2 illiquidity panel ranks it as the least liquid
  currency only because its volume reads zero; 6% of days in 2002-2009 show an unchanged
  settlement (euro: 1%).
- **Moves not captured at a roll.** Because a roll is never moved earlier with hindsight,
  the move between the last price counted for the old contract and the first price counted
  for the new one is lost whenever the old contract has no price on the roll day. There are
  71 such rolls in 1985-2009 and 3 in 2010-2024; `report/roll_gaps.csv` lists every one with
  its dates, the size of the move where another contract shows it, and the cause.
  - *The two contracts' prices never overlap* (6): lean hogs 14 Jul-8 Aug 1986 (the August
    contract has no prices; +3.5%), AEX 4-5 Oct 1989 (-0.7%), IBEX 15-20 Apr 1992, CAC
    21 Dec 1998-8 Jan 1999 (+11.7% on the March and June contracts), JGB 9-14 Jun 1999,
    SEK 15 Mar-15 Apr 2004 (the euro fell 2.7%).
  - *The old contract's prices end early* (12 longer than two business days): the three LME
    metals 30 Jul-8 Dec 1993 (two contracts without prices), around Easter 1998 and 2006
    (three business days each) and aluminium 16 May-10 Jun 1994; soybean meal and oil
    19-24 Sep 2008.
  - *One or two business days* (52 more): LME metals 46, natural gas 3, CAD, JGB and yen 1
    each; median move 0.7%, largest 3.0%.
  - Brent's intended gap (15 May 1998-8 Sep 2003) is the remaining one.
  - *2010-2024*: SPI 200 31 Dec 2009-11 Jun 2010 and 30 Dec 2016-10 Mar 2017 (WRDS has no
    prices for the front contracts), gilt one day in 2013.

  Adding all these moves back from the next contract would change 8 of the 12,976 monthly
  12-month signs in 1985-2009 and none in 2010-2024. It would move the 12-month return by
  more than 0.3 volatility units in 10 instrument-months: the LME metals (4), lean hogs
  (3, in 1987) and CAC (its first 3, late 1999). It would change no volatility estimate by
  more than 4%.

## Extension: trend strength and combined lookbacks

Question: does using the strength of the trend, and combining several lookbacks, improve the
replicated strategy's risk-adjusted return after trading costs? The full method is in
`report/extension_specification.md`; it was fixed before any 2010-2024 result was computed.

Four strategies on the same 54 instruments, the same 40%/sigma sizing, the same equal
allocation and the same eligibility. Only the forecast changes
(`src/tsmom/forecasts.py`), with X(k) = past k-month return / (sigma x sqrt(k/12)):

| | Forecast |
|---|---|
| A | sign of the 12-month return (MOP; identical to the frozen replication, month for month) |
| B | X(12) capped at ±1 |
| C | X(12) capped at ±2 |
| D | X(1), X(3), X(6), X(9), X(12) each capped at ±2, averaged, times 1.25, capped at ±2 |

The strategies run at different risk levels, so compare Sharpe ratios and alpha t-statistics,
not returns or drawdowns.

**Costs** (`src/tsmom/costs.py`): Baltas and Kosowski, "Demystifying Time-Series Momentum
Strategies", Section 6, equations 30-33 and Table V. Per asset class, in basis points:
roll-over 8 / 10 / 8 / 20 per year and rebalancing 3 / 5 / 4 / 6 for currencies / equity
indices / government bonds / commodities. Each month's cost is one twelfth of the roll-over
rate on the allocated weight held plus the rebalancing rate on the absolute change in
allocated weight. Reported at 0, 0.5, 1 and 2 times these rates. Our conventions: the annual
rate is divided by 12; the cost of a month-end trade is charged to the following month, the
one the position is held. No commissions, spreads, ticks or individual rolls are charged.
Australian 3- and 10-year bond futures are quoted as 100 minus yield, so their weights
overstate their notional; their costs are charged on true notional using the ASX pricing
formula (weights and gross returns are unchanged).

**The gate.** `extension.evaluate_through` in `configs/config.defaults.yaml` cuts the data
before anything is computed. It was `2009-12-31` while the method was built and checked
(Gate 1), so no 2010-2024 strategy result existed; the code, settings, specification and
results of that state are recorded in `report/extension_manifest_through_2009-12.txt` and, after
the last corrections, `..._2009-12_pre-gate2.txt`. It was set to `2024-12-31` on 14 December
2026 (Gate 2); `report/extension_manifest_through_2024-12.txt` records that state and
`report/extension_runlog.md` every run and change. The final corrections after the Checkpoint 1
feedback changed no strategy result; `report/final_submission_manifest.txt` records the
submitted state. Keep the extension settings in
`config.defaults.yaml` only; an `extension:` or `costs:` section added to `config.yaml` would
override them (the manifest records the settings actually read). To run a new simulation,
change a setting in the `extension:` or `costs:` block and run `make extend`.

**What `make extend` writes** (`scripts/04_extend.py`), all under `results/extension/`:

| Code | Output | Content |
|---|---|---|
| `extension.py` | `strategies/tables/comparison.csv` | A-D by period and cost multiple: return, volatility, Sharpe, maximum drawdown |
| | `costs.csv`, `cost_by_class.csv`, `cost_by_instrument.csv`, `cost_australian_bonds.csv` | roll-over and rebalancing cost; who pays it; the Australian bond sensitivity |
| | `regressions.csv` | B, C, D on A; C on B; D on C, gross and net: alpha (monthly and annualized), Newey-West t, p-value, 95% interval, beta, R², months. `primary_test` marks net D on net A at 1x costs, 2010-2024 |
| | `diagnostics.csv`, `forecast_distribution.csv`, `strategy_correlations.csv`, `trend_scores.csv` | turnover, exposure, drawdown at A's volatility, cap frequencies, forecast percentiles, correlations |
| | `by_asset_class.csv`, `stress.csv`, `position_events.csv`, `baseline_check.csv` | Sharpe by asset class; equity stress months; entries and exits; strategy A against the frozen replication |
| | `strategies/series/` | monthly returns at each cost multiple, monthly costs, forecasts, allocated weights, eligibility |
| `pipeline.run_sample` | `tables/` (49 files), `figures/` (9) | every paper exhibit of `results/replication/`, recomputed on 2010-2024 with the same code |
| `robustness.py` | `robustness/summary_by_period.csv` | the original strategy by period: Sharpe gross and net, costs, share of instruments with positive Sharpe, alphas after each factor set |
| | `factor_exposures.csv`, `reverse_regressions.csv`, `tsmom_vs_xsmom.csv` | Table 3A, 3B and 5A regressions for A-D (gross on gross); Table 5C; TSMOM, XSMOM and passive long |
| | `paper_findings.csv`, `market_conditions.csv`, `table1_by_period.csv`, `benchmark_coverage.csv` | one headline per paper exhibit by period; Table 3 Panel C by period; Table 1 with full-history coverage and per-period statistics kept apart; first and last date of every benchmark |
| | `aqr_benchmark_by_period.csv`, `aqr_rolling_sharpe.csv` | supplementary: strategy A against AQR's updated TSMOM factor (see below) |
| `exhibits.py` | `exhibits/fig01` ... `fig10`, `figS1`, `figS2` (PNG, PDF, `data/*.csv`) | the figures below |
| | `dashboard.html` | one self-contained page: the main tables and all 13 figures |
| `supplementary.py` | `supplementary/` (10 CSV files, 1 figure) | diagnostics added after Gate 2 for the presentation (see "Supplementary diagnostics" below); nothing else in `results/` depends on them |

| Figure | Shows | Drawn from |
|---|---|---|
| `fig01_return_predictability` | t-statistic by lag, return and sign specifications (paper Fig. 1) | `fig1_lag_tstats.csv` of each period |
| `fig02_instrument_sharpe` | Sharpe of each instrument's own strategy, by asset class (Fig. 2) | `fig2_instrument_tests.csv` |
| `fig03_lookback_holding_tstats` | Table 2 alpha t-statistics, one colour scale | `table2_ALL_long.csv` |
| `fig04_tsmom_xsmom_passive` | Sharpe of TSMOM, XSMOM, passive long | `tsmom_vs_xsmom.csv` |
| `fig05_sharpe_gross_net` | A-D gross and net Sharpe, with 0.5x and 2x costs | `comparison.csv` |
| `fig06_cumulative_net_<period>` | net cumulative return and drawdown, one file per period | `series/returns.csv` |
| `fig07_cost_decomposition` | roll-over and rebalancing cost | `costs.csv` |
| `fig08_cost_sensitivity` | net Sharpe at 0, 0.5, 1, 2 times costs | `comparison.csv` |
| `fig09_factor_alphas` | annualized alpha of A-D with 95% intervals, by factor set | `factor_exposures.csv` |
| `fig10_asset_class_sharpe` | Sharpe of A-D within each asset class | `by_asset_class.csv` |
| `figS1_cost_by_asset_class` | supplementary: cost by asset class | `cost_by_class.csv` |
| `figS2_rolling_sharpe_aqr` | supplementary: trailing 60-month Sharpe of strategy A and of AQR's updated TSMOM factor, gross | `aqr_rolling_sharpe.csv` |

Panels that are compared share one axis. Maximum drawdown is the loss from the running peak
of wealth, with wealth equal to 1 before the first month of the period.

**Benchmarks and their coverage.** MKT is AQR's global equity market excess return (stand-in
for MSCI World); SMB, HML, UMD are Ken French's US factors; value and momentum "everywhere"
are AQR's; the bond factor is the CRSP 10-year Treasury return less the bill. All cover both
periods in full. The TED spread ends on 21 January 2022 (145 of the 180 months of 2010-2024;
its Table 3C row has 49 quarters, the last an average of three weeks) and the Baker-Wurgler
sentiment series ends in December 2018 (108 months; 36 quarters). Each regression uses the
months its own regressors cover; nothing is forward-filled. The sentiment workbook states that
its level series must not be differenced to measure changes, so the "change in sentiment" row
of Table 3 Panel C is not a valid measure in either period: `pipeline.run_sample` still
writes it, and `market_conditions.csv` and `paper_findings.csv` leave it out. Factor and
cross-sectional momentum regressions are gross on gross.

**Results** (300 and 180 months; costs at 1x published rates):

| | A | B | C | D |
|---|---|---|---|---|
| *1985-2009* | | | | |
| Sharpe, gross | 1.35 | 1.32 | 1.24 | 1.19 |
| Sharpe, net | 1.27 | 1.25 | 1.17 | 1.09 |
| Cost per year | 0.93% | 0.75% | 1.11% | 1.47% |
| Volatility | 12.2% | 10.4% | 15.7% | 15.4% |
| Maximum drawdown, net | -16.4% | -15.1% | -20.6% | -17.2% |
| *2010-2024* | | | | |
| Sharpe, gross | 0.27 | 0.34 | 0.38 | 0.39 |
| Sharpe, net | 0.16 | 0.23 | 0.28 | 0.24 |
| Cost per year | 1.57% | 1.17% | 1.61% | 2.23% |
| Volatility | 13.4% | 10.9% | 15.3% | 15.0% |
| Maximum drawdown, net | -33.8% | -22.0% | -26.8% | -35.4% |

Primary test (net D on net A, 1x costs, January 2010-December 2024, Newey-West with 4 lags):
alpha 0.15% per month, 1.76% annualized, 95% interval -2.63% to 6.14%, t 0.79, p 0.43, beta
0.90, R² 0.65, 180 months.

Original strategy by period (`robustness/summary_by_period.csv`), 1985-2009 then 2010-2024:
instruments with a positive Sharpe 54 and 30 of 54; (12,1) alpha on the paper's six factors
13.3% a year (t 5.81) and 2.1% (t 0.66); alpha after market, SMB, HML, UMD 14.6% (t 6.20) and
2.1% (t 0.67); after market, value and momentum everywhere 8.8% (t 3.98) and 1.5% (t 0.57);
after cross-sectional momentum 8.2% (t 5.69) and 0.0% (t 0.01); Sharpe of the passive long 0.89
and 0.39, of XSMOM 0.83 and 0.34. Alphas are gross and annualized; t-statistics are OLS.

**Supplementary external benchmark: AQR's updated TSMOM factor.** Strategy A (gross) is set
beside the TSMOM factor AQR publishes and updates monthly
(`Time-Series-Momentum-Factors-Monthly.xlsx`), matched by calendar month, with nothing filled.
AQR builds its factor with a closely related method on overlapping markets, so it is an
outside check on our return series.

| | Months | Return / year | Volatility | Sharpe | Monthly correlation |
|---|---|---|---|---|---|
| 1985-2009: ours | 300 | 16.5% | 12.2% | 1.349 | 0.917 |
| 1985-2009: AQR updated | 300 | 16.8% | 11.9% | 1.411 | |
| 2010-2024: ours | 180 | 3.7% | 13.4% | 0.274 | 0.972 |
| 2010-2024: AQR updated | 180 | 4.6% | 13.4% | 0.346 | |

`figS2_rolling_sharpe_aqr` plots the trailing 60-month annualized Sharpe ratio of both
(sqrt(12) x mean / sample standard deviation, complete windows only). The series runs without a
break from the window ending December 1989 to December 2024; it is not restarted in 2010 and
not smoothed. Consecutive windows share 59 of their 60 months. A vertical line marks December
2009, and the first window that lies wholly after 2009 ends in December 2014.
This additional diagnostic was specified after viewing the initial Gate 2 results. It is a
descriptive check, not a pre-specified hypothesis test and not evidence of an economic cause.
It changes no parameter, no primary test and no other result, and nothing was calibrated to
AQR's series.

**Supplementary diagnostics added after Gate 2.** `src/tsmom/supplementary.py` writes
`results/extension/supplementary/`. These were specified on 15 December 2026, after all
results had been seen, to support the presentation (specification, Section 9.3). They are
descriptive, they are not pre-specified tests, and they change no other file: the replication,
the forecasts, positions, returns and costs of A-D, the regressions and the figures are
byte-identical to the build before they were added.

| File in `supplementary/` | Holds | Reconciles with |
|---|---|---|
| `asset_class_contributions.csv`, `_monthly.csv`, `_reconciliation.csv`, `figS3_asset_class_contributions.png/.pdf` | strategy A, gross: each asset class's part of the diversified portfolio return (allocated weight at t-1 x return in t, summed within the class) | the four classes sum to `A_x0` in `series/returns.csv` every month |
| `mean_return_tests.csv` | A-D net of 1x costs, each period: mean monthly return, Newey-West standard error (4 lags), t-statistic, p-value, 95% interval | return, volatility, Sharpe and drawdown equal `comparison.csv` |
| `replication_cumulative_wealth.csv`, `replication_cumulative_wealth_vol_matched.csv` | the two lines of `fig3_cumulative.png` and of `fig3_cumulative_10pct.png`, 1985-2009 | cumulative product of 1 + `TSMOM_ALL`, `LONG_ALL` in `tsmom_returns.csv` |
| `drawdowns_net_<period>.csv`, `drawdown_summary.csv` | monthly drawdown of A-D net of 1x costs (lower panel of `fig06`), and the peak, trough and recovery month of each maximum drawdown | the minimum equals `max_drawdown` in `comparison.csv` |
| `speculator_positions_summary.csv` | count of Fig. 5: instruments with a higher average net speculator position after positive than after negative 12-month returns; CFTC date coverage | `fig5_positions_by_sign.csv` of each period |

Asset-class contributions of strategy A before costs (per cent a year; the last two columns
are each class's share of the period's return):

| | 1985-2009 | 2010-2024 | Change (pp) | Share of the change | Share 1985-2009 | Share 2010-2024 |
|---|---|---|---|---|---|---|
| Commodities | 7.05 | 0.68 | -6.37 | 49.8% | 42.8% | 18.5% |
| Equity indices | 2.88 | 0.07 | -2.81 | 22.0% | 17.5% | 1.9% |
| Government bonds | 3.99 | 3.34 | -0.64 | 5.0% | 24.2% | 90.6% |
| Currencies | 2.55 | -0.40 | -2.95 | 23.1% | 15.5% | -10.9% |
| Total portfolio | 16.47 | 3.69 | -12.78 | 100.0% | 100.0% | 100.0% |

This is not `by_asset_class.csv`, which reports each class traded on its own. The mean-return
tests have the null hypothesis of a zero expected monthly net excess return; they are post hoc
and separate from the primary test (net D on net A).

**Limitations of the cost model.** One rate per asset class; levels from discussions with
market participants around 2013, not from data, applied unchanged to 1985-2024 (likely too
low for the early years); roll-over cost spread evenly over the year; no market impact.
Low-volatility bond futures carry large notional positions and pay a large share of the cost.
This replaces the proposal's instrument-by-instrument cost estimate (tick, commission, typical
price); the differences from the proposal are listed in the specification, Section 7.

## Checks, failures and records

**A required result that cannot be computed stops the run.** `pipeline.run_sample` wraps each
required table and figure in `_required`, which raises `ExhibitError` naming the exhibit and
the period; `models.lag_regression_table` raises with the panel, specification and lag of a
failed regression. Either ends `make replicate` or `make extend` with a non-zero exit. The only
thing allowed to be absent is an optional input file (for example a benchmark that was not
downloaded): `_optional_input` prints `[optional input missing] <name>`, the exhibits that need
it are not written, and `make verify` then reports the missing files. A regression on a
benchmark with a short history uses the months that benchmark covers, as before.

**`make verify`** (`scripts/05_verify.py`) runs 53 checks on the result files and writes
`report/final_verification_report.txt`: exact file lists for both periods (49 tables and 9
figures each, three Fig. 7 files, no obsolete file), 54 instruments, 300 and 180 months, the
required panels and regression specifications, four strategies by four cost scenarios, strategy
A against the frozen replication, summary tables against the return series, net against gross
less cost, the primary test, the AQR comparison and its rolling windows, the
paper-vs-replication table against the result tables, figure data against the tables, the
dashboard, the supplementary diagnostics against the series they derive from, the files
named in `report/presentation_sources.md`, and the presentation values (each saved value
against a fresh read of its result file and against its own rounding, the tables, the figure
list, the Checkpoint 1 comparison and the equations), the Checkpoint 1 audit files (the
baseline's file hashes, the change table and the file inventory), and the guide (every chart on
disk is in the registry and Figures 1 to 7 carry their journal page; every number of the final
deck is traced and every result equals its result file at the deck's rounding; the points
stored in the deck's charts equal the result files; the headline Sharpe ratios recomputed from
the monthly returns; the guide, the deck and the companion files are in `report/`). It reads
results only; the rebuild from raw data is `make reproduce`.

Strategy A is compared with the frozen replication series with a tolerance of 1e-12. On the
machine that wrote the reference the two are identical; on another processor the last binary
digit can differ (2.8e-17 on Apple silicon), with identical positions.

**Full history and the gate.** The extension (`extension.build`) cuts every input at
`extension.evaluate_through` before it computes anything. The paper exhibits
(`pipeline.run_sample`, called by `03_replicate.py` for 1985-2009 and by `04_extend.py` for
2010-2024) are built differently: volatility, signals and eligibility are computed on the full
history in `data/processed/` and the evaluation months are then selected. Each of those inputs
looks backwards only, so a 1985-2009 number does not depend on later data (the replication
files were byte-identical before and after the gate was opened), and a 2010-2024 exhibit uses
pre-2010 history only for the 12-month signal, the volatility estimate and eligibility at the
start of the period.

**Records.** `report/extension_manifest_through_2009-12.txt`, `..._2009-12_pre-gate2.txt` and
`..._2024-12.txt` are the Gate 1 and Gate 2 manifests and are kept unchanged.
`report/final_submission_manifest.txt` (`make final-manifest`) covers the final code, settings,
reference files, comparison files and all numerical results.

| Script | Calls | Writes |
|---|---|---|
| `scripts/02_build_dataset.py` (`make build`) | `futures.py`, `data.py` | `data/processed/` return series |
| `scripts/03_replicate.py` (`make replicate`) | `pipeline.run_sample`, `comparison.write` | `results/replication/`, `report/paper_vs_replication.*` |
| `scripts/04_extend.py` (`make extend`) | `extension`, `pipeline.run_sample`, `robustness`, `exhibits`, `supplementary` | `results/extension/` |
| `scripts/05_verify.py` (`make verify`) | `comparison.build` | `report/final_verification_report.txt` |
| `scripts/06_spec_hash.py` (`make spec`) | | `report/extension_manifest_*.txt` |
| `scripts/07_final_manifest.py` (`make final-manifest`) | | `report/final_submission_manifest.txt` |
| `scripts/08_presentation.py` (`make presentation`) | `presentation.py` (reads result files only) | `results/presentation/`, `report/checkpoint1_evolution.md`, `report/checkpoint1_file_inventory.csv`, `report/presentation_equations.tex` |
| `scripts/09_checkpoint1_audit.py <Checkpoint 1 folder>` (run by hand; not part of `make reproduce`) | `audit.py` | `configs/checkpoint1_baseline_files.csv`, `configs/checkpoint1_reference.csv` |
| `scripts/10_guide.py` (`make guide`; `--pdf` with `make guide-pdf`) | `guide.py`, `deck.py`, `guide_html.py` (read result files and the deck only) | `report/chart_inventory.csv`, `report/deck_number_trace.csv`, `report/deck_chart_data.csv`, `report/slide_values.csv`, `report/dashboard.html`, `results/guide/`; `report/TSMOM_Repository_Guide.pdf`, `report/TSMOM_Repository_Guide_Appendix.pdf` |

Coding done via Claude and inspired by Robert Carver's pysystemtrade. The extension's forecasts follow strategies 7 and 9 of Carver, *Advanced Futures Trading Strategies* (2023). 
https://github.com/pst-group/pysystemtrade

