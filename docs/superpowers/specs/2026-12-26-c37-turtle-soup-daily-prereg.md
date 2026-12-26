# Cycle 37: Turtle Soup, original 1995 daily rules, pre-registration

**Status:** APPROVED by the owner on 2026-12-26 ("Approved, run it once") and FROZEN. No code existed and no run of any
kind, not even a signal count, had been made when this file was committed.

ICT, Silver Bullet and SMC are a closed line of research. The owner supplied three course pages on 2026-12-26 (Turtle Soup,
ICT 2022 Model, Silver Bullet) and asked for a test. The new written hypothesis the project rules require is below. It covers
Turtle Soup only. The 2022 Model and Silver Bullet have no new hypothesis and stay closed.

**Source:** Linda Raschke and Laurence Connors, *Street Smarts* (1995), "Turtle Soup", as summarised in lesson 7 of the owner's
course page ("Turtle Soup course", claude.ai artifact, read in full on 2026-12-26) and from general knowledge of the book. The
book itself was not opened for this file. The 200 charts in the course are made-up teaching examples and are not used as data.

## Hypothesis

When an index makes a new 20-day low and the previous 20-day low is at least four sessions old, traders who sold the break
are trapped if price climbs back above the old low on the same day. Their buying carries price up for a few days. The mirror
image applies to new 20-day highs.

What is new against earlier cycles: every failed-break test here was intraday (cycle 9: previous-day high and low on M15;
cycles 1, 17 to 26, 32, 35, 36: ICT sweeps). None used a daily 20-day level, a stop-order entry above the old level, or a
multi-day trailing exit. This is a reason to call it a new idea. It is not evidence that it works.

## Rules the source states

A buy is described. A sell is the mirror image.

| # | Rule |
|---|---|
| 1 | Today makes a new 20-day low |
| 2 | The previous 20-day low was made at least four trading sessions earlier |
| 3 | After price falls below the previous 20-day low, place a buy stop 5 to 10 ticks above that low. The order is good for today only |
| 4 | If filled, place the stop loss 1 tick under today's low |
| 5 | Protect profits with a trailing stop. No number is given |
| 6 | If stopped out on day one or day two, the trade may be entered again on a buy stop at the original entry price |

## Settings where the source is silent or written for 1995 futures

These are not the book's numbers. The owner chose items 1 to 3 on 2026-12-26 from options with examples.

| Gap | Setting |
|---|---|
| 1. Trailing stop | Each new day the stop moves to just under the previous day's low, and never moves down. The trade ends only when the stop is hit |
| 2. "5 to 10 ticks" | 0.05% of the old 20-day low. Example: old low 20,000, buy stop 20,010 |
| 3. Daily candle | Broker day: New York 17:00 to 17:00, the candle FTMO MT5 shows |
| 4. "1 tick" | 0.01% of price. This follows from item 2 (5 ticks = 0.05%), so it is not a new choice |
| 5. Markets | US100, US500 and US30, judged as one pooled result. One variant |
| 6. Sides | Buys and sells, as in the book. No direction filter is added |
| 7. Re-entry | Rule 6 is used once per setup: one re-entry at most, on day one or day two |
| 8. Other rules | None. No target, no time limit, no minimum stop size, no news filter. The book has none |

## Earlier evidence against this idea

- The owner's own course page reports one public test of the previous-day version on gold, 2021 to 2026: 881 trades, 33.5%
  winners, mean -0.054R after costs, worse than random entries. Nine exit variants all lost.
- Cycle 9 (previous-day high and low sweep, NAS100 M15): 0 of 12 passed, best profit factor 1.054.
- RSI(2), another buy-weakness daily rule on indices, passed on 1991 to 2011 and lost 70 to 85% of its edge by 2016 to 2024.
- IBS shorts on indices lost in every period (cycle 15). The sell side here fades new highs in markets that drift up.
- The rules have been public since 1995.
- Honest chance of passing every gate: about 2%. This is a judgement, not a calculation. The sample may not reach 200 trades.

## Data and costs

- `USATECHIDXUSD` in `data/parquet`; `USA500IDXUSD` and `USA30IDXUSD` in `data/bars_m1_paired`. 1-minute bars.
- Overnight prices before 2018-04-12 are not real, so no bar before trading day 2018-04-16 is loaded.
- Development: trading days 2018-04-16 to 2023-12-29. Holdout: 2024-01-02 onward, never loaded by this cycle's code, opened
  once and only if development passes every gate.
- These index years were used in many earlier tests, so they are not fresh data for this project.
- Costs from `cost.py`, per market: spread 1.4 / 0.6 / 2.0 points and slippage 0.5 / 0.3 / 0.5 points a side for US100 / US500
  / US30. These spreads are placeholders until checked against the real FTMO account.
- Overnight financing: 4% a year of the entry price for each calendar night held, charged on buys and on sells. This is the
  cycle 31 figure. It is an assumption, not an FTMO quote, and it is not raised in the spread stress.

## Test conditions that will not change

- All gates in `docs/RULES.md` and the luck bar in ADR 0010 apply. None is lowered.
- Logged in `docs/research/trial_log.csv` as c37 with 1 variant when this file is committed.
- Count trades first, without looking at profit. Fewer than 200 pooled trades stops the test there.
- A second, separately written program must match every trade before any result is reported.
- One run. No rescue test, no changed settings, no second version. If it fails, Turtle Soup is shelved and daily failed-break
  entries join the closed list.

## Gates (all must pass on the pooled development trades)

