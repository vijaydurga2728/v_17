# Cycle 30: Daily pairs trading (distance method), pre-registration

Date: 2026-12-08. Status: APPROVED by the user 2026-12-08 and frozen. No profit or loss run had been made at commit time.
One run, no tuning. One rescue test is allowed only if it is written and committed before it runs.

## 0. Prior evidence

- Source rule: Gatev, Goetzmann and Rouwenhorst (2006), "Pairs Trading: Performance of a Relative-Value
  Arbitrage Rule", Review of Financial Studies 19(3). US stocks, 1962-2002, distance method.
- They report positive excess returns that fell over time. Later work (Do and Faff, 2010) reports further decline.
- They tested stocks, not FX or index CFDs. Our instruments and our period (2016-2026) are outside their
  sample, so this is an out-of-sample test of the idea on new markets, not a replication.
- Our own record: daily reversion on single instruments failed or decayed (cycles 11-16). Pairs is the first
  relative-value test.
- Prior chance of passing every gate: about 5%.

## 1. Data

- FX: `data/bars_d1_fxny/<PAIR>/d1.parquet` (daily bid/ask bars, NY 17:00 close).
- Indices: `data/bars_d1_ny17/<SYMBOL>/d1.parquet` (daily bid/ask bars, NY 17:00 close).
- Mid price = (bid close + ask close) / 2, used for signals only.
- A pair uses only days on which both legs have a bar (inner join on `day`).
- First formation year 2015. Trading 2016-01-01 to the last common bar (about 2026-09-25).

## 2. Pairs (fixed now, no selection from the data)

| Pair | Leg A | Leg B | Economic link |
|---|---|---|---|
| P1 | AUDUSD | NZDUSD | Commodity-bloc currencies, linked economies |
| P2 | EURUSD | GBPUSD | European currencies against the same base |
| P3 | USA500IDXUSD | USA30IDXUSD | Two broad US large-cap indices |

- USATECHIDXUSD is excluded: its spread against US500 trended for years (tech outperformance).
- Deviation from the source: Gatev selects the 20 pairs with the smallest distance from a stock universe.
  We have too few instruments for that, so pairs are fixed by economic link.

## 3. Rules (Gatev distance method)

| Item | Value | Stated by source |
|---|---|---|
| Periods | 12-month formation, then 6-month trading. New formation every 6 months: trading periods are Jan-Jun and Jul-Dec, each using the 12 calendar months before it | 12/6 yes; non-overlapping 6-month steps is our choice (source starts one each month) |
| Normalised price | Mid close divided by mid close on the first day of the period (formation and trading each renormalised) | Yes |
| Spread | d = normalised A - normalised B | Yes |
| sigma | Standard deviation of d over the formation period | Yes |
| Entry signal | Close on day t: \|d\| >= 2 sigma, no position open | Yes |
| Direction | Long the lower leg, short the higher leg, equal dollar notional per leg | Yes |
| Exit signal | d crosses zero (sign changes against the entry sign, or d = 0) | Yes |
| Execution | One-day wait: entry and exit fill at the close of day t+1 | Yes |
| Re-entry | Allowed after an exit, same trading period | Yes |
| Period end | Open position closed at the close of the last trading day of the period | Yes |
| Stop loss | None | None in source |
| Filters | None | None |

## 4. Sizing and R

- Notional per leg N = 1R / (2 x sigma). A further 2-sigma divergence after entry costs about 1R.
- Trade result in R = (return of long leg - return of short leg) x N / 1R, after costs.
- sigma is fixed per trading period (from its formation period).

## 5. Costs

Real FTMO spreads, commission and swap are **not verified**.

- Fills: long leg buys at ask close and sells at bid close; short leg sells at bid close and buys at ask close.
- Base: recorded spread; FX commission 0.6 bp of notional per leg per round trip; index commission 0;
  swap 1.0 bp of notional per leg per calendar night held (both legs pay).
- Stress: spread x 2, FX commission 1.2 bp, swap 3.0 bp per leg per night.

## 6. Gates (all must pass, pooled over P1-P3)

| Gate | Condition |
|---|---|
| G1 | Base PF >= 1.30 |
| G2 | At least 100 trades |
| G3 | Mean R beats random direction, p <= 0.0017 (0.05 divided by 30 cycles) |
| G4 | Base max drawdown <= 28R, on daily mark-to-market |
| G5 | Stress PF >= 1.15 |
| G6 | At least 7 of the 10 full years 2016-2025 have positive total R |
| G7 | FTMO simulation at 0.25% risk per R: both phases (+10%, then +5%) passed in >= 50% of runs; 10% total limit or 5% daily limit hit in <= 10% |

