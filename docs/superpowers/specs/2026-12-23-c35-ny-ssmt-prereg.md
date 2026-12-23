# Cycle 35: New York SSMT session, pre-registration

**Status:** APPROVED by the owner on 2026-12-23 ("approved") and FROZEN. No code existed and no run of any kind had been
made when this file was committed.

ICT is a closed line of research (cycle 23). This is the new written hypothesis that the project rules require. The owner
approved it for one test only.

**Source:** "How to Become a Profitable ICT Trader in 2027", Skywalker (@NQSKYWALKER), 14 pages, supplied by the owner as
images. All 14 pages were read. The posts it links to were not.

## Hypothesis

When Nasdaq breaks the low of the previous quarter of the session and the Dow does not break its own, the Nasdaq move was
a trap that took out stops, and price turns back up. The mirror image applies to highs.

Who loses, according to the workbook: traders whose stops sit under the old low (page 5). It gives no evidence for this.

## Rules the workbook states

A buy is described. A sell is the mirror image.

| # | Rule | Page |
|---|---|---|
| 1 | Trade one market: Nasdaq. Use the Dow and S&P 500 only to compare | 3 |
| 2 | Buy in the lower half of the bigger move, sell in the upper half | 5, 6 |
| 3 | On a bullish day, wait for price to go under the open first. That is the trap | 5 |
| 4 | Split the session into four quarters. Proof (SSMT): Nasdaq takes the low of the quarter before and another index does not | 7 |
| 5 | Second proof (CISD): price closes back through the open of the candles that made the move | 7 |
| 6 | Use one or two proofs, not all of them | 7 |
| 7 | Risk the same amount on every trade. Do not change it after a win or a loss | 8 |
| 8 | Once in, only the stop or the target closes the trade | 9 |

His example (page 12): 16 December, bought at 11:31 New York time after Nasdaq broke its morning low and the Dow did not.
The stop was 25 points away and the target was the high of the day.

He gives no win rate and no list of trades for this setup. He says to collect 100 examples before trusting it (page 10).

## Settings where the workbook is silent

These are not his rules. The owner approved them on 2026-12-23.

| Gap | Setting |
|---|---|
| Which session | New York morning. Entries from 09:30 to 12:00 New York time |
| Quarters | 90 minutes each: 06:00, 07:30, 09:00 and 10:30. The usual Quarterly Theory split, from general knowledge and not from the workbook. His example fits it |
| Bigger move | From the lowest to the highest price since the start of the previous trading day (18:00 New York time) |
| Which open | 09:30 New York time, as marked in his example |
| Bias | No forecast. Under the open and in the lower half: only buy. Above the open and in the upper half: only sell. His market maker model needs judgement, so it is left out |
| SSMT | Nasdaq trades below the low of the quarter before. Up to the entry signal, the Dow has not traded below its own |
| CISD | A 5-minute candle closes above the open of the first candle in the unbroken run of falling candles that made the low |
| Entry | Open of the next 1-minute bar after that candle closes |
| Stop | 1 point below the lowest price of the trap. His own stop was above the low, and he does not explain how he placed it |
| Stop and target in the same minute | The stop counts |
| Trades | First signal of the day only |

## Owner decisions, 2026-12-23

1. Reopen ICT for this one test. If it fails, ICT closes again with no changed settings.
2. Target for a buy: the high of the day so far. For a sell: the low of the day so far.
3. If neither stop nor target is hit, close at 16:00 New York time. This is the owner's rule, not the workbook's.

## Earlier evidence against this idea

- Cycle 20 already used this kind of proof (SMT). It compared the Dow with the S&P 500, as a filter on Silver Bullet
  trades. None of its 18 market and time combinations passed.
- Its best Dow result, 10:00 to 11:00 New York time, was profit factor 2.82 on 16 trades. That is far too few to mean
  anything, and it did not pass its luck test.
- Ten ICT versions failed in this project. 2 Lines, another ICT course strategy, failed on the trading desk on 2026-12-23.
- What is new here: Nasdaq against the Dow, 90-minute quarters, the comparison as the main signal and not a filter, and
  far fewer conditions. This is a reason to call it a new idea. It is not evidence that it works.

## Data and costs

- `USATECHIDXUSD` in `data/parquet`, and `USA30IDXUSD` in `data/bars_m1_paired`. 1-minute bars, 2015 to October 2026.
- Overnight prices before 2018-04-12 are not real, so the test starts on 2018-04-16.
- Development: 2018-04-16 to 2023-12-29. Holdout: 2024-01-02 onward, opened once and only after development passes.
- These Nasdaq years were used in many earlier tests, so they are not fresh data for this project.
- Cost from `cost.py`: 1.4 points spread and 0.5 points slippage a side, 2.4 points a round trip. With a 25-point stop
  that is about 0.1 of the risk. The spread must be checked against the real account.

## Test conditions that will not change

- All gates in `docs/RULES.md` and the luck bar in ADR 0010 apply. None is lowered.
- The cycle is logged in `docs/research/trial_log.csv` when the rules are frozen.
- Count signals first, without looking at profit. Fewer than 200 trades stops the test there.
- A second, separately written program must match every trade before any result is reported.
- One run. If it fails, ICT is closed again, with no changed settings and no second version.

## Gates (all must pass on the development trades)

