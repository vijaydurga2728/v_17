# Cycle 40 hypothesis, DRAFT for owner approval: trade ahead of pension-fund rebalancing

Status: APPROVED by the owner on 2026-12-26 and replaced by `2026-12-26-c40-rebalancing-flow-prereg.md`, which
holds the final settings (period 2018-04-16 to 2023-12-29, every day, no stop, SPY and IEF). Text below is the draft as
first shown: it was not pre-registered and not in the trial log. Nothing has been run and no data for this idea has
been looked at. If approved, this becomes a full pre-registration with every rule locked, committed before any code.

## The idea in plain words

Big funds (pension funds, target-date funds) promise to hold a fixed mix, for example 60% stocks and 40% bonds. When
stocks rise more than bonds, the mix drifts and the funds must sell stocks to get back to 60%. When stocks fall more than
bonds, they must buy stocks. These trades are huge, they are forced, and their direction can be worked out from public
prices the day before.

Example. A fund starts the month at 60 stocks and 40 bonds. Stocks gain 5% in the month, bonds gain 0%. The fund now
holds 63 of stocks and 40 of bonds, so stocks are 63 / 103 = 61.2% of the fund. The fund is 1.2 points overweight in
stocks and must sell. The hypothesis: US500 is weak on the following day, so we sell US500 at today's close and buy it
back at tomorrow's close. In the opposite case (stocks fell behind bonds) we buy.

## Source

Harvey, Mazzoleni and Melone, "The Unintended Consequences of Rebalancing", NBER working paper 33554 / SSRN 5122748,
version dated 14 January 2026. Read in full from
https://www.edhec.edu/sites/default/files/2026-03/Scientific%20paper.%20ssrn-5122748.pdf on 2026-12-26.

What the paper reports (S&P 500 futures against 10-year Treasury note futures, daily, 1997-09-10 to 2023-03-17, 6,226
days):

- A one-standard-deviation rise in the overweight signal is followed by a fall of about 20 basis points in stocks minus
  bonds on the next trading day. For stocks alone the abstract gives 17 basis points. t-statistics are about 4.
- The month-end version works only in the last 5 business days of the month.
- A strategy that trades on both signals earned 10.2% a year at 9.2% volatility: Sharpe ratio 1.11 before costs, "close
  to 1" after the authors' cost estimate, and 0.90 when September 2008 to March 2009 and March 2020 are left out.
- The profit is lumpy: skewness 5.23. In calm periods the strategy earned about 4% to 5.5% a year, in stressed periods 15%
  to 18%.

## Why this is not one of the 39 ideas already tested

- Every earlier cycle used the index's own price pattern (a sweep, a gap, a level, a time of day). This idea uses a
  second market (bonds) and a known forced flow. No earlier cycle used either.
- The reported effect is 17 to 20 basis points on a signal day. The public index rules found in the December research
  were 1 to 5 basis points, the same size as the cost. A US500 round trip costs about 2.7 basis points at the placeholder
  spread.
- The paper's data stop on 2023-03-17. Our holdout (2024-01-02 onward) is entirely after it, so it is a true test on
  data the authors never saw.
- It is not on the closed list in `.claude/CLAUDE.md`.

## Rules the source states (these would be locked as written)

- Simulate a portfolio that starts at 60% S&P 500 and 40% 10-year Treasury notes. Each day the stock weight becomes
  w x (1 + stock return) / (w x (1 + stock return) + (1 - w) x (1 + bond return)).
- Calendar signal = stock weight minus 60%, where the weight is reset to 60% on the last business day of each month.
- Threshold signal = stock weight minus 60%, where the weight is reset to 60% whenever it is more than d away from 60%.
  It is averaged over d = 0%, 0.1%, ... , 2.5%.
- A positive signal means stocks are overweight: sell stocks. A negative signal: buy.
- The calendar signal is used only in the last 5 business days of the month. On the first business day of the new month
  the paper takes the opposite side (a reversal).
