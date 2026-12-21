# From Checkpoint 1 to the final submission

Written by `src/tsmom/presentation.py` (`make presentation`). Do not edit by hand.

## 1. Baseline

The baseline is the Checkpoint 1 (midterm) code submission, which was delivered as a ZIP file: 302 files dated 2026-11-01 to 2026-11-02. There is no Git repository, so there are no commit hashes; the submission is identified by the SHA-256 of the ZIP and of each file in it (`configs/checkpoint1_baseline_archives.csv`, `configs/checkpoint1_baseline_files.csv`).

| ZIP file | Bytes | SHA-256 | Files | Identical to the baseline | Not in the baseline | File dates |
|---|---:|---|---:|---:|---:|---|
| `midterm-code-submission.zip` | 167,657,018 | `f71f7028379aef87210c76e00615dcb741507c20a151caa8bea10ad541eea495` | 302 | 302 | 0 | 2026-11-01 to 2026-11-02 |
| `ddfm-tsmom_fan_rodden_reproduction.zip` | 168,671,624 | `941de3ce7b022a15d65eac3a5c4d67178169c2bbbfdc3b0d1e6d4f76af821e36` | 302 | 302 | 0 | 2026-11-01 to 2026-11-02 |

The two copies differ only in macOS archive metadata and the name of the top folder; their files are the same. The submission also agrees with every point of the professor's feedback that can be checked against files (Table 3A alpha 1.24%, t = 6.3, UMD 0.26, R-squared 13%; five stale `table2_kh_*.csv` files; no `tests/`; no `report/`; a helper that catches any exception and continues). The final version is this repository, identified by `report/final_submission_manifest.txt`.

Checkpoint 1 values below are read from that submission's own result files, or, where marked, computed for this audit from its saved series and built data with the final build's definitions (`configs/checkpoint1_reference.csv`, column `basis`). Nothing is estimated.

## 2. For a main slide: the five most consequential changes

Selected by the authors' audit by two criteria: effect on the reported replication numbers, and effect on whether the results can be relied on.

- Contract rolling was rebuilt on a fixed schedule with no substitution of other delivery months: rolls back to an earlier contract fell from 125 to 0 and one-day substitutions from 95 to 0 (1985-2009, 54 instruments).
- Look-ahead was removed from the construction of the return series (vendor code chosen by bar count, expiry filled with the last price, roll placed using later settlements) and its absence is now tested by deleting and changing future prices.
- Data corrections: the Norwegian krone excluded (55 to 54 instruments), seven last trading days corrected to the exchange rule, Brent restarted with the November 2003 contract. With all replication corrections the 1985-2009 gross Sharpe ratio moved from 1.365 to 1.349.
- The replication is compared with the article number by number (682 published values of Fig. 2 and Tables 2 to 6) and with AQR's original paper data (correlation 0.886); partial matches are explained.
- Tests and verification: from no tests and 2 file-count checks to 18 test files (172 test functions) and 53 verification checks; a failed exhibit stops the run; a fresh unzip rebuilds byte-identical results.

The 2010-2024 analysis, strategies B to D and transaction costs are additional research for the extension and did not change the replication.

## 3. Before and after, 1985-2009

