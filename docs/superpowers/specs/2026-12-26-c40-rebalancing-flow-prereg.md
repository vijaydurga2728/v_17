# Cycle 40 pre-registration: trading ahead of fund rebalancing on US500

Date: 2026-12-26. Status: frozen before any code. Owner approved the idea and every setting marked "owner" below.
Draft that led here: `2026-12-26-c40-rebalancing-flow-hypothesis-DRAFT.md`.

## Hypothesis

Funds that hold a fixed mix of stocks and bonds must sell stocks after stocks have beaten bonds and buy stocks after
stocks have lagged. The size and direction of that flow can be computed from public closing prices. US500 is therefore
weak on the day after stocks are overweight and strong on the day after they are underweight.

## Source

Harvey, Mazzoleni and Melone, "The Unintended Consequences of Rebalancing", NBER working paper 33554 / SSRN 5122748,
version of 14 January 2026, read in full on 2026-12-26 from
https://www.edhec.edu/sites/default/files/2026-03/Scientific%20paper.%20ssrn-5122748.pdf.
Sample in the paper: 1997-09-10 to 2023-03-17, S&P 500 futures against 10-year Treasury note futures. Reported: Sharpe
ratio 1.11 before costs for the two-sided strategy of its Section 4.

## Rules the source states

- Simulate a portfolio that targets 60% stocks and 40% bonds. After a day with stock return Rs and bond return Rb a
  stock weight w becomes w(1 + Rs) / (w(1 + Rs) + (1 - w)(1 + Rb)).
- Calendar portfolio: set back to 60% on the last business day of every month.
- Threshold portfolio with range d: set back to 60% when its weight is d or more away from 60%.
- Signal = weight minus 60%. The threshold signal is the average over d = 0%, 0.1%, ..., 2.5% (26 portfolios).
- Strategy weight (Section 4) = the average of two parts:
  - minus the threshold signal divided by 1.5%;
  - the sign of minus the calendar signal on the last 5 business days of a month; on the first business day of a month
    the sign of the calendar signal "-4"; zero on every other day.
- The position is held for one trading day, close to close.

## Settings where the source is silent or cannot be followed

| Setting | Value | Decided by |
|---|---|---|
| Days traded | Every day, in the direction of the strategy weight | owner |
| Stop | None. Exit only at the next day's trade bar | owner |
| Bond series | iShares 7-10 Year Treasury ETF (IEF), daily adjusted close, Yahoo | owner |
| Stock series for the signal | SPDR S&P 500 ETF (SPY), daily adjusted close, Yahoo | owner |
| Spread and slippage | Paid only when the direction changes | owner |
| First business day of a month | Sign of the calendar signal 4 business days earlier. This is a reading of an unclear formula in the paper | owner |
| Development period | 2018-04-16 to 2023-12-29 | owner |
| Overnight financing | 4% a year of the entry price for each calendar night, charged on buys and on sells (as cycle 37) | owner, cycle 37 |
| Market traded | US500 only. One market, one verdict | this file |
| Position size | The same risk every day; the weight's size is not used, only its sign | this file |

- The paper trades stocks against bonds. This test trades the stock side only, because the account trades index CFDs.
- The development period cannot start in 2015: the US500 file has no real bars after 16:00 New York before April 2018
  (counted on 2026-12-26: 4 of 250 days in 2016, 247 of 247 in 2019), and the signal is known only at 16:00.
- The development period lies inside the paper's sample up to 2023-03-17. Only the holdout is data the authors did not
  have.

## Evidence against this idea

- One working paper; no independent replication was found.
- The authors chose the signal settings with the full sample in hand.
- The paper's profit is lumpy (skewness 5.23) and is three times larger in stressed markets than in calm ones.
- Public since 2025. The authors advise funds to hide their rebalancing.
- Arithmetic done before the run: a Sharpe ratio of 1.1 on daily trades is a profit factor of about 1.19, below the 1.30
  gate, and gives an expected t-stat of about 2.6 over 5.7 years against 3.12 needed. A pass would need this test to do
  better than the paper. Estimated chance of passing every gate: about 5%.

## Data and costs

