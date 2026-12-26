# Cycle 38: intraday pattern discovery, pre-registration

**Status:** APPROVED by the owner on 2026-12-26 ("run now with the 7 markets and leave gold out - yes", "run now on the
placeholder spreads and repeat the cost check later - yes") and FROZEN. No code existed and no run of any kind had been made
when this file was committed.

The owner asked on 2026-12-26 for a fresh mechanical strategy that is not taken from any course. Owner decisions that day:
the idea comes from a search of real data; intraday only; markets US100, US500, US30, gold and forex majors; any hour of the
day (a bot runs 24 hours); a medium search of about 300 patterns.

**Source:** none. Every rule below is ours. This is a search, so no single hypothesis is claimed in advance. The claim to be
tested is: at least one simple "what happened so far today" condition predicts the next 90 minutes strongly enough to survive
costs, and what is found in 2018 to 2020 still holds in 2021 to 2023.

## How the cycle works

1. **Discovery.** Measure 252 fixed patterns on 2018-04-16 to 2020-12-31. All 252 results are reported.
2. **Selection.** A pattern qualifies only if it meets every line of the selection bar below. If none qualifies, the cycle
   stops there. Nothing is loosened and no further pattern is tried.
3. **Freeze.** The best one or two qualifying patterns become the strategy. A second program is written from this file.
4. **Validation.** The frozen strategy is run once on 2021-01-04 to 2023-12-29, which the search never saw, against gates G1
   to G7.
5. **Holdout.** 2024-01-02 onward is never loaded by this cycle's code. It is opened once and only if validation passes.

## The 252 patterns

A pattern = market x decision time x condition x direction. 7 x 6 x 3 x 2 = 252.

| Part | Values |
|---|---|
| Market (7) | US100, US500, US30, EURUSD, GBPUSD, USDJPY, AUDUSD |
| Decision time T, New York (6) | 03:00, 04:30, 08:00, 09:30, 11:00, 14:00 |
| Condition (3) | LEG: the move over the last 90 minutes. DAY: the move since the trading day began. RANGE: price is above yesterday's high or below yesterday's low |
| Direction (2) | FOLLOW: trade the way the condition points. FADE: trade against it |

Every pattern trades the same way: enter at T, stop one typical 90-minute range away, exit 90 minutes later if the stop was
not hit. At most one trade a day per pattern. There is no target.

LEG and DAY trade only on days when the move is at least as large as its own 20-day median size, so flat days are skipped.

**Gold is left out; the owner confirmed this on 2026-12-26.** The repo has gold data from 2021 only, so gold has no discovery
period, and `cost.py` has no gold cost. EURUSD, GBPUSD, USDJPY and AUDUSD are the forex majors with data.

## Selection bar (discovery period, after costs)

| # | Condition |
|---|---|
| S1 | At least 150 trades |
| S2 | Mean R above 0 in each of 2018, 2019 and 2020 |
| S3 | t-stat of R at least 3.0 |
| S4 | Mean R still above 0 with the spread doubled |
| S5 | The same time, condition and direction has mean R above 0 on at least one other market of the same group (the three indices; the four forex pairs) |

- Qualifying patterns are ranked by t-stat. The first is taken. A second is added only if it qualifies and is on a different
  market, or on the same market with a different decision time. No more than two.
- With 252 patterns and no real edge, about one search in three would still show a t-stat of 3.0 somewhere by luck. That is
  why selection proves nothing and validation decides.

## Gates (validation period, the frozen strategy, pooled if two patterns)

| Gate | Condition |
|---|---|
| G1 | At least 200 trades, and at least 30 in each of 2021, 2022 and 2023 |
| G2 | Profit factor >= 1.30 |
| G3 | Mean R beats random entries, p <= 0.05 (see "Random entries") |
| G4 | 5th-percentile profit factor > 1.0 over 10,000 resamples of the trades |
| G5 | 95th-percentile maximum drawdown <= 16R (8% at 0.5% risk), 10,000 circular block resamples of daily R, 5-day blocks |
| G6 | At spread x 1.5 and at spread x 2: profit factor >= 1.30 and mean R > 0 |
| G7 | Daily t-stat > max(3.0, luck bar), with this cycle logged as 252 variants (ADR 0010) |
| H1 | Holdout, opened once, only if G1 to G7 pass: G2 and G3 again |

- All gates in `docs/RULES.md` apply. None is lowered. Any failed gate shelves the strategy. No rescue test.
- Passing means a demo forward test only. The word "profitable" also needs profit factor >= 1.8. This cycle never writes
  `GATE_PASSED`.
- Before any result is reported from validation, a second program written by a separate agent from this file must match the
  frozen strategy's trades one for one, on discovery and on validation. Validation prints counts only until then.

## Evidence against this working

- 37 cycles and about 380 variants have failed here, including intraday momentum on NAS100 (cycle 10, best profit factor
  1.21, 0.98 with one more point of slippage). LEG and DAY with FOLLOW are relatives of that cycle; they are included because
  the owner asked for a fresh search that does not start from the failed list.
- Web research on 2026-12-26 found no public intraday index rule with clean after-cost evidence since 2018.
- 2018 to 2023 index and forex data has been used in many earlier cycles, so the validation period is new for these patterns
  but not for the project.
- Honest chance of passing every gate: about 3%. This is a judgement, not a calculation.

## Data and costs

- US100: `data/parquet/USATECHIDXUSD`. US500, US30, AUDUSD: `data/bars_m1_paired`. EURUSD, GBPUSD, USDJPY: `data/parquet`.
  1-minute bars. No bar before trading day 2018-04-16 is loaded (index overnight prices before 2018-04-12 are not real).
- Spread and slippage a side from `cost.py`: US100 1.4 and 0.5 points; US500 0.6 and 0.3; US30 2.0 and 0.5; EURUSD 0.6 and
  0.3 pips; GBPUSD 1.2 and 0.3; USDJPY 1.2 and 0.3; AUDUSD 0.8 and 0.3. A pip is 0.0001, or 0.01 for USDJPY.
- Forex commission: 0.3 pip a side (about $6 a lot round trip). `cost.py` holds 0 for this, so it is added here.
- All spreads are placeholders until measured on the real FTMO account. No overnight financing: every trade ends the same day.

## Implementation conventions (fixed before any code)

Prices and time
- All rules use mid prices. For the paired files mid = (bid + ask) / 2, field by field. A 1-minute bar whose open, high, low
  and close are all equal is dropped. Clock times are America/New_York, from the time zone database.
- Trading day = calendar date of (New York time + 7 hours). Only Monday to Friday labels count. On trading day D, every
  decision time T is on calendar date D.
- Discovery: trading days 2018-04-16 to 2020-12-31. Validation: 2021-01-04 to 2023-12-29. The first days of each period
  only build the 20-day histories; the validation run may read discovery bars for those histories and for nothing else.

Per market, decision time T and trading day D
- Entry bar = the first bar that starts in [T, T+5 min). Without one there is no trade for any pattern at T that day.
- p = the close of the last bar before the entry bar. It must start at or after T - 5 min, otherwise no trade.
- LEG: r = the close of the last bar that starts before T - 90 min; it must start at or after T - 95 min. m = p / r - 1.
- DAY: r = the open of the first bar of trading day D; it must start at least 180 minutes before T. m = p / r - 1.
- LEG and DAY signal: none if m = 0. Size test: |m| must be >= the median of |m| over the last 20 earlier trading days on
  which m could be computed for this market, T and condition. Fewer than 20 such days: no trade. Signal = sign of m.
- RANGE: yesterday = the previous trading day in this market's list. Signal +1 if p > yesterday's high, -1 if p < yesterday's
  low, otherwise none.
- Side = signal for FOLLOW, the opposite for FADE.
- Stop size S = the median, over the last 20 earlier trading days that have an entry bar at T, of (highest high - lowest low)
  of the bars that start in [T, T+90 min). Fewer than 20 such days: no trade.

Trade (buy; a sell is the mirror)
- Raw fill F = the open of the entry bar. Cost a fill c = spread x multiplier / 2 + slippage + commission. Entry E = F + c.
  Stop X = F - S. Risk D = E - X.
- For each bar that starts in [T, T+90 min), from the entry bar on: stopped if low <= X. In the entry bar the exit price is
  X; in later bars it is the lower of X and the bar's open.
- Otherwise exit at the open of the first bar that starts in [T+90 min, T+120 min). If there is none, exit at the close of
  the last bar that starts before T+90 min.
- R = (exit price - c - E) / D. Only the spread part of c is multiplied in S4 and G6.
- Patterns are measured independently in discovery. In the frozen strategy two patterns may hold trades at the same time.

Statistics
- Discovery t-stat = mean R / standard deviation of R x square root of the number of trades (one trade a day per pattern).
- G5 and G7 use R summed by exit day over the frozen patterns; G5 over every weekday of the validation period.
- Random entries (G3, H1): for each real trade, the pool is the 60 trading days before and the 60 after it, inside the
  period, same market, same T, same side, with the stop size S of that pool day and the same exit rule. The trade's own day
  is left out. One repetition draws one pool day per real trade and takes the mean R. 10,000 repetitions.
  p = (1 + number of repetitions with mean >= the real mean) / 10,001.
- All resampling uses numpy `default_rng(20261226)`, a new generator for each gate.

Code
- Main: `src/v17/setups/c38_discovery.py`, tests in `tests/unit/test_c38_discovery.py`. Runner:
  `scripts/run_c38_discovery.py`, output in `out/c38/`. Second program: `scripts/check_c38_discovery.py`.
- The discovery table lists all 252 patterns with trades, mean R, t-stat, yearly means and the S1 to S5 results.
