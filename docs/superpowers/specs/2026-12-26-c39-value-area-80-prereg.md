# Cycle 39: 80% value-area rule, pre-registration

**Status:** APPROVED by the owner on 2026-12-26 ("80% value-area rule", "Beyond today's extreme outside value", "Approved, run
end to end") and FROZEN. No code existed and no run of any kind had been made when this file was committed.

The owner asked on 2026-12-26 for "a different kind of idea" built on how real traders think. Auction Market Theory was taken
from two installed skills (`volume-profile-amt-analyzer`, `es-nq-futures-session-structure`). The owner chose this rule from
three. It has not been tested in this project.

**Source:** the "80% rule" of Market Profile practice, as worded in the `volume-profile-amt-analyzer` skill: "if price opens
outside prior day's VA, re-enters VA, and holds two consecutive 30-minute periods inside VA, flag high-probability traversal
to the opposite VA boundary." No book or web page was opened for this file. No evidence for the "80%" figure was found or
looked for.

## Hypothesis

Yesterday's value area is the price zone where the cash session spent 70% of its time. When today opens outside it and price
is then accepted back inside for two 30-minute periods, traders who pushed the open away from value are wrong and price
crosses the zone to its other side.

## Rules the source states

| # | Rule |
|---|---|
| 1 | Value area = 70% of the prior day's activity around its busiest price |
| 2 | Today opens outside the prior day's value area |
| 3 | Price re-enters the value area and holds two consecutive 30-minute periods inside it |
| 4 | Target: the opposite boundary of the value area |
| 5 | Use the regular cash session, not the 24-hour session |

## Settings where the source is silent

These are not the source's rules. The owner chose item 1 on 2026-12-26. Items 2 to 9 are ours, fixed here before any code.

| Gap | Setting |
|---|---|
| 1. Stop | Just beyond the furthest price today's cash session reached outside the zone, by 0.01% of price |
| 2. Activity | Time at price from 1-minute bars. The CFD data has no real volume |
| 3. "Holds inside" | The last close of each of two consecutive 30-minute periods is inside the zone |
| 4. Entry | Open of the first bar after the second period ends |
| 5. Crossing already done | No trade if price touched the target earlier in today's cash session |
| 6. Markets | US100, US500 and US30, judged as one pooled result. One variant |
| 7. Sides | Buys (open below the zone) and sells (open above it) |
| 8. End of day | Close at 16:00 New York time if neither level is hit. The owner asked for intraday only |
| 9. Trades | One a day per market. Stop and target in the same bar: the stop counts |

## Evidence against this idea

- The "80%" figure is trader lore. No study was found or looked for.
- Fading toward a prior-day reference failed here before: previous-day high and low (cycle 9), pivot levels (cycle 33, profit
  factor 0.91 on 13,528 trades), gap fade (cycle 3).
- Cycle 38 on 2026-12-26: 0 of 252 intraday patterns survived costs on 2018 to 2020.
- 2018 to 2023 index data has been used in many earlier cycles.
- Honest chance of passing every gate: about 2%. This is a judgement, not a calculation.

## Data and costs

- `USATECHIDXUSD` in `data/parquet`; `USA500IDXUSD` and `USA30IDXUSD` in `data/bars_m1_paired`. 1-minute bars.
- Development: New York dates 2018-04-16 to 2023-12-29. Holdout: 2024-01-02 onward, never loaded by this cycle's code.
- Costs from `cost.py`: spread 1.4 / 0.6 / 2.0 points and slippage 0.5 / 0.3 / 0.5 points a side for US100 / US500 / US30.
  The spreads are placeholders until measured on the real FTMO account. No overnight financing: every trade ends the same day.

## Test conditions that will not change

- All gates in `docs/RULES.md` and the luck bar in ADR 0010 apply. None is lowered.
- Logged in `docs/research/trial_log.csv` as c39 with 1 variant when this file is committed.
- Count trades first, without looking at profit. Fewer than 200 pooled trades stops the test there.
- A second, separately written program must match every trade before any result is reported.
- One run. No rescue test, no changed settings, no second version. If it fails, value-area entries join the closed list.

## Gates (all must pass on the pooled development trades)

| Gate | Condition |
|---|---|
| G1 | At least 200 trades, and at least 30 in every calendar year 2018 to 2023 |
| G2 | Profit factor >= 1.30 |
| G3 | Mean R beats random entries, p <= 0.05 (see "Random entries") |
| G4 | 5th-percentile profit factor > 1.0 over 10,000 resamples of the trades |
| G5 | 95th-percentile maximum drawdown <= 16R (8% at 0.5% risk), 10,000 circular block resamples of daily R, 5-day blocks |
| G6 | At spread x 1.5 and at spread x 2: profit factor >= 1.30 and mean R > 0 |
| G7 | Daily t-stat > max(3.0, luck bar) with this cycle logged as 1 variant (ADR 0010) |
| H1 | Holdout, opened once, only if G1 to G7 pass: G2 and G3 again |

- Passing means a demo forward test only. The word "profitable" also needs profit factor >= 1.8. This cycle never writes
  `GATE_PASSED`.
- Reported without a gate: per market, per year, buys and sells, exit reasons, median stop and target distance as a percentage
  of price, and the share of trades that reach the target (the "80%" claim).

## Implementation conventions (fixed before any code)

Prices and time
- All rules use mid prices. For the paired files mid = (bid + ask) / 2, field by field. A 1-minute bar whose open, high, low
  and close are all equal is dropped. Clock times are America/New_York, from the time zone database.
- Cash session of a New York calendar date = the bars that start in [09:30, 16:00). Only Monday to Friday dates count.
- Each market is processed alone. Its day list = the dates with at least one cash-session bar. "Yesterday" = the date before
  today in that list.

Value area of a day (needs at least 300 cash-session bars, otherwise the next day has no trade)
- w = (open of the day's first cash-session bar) x 0.0001. Bin of a price q = floor(q / w).
- Each cash-session bar adds 1 to every bin from floor(low / w) to floor(high / w), both included.
- Busiest bin = the bin with the highest count; if several, the lowest of them.
- The zone starts as the busiest bin alone and grows one step at a time until its count sum is >= 0.70 x the sum over all
  bins. A step looks at the bin just above the zone and the bin just below it (a bin beyond the day's highest or lowest bin
  does not exist). The one with the higher count is added. If the counts are equal, both are added.
- VAL = (lowest bin of the zone) x w. VAH = (highest bin of the zone + 1) x w.

Setup on a day, with yesterday's VAL and VAH (buy case)
- O = the open of the first cash-session bar, which must start in [09:30, 09:35). Otherwise no trade. A buy needs O < VAL.
  A sell needs O > VAH.
- Periods are [09:30, 10:00), [10:00, 10:30), ... , [15:30, 16:00). A period's close = the close of its last bar. A period is
  inside if it has a bar and VAL <= its close <= VAH.
- Signal = the first period that is inside and directly follows an inside period. The period that ends at 16:00 cannot be
  the signal.
- Entry bar = the first bar that starts in [signal period end, signal period end + 5 min). Without one there is no trade.
- No trade if any cash-session bar before the entry bar has high >= VAH (the target was already touched).
- Raw fill F = the open of the entry bar. Target T = VAH. Stop X = (lowest low of today's cash-session bars before the entry
  bar) x 0.9999. No trade unless X < F < T.
- A sell mirrors every line: O > VAH, target VAL, cancelled if an earlier low <= VAL, stop = (highest high) x 1.0001.

Trade
- Cost a fill c = spread x multiplier / 2 + slippage. Entry E = F + c. Risk D = E - X. Sell: E = F - c, D = X - E.
- Entry bar: only the stop can fill (low <= X), at X.
- Later cash-session bars: if low <= X, exit at the lower of X and the bar's open, reason "stop". Otherwise, if high >= T,
  exit at the higher of T and the bar's open, reason "target". The stop is checked first.
- Otherwise exit at the open of the first bar that starts in [16:00, 16:30) on that date, reason "time". If there is none,
  exit at the close of the last cash-session bar, reason "close".
- R = (exit price - c - E) / D. Sell: R = (E - exit price - c) / D. Only the spread part of c is multiplied in G6.

Random entries (G3 and H1)
- For each real trade, the pool is the 60 days before and the 60 after it in the market's day list, inside the period, that
  have a bar starting at the same New York minute as the real entry bar. The trade's own day is left out.
- On each pool day a trade opens at that bar's open on the same side. Stop and target are the same percentages of price away
  as in the real trade: X = open x (real X / real F), T = open x (real T / real F). Same exits and costs.
- One repetition draws one pool day per real trade and takes the mean R. 10,000 repetitions.
  p = (1 + number of repetitions with mean >= the real mean) / 10,001. An empty pool uses the real trade's own R.

Statistics
- Daily R for G5 and G7 = R summed by date over the three markets. G5 uses every weekday from 2018-04-16 to 2023-12-29.
- All resampling uses numpy `default_rng(20261226)`, a new generator for each gate.

Code
- Main: `src/v17/setups/c39_value_area.py`, tests in `tests/unit/test_c39_value_area.py`. Second program:
  `scripts/check_c39_value_area.py`, written by a separate agent from this file only. Runner:
  `scripts/run_c39_value_area.py`, output in `out/c39/`.
- The count step prints trade counts only. R is not shown until both programs match on every trade: market, date, side,
  entry time, exit time and reason exactly, and VAL, VAH, prices and R to 1e-9.

## Amendment 1 (2026-12-26): bad US30 prices in March 2020

Written after the count step and the trade-for-trade match, before any R, profit factor or gate was computed or seen.
Approved by the owner.

What was found
- Every cash session was compared with the official index values (Nasdaq 100, S&P 500, Dow Jones; daily open, high, low
  and close). US100 and US500 agree: the median close differs by 0.02%.
- In the US30 file the ask price is stuck at 24,567.25 from 2020-03-10 20:01 to 2020-03-31 19:59 New York (19,964
  one-minute bars). The bid is correct. The mid price is therefore wrong by 600 to 3,000 points. Example: on 2020-03-23
  the Dow closed at 18,591.93 and the file's mid closes at 21,575.42.
- Three of the 684 matched trades are on these dates: US30 on 2020-03-13, 2020-03-17 and 2020-03-27.

Rule (US30 only; US100 and US500 are unchanged)
- Bad dates = the New York dates 2020-03-11 to 2020-03-31, both included.
- A bad date has no trade and gives no value area. It stays in the day list, so the day after it (2020-04-01) has no
  yesterday value area and no trade. The value area of 2020-04-01 is computed as usual and serves 2020-04-02.
- A bad date is never a pool day for random entries.
- Nothing else changes: no gate, no parameter, no other date and no other market.

Both programs apply this rule and must match again on every trade before any result is computed.