- Signal inputs: `data/external/rebalancing/SPY.csv` and `IEF.csv`, columns day, close, adjclose, 3,522 days each,
  2010-01-04 to 2023-12-29, the same day list in both. Downloaded once by `scripts/fetch_c40_yahoo.py`.
  SHA-256: SPY `0515b6c3f23f1fe4862679bec1a04fd4094e7252bf34602d8c993f231bd00fa3`,
  IEF `e04a15e632317dd4224a4713933df1df80feb4cbba994d96aaf19f2888c858ab`. Both programs read these files and nothing newer.
- Trade prices: `data/bars_m1_paired/USA500IDXUSD/year=2018` to `year=2023` only. The holdout years are never opened.
  This file was compared with the official S&P 500 values in `out/c39/price_check.md` (median close difference 0.02%).
- Costs from `src/v17/backtest/cost.py`: spread 0.6 points, slippage 0.3 points a side. One fill costs
  c = 0.6 x multiplier / 2 + 0.3 points. The spread is a placeholder, not measured on the FTMO account. The median quoted
  spread in our file between 16:01 and 16:10 is about 0.7 points, so 0.6 is slightly kind; G6 covers x 1.5 and x 2.

## Test conditions that will not change

- All gates in `docs/RULES.md` and the luck bar in ADR 0010 apply. None is lowered.
- Logged in `docs/research/trial_log.csv` as c40 with 1 variant when this file is committed.
- Count trades first, without looking at profit. Fewer than 200 trades stops the test there.
- A second, separately written program must match every trade before any result is reported.
- One run. No rescue test, no changed settings, no second version (the month-end-only version is a second version). If
  it fails, rebalancing-flow entries join the closed list.

## Gates (all must pass on the development trades)

| Gate | Condition |
|---|---|
| G1 | At least 200 trades, and at least 30 in every calendar year 2018 to 2023 |
| G2 | Profit factor >= 1.30 |
| G3 | Mean R beats shifted signals, p <= 0.05 (see "Shifted signals") |
| G4 | 5th-percentile profit factor > 1.0 over 10,000 resamples of the trades |
| G5 | 95th-percentile maximum drawdown <= 16R (8% at 0.5% risk), 10,000 circular block resamples of daily R, 5-day blocks |
| G6 | At spread x 1.5 and at spread x 2: profit factor >= 1.30 and mean R > 0 |
| G7 | Daily t-stat > max(3.0, luck bar) with this cycle logged as 1 variant (ADR 0010) |
| H1 | Holdout 2024-01-02 onward, opened once, only if G1 to G7 pass: G2 and G3 again |

- Passing means a demo forward test only. The word "profitable" also needs profit factor >= 1.8. This cycle never writes
  `GATE_PASSED`.
- Reported without a gate: per year, buys and sells, month-end days against other days, number of direction changes,
  share of days in the market, and the result with a full round trip charged every day.

## Implementation conventions (fixed before any code)

Signal (from the two input files only)
- Business days = the rows of the input files, in order. Day 0 is 2010-01-04.
- Rs on a day = SPY adjclose / previous SPY adjclose - 1. Rb the same from IEF. Day 0 has no return.
- drift(w, t) = w(1 + Rs[t]) / (w(1 + Rs[t]) + (1 - w)(1 + Rb[t])).
- Every portfolio has weight 0.60 at the close of day 0. For t >= 1 its weight at the close of day t is
  drift(base, t), where base = 0.60 if the portfolio was set back at the close of day t-1 and otherwise its weight at the
  close of day t-1.
- Calendar portfolio: set back at the close of day t-1 if day t-1 is the last business day of its calendar month.
  C[t] = its weight at the close of day t minus 0.60. So C on the last business day of a month holds the whole month's drift.
- Threshold portfolio with range d: set back at the close of day t-1 if the absolute value of (its weight at the close of
  day t-1 minus 0.60) >= d. d takes the 26 values k / 1000 for k = 0, 1, ..., 25. T[t] = the mean over the 26 portfolios
  of (weight at the close of day t minus 0.60). With d = 0 the portfolio is set back every day.
  (The paper's formula, read literally, would put the weight at exactly 60% on the day after a reset. This file uses the
  reading above: reset, then one day of drift.)
