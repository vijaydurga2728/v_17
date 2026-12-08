# Cycle 31: VIX term-structure filter on long US500, pre-registration

Date: 2026-12-08. Status: APPROVED by the user 2026-12-08 and frozen. No profit or loss run had been made at commit time.
One run, no tuning. One rescue test is allowed only if it is written and committed before it runs.

## 0. Question and prior evidence

- Question: does stepping out of a long US500 position while VIX is above VIX3M (term structure in
  backwardation, a stress signal) improve risk-adjusted return enough to pass FTMO?
- This is a filter on constant long exposure, not a stand-alone signal. The base is buy-and-hold US500.
- Evidence: term-structure backwardation is widely used by practitioners as a stress flag. I know of no
  peer-reviewed study proving it improves equity index Sharpe after costs; treat this as unproven.
- Known risk to the idea: the best index days often come inside stress periods (rebounds), so a filter
  can cut losses and gains together.
- What I already know about this period: 2020 crash (backwardation, the filter likely exits) and the slow
  2022 fall (often in contango, the filter likely stays in). This general knowledge comes before the test.
- Prior chance of passing every gate: about 5%.

## 1. Data

- US500: `data/bars_d1_ny17/USA500IDXUSD/d1.parquet` (daily bid/ask bars, NY 17:00 close),
  2015-01-01 to 2026-10-14.
- VIX and VIX3M: `data/external/vix/` via `v17.data.external.load_vix` and `align` (VIX close dated D is
  used from D + 1 day; see `docs/research/2026-12-08-external-filter-data.md`).
- Test days: US500 bar days from the first day with a VIX ratio to the last bar day. No holdout.

## 2. Rules

| Item | Value |
|---|---|
| Stress signal | ratio = VIX close / VIX3M close, as aligned to bar day t (latest close known on day t) |
| Calm | ratio < 1.00 |
| Filtered position over close t to close t+1 | long US500 if calm on day t, else flat |
| Unfiltered (comparison) | long US500 every day |
| Exposure | fixed notional = L x starting balance, L = 1.0, not compounded |
| Execution | at the close of day t, the day the state changes |
| Stop, target, other filters | none |

The 1.00 threshold is the natural contango/backwardation boundary. It is not fitted.

## 3. Returns and costs

FTMO's real US500 spread and swap are **not verified**.

- Held interval t to t+1: return = mid_{t+1} / mid_t - 1 - financing x nights / 365, where
  nights = calendar days from t to t+1 and mid = (bid close + ask close) / 2.
- Entry at close t: extra cost (ask_t - mid_t) / mid_t. Exit at close t: extra cost (mid_t - bid_t) / mid_t.
  Stress multiplies these half-spreads by 2.
- Financing on long index CFDs, fixed annual rate: base 4%, stress 7%. (Real broker financing is the
  benchmark rate plus a markup; rates moved from near 0% to about 5% in this period.)
- The unfiltered series enters at the first test day and pays no further spread.
- Daily return series include 0 for flat days.

## 4. Gates (all must pass)

| Gate | Condition |
|---|---|
| G0 | At least 20 flat episodes (precondition for G1) |
| G1 | Filtered Sharpe beats the circular-shift null, p <= 0.0016 (0.05 divided by 31 cycles) |
| G2 | Filtered max drawdown <= 0.6 x unfiltered max drawdown (base costs) |
| G3 | Stress costs: filtered Sharpe >= unfiltered Sharpe and filtered Sharpe >= 0.30 |
| G4 | Filtered return >= 0 in at least 8 of the 11 full years 2015-2025 |
| G5 | FTMO simulation at L = 1.0: both phases (+10%, then +5%) passed in >= 50% of runs; 5% daily or 10% total limit hit in <= 10% |

- Sharpe = mean / standard deviation of daily returns x sqrt(252).
- G1 null: shift the whole calm/flat mask circularly by every offset 1..n-1 over the test days and rerun
  with base costs. This keeps the number and length of flat episodes and the number of switches.
  p = (1 + count of shifted Sharpes >= real Sharpe) / n.
- Drawdown: largest fall of cumulative simple return (sum of daily returns x L) from its running peak,
  starting at 0.
- G5: 5-day block bootstrap of daily filtered returns x L, 10,000 runs, seed 20261208, no time limit,
  runs capped at 1,500 trading days (a capped run counts as not passed). Fail if a daily step <= -5% or
  equity <= -10%. Phase 2 restarts from 0.
- Reported only: unfiltered G2-G5 values; days in market; number of switches; US100 and US30 with the
  same VIX signal; L = 0.5 and L = 2.0 for G5; 2026 partial year.

## 5. Verification before any result is shown

Unit tests first. A second, independently written implementation must match the daily return series to
1e-12. At least 20 switch days are checked by hand against raw VIX files and bars.

## 6. Decision

- Any gate fails: shelve, unless one rescue test is pre-registered and committed before it runs.
- All pass: demo forward test only, under new frozen kill rules. No challenge fee.

## 7. Known limits

- Daily bars miss intraday moves, so the 5% daily-limit check understates real breach risk.
- The signal is one day stale on purpose (no same-day VIX), which can cost part of the effect.
- Financing is a fixed guess; in 2016-2021 real rates were lower, in 2023-2025 higher.
- About 11 years and few stress episodes: a pass is still thin evidence.