| Metric | Checkpoint 1 | Final | Change | Basis of the Checkpoint 1 value | Explanation |
|---|---:|---:|---:|---|---|
| Instruments in the universe | 55 | 54 | −1 | reported | The Norwegian krone is excluded in the final build (bars dated before their contract, a different price scale, three one-day returns of -99.9%). |
| TSMOM gross Sharpe ratio, 1985-2009 | 1.365 | 1.349 | −0.016 | reported | Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| TSMOM gross annualised return | 16.71% | 16.47% | −0.24 | reported | Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| TSMOM annualised volatility | 12.24% | 12.21% | −0.03 | reported | Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| TSMOM maximum drawdown | −15.4% | −16.2% | −0.8 | reported | The final build measures drawdown from wealth of 1 before the first month; on this series both definitions give the same number at Checkpoint 1 (see the next row). Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| TSMOM maximum drawdown, Checkpoint 1 series under the final definition | −15.4% | −16.2% | −0.8 | computed for this audit | Shown to confirm the two drawdown definitions agree on the Checkpoint 1 series. |
| Passive long gross Sharpe ratio | 0.908 | 0.890 | −0.018 | reported | Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| TSMOM gross Sharpe ratio, commodities | 1.029 | 0.985 | −0.044 | reported | Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| TSMOM gross Sharpe ratio, equity indices | 0.649 | 0.642 | −0.007 | reported | Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| TSMOM gross Sharpe ratio, government bonds | 0.667 | 0.680 | 0.012 | reported | Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| TSMOM gross Sharpe ratio, currencies | 0.717 | 0.718 | 0.001 | reported | Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| Monthly correlation with AQR's updated TSMOM factor | 0.911 | 0.917 | 0.006 | reported | Same benchmark file in both builds (AQR's monthly-updated factor). Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| Monthly correlation with AQR's original paper data | 0.878 | 0.886 | 0.008 | computed for this audit | Checkpoint 1 did not compare with this file; the value is the correlation of its saved monthly series with it. Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| Table 2 Panel A, (12,1) alpha t-statistic | 5.89 | 5.81 | −0.08 | reported | The regression code and the benchmark stand-ins are the same in both builds, so the change comes from the return series. Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| Table 3 Panel A, monthly alpha | 1.24% | 1.22% | −0.02 | reported | The regression code and the benchmark stand-ins are the same in both builds, so the change comes from the return series. Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| Table 3 Panel A, alpha t-statistic | 6.28 | 6.21 | −0.07 | reported | The regression code and the benchmark stand-ins are the same in both builds, so the change comes from the return series. Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| Table 3 Panel A, UMD loading | 0.256 | 0.258 | 0.002 | reported | The regression code and the benchmark stand-ins are the same in both builds, so the change comes from the return series. Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| Table 3 Panel A, R-squared | 13.2% | 13.5% | 0.3 | reported | The regression code and the benchmark stand-ins are the same in both builds, so the change comes from the return series. Net effect of the replication corrections (Section 5, categories B to F). Not isolated by correction in this audit; Section 4 has what was recorded at the time. |
| Instruments with a positive Sharpe ratio | 54 | 54 | 0 | reported | At Checkpoint 1 one instrument of 55 was not positive (GAS_US, Sharpe ratio -0.0141) and the krone, since excluded, was positive. In the final build all 54 are positive; the smallest is GAS_US (see the next row). |
| Lowest instrument Sharpe ratio (GAS_US) | −0.0141 | 0.0000 | 0.0141 | reported | The count of positive Sharpe ratios rests on this instrument, whose final Sharpe ratio is zero to four decimals. |
| Instruments with a Sharpe ratio significant at 5% | 27 | 25 | −2 | reported | Soybean meal and LME nickel were above 1.96 at Checkpoint 1 (t = 2.17 and 1.98) and are below it in the final build; the same 25 others are significant in both. Which correction moved them was not isolated. |
| Instrument-days with a return, the 54 final instruments | 280,851 | 279,555 | −1,296 | computed for this audit | Counted on both builds with src/tsmom/audit.py. Returns from substituted or out-of-schedule contracts are no longer produced; the count by cause is in the development notes, not re-derived here. |
| Instrument-months with a return, the 54 final instruments | 13,380 | 13,328 | −52 | computed for this audit | Counted on both builds with src/tsmom/audit.py. |
| Contract rolls, the 54 final instruments | 7,166 | 6,920 | −246 | computed for this audit | A roll is two consecutive returns of an instrument from different contracts. |
| Rolls back to an earlier delivery month | 125 | 0 | −125 | computed for this audit | At Checkpoint 1 each day's return came from the eligible contract with the nearest roll date that had a price change that day; the final build follows a fixed schedule. |
| One-day substitutions of another delivery month | 95 | 0 | −95 | computed for this audit | A contract that supplies one return between two returns of the same other contract. The final build never substitutes another delivery month. |
| Rolls to a contract more than 12 delivery months later | 29 | 1 | −28 | computed for this audit | The one remaining case is Brent, across the gap in the vendor data (June 1998 contract to November 2003 contract). |
| Daily returns at or below -50%, all instruments of each build | 3 | 0 | −3 | computed for this audit | The three at Checkpoint 1 are the krone's; it is excluded in the final build. |
| Contracts held on or after first notice day, 1985-2024 | 0 | 0 | 0 | computed for this audit | Zero in both builds. An intermediate build of 14 December 2026 (one-business-day buffer, forward-only rule) had 25; the three-business-day buffer removed them. |
| Contracts earning a return after their WRDS last trading day, 1985-2024 | 0 | 0 | 0 | computed for this audit | Zero in both builds. |
| Rolls with a move not captured, 1985-2009 | unavailable | 71 | unavailable | unavailable | The final build lists every such roll with its cause in report/roll_gaps.csv. No comparable Checkpoint 1 figure exists. |
| CSV files in results/replication/tables | 52 | 49 | −3 | reported | Five stale files removed and Fig. 7 written as three files instead of one (52 - 5 + 2 = 49). |
| table2_kh_*.csv files no longer written by the code | 5 | 0 | −5 | reported | Deleted. None is in the final working, submission or results ZIP. |
| Test files (tests/test_*.py) | 0 | 18 | 18 | reported | The submission has no tests/ folder. |
| Test functions (def test_ in tests/) | 0 | 172 | 172 | reported | pytest runs more cases than functions because some tests are parametrised. |
| Checks in scripts/05_verify.py | 2 | 53 | 51 | reported | The Checkpoint 1 script compared two file counts with expected minimums and printed five numbers without testing them. |

Changes in rows shown in per cent are in percentage points. 'Reported' values are read from the Checkpoint 1 result files. 'Computed for this audit' values apply the final build's code to the Checkpoint 1 submission's own saved series or built data (`scripts/09_checkpoint1_audit.py`); the Checkpoint 1 code was not rerun. Both builds use the same definitions for returns, volatility, Sharpe ratios, the regressions and the AQR benchmark named in each row.

## 4. Intermediate builds

The corrections were made in four builds on 14 December 2026. Their headline numbers are copied from the development notes written at the time; those builds were not regenerated for this audit, so the rows between the first and the last are a record, not a recomputation. The last row equals the final build.