- Month-end part M[t]: sign(-C[t]) if day t is one of the last 5 business days of its calendar month; sign(C[t-4]) if day
  t is the first business day of a calendar month; otherwise 0. sign(0) = 0. Month membership uses the day list; the
  list ends on the last business day of December 2023.
- Strategy weight W[t] = 0.5 x (-T[t] / 0.015) + 0.5 x M[t]. Side[t] = sign(W[t]): +1 buy, -1 sell, 0 flat.

Prices and time
- US500 mid = (bid + ask) / 2, field by field. A 1-minute bar whose open, high, low and close are all equal is dropped.
  Clock times are America/New_York, from the time zone database.
- Trade bar of a day = the first bar that starts in [16:01, 16:10) on that date. P[t] = its open.
- Session range of a day = highest high minus lowest low of the bars that start in [09:30, 16:00), if there are at least
  300 such bars; otherwise the day has no session range.
- D[t] = the median of the 20 most recent session ranges on dates up to and including day t. Dates before 2018-04-16 may
  be used for D (cash-session prices only), back to 2018-01-02. With fewer than 20 session ranges the day has no D.
- Tradable days = business days from 2018-04-16 to 2023-12-29 that have a trade bar and a D. Call them d1, d2, ..., dn in
  order. A business day without a trade bar is not tradable: nothing is done on it and an open position stays open.

Trades
- For i = 1 to n-1 the position from di to d(i+1) has side Side[di]. If the side is 0 there is no trade for that interval.
  Otherwise the interval is one trade with day di.
- Gross = side x (P[d(i+1)] - P[di]).
- opened = 1 if i = 1 or Side[d(i-1)] differs from Side[di], else 0. closed = 1 if i = n-1 or Side[d(i+1)] differs from
  Side[di], else 0. (A change to or from 0 is a difference.)
- nights = calendar days from di to d(i+1). Financing = 0.04 x P[di] x nights / 365.
- R = (gross - c x opened - c x closed - financing) / D[di]. Only the spread part of c is multiplied in G6.
- Reported extra, no gate: the same with opened = closed = 1 on every trade.

Shifted signals (G3 and H1)
- Take the list of sides for the intervals 1 to n-1, zeros included. For each whole number k from 20 to n-21, shift the
  list by k places in a circle (the side of interval i becomes the side of interval i-k, wrapping round), recompute
  opened and closed from the shifted list by the rule above, and compute every R with the unshifted prices, D and nights.
  The mean R of the intervals whose shifted side is not 0 is one null value.
- p = (1 + number of null values >= the real mean R) / (1 + number of shifts). No random numbers are used.

Statistics
- Daily R for G5 and G7 = each trade's R on its exit date d(i+1). G5 uses every weekday from 2018-04-16 to 2023-12-29.
- G4 and G5 use numpy `default_rng(20261226)`, a new generator for each gate.

Code
- Main: `src/v17/setups/c40_rebalancing.py`, tests in `tests/unit/test_c40_rebalancing.py`. Second program:
  `scripts/check_c40_rebalancing.py`, written by a separate agent from this file only. Runner:
  `scripts/run_c40_rebalancing.py`, output in `out/c40/`.
- Trade file columns: day, next_day, side, entry_ts, exit_ts, p_in, p_out, d, threshold, calendar, month_end, weight,
  opened, closed, nights, r. `threshold` is T[di], `calendar` is C[di], `month_end` is M[di], `weight` is W[di]. Times are
  the UTC start of the trade bars in nanoseconds.
- The count step prints trade counts only. R is not shown until both programs match on every trade: day, next_day, side,
  entry_ts, exit_ts, month_end, opened, closed and nights exactly, and p_in, p_out, d, threshold, calendar, weight and R
  to 1e-9.

## Not verified

- The FTMO spread, the FTMO overnight financing rate, and whether a short position pays or receives financing.
- How a live bot would get the SPY and IEF closing prices by 16:01 New York. No live use follows from this cycle.
- IEF and SPY stand in for the futures used in the paper.
