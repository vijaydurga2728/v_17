# Cycle 29: DE40 range breakout, pre-registration

Date: 2026-12-04. Status: APPROVED by the user 2026-12-04 and frozen. No profit or loss run had been made at commit time.
This is the final intraday research test for FTMO. One run, no tuning, no rescue test.

## 0. Prior evidence

- Source: https://fxvps.biz/blog/dax-opening-range-breakout-14-year-study/ (vendor marketing, no code, no data
  vendor, no cost value). Claims H1: PF 1.25, 2,199 trades, +206R, max DD 21.4R, 2013-2026.
- Its yearly table sums to about +153R, not +206R. PF 1.22 and 1.25 both appear for DE40.
- Our data lies inside the source's period. This is a replication on a second feed, **not** an out-of-sample
  test. It can reject the idea. It cannot prove it.
- Prior chance of passing every gate: about 5% or less.

## 1. Data

- `data/bars_m1_paired/DE40` (IC Markets MT5 M1), 2021-01-04 to 2026-11-20.
- Defect found by audit: `scripts/ingest_gold_dax.py` converted server time with `Europe/Helsinki`. The server
  runs on New York + 7 hours. The loader corrects this (134,574 rows move by one hour; the cash open then
  appears at 09:00 Berlin in the mismatch weeks). Stored files are not changed.
- A day is used if at least 324 of the 360 range minutes (90%) exist. Skipped days are counted and reported.

## 2. Rules

| Item | Value | Stated by source |
|---|---|---|
| Range | High and low of bid bars 03:00-08:59 Europe/Berlin | Times yes; excluding the 09:00 bar is our choice |
| Entry | Buy stop at range high, sell stop at range low, no buffer, active 09:00-12:59 | Stops yes; no buffer is our choice |
| One trade a day | First trigger cancels the other side | "One per day"; cancelling is our choice |
| Stop | Opposite side of the range; R = range height | Yes |
| Target | Entry level plus or minus 2R | Yes |
| Time exit | Market at the 13:00 Berlin open | Yes |
| Execution bars | M1 | Our choice: the source's "H1" is not explained |
| Same bar | Stop before target; no target on the entry bar; both entries triggered in one bar = loss of 1R plus costs | Stop first yes; rest our choice |
| Gap | If price is already past a level, fill at that bar's open | Our choice |
| Filters | None (no weekday, range size or news filter) | None stated |

Longs fill on ask and exit on bid. Shorts fill on bid and exit on ask.

## 3. Costs

Real FTMO GER40 spread and commission are **not verified**.

- Base: spread = the larger of recorded spread and 1.0 point; plus 1.0 point slippage on stop entry, stop exit
  and time exit. Target fills have no slippage. No commission. No swap (flat intraday).
- Stress: spread floor 2.0 points, slippage 2.0 points.

## 4. Gates (all must pass)

| Gate | Condition |
|---|---|
| G1 | Base PF >= 1.30 |
| G2 | At least 200 trades |
| G3 | Mean R beats random entries, p <= 0.002 (0.05 divided by about 27 cycles) |
| G4 | Base max drawdown <= 28R (7% at 0.25% risk) |
| G5 | Stress PF >= 1.15 |
| G6 | At least 4 of the 5 full years 2021-2025 have positive total R |
| G7 | FTMO simulation at 0.25% risk: both phases (+10%, then +5%) passed in >= 50% of runs, 10% limit hit in <= 10% |

- G3 null: same days with a trade, direction random, entry at the open of a random minute 09:00-12:59, stop one
  range height away, target 2R, same exit and costs. 10,000 repetitions.
- G7: 5-day block bootstrap of daily R, 10,000 runs, no time limit, runs capped at 1,500 trading days (a capped
  run counts as not passed).
- Reported only: the slice from 2026-06-10 (after publication), long and short separately, skipped days.

## 5. Verification before any result is shown

Unit tests first. A second, independently written implementation must match every trade. At least 20 trades are
checked by hand against raw bars.

## 6. Decision

- Any gate fails: retire. Intraday research for FTMO ends.
- All pass: demo forward test only, under new frozen kill rules. No challenge fee.

## 7. Implementation conventions (added before the commit and before any run)

- Ask = bid + max(recorded spread, floor), per bar, for triggers and fills.
- Long: entry max(level, ask open) + slip; stop exit min(stop, bid open) - slip; target fill max(target, bid open).
  Short is the mirror image.
- R = range high - range low (bid). Result in R = price difference / R.
- Time exit: open of the first bar at or after 13:00 Berlin that day (bid for long, ask for short) with slip;
  if there is none, the close of the day's last bar.
- Both entries in one bar: result = -1 - (spread of that bar + 2 x slip) / R.
- Eligible day: a Monday-Friday Berlin date with at least 324 range minutes. Days without a trigger are 0R.
- PF = sum of winning R / absolute sum of losing R. Drawdown is on the running total of closed trades.
- G3: random entry at that bar's open (long ask + slip, short bid - slip); stop one R from the fill, target two R;
  stop checked on the entry bar, target not. p = (1 + count of random means >= real mean) / (1 + repetitions).
- G7: eligible days including 0R days; fixed risk of 0.25% of the starting balance per R, not compounded.
  Phase 2 restarts from a fresh balance.
