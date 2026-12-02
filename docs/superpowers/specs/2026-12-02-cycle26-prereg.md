# Cycle 26 — ICT sweep → MSS → FVG with FTMO risk guard: pre-registration

Date frozen: 2026-12-02. Branch `cycle26-ict-ftmo` (worktree `.worktrees/cycle26`), base `a4edfd7`.
Source spec: "ICT FTMO Strategy Spec", 2 Dec 2026 (pasted by user). Decisions below come from grilling
rounds 1-3 on 2026-12-02. Nothing in this file may change after the setup count (step 3) runs; any
later change is a deviation and must be logged in a separate section with a reason.

## 0. Status of the ICT commitment (Q1)

Cycle 23 (2026-11-19) recorded: "a fail closes ICT permanently, no rescue filters, no c24 ICT variant".
This spec is mostly the c21 Model A chain (0 trades, NAS100/SPX/US30, 2018-2024) with looser
tolerances, i.e. close to a rescue filter. Therefore:

- The commitment is **not** broken yet. Step 3 (setup count) uses no P&L and cannot be tuned for results.
- Setup count < 200 on the in-sample period → ICT closed for good. Nothing more is run.
- Setup count >= 200 → c26 is a documented exception to the cycle 23 commitment, with a binding rule:
  **if c26 fails any gate, there is no c27 ICT variant.**

## 1. Order of work (frozen)

1. Approve the rule-reading table (§5). Done 2026-12-02.
2. Freeze this document (commit).
3. Stage-by-stage setup count on in-sample data + hand-check 10 "no sweep" days on charts.
4. Decide Q1 (§0).
5. Only then any P&L test (§7).

## 2. Market and data (Q3, Q7)

- NAS100 only. Feed: Dukascopy-style paired bid/ask M1, `USATECHIDXUSD`
  (`.worktrees/sb-6-engine-gate/data/bars/USATECHIDXUSD/{dev,holdout}`), 2015-01-01 to 2026-10-14.
- Split by calendar time, 70/30:
  - In-sample (IS): trading dates 2015-01-01 .. 2023-03-31.
  - Out-of-sample (OOS): trading dates 2023-04-01 .. 2026-10-14. Locked until §7 step 3.
- Known limit, recorded: this data was already used by ICT cycles without P&L tuning — c19 (2015-2017)
  and c21/c23 (2018-2024). c21's funnel failure (where it rejected days) shaped this spec's looser
  tolerances. So the OOS period is not fully unseen; no P&L result has been tuned on it.
- XAUUSD is not tested. It may only be a later confirmation market if NAS100 passes every gate.

## 3. Costs (Q13)

- Spread: per M1 bar, the larger of the feed spread (ask − bid) and FTMO's US100.cash spread for that
  hour. FTMO's hourly profile comes from an MT5 tick-spread logger run for one week on an FTMO Free
  Trial (London + NY AM). Until it exists, only the setup count (no P&L) may run, on feed spread.
- Commission: 0 (FTMO index CFDs are commission-free; FTMO blog "Zero commissions on indices").
  To be reconfirmed on the US100.cash specification.
- Slippage: at least 1 tick adverse on every fill, entry and exit, including limit fills.
- Swap: 0, because every position is flat by 15:45 NY. To be confirmed on the US100.cash specification
  that no swap applies to positions opened and closed the same day.
- Cost stress: 2× spread and 2× slippage. Must widen around mid without breaking bid/ask OHLC bounds
  (c21 `widen_costs` defect — do not reuse it as is).
- Every trade R includes spread and slippage.

## 4. Strategy (source spec steps 1-9, defaults only)

Defaults only can pass or fail (Q6): entry at FVG top, break-even at +1R (variant A), kill zones London
02:00-05:00 and NY AM 08:30-11:00 NY. Every other variant and parameter is a sensitivity check only.

Additional frozen rules:
- Flat by 15:45 NY every day (Q9). No overnight holds. No position is ever open at the Prague-midnight
  reset (18:00 NY).
- No entries Friday after 11:00 NY (source spec).
- News blackout (Q4): USD CPI, NFP, FOMC statement, advance GDP. No new orders from T−15 to T+15 min;
  pending orders cancelled at T−15. Positions already open are held. Schedule built in code for
  2015-2026: FOMC dates entered by hand from the Fed's published calendars (not derived); NFP dates
  include holiday and shutdown moves (2018-19, 2025). Pass bar, fixed before checking: >= 95% of
  high-impact US events of these four types in `data/calendar/ff_2021_2024.json` matched to within
  5 minutes. FTMO's own 2-minute news restriction does not apply in Challenge/Verification.
