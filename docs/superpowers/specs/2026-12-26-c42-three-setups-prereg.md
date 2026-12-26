# Cycle 42 pre-registration: the owner's three rule sets, run as written

Date: 2026-12-26. Status: frozen. Committed as a draft before any code (41f4aef); the owner read and approved it
unchanged on 2026-12-26. Rules file: `2026-12-26-c42-three-setups-rules.json` (the owner's file, saved unchanged).

## Reopening three closed lines

Silver Bullet (closed after cycles 1, 17, 18, 18b, 19, 20, 22, 24, 25), the ICT 2022 Model (closed after cycles 21, 23,
26, 32) and intraday failed-break entries (cycle 9; daily form cycle 37) are closed lines. The owner reopened them on
2026-12-26 after being told so.

Written hypothesis: the three rule sets in the rules file, with their exact numbers, have never been run in this project
unchanged. Earlier cycles used other rule versions. Each setup's reason for an edge is the `counterparty_hypothesis`
text in the rules file. The rules file itself calls each reason unproven.

## Evidence against

- The rules file's author expects all three to fail. Its eight public tests show profit factors from 0.72 to 1.00.
- This project's own results on the same families: best profit factor 1.05.
- 17 numbers in the rules file are tagged `course_choice`: chosen by the author, never tested.
- Estimated chance that any one setup passes every gate: under 2%.

## Owner decisions (2026-12-26)

| Setting | Value |
|---|---|
| Scope | The three setups with their default rules and default timeframes. No variant from the rules file |
| Markets | US100, US500 and US30, pooled. One verdict per setup |
| Period | Development 2018-04-16 to 2023-12-29. Holdout 2024-01-02 onward, never loaded |
| Rules added by the file's author | Time exits kept. The 2-losses-a-day stop and the news block are dropped |
| Costs | Placeholders from `src/v17/backtest/cost.py` |
| Run | Only after the owner has read and approved this file |

## Where this test departs from the rules file

| Rules file | This test | Why |
|---|---|---|
| Bid prices; a buy pays bid + spread | Mid prices; every fill pays c = spread x multiplier / 2 + slippage | The US100 file holds mid prices only. Same method as cycles 36 and 39 |
| `daily_loss_stop`, `news` filter | Not applied | Owner decision |
| `position_size`, minimum lot | Not applied; every trade risks 1R | Lot data is not measured |
| Sessions `london`, `ny_forex` | Not used | Index markets; the file marks two sessions as index sessions |
| Through-fill rule stated for the entry limit only | Applied to target limits too | Same reason: a touch does not prove a fill |
| "Report both" fill models | Through fills give the verdict. Touch fills are reported for Silver Bullet and the 2022 Model, no gate | Rules file |
| `tick_size` not given | 0.01 for all three markets | Placeholder, not measured |

Every other sentence of the rules file applies. The section "Implementation conventions" below fixes each point the
rules file leaves open. Where the two disagree, this file wins.

## Data and costs

- 1-minute bars. US100: `data/parquet/USATECHIDXUSD/1m/year=Y/part-00.parquet`, columns `ts` (UTC bar start), `open`,
  `high`, `low`, `close`, already mid prices. US500 and US30: `data/bars_m1_paired/<USA500IDXUSD or USA30IDXUSD>/year=Y/
  part-00.parquet`, columns `ts_utc` (UTC bar start, nanoseconds), `bid_o`, `bid_h`, `bid_l`, `bid_c`, `ask_o`, `ask_h`,
  `ask_l`, `ask_c`; mid = (bid + ask) / 2 field by field. Years 2018 to 2023 only.
- A 1-minute bar whose open, high, low and close are all equal is dropped.
- Only bars that start at or after 2018-04-12 17:00 New York and before 2023-12-29 17:00 New York are kept (index
  overnight prices are not real before 2018-04-12).
- US30: bars that start at or after 2020-03-10 17:00 New York and before 2020-03-31 17:00 New York are dropped (stuck ask
  price, see `out/c39/price_check.md`). US30 has no trade in trading day 2020-04-01.
- Costs per fill, in index points: US100 c = 1.4 x m / 2 + 0.5; US500 c = 0.6 x m / 2 + 0.3; US30 c = 2.0 x m / 2 + 0.5,
  where m is the spread multiplier (1, 1.5 or 2). Each trade pays two fills. The spreads are placeholders, not measured
  on the FTMO account. No financing: every trade ends the same day.

## Test conditions that will not change

- All gates in `docs/RULES.md` and the luck bar in ADR 0010 apply. None is lowered.
- Logged in `docs/research/trial_log.csv` as c42 with 5 variants (three verdict runs and two touch-fill reports) when
  this file is committed.
- For each setup: count trades first, without looking at profit. Fewer than 200 pooled trades stops that setup there.
- A second, separately written program for each setup must match every trade before any result of that setup is reported.
- One run per setup. No rescue test, no changed number, no variant, no other timeframe, no single-market verdict.
- If a setup fails, its line is closed again. Per-market and per-window results are reported without a gate and are not
  findings.

## Gates (each setup alone, on its pooled development trades, through fills)

| Gate | Condition |
|---|---|
| G1 | At least 200 trades, and at least 30 in every calendar year 2018 to 2023 |
| G2 | Profit factor >= 1.30 |
| G3 | Mean R beats random entries, p <= 0.05 (see "Random entries") |
| G4 | 5th-percentile profit factor > 1.0 over 10,000 resamples of the trades |
| G5 | 95th-percentile maximum drawdown <= 16R, 10,000 circular block resamples of daily R, 5-day blocks |
| G6 | At spread x 1.5 and at spread x 2: profit factor >= 1.30 and mean R > 0 |
| G7 | Daily t-stat > max(3.0, luck bar) with this cycle's logged variant count (ADR 0010) |
| H1 | Holdout, opened once, only if G1 to G7 pass: G2 and G3 again |

- Passing means a demo forward test only. "Profitable" also needs profit factor >= 1.8. This cycle never writes
  `GATE_PASSED`.
- Reported without a gate: per market, per window or session, per side, per year, per exit reason, the result before
  costs, the mean gross gain against the round-trip cost, and the touch-fill result.

## Implementation conventions (fixed before any code)

All rules below are written for a long trade. A short trade is the mirror: swap high and low, above and below, min and
max, and the sign of every buffer and of the tick. Each market is processed alone. Each setup is processed alone: the
three setups never share a position or an order.

### Bars

- Clock times are America/New_York from the time zone database.
- Setup bars: tf = 3 minutes for Silver Bullet, 5 minutes for the other two. slot = floor(UTC minutes since 1970 / tf).
  A setup bar exists for every slot that has at least one kept 1-minute bar. Its open time is slot x tf, its open is the
  first 1-minute open, its high the highest high, its low the lowest low, its close the last 1-minute close. Its close
  time is its open time + tf.
- "Bar i-1", "bar i+1" and every count of bars mean position in the list of existing setup bars of that market.
- Three bars are consecutive when their slots are k, k+1, k+2.
- "Opens inside [a, b)" means the bar's open time, read on the New York clock, is >= a and < b on that date.
- Trading day of a bar = the New York calendar date of (open time + 7 hours). The trading-day list of a market = the
  trading days that have at least one bar. The previous trading day = the one before it in that list.
- tick = 0.01.

### Indicators

- TR[0] = high[0] - low[0]. TR[i] = max(high[i] - low[i], |high[i] - close[i-1]|, |low[i] - close[i-1]|).
  ATR[13] = mean(TR[0..13]). ATR[i] = (13 x ATR[i-1] + TR[i]) / 14 for i > 13. Bars 0 to 12 have no ATR; any rule that
  needs a missing ATR gives no trade. The series runs over all kept bars without a reset.
- Pivot high at p: high[p] > high[p-k] and high[p] >= high[p+k] for k = 1 and 2. It may be used from bar p+3 on (bar p+2
  has closed). Pivot low is the mirror.
- Displacement bar at j: bars j-20 to j-1 exist and |close[j] - open[j]| >= 1.5 x mean(|close[k] - open[k]| for k = j-20
  to j-1).
- Bullish gap at i: bars i-2, i-1, i are consecutive, low[i] > high[i-2] and low[i] - high[i-2] >= 0.10 x ATR[i].
  near_edge = low[i]. Its bar1, bar2, bar3 are i-2, i-1, i. It is known from the close of bar i.

### Levels

A level has a side and a price. Two levels with the same side and price are one level. T is the trading day of the bar
at which a level is used.

- PDH, PDL: highest high and lowest low of the bars of the previous trading day of T. They start with the first bar of T.
- DAY_HIGH, DAY_LOW, for a window or session with reference time X on a date: highest high and lowest low of the bars of
  T whose close time is <= X. They start at X. X = window start - 60 minutes for Silver Bullet, session start - 60
  minutes for the 2022 Model, session start for Turtle Soup. If no bar of T closes by X, they do not exist.
- EQ_HIGH from two pivot highs p1 < p2: |high[p1] - high[p2]| <= 0.10 x ATR[p2+2]. price = the higher of the two. Let q
  be the bar of the higher one (p1 if equal). The level exists only if no bar from q+1 to p2+2 has high > price. It
  starts at the close of bar p2+2 (usable from bar p2+3). It is usable at a bar of trading day T only while the trading
  day of p1 is T or the previous trading day of T. EQ_LOW is the mirror.
- A high-side level is taken by the first bar, from its start on, with high > price. A low-side level is taken by the
  first bar with low < price. A level is untaken at bar i if no bar from its start up to and including i has taken it.

### Sweeps (Silver Bullet and 2022 Model)

- A low-side level L that started before bar s and was untaken through bar s-1 is penetrated at s if
  low[s] < L.price - tick. (If L.price - tick <= low[s] < L.price the level is taken and can never be swept.)
- The sweep of L is complete at the first bar r in {s, s+1} with close[r] > L.price. If neither closes above, there is
  no sweep of L. Its extreme = min(low[s..r]).
- A long sweep event at bar r = all levels whose sweep is complete at r. Event extreme = the lowest of their extremes.
  Event first bar = the earliest of their bars s.

### Target, risk and fills (all three setups)

- Target level for an order with price P, decided at the close of bar i: among high-side levels (PDH, DAY_HIGH of that
  window or session, EQ_HIGH) that have started and are untaken through bar i, with price > P, the one with the lowest
  price. target = its price - 0.10 x A, where A is the ATR named in the setup. No such level: no order.
- risk = P - stop. If risk <= 0 there is no order. rr = (target - P) / risk. If rr < 2.0 there is no order.
- Buy limit at P on bar j: fills if low[j] <= P - tick (through) or low[j] <= P (touch report). Fill price = P.
- Buy stop at P on bar j: fills if high[j] >= P. Fill price = max(P, open[j]).
- An order that could both fill and be cancelled on the same bar is filled.
- On the fill bar only the stop is checked: if low <= stop the trade exits at the stop price. A target is never
  credited on the fill bar.
- On each later bar k, in this order: if low[k] <= stop, exit at min(stop, open[k]), reason `stop`. Otherwise if
  high[k] >= target + tick (through) or high[k] >= target (touch report), exit at the target price, reason `target`.
- Time exit: if the trade is still open after those checks on the setup's last bar, exit at that bar's close, reason
  `time`. The last bar is never earlier than the fill bar.
- R = (exit price - fill price - 2c) / risk.
- A market has at most one pending order or open position of a setup at a time. A new order that would break this is
  not created.

### Silver Bullet (3-minute bars)

Windows on each New York date: 03:00-04:00, 10:00-11:00, 14:00-15:00. X = window start - 60 minutes. Long and short
share every count below.

At the close of bar i there is a long signal when all of these hold:
1. Bars i-1 and i open inside the window, and there is a bullish gap at i.
2. Bar i-1 is a displacement bar.
3. There is at least one unused long sweep event with bar r <= i-2 whose bar r opens inside [X, window end). The latest
   such event gives sweep_extreme. Every long sweep event with r <= i-2 is now used, whatever happens next.
4. The window has no filled trade yet; or it has exactly one, that trade's reason is `stop`, and r is after its exit bar.

On a signal: P = near_edge, stop = sweep_extreme - 0.10 x ATR[i], A = ATR[i]. The order is a buy limit, live on bars
i+1 onward that open before the window end. It is cancelled, unfilled, at the first bar that opens at or after the
window end, or has high >= target, or has low < sweep_extreme. Last bar for the time exit = the last bar with close
time <= window end + 45 minutes.

### 2022 Model (5-minute bars)

Sessions on each New York date: 08:30-11:00 and 13:30-16:00. X = session start - 60 minutes. Long and short share every
count below.

- A long raid = a long sweep event whose bar r opens inside [X, session end). raid_extreme = the event extreme.
- S = the latest pivot high p with p+2 before the event's first bar. No such pivot: the raid is dropped.
- Walk the bars after r in order. A bar with low < raid_extreme drops the raid. Otherwise the first bar with
  close > high[S] is the shift bar m. The raid is dropped unless m opens inside the session and m - r <= 12.
- At the close of m the raid becomes the market's active setup if the market has no active setup, and the session has
  fewer than 2 filled trades, and, if it has 1, m is after that trade's exit bar. Otherwise the raid is dropped. If two
  raids have the same m, the one with the later r is taken; if still equal, the long one.
- A0 = ATR[m]. stop = raid_extreme - 0.10 x A0. A = A0.
- Candidates = bullish gaps with bar2 in [r+1, m]. If the session already has a filled trade, a candidate's bar3 must be
  after that trade's exit bar. If there is no candidate at the close of bar m+1, the setup ends.
- At the close of each bar i >= m while the setup is active and unfilled: leg_high = max(high[r..i]),
  half = (raid_extreme + leg_high) / 2. Valid candidates are those known by the close of i with near_edge <= half. The
  one with the lowest near_edge is chosen (the earliest if equal). If one is chosen and the target and rr rules allow it,
  a buy limit at its near_edge, with the target decided at this close, is live for bar i+1 only. Otherwise no order is
  live for bar i+1.
- Bar j while active and unfilled, in this order: if it opens at or after the session end the setup ends; if an order is
  live and fills, the trade starts; if low[j] < raid_extreme the setup ends; if an order is live and high[j] >= its
  target the setup ends.
- Last bar for the time exit = the last bar that opens inside the session. The setup ends when the trade exits.

### Turtle Soup, intraday (5-minute bars)

Sessions on each New York date: 08:30-11:00 and 13:30-16:00. X = session start. T = the trading day of the session.

- Levels of a session, long side: PDL, DAY_LOW and every EQ_LOW that started at or before X, each only if untaken
  through the last bar that closes at or before X.
- For each such level L: b = the first bar that opens inside the session with low[b] < L.price - tick.
- Pair: r = the first bar from b to b+6 with close[r] > L.price. If there is none, or r does not open inside the
  session, the level is finished for trading day T. break_extreme = min(low[b..r]).
- This is pair number n for (L.side, L.price) in trading day T, counted across both sessions. If n > 2 the level is
  finished.
- Trend filter: day_open = open of the first bar of T; hi and lo = highest high and lowest low of the bars of T up to
  and including r. If close[r] < day_open and |close[r] - day_open| / (hi - lo) >= 0.6, there is no order and the level
  is finished.
- Order at the close of r: buy stop at P = high[r] + tick, stop = break_extreme - 0.10 x ATR[r], A = ATR[r]. If the
  target, rr or one-order rule forbids it, there is no order and the level is finished. If several orders would be
  created at the same bar close, long ones come before short ones and lower level prices before higher; the first is
  created and the others are forbidden.
- The order is live on bars r+1 to r+3 that open before the session end. On a live bar, in this order: it fills if
  high >= P; otherwise, if low < break_extreme, it is cancelled and that bar becomes b for a new pair. If it is neither
  filled nor so cancelled by the end of its life, the level is finished.
- Last bar for the time exit = the last bar that opens inside the session.
- If the trade exits with reason `stop` at bar k, bar k becomes b for a new pair. After any other exit the level is
  finished.

### Random entries (G3 and H1)

- For each real trade with side, risk and target distance g = |target - P|: the candidate bars are the bars of the same
  market that open inside the trade's window or session on its date, except the trade's own fill bar. A random trade
  enters at the open of a candidate bar with the same side, stop = open - risk, target = open + g, the same fill and
  exit rules from "Target, risk and fills" (the candidate bar is its fill bar), the same last bar, and the same costs.
  Candidate bars after the last bar are not candidates.
- One null value = the mean R when each real trade is replaced by one of its candidates, drawn with equal chance.
  2,000 null values from numpy `default_rng(20261226)`: for each null value one call `rng.random(number of trades)`,
  in trade order (market US100, US500, US30, then fill time), and the candidate at position floor(u x number of
  candidates) in time order. Trades with no candidate are left out of the null value.
- p = (1 + number of null values >= the real mean R) / 2,001. Only the main program runs this.

### Statistics

- Daily R for G5 and G7 = each trade's R on the New York calendar date of its exit bar's open time, pooled over the
  three markets. G5 uses every weekday from 2018-04-16 to 2023-12-29.
- G4 and G5 use numpy `default_rng(20261226)`, a new generator for each gate.
- Only trades whose trading day is from 2018-04-16 to 2023-12-29 count.

### Code

- Shared helpers and the three engines: `src/v17/setups/c42_three_setups.py`; tests on hand-made bars in
  `tests/unit/test_c42_three_setups.py`. Runner: `scripts/run_c42_three_setups.py`; output in `out/c42/<setup>/`.
- Second programs, one per setup, each written by a separate agent from this file only:
  `scripts/check_c42_silver_bullet.py`, `scripts/check_c42_model_2022.py`, `scripts/check_c42_turtle_soup.py`, called as
  `python <script> <output csv> --spread-mult <1.0, 1.5 or 2.0> --fill <through or touch>`.
- Trade file columns: market, date, window, side, signal_ts, entry_ts, exit_ts, order_price, fill_price, stop, target,
  exit_price, reason, r. `market` is US100, US500 or US30. `date` is the New York date of the window or session.
  `window` is its start time as HH:MM. `side` is 1 or -1. `signal_ts`, `entry_ts` and `exit_ts` are the open times, in
  UTC nanoseconds, of the bar at whose close the filled order was created, the fill bar and the exit bar.
- The count step prints trade counts only. R is not shown until both programs match on every trade of that setup:
  market, date, window, side, signal_ts, entry_ts, exit_ts and reason exactly, and the six prices and R to 1e-9.

## Not verified

- FTMO spreads, tick sizes, minimum lots and trading hours for the three index symbols.
- The public test figures quoted in the rules file.
- Whether the rules file states the three methods as their teachers intend. It is the owner's file and is run as given.

## Amendment 1 (2026-12-26): one rescue test, wider stop

Written after the first run was judged (`out/c42/VERDICT.md`: all three setups failed) and before any code for this
test. The owner asked twice for a wider stop and chose every setting below. This is the single rescue test that project
rule 7 allows. It replaces the line "No rescue test" above for this one test only.

- Reason given: with a stop buffer of 0.10 x ATR many stops sit inside the cost of one fill (Silver Bullet: 149 trades
  with a stop under 1 point from the order).
- Change: `stop_buffer_atr` goes from 0.10 to 1.0. Every stop becomes the sweep, raid or break extreme minus 1.0 x the
  same ATR as before. Nothing else changes: the target buffer, the gap size and the equal-level tolerance stay at 0.10,
  and the reward-to-risk rule stays at 2.0 measured against the new stop.
- Setups: all three. Markets, period, costs, fills and every other convention are as above. Through fills only.
- Trials: 3 more. The trial log entry for c42 goes from 5 to 8 variants; the luck bar is recomputed from that.
- Gates: G1 to G7 as above, each setup alone. Fewer than 200 pooled trades stops that setup.
- Both programs get the same change and must match on every trade again before any result is shown.
- Output: `out/c42/rescue/<setup>/`. Second programs take one more argument, `--stop-buffer 1.0` (default 0.10).
- This data has already been seen with the first stop, so a pass here is weaker evidence than a first-run pass and would
  lead only to the holdout test H1, never straight to a demo.
- Pass or fail, this is the last test of cycle 42. No other stop value, no further change.