| Gate | Condition |
|---|---|
| G1 | At least 200 trades, and at least 30 in every development year (2018 is a part year) |
| G2 | Profit factor >= 1.30 |
| G3 | Mean R beats random entries, p <= 0.05 (see "Random entries" below) |
| G4 | 5th-percentile profit factor > 1.0 over 10,000 resamples of the trades |
| G5 | 95th-percentile maximum drawdown <= 16R (8% at 0.5% risk), 10,000 circular block resamples of daily R, 5-day blocks |
| G6 | At spread x 1.5 and at spread x 2: profit factor >= 1.30 and mean R > 0 |
| G7 | Daily t-stat > max(3.0, luck bar) with this cycle logged as 1 variant (ADR 0010) |
| H1 | Holdout, opened once, only if G1 to G7 pass: G2 and G3 again |

- Passing means a demo forward test only. The word "profitable" also needs profit factor >= 1.8. This cycle never writes
  `GATE_PASSED`.
- No rescue test. Any failed gate shelves the idea, and ICT is closed again.
- Reported without a gate: per year, buys and sells, exit reasons, median stop and target size.

## Implementation conventions (fixed before any code)

Prices and time
- All rules and triggers use mid prices. Dow mid = (bid + ask) / 2, field by field. A bar whose open, high, low and close
  are all equal is dropped. All clock times are America/New_York, from the time zone database.
- Trading day = calendar date of (New York time + 6 hours), so it starts at 18:00. Only Monday to Friday labels count.
  "Previous trading day" = the previous label that has Nasdaq bars.
- Quarters are half open: [06:00, 07:30), [07:30, 09:00), [09:00, 10:30), [10:30, 12:00).
- 5-minute candles start on clock multiples of 5 minutes and are built from the 1-minute bars that exist. A candle with no
  bars does not exist. "Neighbouring" candles are neighbours in the list of existing candles of the same trading day.

Signal, checked at the close of each 5-minute candle j that starts in [09:30, 11:55). The buy case:
- Q = the quarter in which candle j starts. P = the quarter before Q. Everything uses bars up to the end of candle j only.
- Data check: in P, and in Q up to the end of candle j, each market has bars for at least 80% of the minutes.
- Trap low L = lowest Nasdaq low from the start of Q to the end of j. SSMT needs L < the Nasdaq low of P, and the lowest
  Dow low from the start of Q to the end of j must be >= the Dow low of P. A trap made from 09:00 to 09:30 counts.
- k = the candle in Q that made L (the latest one if tied). Falling candle = close < open. If k is falling, the run is k and
  the falling candles directly before it. If k is not falling, the run is the falling candles directly before k. The run
  may reach back before Q. If it is empty, there is no signal for this low.
- CISD level = open of the first candle of the run. Candle j triggers if its close > level, and j > k (or j = k when k is not
  falling), and no earlier candle allowed by that same condition closed above the level. So each low triggers once, even if
  that happened before 09:30.
- Bias, read at the close c of candle j: c < open of the 09:30 Nasdaq bar, and c < (H + W) / 2, where H and W are the
  highest and lowest Nasdaq prices from the start of the previous trading day to the end of j. If the 09:30 bar does not
  exist, the day has no signal.
- A sell mirrors every line: highs for lows, rising for falling, above for below.
- The first candle that meets everything is the day's only signal, even if no trade follows from it.

Trade
- Entry bar = first Nasdaq bar at or after the end of j. It must start before 12:00.
- Stop X = L - 1.0 (sell: trap high + 1.0). Target T = highest Nasdaq price of the trading day, from 18:00 to the end of j
  (sell: lowest). If the entry bar's open is not strictly between X and T, there is no trade.
- Every fill is adverse by half the spread plus slippage: 0.7 + 0.5 = 1.2 points a side. Only the spread part is multiplied
  in G6. Entry E = open + cost for a buy, open - cost for a sell. Risk D = side x (E - X).
- From the entry bar on, for each bar that starts before 16:00: if the stop is touched (buy: low <= X), exit at the worse of
  X and the bar's open. Otherwise, if the target is touched (buy: high >= T), exit at the better of T and the bar's open. The
  stop is always checked first.
- Otherwise exit at the open of the first bar at or after 16:00 on that trading day. If there is none (early close), exit at
  the close of the day's last bar.
- R = side x (exit fill - E) / D.

Random entries (G3 and H1)
- For each real trade, the pool is the 60 trading days before and the 60 after it that lie inside the period and have a bar
  at the same New York minute as the real entry. The trade's own day is left out.
- On each pool day, a trade is opened at that minute's open, on the same side. The distances from the open to the stop and to
  the target are the same percentages of price as in the real trade. The same exits and costs apply.
- One repetition draws one pool day for each real trade and takes the mean R. 10,000 repetitions.
  p = (1 + number of repetitions with mean >= the real mean) / 10,001.
- The side, time of day, stop size and target size all stay the same, so index drift does not count as skill.
- All resampling uses numpy `default_rng(20261223)`, a new generator for each gate.

Code
- Main: `src/v17/setups/c35_ssmt.py`, tests in `tests/unit/test_c35_ssmt.py`. Second program: `scripts/check_c35_ssmt.py`,
  written by a separate agent from this file only. Runner: `scripts/run_c35_ssmt.py`, output in `out/c35/`.
- The count step prints trade counts only. R is not shown until both programs match on every trade: signal time, entry
  time, exit time, side and exit reason exactly, and R to 1e-9.