| Gate | Condition |
|---|---|
| G1 | At least 200 trades, and at least 30 with an entry day in every calendar year 2018 to 2023 |
| G2 | Profit factor >= 1.30 |
| G3 | Mean R beats random entries, p <= 0.05 (see "Random entries") |
| G4 | 5th-percentile profit factor > 1.0 over 10,000 resamples of the trades |
| G5 | 95th-percentile maximum drawdown <= 16R (8% at 0.5% risk), 10,000 circular block resamples of daily R, 5-day blocks |
| G6 | At spread x 1.5 and at spread x 2: profit factor >= 1.30 and mean R > 0 |
| G7 | Daily t-stat > max(3.0, luck bar) with this cycle logged as 1 variant (ADR 0010) |
| H1 | Holdout, opened once, only if G1 to G7 pass: G2 and G3 again |

- Passing means a demo forward test only. The word "profitable" also needs profit factor >= 1.8. This cycle never writes
  `GATE_PASSED`.
- Reported without a gate: per market, per year, buys and sells, exit reasons, first entries and re-entries, median stop size
  as a percentage of price, median days held, and the largest single R.

## Implementation conventions (fixed before any code)

Prices and time
- All rules and triggers use mid prices. For the paired files mid = (bid + ask) / 2, field by field. A 1-minute bar whose
  open, high, low and close are all equal is dropped. Clock times are America/New_York, from the time zone database.
- Trading day = calendar date of (New York time + 7 hours), so it starts at 17:00. Only Monday to Friday labels count; bars
  with another label are dropped. A trading day exists for a market if it has at least one bar left.
- Daily bar of a trading day: high = highest high and low = lowest low of its 1-minute bars.
- Each market is processed alone, on its own list of trading days. Days are numbered t = 0, 1, 2, ... in that list.

Setup, buy case, on day t (needs t >= 20)
- L = the lowest daily low of days t-20 to t-1. The low day is the latest of those days whose low equals L. A setup needs the
  low day to be t-4 or earlier.
- Break bar = the first bar of day t with low < L. Without one there is no setup.
- Entry level P = L x 1.0005.
- Sell case: H = highest daily high of days t-20 to t-1, high day t-4 or earlier, break bar = first bar with high > H,
  P = H x 0.9995. Every line below is mirrored the same way.

Entry
- Fill bar = the first bar after the break bar, on day t, with high >= P. Raw fill F = the higher of P and that bar's open.
- No fill if a trade in the same market is open at that bar. A trade counts as open up to and including its exit bar. The
  order is then cancelled; later bars are not tried. The same holds for a re-entry order.
- Stop X = (lowest low from the first bar of day t to the bar before the fill bar) x 0.9999. For a sell: (highest high) x
  1.0001.
- Cost per fill c = spread x multiplier / 2 + slippage. Entry E = F + c. Risk D = E - X.
- If a buy setup and a sell setup of one market could fill in the same bar, the buy is checked first.

Exit
- In the fill bar and every later bar of the fill day: stopped if low <= X. In the fill bar the exit price is X. In later bars
  it is the lower of X and the bar's open.
- At the first bar of each trading day d after the fill day, before that bar is checked: X = the higher of X and (daily low
  of day d-1) x 0.9999. Then the same stop check runs on every bar of day d. A day that opens under X exits at its first bar's open.
- There is no other exit. A trade still open after the last development bar is closed at that bar's close, reason "end".
- Nights = number of calendar days from the fill day's label to the exit day's label.
- R = (exit price - c - E - 0.04 x F x nights / 365) / D. For a sell the price terms are mirrored and the financing is still a
  cost.

Re-entry
- Only after a first entry is stopped on day t or day t+1. Re-entry fill bar = the first bar after that exit bar, no later
  than the last bar of day t+1, with high >= P. Raw fill = the higher of P and that bar's open.
- Its stop X = (lowest low from the first bar of day t to the bar before the re-entry fill bar) x 0.9999. It is not raised on
  the re-entry's own fill day. Trailing starts on the day after the fill day, as for any trade.
- It is a separate trade with its own E, D and R, and the same exit rules. A re-entry is never followed by another one.
- A re-entry order does not block a new setup, but its fill is subject to the one-open-trade rule like any other.

Random entries (G3 and H1)
- For each real trade, the pool is the 60 trading days before and the 60 after its fill day, in the same market and inside the
  period, that have a bar at the same New York minute as the real fill. The trade's own fill day is left out.
- On each pool day a trade is opened at that bar's open on the same side. Its first stop is the same percentage of price away
  as in the real trade: X = open x (real X / real F). The same trailing rule, costs and financing apply. Pool trades ignore
  the one-open-trade rule.
- One repetition draws one pool day for each real trade and takes the mean R. 10,000 repetitions.
  p = (1 + number of repetitions with mean >= the real mean) / 10,001. An empty pool uses the real trade's own R.
- The market, side, time of day, stop size and exit rule stay the same, so index drift does not count as skill.

Statistics
- Daily R for G5 and G7 = R summed by exit day over the three markets. G5 uses every weekday from 2018-04-16 to 2023-12-29,
  with 0 on days without an exit.
- All resampling uses numpy `default_rng(20261226)`, a new generator for each gate.

Code
- Main: `src/v17/setups/c37_turtle_soup.py`, tests in `tests/unit/test_c37_turtle_soup.py`. Second program:
  `scripts/check_c37_turtle_soup.py`, written by a separate agent from this file only. Runner:
  `scripts/run_c37_turtle_soup.py`, output in `out/c37/`.
- The count step prints trade counts only. R is not shown until both programs match on every trade: market, side, fill time,
  exit time and exit reason exactly, and prices and R to 1e-9.