- Holding period: one trading day, close to close.

## Where the source is silent (owner decisions; nothing here is assumed)

1. Which days to trade.
   - A. Last 5 business days of each month only, by the sign of the calendar signal. About 60 trades a year.
   - B. Every day, by the sign of the paper's combined weight. About 250 trades a year.
   Each version counts as one variant in the luck bar. Testing both counts as two.
2. Stop. The paper has no stop: it simply exits at the next close.
   - A. No stop inside the day. Position size is set from the 20-day median daily range, so that a normal day against us
     costs 0.5% of the account. A very large day can cost more than 0.5%.
   - B. A hard stop at a fixed multiple of the daily range. This is a rule the source does not have.
3. Bond prices. The project holds no bond data. The paper uses 10-year Treasury note futures.
   - A. The owner supplies daily closes of the 10-year Treasury note future (CME symbol ZN or TY), 2014 to 2026.
   - B. A free substitute: the iShares 7-10 Year Treasury ETF (IEF) daily adjusted close. The paper's appendix reports
     similar results with a bond index in place of the future, but IEF itself is not in the paper.
4. Test period. The signal needs only daily closes, so data from 2015 can be used (the fake overnight prices before
   2018-04-12 do not touch a close-to-close trade without a stop). Proposed development period: 2015-01-02 to
   2023-12-29. Holdout: 2024-01-02 onward, opened once.
5. Market. US500 only, because the signal is built on the S&P 500. One market, one verdict.

## Honest odds, with the arithmetic

The gates stay exactly as they are: profit factor >= 1.30, daily t-stat above the luck bar (3.12 after about 600 earlier
variants), and the rest of G1 to G7.

Take the paper at full face value, with no decay at all:

- Version B (every day). A Sharpe ratio of 1.1 on daily trades is a profit factor of about 1.19. That is below 1.30. Over
  9 years the expected t-stat is 1.1 x sqrt(9) = 3.3 before costs, against 3.12 needed. So even a perfect replication
  is expected to fail G2 and to sit on the edge of G7.
- Version A (month-end). About 15 basis points a trade before costs, about 10 after spread and one night of financing,
  on a daily move of about 120. That is a profit factor of about 1.24 and, with about 540 trades in 9 years, a t-stat of
  about 2.0. Expected to fail G2 and G7.

Our version is weaker than the paper's in three ways: we trade stocks only (the paper also trades the bond side), we pay
CFD spread and overnight financing, and the result has been public since 2025, so other traders now do the same thing.

My estimate: about a 5% chance that this passes every gate. The most likely result is a small positive number that
is real but too small for the gates. The FTMO edge-maths note says an edge of that size (profit factor 1.1 to 1.2) can
still pass a challenge more often than not, but the gates cannot be lowered to let it through, and a profit factor under
1.8 may not be called profitable.

It does not fit "a payout every month": the paper's own profit comes in bursts during market stress.

## Evidence against the idea

- No independent replication was found. It is one working paper.
- The authors chose the signal settings with the full sample in hand. They report that a first-half calibration gives
  similar results.
- The development period lies inside the paper's sample, so a pass there repeats their finding on CFD prices; it does not
  confirm it. Only the holdout is new data.
- March 2020 is in the development period and may carry much of the profit. The US30 file was wrong in that month
  (`out/c39/price_check.md`); US500 was checked and is correct.
- The paper itself proposes that funds hide their rebalancing dates. If they do, the effect shrinks.
- Overnight financing on FTMO index CFDs is not measured. A long position pays it every night.

## What approval would start

1. The owner answers decisions 1 to 4 above.
2. I write the full pre-registration with those answers, log cycle 40 in the trial log with its variant count, and
   commit both before any code or data for this idea.
3. Then the usual order: code with unit tests, a second program written separately that must match trade for trade,
   a hand-check table, one gate run, a verdict. One run, no rescue test, no second version.