| Build | Date | Instruments | Return | Volatility | Sharpe | Max drawdown | (12,1) t | Corr. AQR original | Corr. AQR updated | Rolls | Backward rolls | One-day substitutions | Rolls with an uncaptured move | Contracts held on first notice day, 1985-2024 | Tests passing | What changed |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| Checkpoint 1 submission | 2026-11-02 | 55 | 16.71% | 12.24% | 1.365 | -15.4% | 5.89 | 0.878 | 0.911 | 7,166 | 125 | 95 | not measured | not measured | 0 in the submission (38 tests on an author's machine) | Starting point. |
| First roll and universe corrections | 2026-12-14 | 54 | 16.32% | 12.26% | 1.331 | -16.2% | 5.72 | 0.881 | 0.915 | 6,922 | 0 | 0 | not measured | not measured | 41 | Krone excluded; fixed roll schedule with no substitution of other delivery months; switch months for second vendor codes; roll date the earlier of expiry minus offset and first notice minus one business day. |
| Hand-off on the last common settlement day | 2026-12-14 | 54 | 16.54% | 12.17% | 1.358 | -15.6% | 5.86 | 0.884 | 0.917 | 6,927 | 0 | 0 | 7 | not measured | 56 | Superseded: the hand-off looked back from the roll date. Also four Canadian dollar expiry corrections, the Brent restart, eligibility over the latest 12 months, AQR original paper data as the first benchmark. |
| Forward-only hand-off | 2026-12-14 | 54 | 16.47% | 12.21% | 1.349 | -16.2% | 5.82 | 0.884 | 0.916 | 6,921 | 0 | 0 | 74 | 25 | 68 | Rolls decided on the day; zero return for a decided position whose return is missing; out-of-sample end set to December 2024. |
| Frozen replication | 2026-12-14 | 54 | 16.47% | 12.21% | 1.349 | -16.2% | 5.81 | 0.886 | 0.917 | 6,921 | 0 | 0 | 71 | 0 | 70 | First-notice buffer of three business days; three more expiry corrections (two sugar, one FTSE 100). The replication has not changed since. |

Effects on the gross Sharpe ratio that were isolated at the time (each change applied alone to the build before it):

- Excluding the krone alone, on the Checkpoint 1 build: 1.365 (no change).
- First roll corrections: 1.365 to 1.331.
- From 1.331 to 1.358: Canadian dollar expiry corrections +0.009; hand-off rule on the LME metals +0.011; hand-off rule on the other instruments +0.003; Brent restart -0.006; S&P 500 and the re-entry rule 0.000.
- From 1.358 to 1.349: the forward-only roll rule; the zero return for a decided position moved it by 0.0001.
- First-notice buffer of three business days and three more expiry corrections: 1.349 (no change).

The notes counted rolls as rows of `roll_calendar.csv`; the audit counts changes of contract between consecutive returns, which gives the same number for Checkpoint 1 and 6,920 instead of 6,921 for the final build.

## 5. Changes by category

Net differences between the Checkpoint 1 submission and the final build, and (marked 'intermediate') corrections that were made and then replaced. 'No change' rows record areas that were audited and found identical.

### A. Data acquisition and cleaning

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Raw downloads | 182 files in data/raw from WRDS Datastream futures, CFTC and the benchmark sources. | The same 182 files, byte for byte. The queries, column mapping and cache of the download module are unchanged. Its WRDS login was changed on 21 December 2026: `make data` logs in once, first, and uses that one connection for the whole download; the user name comes from ~/.pgpass when it has a WRDS entry (the placeholder in the config is never sent); the download no longer stops at the excluded instrument (NOK); and the build stops with a message instead of connecting when a contract table is missing. | Reproducing from a clone with no data asked for the WRDS user name and password once per contract code, because the build opened a new connection for every missing table and the placeholder user name defeated ~/.pgpass. A from-scratch `make data` also stopped with a KeyError at NOK, which the instrument table no longer lists. | None on any data file or result: a download through the changed code returns the same 129 WRDS tables, byte for byte. `make data` logs in once; `make reproduce` never asks for credentials. | `src/tsmom/data.py`; `scripts/01_get_data.py`; `scripts/02_build_dataset.py`; `scripts/02a_diagnose_bars.py` | `configs/checkpoint1_baseline_files.csv` (hashes); `tests/test_data.py::test_one_wrds_connection_serves_every_call_of_a_run`; `tests/test_data.py::test_wrds_user_name_comes_from_pgpass_when_there_is_one`; `tests/test_data.py::test_the_build_stops_with_a_message_and_no_login_when_raw_contract_tables_are_missing`; `tests/test_data.py::test_the_download_covers_every_contract_code_including_the_excluded_instrument` | testing and reproducibility |
| Bar filters | clean_bars: drop bars without a settlement, duplicate dates and stale prints. | The same function, unchanged. | None needed. | None. | `src/tsmom/futures.py` | `tests/test_futures.py::test_open_interest_is_ignored`; `tests/test_futures.py::test_duplicate_dates_within_a_contract_are_collapsed` | no change |

### B. Futures contract construction and rolling methodology

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Which contract supplies a day's return | Each contract kept its bars up to its roll date; each day's return was taken from the eligible contract with the nearest roll date that had a price change that day. | A fixed schedule: one contract per delivery month in order; a return counts only if that contract was already held at the start of the day. | The Checkpoint 1 rule could take a day's return from another delivery month and move back to an earlier contract. | Rolls back to an earlier delivery month 125 to 0; one-day substitutions 95 to 0; rolls over 12 delivery months 29 to 1 (1985-2009, 54 instruments). | `src/tsmom/futures.py` | `tests/test_futures.py::test_never_rolls_back_to_an_earlier_contract`; `tests/test_futures.py::test_no_substitution_when_the_scheduled_contract_has_no_price`; `tests/test_build.py::test_no_roll_goes_back_or_jumps_to_a_distant_contract` | replication correction |
| Roll date | First notice day minus 1 business day where WRDS has a first notice day, otherwise last trading day minus the instrument's offset. | The earlier of last trading day minus the offset and first notice day minus 3 business days (roll.first_notice_buffer_days). | Energy and sugar contracts were held to expiry under the first rule; with a one-day buffer a roll delayed by a holiday landed on first notice day. | No contract earns a return on or after first notice day or after its last trading day (1985-2024). | `src/tsmom/futures.py`; `configs/config.defaults.yaml` | `tests/test_futures.py::test_roll_date_is_the_earlier_of_ltd_offset_and_fnd`; `tests/test_futures.py::test_position_is_out_before_first_notice_day_even_when_the_roll_slips`; `tests/test_build.py::test_no_contract_is_held_on_or_after_first_notice_day_or_past_expiry` | replication correction |
| Hand-off between contracts | No explicit hand-off: implied by which contract had the nearest roll date and a price change. | handoff_day: on the scheduled day (the Friday before, if it falls on a weekend) if the next contract settles; otherwise the current contract is kept until the next day the next contract settles. | The roll has to be decided from information available on the day. | Each roll is decided on the day from that day's data; a roll can only slip later. | `src/tsmom/futures.py` | `tests/test_futures.py::test_handoff_day_is_the_scheduled_day_or_the_next_day_with_a_price`; `tests/test_futures.py::test_future_prices_cannot_change_what_was_held_or_earned` | replication correction |
| Hand-off on the last day both contracts settle | Not present at Checkpoint 1. | Built on 14 December 2026 and replaced the same day by the forward-only rule above. | It placed 343 of 6,927 rolls before the scheduled day using settlements that were not yet known (69 on a missing observation nobody could foresee). | Recorded at the time: gross Sharpe ratio 1.358 with this rule, 1.349 with the forward-only rule. | `src/tsmom/futures.py` | `tests/test_futures.py::test_outgoing_contract_that_stops_early_is_not_rolled_early`; `tests/test_futures.py::test_future_prices_cannot_change_what_was_held_or_earned` | replication correction; intermediate (superseded) |
| One-business-day first-notice buffer | Present at Checkpoint 1 with the look-back selection. | Kept through the first corrections of 14 December 2026, then replaced by three business days. | Combined with the forward-only rule, 25 rolls in 1985-2024 landed on first notice day (the scheduled day was a holiday). | Recorded at the time: 25 contracts held on first notice day, then 0; gross Sharpe ratio 1.349 before and after. | `src/tsmom/futures.py` | `tests/test_build.py::test_no_contract_is_held_on_or_after_first_notice_day_or_past_expiry` | replication correction; intermediate (superseded) |
| Instruments listed under two WRDS contract codes | All codes pooled; for a delivery month under two codes, the contract with more price bars was kept. | A second code is used from a fixed delivery month (SwitchMonth in contrcodes.csv); Brent's old code ends at a fixed month (LastMonth). | 'More bars wins' depends on the whole price history, including prices after the date. | Every delivery month comes from one code fixed in advance, for eight instruments. | `configs/contrcodes.csv`; `src/tsmom/config.py`; `src/tsmom/futures.py` | `tests/test_futures.py::test_second_code_is_used_from_its_switch_month`; `tests/test_config.py::test_second_codes_have_a_switch_month`; `tests/test_config.py::test_last_month_closes_only_brents_old_code` | replication correction |
| Contracts with out-of-order roll dates | Could be selected like any other contract. | A contract whose roll date is not later than an earlier contract's is never held. | WRDS dates are out of order for a few contracts. | No return from such a contract. | `src/tsmom/futures.py` | `tests/test_futures.py::test_contract_with_an_out_of_order_roll_date_is_never_held` | replication correction |

### C. Missing observations and historical data corrections

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Missing settlement of the held contract | Another delivery month's price change was used for that day. | No return that day; the next return of the same contract spans the gap. | A substituted return belongs to a different contract and can count a move twice or not at all. | Each return is counted once and comes from the contract held. | `src/tsmom/futures.py` | `tests/test_futures.py::test_no_substitution_when_the_scheduled_contract_has_no_price`; `tests/test_futures.py::test_incoming_contract_missing_on_the_roll_day_counts_each_return_once`; `tests/test_futures.py::test_monthly_from_daily_never_zero_fills` | replication correction |
| Missing last trading day in WRDS | Filled with the contract's last price date. | Derived from the delivery month and the code's median expiry day. | The last price date is known only after the contract has stopped trading. | The roll date of these contracts no longer depends on their own later prices. | `src/tsmom/futures.py` | `tests/test_futures.py::test_missing_lasttrddate_is_derived_from_the_delivery_month` | replication correction |
| Wrong last trading days in WRDS | Used as given. | Seven contracts corrected to the exchange rule of the time (four Canadian dollar, two sugar, one FTSE 100), each with its reason. | The WRDS date is one to four weeks after the contract stopped trading, so stray prints entered the series. | The +4.6% Canadian dollar return of 20 December 1985 is +0.41%; the corrected dates also clean the nearest-contract series behind Table 6 and Fig. 7. | `configs/lasttrddate_overrides.csv`; `src/tsmom/config.py`; `src/tsmom/futures.py` | `tests/test_futures.py::test_lasttrddate_override_replaces_the_wrds_date`; `tests/test_config.py::test_lasttrddate_overrides_are_documented`; `tests/test_build.py::test_known_bad_observations_are_not_in_the_returns` | replication correction |
| Brent across the gap in the vendor data | Returns for 2002 to September 2003 came from two contracts held up to a year before expiry. | The old code is used to the June 1998 contract; nothing is held until the November 2003 contract of the new code. | The two far contracts were each the only price for a year. | Brent has no return from 15 May 1998 to 8 September 2003 and no position until September 2004. | `configs/contrcodes.csv`; `src/tsmom/futures.py` | `tests/test_futures.py::test_code_supplies_nothing_after_its_last_month`; `tests/test_config.py::test_last_month_closes_only_brents_old_code`; `tests/test_build.py::test_known_bad_observations_are_not_in_the_returns` | replication correction |
| Moves not captured at a roll | Not measured. | Every roll at which a move is not captured is listed with dates, size and cause: 71 in 1985-2009 and 3 in 2010-2024. | The forward-only rule cannot recover a move when the outgoing contract has no price on the roll day. | The limitation is stated and quantified; no value is filled in. | `report/roll_gaps.csv`; `README.md` | `report/roll_gaps.csv` | documentation improvement |
| Return missing after a position is decided | The position dropped out of the month's average, so the other positions were reweighted. | The position earns zero and stays in the 1/S_t average. | A return that goes missing after the decision must not change the weights decided before it. | One instrument-month in 1985-2009 (Brent, June 1998) and three in 2010-2024. Recorded at the time: the Sharpe ratio moved by 0.0001. | `src/tsmom/features.py` | `tests/test_features.py::test_a_missing_return_after_the_decision_does_not_reweight_the_others`; `tests/test_forecasts.py::test_a_position_whose_return_goes_missing_earns_zero_and_keeps_its_place` | replication correction |

### D. Instrument selection and exclusions

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Norwegian krone | Included; status 'to_decide'. 55 instruments. | Excluded from every table, figure and portfolio; raw data kept. 54 instruments. | 675 bars dated before their contract on a different price scale; three one-day returns of -99.9% in 2002-03. | Instruments 55 to 54. Recorded at the time: excluding the krone alone left the Sharpe ratio at 1.365. | `configs/instrumentconfig.csv`; `src/tsmom/config.py` | `tests/test_config.py::test_nok_is_excluded_and_its_raw_data_is_kept`; `tests/test_build.py::test_built_universe_is_54_instruments_without_nok` | replication correction |
| Swedish krona | Included; status 'to_decide'. | Kept; status 'core'. Its limits (history from May 2002, no volume before 2019) are in the README. | Its settlements pass the checks the krone failed. | No change to the series. | `configs/instrumentconfig.csv`; `README.md` | `tests/test_config.py::test_status_column_matches_proposal` | documentation improvement |

### E. Look-ahead bias prevention

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Roll decisions | Depended on later data in three ways: the code with more bars, a missing expiry filled with the last price, and the nearest contract with a price change. | Use only the schedule and that day's settlements. | Look-ahead in the construction of the return series. | Deleting or changing any later price leaves every earlier held contract and return unchanged. | `src/tsmom/futures.py` | `tests/test_futures.py::test_future_prices_cannot_change_what_was_held_or_earned`; `tests/test_build.py::test_real_series_up_to_a_day_do_not_depend_on_later_prices` | replication correction |
| Signals, volatility and weights | Lagged one month before being applied to returns; not tested. | The same one-month lag, now tested by changing future returns. | Causality was stated but not checked. | No number changed. | `src/tsmom/features.py` | `tests/test_features.py::test_future_returns_cannot_change_past_signals_weights_or_the_instrument_count`; `tests/test_features.py::test_ex_ante_vol_is_annualised_and_causal` | testing and reproducibility |
| Extension evaluation date | Not applicable (no extension). | extension.evaluate_through cuts every input before anything is computed; 2010-2024 was opened once, after the specification and code were fixed on 1985-2009. | To keep the out-of-sample period unseen while the strategies were specified. | The manifests of 14 December 2026 record the state before and after the period was opened. | `src/tsmom/extension.py`; `configs/config.defaults.yaml`; `report/extension_manifest_through_2009-12.txt`; `report/extension_manifest_through_2024-12.txt` | `tests/test_extension.py::test_nothing_after_the_gate_is_written`; `tests/test_extension.py::test_real_results_up_to_a_month_do_not_depend_on_later_data` | extension |

### F. Volatility estimation and portfolio construction

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Volatility estimate, 12-month signal, 40% scaling | Exponentially weighted variance of daily returns, centre of mass 60 days, annualised by 261; sign of the past 12-month return; 40% / sigma. | Unchanged. | None needed. | None. | `src/tsmom/features.py` (these functions unchanged) | `tests/test_features.py::test_ex_ante_vol_is_annualised_and_causal`; `tests/test_features.py::test_weights_are_sign_times_target_over_sigma` | no change |
| Eligibility | At least 12 monthly returns in total and 60 daily returns. | A return in each of the latest 12 months and 60 daily returns. | A series that stops and starts again should re-enter only with a full year of new returns. | In 1985-2009 only Brent is affected (after its restart); the 12-month strategy is unchanged, the passive long and short look-backs lose those months. | `src/tsmom/features.py` | `tests/test_features.py::test_eligibility_entry_rule`; `tests/test_features.py::test_eligibility_starts_again_after_a_gap` | replication correction |
| Maximum drawdown | Measured from the running peak of cumulative wealth. | The same, with wealth of 1 before the first return, so a loss in the first month counts. | A first-month loss was not a drawdown under the first definition. | No reported 1985-2009 number changed (the Checkpoint 1 series gives −15.4% under both definitions). | `src/tsmom/evaluation.py` | `tests/test_evaluation.py::test_a_loss_in_the_first_month_is_a_drawdown` | replication correction |

### G. Regression methodology and statistical inference

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Regression specifications of the replication | Tables 2, 3, 5 and 6 and Fig. 1 as in the final build, with AQR's global market and the CRSP 10-year Treasury return as stand-ins. | Unchanged. | None needed. | None. | `src/tsmom/models.py`; `src/tsmom/pipeline.py`; `src/tsmom/evaluation.py` | `tests/test_models.py::test_factor_regression_alpha` | no change |
| Failed regressions and exhibits | pipeline._try caught any exception, printed '[skip]' and continued; a failed Fig. 1 lag regression was skipped. | A required exhibit or regression that fails stops the run and names itself; only a missing optional input file is tolerated, and it is printed. | The professor's feedback: broad exception handling can skip an exhibit silently. | No earlier run had skipped a result; a failure can no longer pass unnoticed. | `src/tsmom/pipeline.py`; `src/tsmom/models.py` | `tests/test_fail_loudly.py::test_a_required_exhibit_that_fails_raises_and_names_the_exhibit`; `tests/test_fail_loudly.py::test_a_failed_lag_regression_says_panel_specification_and_lag`; `tests/test_fail_loudly.py::test_the_pipeline_has_no_silent_skip` | replication correction |
| Inference for the extension | Not applicable. | Alpha regressions with Newey-West standard errors, 4 lags; one pre-specified test (net D on net A, 2010-2024). | Specified before 2010-2024 was opened. | New results. | `src/tsmom/extension.py`; `report/extension_specification.md` | `tests/test_extension.py::test_alpha_regression_recovers_a_known_alpha_and_beta`; `tests/test_extension.py::test_regression_table_labels_alphas_and_marks_only_the_primary_test` | extension |

### H. Benchmark selection and AQR comparisons

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| AQR comparison | One comparison, with AQR's monthly-updated TSMOM factor (correlation 0.911). | AQR's original paper data first (correlation 0.886); the updated factor second (correlation 0.917). | The series AQR distributes with the paper is the like-for-like benchmark for 1985-2009. | The headline correlation is reported against the paper's own series. The Checkpoint 1 series correlates 0.878 with it (computed for this audit). | `src/tsmom/pipeline.py`; `results/replication/tables/aqr_comparison.csv` | `scripts/05_verify.py` (replication: AQR comparison) | replication correction |
| AQR benchmark by period and rolling Sharpe ratio | Not present. | Strategy A against AQR's updated factor for 1985-2009 and 2010-2024, and 60-month rolling Sharpe ratios. | The original paper data end in 2009. | New results. | `src/tsmom/robustness.py`; `results/extension/robustness/aqr_benchmark_by_period.csv`, aqr_rolling_sharpe.csv | `tests/test_robustness.py::test_aqr_benchmark_matches_months_and_does_not_restart_at_the_period_boundary`; `tests/test_robustness.py::test_rolling_sharpe_uses_complete_windows_and_the_sample_standard_deviation` | robustness check |

### I. Replication exhibits and corrections

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Paper-versus-replication table | The README listed each exhibit with 'yes' and a few numbers; no published values were stored. | 682 published numbers of Fig. 2 and Tables 2 to 6 with exhibit, panel and page, beside the replicated value and the difference. | The professor's feedback: commit a paper-vs-replication table (Tables 2-5, Fig. 2). | Every comparison with the paper is traceable to a page and a result file. | `configs/paper_reference.csv`; `src/tsmom/comparison.py`; `report/paper_vs_replication.md`; `report/paper_vs_replication.csv` | `tests/test_comparison.py`; `scripts/05_verify.py` (paper vs replication) | replication correction |
| Coverage of Table 2 Panels B to E and Table 5 Panels A and C | Not applicable. | The comparison of 15 December 2026 held one cell of each of Panels B to E and 38 of the 90 values of Table 5 Panel A. All 320 cells of Table 2 and every printed value of Table 5 are now listed; values the replication does not compute are marked 'not replicated' with the reason. | This audit found the omissions when the comparison was checked against the article's pages. | Rows 374 to 682. No replication result changed. | `configs/paper_reference.csv`; `src/tsmom/comparison.py` | `tests/test_comparison.py::test_reference_covers_figure_2_and_tables_2_to_5_panel_by_panel` | documentation improvement |
| Partial matches (Fig. 2, Table 6, Fig. 7 Panels B and C) | Marked 'yes' or 'qualitative' in the README without explanation. | Each has a note that separates what was verified from what is plausible but untested. | The professor's feedback: partial matches not yet explained. | No number changed. | `report/paper_vs_replication.md` ('Partial matches'); `src/tsmom/comparison.py` | `tests/test_comparison.py` | documentation improvement |
| Fig. 7 impulse responses | All three panels were written to one file name (fig7_irf_panel.csv), so two of them were overwritten. | One file per panel: fig7_irf_futures.csv, fig7_irf_spot.csv, fig7_irf_roll.csv. | An exhibit's data must not overwrite another's. | All three panels are on disk; the figure itself was not affected. | `src/tsmom/pipeline.py` | `tests/test_fail_loudly.py::test_figure_7_writes_one_file_per_panel`; `tests/test_fail_loudly.py::test_figure_7_exports_are_complete_and_stale_files_are_gone` | replication correction |
| Stale table2_kh_*.csv files | 5 files in results/replication/tables that the code no longer wrote. | Deleted; make verify compares the list of result files exactly. | The professor's feedback: remove stale outputs. | Result tables 52 to 49; every file in results/ is written by the current code. | `scripts/05_verify.py` | `tests/test_fail_loudly.py::test_figure_7_exports_are_complete_and_stale_files_are_gone`; `scripts/05_verify.py` (replication: exact file lists) | replication correction |

### J. Out-of-sample analysis

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Out-of-sample period | make extend was a placeholder for a 2010-2026 rerun; results/extension was empty; extension_end 2026-03-31. | January 2010 to December 2024: the paper's exhibits and strategies A to D. | After 2024 the US 5- and 10-year notes (April 2025) and the CME group series (April 2026) end in WRDS. | New results; 52 to 54 instruments hold a position every month. | `scripts/04_extend.py`; `src/tsmom/extension.py`; `configs/config.defaults.yaml`; `results/extension`/ | `tests/test_extension.py::test_both_periods_have_every_month`; `tests/test_extension.py::test_the_gate_decides_which_periods_are_evaluated` | extension |

### K. Alternative momentum strategies

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Strategies B, C and D | Not present. | Trend score X(k) = past k-month return / (sigma x sqrt(k/12)); B caps X(12) at 1, C at 2, D averages five capped horizons, multiplies by 1.25 and caps at 2. A is the replication's rule. | The extension's question: does sizing by trend strength help after costs. | New results; strategy A equals the frozen replication in every month. | `src/tsmom/forecasts.py`; `src/tsmom/extension.py`; `report/extension_specification.md` | `tests/test_forecasts.py`; `tests/test_extension.py::test_strategy_a_is_the_frozen_step_11_baseline_month_for_month` | extension |

### L. Transaction cost methodology

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Transaction costs | None modelled. | Baltas and Kosowski's roll-over and rebalancing rates by asset class, at 0, 0.5, 1 and 2 times; the two Australian bond futures costed on true notional. | The proposal promised returns after costs. | New results: gross and net returns for A to D. | `src/tsmom/costs.py`; `configs/config.defaults.yaml`; `report/extension_specification.md` | `tests/test_costs.py` | extension |

### M. Robustness and supplementary analyses

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Factor exposures, cross-sectional momentum, market conditions | Replication tables only. | The paper's factor regressions for A to D in both periods, TSMOM against XSMOM and passive long, equity stress months. | Additional instructions for the extension. | New results. | `src/tsmom/robustness.py`; `results/extension/robustness`/ | `tests/test_robustness.py` | robustness check |
| Supplementary diagnostics for the presentation | Not present. | Asset-class contributions of strategy A, tests of a zero mean net return, drawdown series and episodes, speculator position counts. Post hoc and descriptive. | Requested for the presentation after all results had been seen. | New results; no earlier file changed. | `src/tsmom/supplementary.py`; `results/extension/supplementary`/ | `tests/test_supplementary.py` | robustness check |

### N. Automated testing and validation

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Unit and build tests | No tests/ folder in the submission. Six test files existed on an author's machine and were not part of it. | 18 test files, 172 test functions. | The professor's feedback: make test points to a missing tests/. | Results are checked by code on every rebuild. | `tests/` | make test | testing and reproducibility |
| make verify | Compared two file counts with expected minimums and printed five numbers. | 53 checks on file lists, columns, panels and numbers; exits non-zero on a failure. | The first script could not detect a wrong number. | A stale, missing or inconsistent result file fails the build. | `scripts/05_verify.py`; `report/final_verification_report.txt` | make verify | testing and reproducibility |

### O. Repository structure and reproducibility

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| Folders | No tests/ and no report/ folder. | tests/ and report/ are part of the repository. | The professor's feedback. | The documents and tests the feedback asked for exist. | `tests/`; `report/` | `scripts/05_verify.py` (repository: `tests/`, `report/` and the documents the feedback asked for) | testing and reproducibility |
| One-command rebuild and manifests | make all (download, build, replicate, extend). | make reproduce (clean, build, replicate, extend, presentation, verify, test); SHA-256 manifests of code, settings and results at each stage. | To show that the delivered results are what the code produces. | A fresh unzip rebuilds byte-identical results. | `Makefile`; `scripts/06_spec_hash.py`; `scripts/07_final_manifest.py`; `report/final_submission_manifest.txt` | `report/final_submission_manifest.txt` | testing and reproducibility |
| .gitignore | Ignores everything under results/ and data/ except .gitkeep files. | Unchanged. | None made. | None for a submission by ZIP, which includes results/. | `.gitignore` | `report/checkpoint1_file_inventory.csv` (column ignored_by_gitignore) | no change |

### P. Documentation, figures and presentation materials

| Area | Original implementation | Final implementation | Reason | Effect on results or reliability | Files | Test or verification | Classification |
|---|---|---|---|---|---|---|---|
| README and written documentation | README of 62 lines. | README with universe and roll rule, assumptions, exhibits, limitations and file map; extension specification; code walkthrough; run log; step notes. | To make each choice and limitation readable without the code. | No number changed. | `README.md`; `report/extension_specification.md`; `report/code_walkthrough.tex`; `report/extension_runlog.md` | `scripts/05_verify.py` (repository: no machine-specific path or credential) | documentation improvement |
| Figures and dashboard | Nine replication figures. | The same nine for each period, thirteen two-period figures with their data, six supplementary charts and an HTML dashboard. | To show both periods side by side. | New files. | `src/tsmom/exhibits.py`; `src/tsmom/supplementary.py`; `results/extension/exhibits`/; `results/extension/dashboard.html` | `tests/test_exhibits.py` | documentation improvement |
| Presentation values, equations and this comparison | Not present. | Every number on a slide traced to one cell of one result file; equations with sources; the Checkpoint 1 comparison and file inventory. | The presentation's numbers have to come from the repository. | No result changed. | `src/tsmom/presentation.py`; `src/tsmom/audit.py`; `scripts/08_presentation.py`; `scripts/09_checkpoint1_audit.py`; `results/presentation`/; `report/checkpoint1_evolution.md` | `tests/test_presentation.py` | documentation improvement |

## 6. File-level inventory

`report/checkpoint1_file_inventory.csv` lists every file of the Checkpoint 1 submission and of this repository outside `data/`, with its status. No file was renamed. The 182 raw data files are byte-identical in the two versions.

| Group | Added | Modified | Unchanged | Deleted |
|---|---:|---:|---:|---:|
| documents | 59 | 0 | 0 | 0 |
| generated results | 224 | 55 | 0 | 10 |
| other | 0 | 0 | 1 | 0 |
| repository root | 0 | 2 | 4 | 0 |
| scripts | 5 | 5 | 7 | 0 |
| settings and reference data | 11 | 4 | 2 | 0 |
| source code | 12 | 7 | 4 | 0 |
| tests | 19 | 0 | 0 | 0 |
| Total | 330 | 73 | 18 | 10 |

285 of these paths are under `results/`, which `.gitignore` lists at Checkpoint 1 and now. The project is submitted as a ZIP, which includes them.

Modified files outside `results/`: `Makefile`, `README.md`, `configs/config.defaults.yaml`, `configs/config.yaml`, `configs/contrcodes.csv`, `configs/instrumentconfig.csv`, `scripts/01_get_data.py`, `scripts/02_build_dataset.py`, `scripts/03_replicate.py`, `scripts/04_extend.py`, `scripts/05_verify.py`, `src/tsmom/config.py`, `src/tsmom/data.py`, `src/tsmom/evaluation.py`, `src/tsmom/features.py`, `src/tsmom/futures.py`, `src/tsmom/models.py`, `src/tsmom/pipeline.py`.

Deleted files: `results/extension/figures/.gitkeep`, `results/extension/tables/.gitkeep`, `results/replication/figures/.gitkeep`, `results/replication/tables/.gitkeep`, `results/replication/tables/fig7_irf_panel.csv`, `results/replication/tables/table2_kh_long.csv`, `results/replication/tables/table2_kh_sharpe.csv`, `results/replication/tables/table2_kh_t_alpha.csv`, `results/replication/tables/table2_kh_t_alpha_nw.csv`, `results/replication/tables/table2_kh_t_mean.csv`.
