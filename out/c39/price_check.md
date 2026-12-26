# Cycle 39 price check (2026-12-26)

Question from the owner: were the prices read correctly?

Answer: US100 and US500 yes. US30 no, for 15 trading days in March 2020. Those days are now removed (spec amendment 1).

## What was checked

Period 2018-04-16 to 2023-12-29, cash session 09:30 to 16:00 New York, mid prices, the same bars the test uses.

1. File health, every 1-minute bar (2,070,711 per market): no missing values, no duplicate times, times sorted, high never
   below low, open and close always inside high and low, no zero or negative price.
2. Clock: the minute with the largest median range is 09:30 New York in summer time and in winter time, for US100 and
   US30. For US500 it is 09:30 in winter and 15:59 then 09:30 in summer (9.0 against 8.9 basis points). So the UTC to New
   York conversion is right in both halves of the year.
3. Official values: each day's session open, high, low and close against the official index (Nasdaq 100, S&P 500, Dow
   Jones) from the Yahoo chart API. 1,438 official trading days, all present in our files. Our files also hold 35 holiday
   dates with about 210 bars each; the 300-bar rule already keeps those from producing a value area.

## Difference from the official index, % of price, full days only

| Market | Days | Close, median | Close, 99th pct | High, median | Low, median | Daily-return correlation |
|---|---|---|---|---|---|---|
| US100 | 1,426 | 0.017 | 0.129 | 0.016 | 0.024 | 0.9992 |
| US500 | 1,423 | 0.018 | 0.134 | 0.011 | 0.014 | 0.9991 |
| US30 | 1,426 | 0.014 | 1.659 | 0.009 | 0.012 | 0.9527 |

- US100 and US500: the largest gaps are on the four circuit-breaker days of March 2020 and are in the open, where the
  official open is not a real traded price. Close never differs by more than 0.4% on US500. On US100 it differs by more
  than 0.5% on 3 days, all in March 2020 (largest 1.0%, 2020-03-16).
- The open differs more than the close (median 0.05% to 0.14%) because the official open is built from each stock's first
  trade, which can be minutes after 09:30. A CFD quote does not have that delay.

## The US30 defect

- In `data/bars_m1_paired/USA30IDXUSD` the ask price is stuck at 24,567.25 from 2020-03-10 20:01 to 2020-03-31 19:59 New
  York: 19,964 bars, all 390 session bars on each of 15 trading days (2020-03-11 to 2020-03-31).
- The bid is correct on those days: its close is within 0.3% of the official close every day.
- The mid price is wrong by 600 to 3,000 points. Example, 2020-03-23: official close 18,591.93, bid close 18,583.60, ask
  24,567.25, mid 21,575.42 (16% too high).
- Outside this stretch US30 has no session bar with a spread above 20 points. US500 has one bar above 3 points in six years.
- 2021-11-26 also shows a 0.5% difference on US30. That is a half day: the official close is at 13:00, ours is the last
  bar we have. Not a defect.

## Effect

- Cycle 39: 3 of 684 trades were on the bad dates (US30 2020-03-13, 2020-03-17, 2020-03-27). Amendment 1 removes US30
  dates 2020-03-11 to 2020-03-31 and the trade day after them. 681 trades remain. The amendment was committed before any
  R was computed.
- Cycles 37 and 38 also used US30 mid prices over this stretch. Their results were not rerun. Cycle 37 failed with profit
  factor 0.60 on 454 trades and cycle 38 found 0 of 252 patterns; a few US30 trades on wrong prices do not change either
  verdict, but neither number is exact.

## Not checked

- Minute-by-minute prices against a second intraday source. Only daily open, high, low and close were compared.
- Whether the spreads in `cost.py` match the real FTMO account. They are still placeholders.
- The forex and gold files against an official source. A scan found no stuck quotes of this kind in AUDUSD, USDJPY or
  US500; wide spreads there are on holidays.