- Risk guard frozen (Q6): 0.5% risk per trade, internal daily stop −2.0% (equity vs day-start
  balance), internal max-loss floor −7.0% vs initial balance, 1 open position, max 2 trades/day,
  throttle and profit lock as in the source spec.

## 5. Rule-reading table (Q14, frozen)

All price logic uses bid bars. Fills use ask for buys (bid + spread). ATR = Wilder ATR(14) of the given
timeframe, read from the last closed bar at that moment. Shorts mirror longs exactly.

| # | Rule | Reading |
|---|---|---|
| C1 | Clocks | NY wall time and Prague wall time each come from their own zoneinfo (`America/New_York`, `Europe/Prague`). No fixed offsets. Unit test covers the US/EU DST mismatch weeks (March, Oct/Nov). |
| B1 | H4 swing | 3-bar fractal (1 bar each side); confirmed only after the right-hand bar closes. |
| B2 | H4 structure | Direction of the most recent H4 close beyond the latest confirmed swing high (bull) or swing low (bear), as of 00:00 NY. |
| B3 | Dealing range | Bull: last confirmed swing low → the swing high after it; 50% = midpoint. Bear mirrors. |
| B4 | Daily bar | Session ends 17:00 NY. "Previous daily close" and PDH/PDL use this session. |
| B5 | Conflict | H4 bull but previous daily close <= midpoint → no trades that day. Bear mirrors. |
| B6 | Draw on liquidity | Candidates: PDH, previous-week high, equal highs (two confirmed H1 fractal highs within 0.1×ATR(14,H1), over the last 5 days). Every candidate must be untraded-through as of 00:00 NY. Take the nearest above the 00:00 price. No candidate → no trades. |
| R1 | Reference levels | Bullish bias: only lows count (Asian low, London low, PDL). Bearish: only highs. London KZ: Asian level only. NY AM: London level + PDL/PDH. |
| R2 | Level already taken | Per level. A level broken before its KZ opens is dead; other levels stay valid. For NY AM, a London level broken 05:00-08:30 counts as already taken. |
| S1 | Sweep | An M1 bid low below level − 1 tick. If several levels are swept, the first one breached in the KZ counts. |
| S2 | Sweep low and depth | Sweep low = lowest low from breach to MSS. ATR(M15) fixed at the breach (last closed M15 bar). Depth > 1.0×ATR(M15) → setup for that level dead. |
| M1 | MSS reference | Most recent confirmed M5 fractal high before the current sweep-low bar; re-picked whenever the sweep low moves lower. |
| M2 | Displacement | Breaking candle closes above the reference and its body >= 1.5× mean body of the previous 20 M5 candles (excluding the breaking candle). |
| M3 | MSS timing | At most 12 M5 bars from the sweep-low bar to the MSS bar, both inclusive. |
| F1 | FVG window and order time | Candle 1 at or after the sweep-low bar; candle 3 at or before the bar after the MSS bar. Order is placed at the later of the candle-3 close and the MSS-bar close. |
| F2 | FVG discount | FVG top <= sweep low + 50% × (highest high of the leg − sweep low). If several FVGs qualify, use the lowest. |
| F3 | FVG minimum size | Candle-3 low − candle-1 high >= 0.15×ATR(14,M5), ATR read at candle 3. |
| T1 | Target | Nearer of the DOL and the opposite side of the swept level's range: Asian low ↔ Asian high, London low ↔ London high, PDL ↔ PDH. |
| T2 | Stop and R:R | Stop = sweep low − (spread at order time + 0.1×ATR(14,M5)). Gross (target − entry)/(entry − stop) >= 2.0. Stop distance within [0.3, 1.5] × ATR(M15) at the sweep. |
| G1 | Same-bar ties | If one M1 bar touches both stop and target, the stop counts. If it fills the order and touches the stop, the stop counts. |
| G2 | Break-even (variant A) | Once bid reaches +1R, stop moves to entry + spread + slippage. |
| G3 | One setup per KZ | Once an order is placed, that KZ is finished even if the order is cancelled. A NY AM setup is skipped if the London position is still open. |
| G4 | Order cancel | KZ ends unfilled; price reaches +1R before fill; bid trades below the sweep low before fill; news T−15. |
| N1 | News events | USD CPI, NFP, FOMC statement, advance GDP. Open positions are held through releases. |
| D1 | Days left out | Days the NYSE is closed, early-close days, days with missing M1 bars (c21 R27-R29). |

Reference windows (NY): Asian range 20:00-00:00 (previous evening), London range 02:00-05:00.

## 6. Setup count (Q2, step 3)

