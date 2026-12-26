# Cycle 41 pre-registration: gold day/night split, long 11:00 to 02:00 New York

Date: 2026-12-26. Status: frozen before any code. Owner approved the idea and every setting marked "owner" below.

## Hypothesis

Gold rises outside London and New York morning hours and falls inside them. Buying XAUUSD at 11:00 New York and selling
at 02:00 New York the next day therefore earns more than a gold position of the same length started at a random time.

## Source

Donati and Jung, "Gold Price Dynamics Around the Clock", MSc thesis, Copenhagen Business School, 15 May 2019,
https://research-api.cbs.dk/ws/portalfiles/portal/59803241/651553_Thesis_Contract_13383.pdf. The PDF text was read by a
research agent on 2026-12-26; this project has not read it line by line.
Sample in the source: COMEX gold futures, 5-minute quote mids, 2001-01-03 to 2018-12-31, 4,528 days, New York clock.
Rule quoted from the source: "Long strategy - holding a long position when gold on average appreciates (11:00-2:00)".
Reported for that rule, before costs: 18.6% a year over the full sample; 23.7% (2001-06), 23.1% (2007-12), 8.9%
(2013-18); -3.2% in 2018.

## Rules the source states

- Buy at 11:00 New York. Sell at 02:00 New York. Every day. Long only. No stop, no target.

## Settings where the source is silent or cannot be followed

| Setting | Value | Decided by |
|---|---|---|
| Trade | Long 11:00 to 02:00 only. The source's short leg (02:00 to 11:00) is not traded | owner |
| Stop | None. Exit only at the exit time | owner |
| Risk unit (1R) | The mean absolute move of the 20 most recent finished 11:00-to-02:00 windows | owner |
| Spread and slippage | 0.30 USD spread and 0.05 USD slippage per fill, two fills per trade. Placeholder | owner |
| Financing | 4% a year of the entry price for each night held past 17:00 New York (as cycles 37 and 40). Placeholder | owner |
| Friday | Traded like any day. The position is held over the weekend to Monday 02:00, as the source trades every day | owner |
| Market | XAUUSD spot CFD in place of COMEX futures. One market, one verdict | owner, this file |
| Development period | 2021-01-04 to 2023-12-29. The gold file starts on 2021-01-03 | owner |
| Position size | The same risk on every trade | this file |

## Evidence against this idea

- The source's authors chose the hours with the whole sample in hand and say so.
- The source's own figures after futures bid-ask costs: +1.7% a year in 2013-18 and -13.5% a year over the full sample.
- The effect shrank in the source's last third and lost in its last year (2018).
- No rigorous test after 2018 was found. One vendor blog reports that a long Asian-session rule lost in 2021 and 2022,
  which are two of the three development years here. A 2012 source put the break-even spread near 0.20 USD.
- Blose, Gondhalekar and Kort (Journal of Economics and Finance, 2018) report the same split and say it survives costs;
  only the abstract was read.
- Arithmetic done before the run: the source's 2013-18 gross figure is about 3.5 basis points a trade, about 0.65 USD at
  a gold price of 1,850. The round trip charged here is 0.40 USD plus about 0.20 USD financing a night, so the expected
  net is near zero. About 750 trades give this test little power to prove an edge of that size. Estimated chance of
  passing every gate: under 5%.

## Data and costs

- Prices: `data/bars_m1_paired/XAUUSD/year=2021`, `year=2022` and `year=2023`, file `data.parquet`, columns `ts_utc`
  (UTC start of the 1-minute bar, nanoseconds), `bid_o`, `bid_h`, `bid_l`, `bid_c`, `ask_o`, `ask_h`, `ask_l`, `ask_c`.
  Both programs read these three files and no other year.
- Checked on 2026-12-26 before this file, on those three years, without computing any return: no negative spread, no
  repeated time, times in order, the daily break is at 17:00 New York, 257 or 258 days a year have a bar at 11:00 and at
  02:00. The bid is stuck for 201 minutes on 2021-11-25 from 13:19 (a holiday afternoon); it does not touch the entry or
  exit bars. No bar in the entry or exit minutes has a spread above 0.50 USD.
- Disclosure: the same coverage check on 2026-12-26 also opened the 2024, 2025 and 2026 gold files. It read times and
  bid/ask spreads only. No price change and nothing about this rule was computed from them.
- The file's own spread (median 0.03 to 0.05 USD) is a data vendor's quote and is not used as a cost.
- One fill costs c = 0.30 x multiplier / 2 + 0.05 USD. These numbers are placeholders: the FTMO XAUUSD spread and swap
  have not been measured. They are constants in the code file because `src/v17/backtest/cost.py` has no gold entry.

## Test conditions that will not change

- All gates in `docs/RULES.md` and the luck bar in ADR 0010 apply. None is lowered.
- Logged in `docs/research/trial_log.csv` as c41 with 1 variant when this file is committed.
- Count trades first, without looking at profit. Fewer than 200 trades stops the test there.
- A second, separately written program must match every trade before any result is reported.
- One run. No rescue test, no changed settings, no second version (other hours, the short leg, skipping Fridays and a
  stop are second versions). If it fails, gold time-of-day entries join the closed list.

## Gates (all must pass on the development trades)