- G3 null: same pair, entry day, exit day and size for every trade; direction (long A / short B, or the
  reverse) chosen at random. Same costs. 10,000 repetitions. p = (1 + count of random means >= real mean) /
  (1 + repetitions).
- G7: daily mark-to-market R summed over open pairs, 5-day block bootstrap, 10,000 runs, no time limit,
  runs capped at 1,500 trading days (capped run = not passed). Fixed risk of 0.25% of starting balance per R,
  not compounded. Phase 2 restarts from a fresh balance. A zero-edge random walk passes both phases about
  33% of the time, so the 50% bar needs real edge.
- Reported only: each pair separately, 2026 partial year, longest hold, worst trade in R.

## 7. Verification before any result is shown

Unit tests first. A second, independently written implementation must match every trade. At least 20 trades
are checked by hand against raw bars.

## 8. Decision

- Any gate fails: shelve, unless one rescue test is pre-registered and committed before it runs.
- All pass: demo forward test only, under new frozen kill rules. No challenge fee.

## 9. Known limits

- Daily bars cannot see intraday moves, so the 5% daily-limit check in G7 understates real breach risk.
- Swap and commission values are guesses, not FTMO's published numbers.
- Three pairs give few trades; a pass on about 100-200 trades is weak evidence.
- P2 includes the June 2016 Brexit vote and P1/P2 include March 2020; these stay in the sample.

## 10. Implementation conventions (added after the approval commit, before any run)

These settle edge cases the rules above leave open. None changes a rule or a gate.

- Data: one row per `day` present in both legs. mid = (bid close + ask close) / 2.
- Periods: trading periods are [Jan 1, Jul 1) and [Jul 1, Jan 1 next year), from 2016-01-01 to the last common
  day. The formation period is the 12 calendar months before the trading start, [start - 12 months, start).
- A trading period is skipped for a pair if its formation has fewer than 200 rows (counted and reported).
- Formation: normalise mid by the first formation row; d = nA - nB; sigma = sample standard deviation (ddof = 1).
- Trading: normalise mid by the first trading row; d = nA - nB. Rows indexed 0..n-1.
- Entry signal at row i when flat and |d_i| >= 2 sigma and i + 1 <= n - 2 (no entry fills on the last row).
  s = sign(d_i). s = +1: short A, long B. s = -1: long A, short B. Fill at row i + 1.
- Exit signal at row k >= fill row when d_k x s <= 0. Fill at row k + 1 (reason `converge`). If k = n - 1, or no
  signal comes, close at row n - 1 (reason `period`).
- After an exit fill at row j, the next entry signal may be on row j itself (fill j + 1).
- Prices with spread multiple m: half = (ask - bid) / 2; bid' = mid - m x half; ask' = mid + m x half.
- Leg returns: long = bid'_exit / ask'_entry - 1; short = 1 - ask'_exit / bid'_entry.
- nights = calendar days from entry day to exit day.
- R = (long + short - 2 x commission - 2 x swap x nights) / (2 x sigma). Commission and swap in fractions
  (1 bp = 0.0001). Commission is 0 for P3.
- Base: m = 1, FX commission 0.6 bp, swap 1.0 bp. Stress: m = 2, FX commission 1.2 bp, swap 3.0 bp.
- A trade's year is its exit year. G1, G2, G3, G4, G7 use every trade to the end of data; G6 uses 2016-2025.
- Daily mark-to-market for open trade at row t (entry row e < t <= exit row): value_t = (bid'_t / ask'_e - 1 for
  the long leg) + (1 - ask'_t / bid'_e for the short leg) - 2 x commission - 2 x swap x nights to t, divided by
  2 sigma; value at the entry row uses the entry row's prices. Daily R = change in value (entry row: value_e).
  The last row's value equals the trade R. Pairs are summed by date over the union of their trading days from
  2016-01-01; a day with no open trade is 0R.
- G4 drawdown = largest fall of the running sum of daily R from its peak (starting at 0).
- G3: each trade also costed in the reverse direction. Null mean = mean of one random choice per trade.
- G7: path step = daily R x 0.0025. Fail if a step <= -0.05 or equity <= -0.10. Phase 1 target +0.10, then
  equity resets to 0 and target +0.05. 5-day blocks drawn uniformly from the daily series. Seed 20261208.