- In-sample only, default rules, feed spread, no costs beyond the stop buffer, no news stage (news is a
  P&L-stage filter; the count without it is an upper bound, so a count < 200 is still conclusive).
- Report days surviving each stage: valid day → bias → kill zone → sweep → MSS → FVG → R:R >= 2
  (with stop bounds). Report per KZ and per year.
- Kill rule: fewer than 200 setups reaching an order on the IS period → shelve, ICT closed (§0).
- Before trusting the funnel, hand-check 10 days rejected at "no sweep" against M1/M5 charts.

## 7. Testing protocol (runs only if §6 passes)

Order, as the source spec, with these changes:
1. Baseline IS backtest, full costs, defaults, >= 200 trades.
2. Sensitivity sweep of each parameter over its range: plateau check, never a pass candidate.
3. OOS run of the frozen defaults, once. No re-tuning.
4. Walk-forward (Q10): defaults only, 12 m / 3 m windows stepped quarterly, stability check only,
   not a gate. (Replaces the source spec's "optimise / test" wording.)
5. Random-entry benchmark (Q18): for each real OOS trade, a random entry minute in the same KZ, same
   day, same direction, at market; real trade's stop and target distances; same management and
   flat-by-15:45. 1,000 runs. Statistic: OOS expectancy in R. Pass: strategy above the 95th percentile.
   Limits: random entries fill at market (slightly worse than limit fills); they only fall on days with
   a real trade, so the test checks entry timing, not day selection.
6. Permutation test (Q12): shuffle M1 returns within each day, keeping each bar's high/low/close
   relative to its open; rebuild M5/M15/H1/H4/D1; rerun the full strategy on IS 1,000 times;
   p = (k + 1)/1001. Tests whether the intraday sequence carries an edge given each day's path (daily
   open and close are preserved, so daily bias is intact).
7. Monte Carlo (Q19): drawdown % = R × 0.5%, guard off. 10,000 shuffles and 10,000 bootstrap resamples
   of the OOS trades; the <= 6% check applies to the worse of the two 95th percentiles.
8. Cost stress: 2× spread and slippage; PF >= 1.1.
9. FTMO simulation (Q11), defined below.

### FTMO simulation (frozen definition)

- Input: every OOS setup generated as an R result **without** any guard blocking, each with its
  1-minute open-P&L path in R. The guard, sizing, throttle and profit lock are applied separately
  inside each simulated challenge.
- Starts: one challenge on every OOS trading day. Horizon 60 calendar days. Starts within 60 days of
  the data end are dropped.
- Rules: FTMO 2-Step Phase 1. Initial capital $10,000.
  - Pass: balance >= +10% with all positions closed, and >= 4 trading days (a trading day = a CE(S)T
    day 00:00-23:59 with at least one position opened).
  - Daily breach: equity < (balance at 00:00 CE(S)T) − 5% × initial capital.
  - Max-loss breach: equity < 90% × initial capital (static).
  - Equity marked on every M1 bar using that bar's adverse extreme.
- Internal guard active (0.5% risk, −2.0% daily, −7.0% floor, 1 position, 2 trades/day, throttle,
  profit lock at +8% → 0.25%).
- Outcome at day 60: pass / breach / still running. Still running counts as not passed.
- Windows overlap heavily, so pass rate is not from independent samples. Report the count of
  non-overlapping 60-day windows next to it.
- 1-Step uses a trailing end-of-day max loss; c26 results do not carry over without a separate run.

## 8. Pass table (Q5, frozen)

| Metric | Pass threshold |
|---|---|
| Trades (IS + OOS) | >= 300 total, >= 80 OOS |
| Profit factor (OOS, after costs) | >= 1.3 |
| Expectancy (OOS) | >= +0.15R per trade |
| OOS vs IS expectancy | OOS >= 50% of IS |
| Random-entry benchmark | above 95th percentile |
| Permutation p-value | <= 0.05 |
| Monte Carlo 95th-pct max drawdown | <= 6% at 0.5% risk |
| Cost stress (2×) | PF >= 1.1 |
| FTMO sim Phase 1 pass rate | >= 50% |
| FTMO sim breach rate | <= 15% |

Red flag check: PF > 3 or win rate > 75% at 2R → audit for look-ahead, repainting and missing costs
before trusting.

## 9. Code and verification

- New code in `src/v17/c26/`. Reuse from c21 (`src/v17/smc_sb/`): data validation, session clock,
  XNYS calendar and day exclusions. c21 unit tests must pass in this worktree and the DST test (C1)
  must pass before the count runs.
- Fractal and FVG detection verified not to repaint (signals only on closed bars).
- Logging per source spec (setups incl. rejected step, trades, days, run metadata with git hash).

## Deviations

None yet.