| Gate | Condition |
|---|---|
| G1 | At least 200 trades, and at least 30 in every calendar year 2021 to 2023 |
| G2 | Profit factor >= 1.30 |
| G3 | Mean R beats random start times, p <= 0.05 (see "Random start times") |
| G4 | 5th-percentile profit factor > 1.0 over 10,000 resamples of the trades |
| G5 | 95th-percentile maximum drawdown <= 16R (8% at 0.5% risk), 10,000 circular block resamples of daily R, 5-day blocks |
| G6 | At spread x 1.5 and at spread x 2: profit factor >= 1.30 and mean R > 0 |
| G7 | Daily t-stat > max(3.0, luck bar) with this cycle logged as 1 variant (ADR 0010) |
| H1 | Holdout 2024-01-02 onward, opened once, only if G1 to G7 pass: G2 and G3 again |

- Passing means a demo forward test only. The word "profitable" also needs profit factor >= 1.8. This cycle never writes
  `GATE_PASSED`.
- Reported without a gate: per year, per weekday of entry, the result before costs, the result without financing, the
  mean R of each of the 47 other start times, and the largest and smallest R.

## Implementation conventions (fixed before any code)

Prices and time
- Mid = (bid + ask) / 2, field by field. A 1-minute bar whose mid open, high, low and close are all equal is dropped.
  The remaining bars are "the bars". Bar times must strictly increase.
- Clock times are America/New_York, from the time zone database. "Instant" means a point in UTC time.
- For an instant T, bar(T) = the first bar that starts in [T, T + 10 minutes). It may not exist.

Windows
- Entry days = the New York calendar dates from 2021-01-04 to 2023-12-29, in order.
- For an entry day d: E(d) = the instant of 11:00 New York on d. The entry bar is bar(E(d)). If it does not exist, d has
  no window.
- X(d) = the instant of 02:00 New York on the first calendar date after d for which bar(02:00 New York on that date)
  exists. That bar is the exit bar. If there is no such date in the three files, d has no window.
- If E(d) is earlier than the exit bar's start of the previous window, d has no window (one position at a time).
- A window has p_in = the entry bar's mid open and p_out = the exit bar's mid open.
- Number the windows 0, 1, 2, ... in order. D of window i = the mean of |p_out - p_in| over windows i-20 to i-1. Windows
  0 to 19 have no D.
- nights of a window = the number of calendar dates q (Saturdays and Sundays included) for which the instant of 17:00
  New York on q is after the entry bar's start and not after the exit bar's start. Monday to Thursday entries normally
  give 1; Friday entries normally give 3.

Trades
- Every window with a D is one trade. Its day is d.
- gross = p_out - p_in. Financing = 0.04 x p_in x nights / 365.
- R = (gross - 2c - financing) / D. Only the spread part of c is multiplied in G6.

Random start times (G3 and H1)
- For a trade with entry instant E and exit instant X (the nominal 11:00 and 02:00 instants, not the bar starts), and
  for each whole number k from 1 to 47: T = E + k x 30 minutes. The shifted trade buys at the mid open of bar(T) and
  sells at the mid open of bar(T + (X - E)). If either bar does not exist, offset k is not valid for that trade.
- R(trade, k) = (shifted gross - 2c - 0.04 x shifted entry price x shifted nights / 365) / D, with the trade's own D and
  with nights counted by the rule above from the shifted bars' starts.
- One null value: for every trade that has at least one valid offset, draw one valid offset with equal chance,
  independently; the null value is the mean of the drawn R(trade, k) over those trades. Trades with no valid offset are
  left out of the null value. 10,000 null values from numpy `default_rng(20261226)`: for each null value in turn, one
  call `rng.random(number of trades)` gives u for every trade in trade order, and the trade's offset is the valid offset
  at position floor(u x number of valid offsets) in increasing k.
- p = (1 + number of null values >= the real mean R) / (1 + 10,000).
- Only the main program runs this test. The second program checks the trades, not the null values.

Statistics
- Daily R for G5 and G7 = each trade's R on the New York date of its exit bar. G5 uses every weekday from 2021-01-04 to
  2023-12-29.
- G4 and G5 use numpy `default_rng(20261226)`, a new generator for each gate.

Code
- Main: `src/v17/setups/c41_gold_day_night.py`, tests in `tests/unit/test_c41_gold_day_night.py`. Second program:
  `scripts/check_c41_gold_day_night.py`, written by a separate agent from this file only. Runner:
  `scripts/run_c41_gold_day_night.py`, output in `out/c41/`.
- Trade file columns: day, exit_day, entry_ts, exit_ts, p_in, p_out, d, nights, r. `day` and `exit_day` are New York
  dates (`exit_day` is the date of the exit bar). Times are the UTC start of the entry and exit bars in nanoseconds.
- The count step prints trade counts only. R is not shown until both programs match on every trade: day, exit_day,
  entry_ts, exit_ts and nights exactly, and p_in, p_out, d and R to 1e-9.
- The second program is called as
  `python scripts/check_c41_gold_day_night.py <output csv> --spread-mult <1.0, 1.5 or 2.0>`.

## Not verified

- The FTMO XAUUSD spread, slippage, swap rate, the triple-swap day, and whether FTMO offers gold on the account type.
- The source's figures; they come from an agent's reading of the thesis and were not checked against a second source.
- Spot gold CFD prices stand in for the COMEX futures used in the source.
- Gold session times were checked only by the position of the daily break (17:00 New York) in the file.
