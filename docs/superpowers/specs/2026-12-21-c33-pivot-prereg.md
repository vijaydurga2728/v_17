# Cycle 33: Pivot support and resistance (book 3.14), pre-registration

Date: 2026-12-21. Status: **APPROVED by the owner 2026-12-21 ("approve all") and frozen.** No run of any
kind had been made at commit time. Items marked **[Q n]** were open questions; every proposed answer in
section 9 is now the locked rule.

## 0. Claim under test and prior evidence

- Source: Kakushadze, Z. & Serur, J. A. (2018), *151 Trading Strategies*, SSRN 3247865, section 3.14
  "Support and resistance", equations (325)-(328). PDF at
  `data/external/151-trading-strategies/151_trading_strategies.pdf`.
- Cross-check: https://github.com/ThewindMom/151-trading-strategies, commit
  `cf296c8e5fdefa7e4557781eba931258c02cbc61`, file `support_resistance.py`. Used only to cross-check the
  formula. Where it differs from the paper, the paper wins and the difference is logged.
- The book gives **no backtest result** for this rule. It cites literature only (e.g. Osler 2000, 2003:
  order clustering at round numbers and published levels in intraday FX).
- Earlier v17 work: none on classic pivots. Cycle 9 (PDH/PDL sweep, NAS100 M15) used previous-day
  high/low with different logic and was shelved (best PF 1.054).
- Prior chance of passing every gate: about 3%.
- Screen that chose this rule: `out/c33/screen.md`.

## 1. Rules from the paper (verbatim meaning)

From the previous trading day's high PH, low PL and close PC:

- C = (PH + PL + PC) / 3
- R = 2C - PL
- S = 2C - PH

With P the current price:

- Establish long if P > C. Liquidate long if P >= R.
- Establish short if P < C. Liquidate short if P <= S.

## 2. Implementation of the rules

- Day: the NY 17:00 to 17:00 trading day, as MT5 uses. Daily PH, PL, PC are built from M1 mid bars,
  mid = (bid + ask) / 2, so backtest and live use the same convention.
- **[Q1] When P is read:** P = the mid open of the first M1 bar of each NY day. One signal per symbol
  per day. P = C exactly: no new trade.
- Entry: market fill at that first bar's open, long at mid + half spread + slippage, short at mid - half
  spread - slippage.
- **[Q2] Stop (the paper gives none):** long stop = S of the entry day; short stop = R of the entry day.
  These are the paper's own levels, so no new parameter is added. R distance = |entry - stop|.
  If the stop is already through at entry (long with P <= S, or short with P >= R): no trade.
- **[Q3] Holding across days:** a trade stays open until stop, target, or the paper's exit. At each later
  day's open:
  - if the new signal has the same direction, the trade stays open. Its paper exit level moves to that
    day's R (long) or S (short). The stop does not move, except by rule 3 (breakeven);
  - if the new signal has the opposite direction, the trade closes at that open and the new trade opens;
  - if P = C, the trade stays open.

## 3. Exit rule (owner-approved 2026-12-21)

1. Stop at 1R (the stop in section 2).
2. Close 50% at +1.5R, 25% at +1.75R, 25% at +2R.
3. After the +1.5R partial fills, the stop on the rest moves to breakeven (entry price).
4. No time exit.
5. The paper's exit (long: P >= R; short: P <= S, the level of the current day) closes whatever is still
   open, at that level.
6. Same M1 bar touches the stop and any target or paper exit: the stop wins for the open part.
7. A gap through any level fills at the bar open, not at the level.

**[Q4] Known effect:** with the stop at S (long) and the paper exit at R, both are about half the previous
day's range from the open. So the paper exit usually sits near +1R and fires before the +1.5R partial.
Most trades will therefore be close to 1:1. The ladder in rules 2-3 will fire only when the paper exit
level moves on later days, or when price gaps. This is a direct result of the owner's rule (d) and of
the paper's levels. It is not a tuning choice.

## 4. Symbols and data

- **[Q5] Universe (7 symbols):** US500 (USA500IDXUSD), US100 (USATECHIDXUSD), US30 (USA30IDXUSD),
  EURUSD, GBPUSD, USDJPY, AUDUSD. Each has M1 bid/ask data, which is needed to tell whether the stop or the
  target came first inside a day.
- Not included: NZDUSD, USDCAD, USDCHF (no M1 data here); EURGBP (spread in `cost.py` is a guess, no direct
  FTMO quote); gold, DE40 (data from 2021 only); WTI (no FTMO spread in `cost.py`).
- Data start:
  - indices: the first full NY day after 2018-04-12 (before that, overnight index prices are filler and
    corrupt the daily high and low);
  - EURUSD 2010-01; GBPUSD 2014-01; USDJPY, AUDUSD 2015-01.
- Files: `data/bars_m1_paired/` (US500, US30, USDJPY, AUDUSD) and `data/parquet/<sym>/1m/` (US100, EURUSD,
  GBPUSD). Session times are checked for each symbol and reported before the run.
- Flat filler bars (open = high = low = close, zero volume) are dropped. The count is reported.
- Dev: data start to 2023-12-31. Holdout: 2024-01-01 to the last bar. The holdout is opened once, only
  if every dev gate passes.
- Folds: calendar years of the dev period. The rule has no fitted parameters, so every dev trade is
  out-of-sample.

## 5. Costs and R

- Spread from `src/v17/backtest/cost.py` (FTMO Normal dashboard values, user-provided): US500 0.6, US100
  1.4, US30 2.0 points; EURUSD 0.6, GBPUSD 1.2, USDJPY 1.2, AUDUSD 0.8 pips. **[Q8] confirm still current.**
- Slippage per fill, every fill including stops and targets: 0.3 pip on FX, 0.3 points on US500, 0.5 points
  on US100 and US30 (the `cost.py` values, all at least 0.3).
- Commission: 0 on indices. FX: `cost.py` gives 0 per lot, while CLAUDE.md says about $6 per lot round
  trip. **[Q8] confirm.** Proposed: charge $6 per lot round trip on FX, converted to R per trade.
- **[Q6] Swap:** trades can be held overnight. Swap rates are not in the repo. Proposed: the owner
  supplies FTMO swap per lot per night for the 7 symbols. If not, a placeholder of 0.02R per night per
  trade is charged and stressed at 2x. The source used goes in the results.
- R per trade = sum over partial closes of (fraction x side x (exit fill - entry fill)) / R distance, minus
  commission and swap in R.
- **[Q7] Lot rounding:** gates are computed in R without lot rounding. A separate table reruns the dev
  trades with rounding rule (c), using the real FTMO lot step, minimum lot and contract size per symbol.
  The owner supplies these values; they are not guessed.
- Stress runs: spread x 1.5 and spread x 2. Slippage stays at base.

## 6. Gates (all must pass on the pooled 7-symbol dev trades)

| Gate | Condition |
|---|---|
| G1 | At least 200 trades, and at least 30 in every dev year |
| G2 | PF >= 1.30 |
| G3 | Mean R beats the null, p <= 0.05 (owner-approved 2026-12-21; see null below) |
| G4 | Monte Carlo 5th-percentile PF > 1.0 (10,000 bootstrap resamples of trades, seed 20261221) |
| G5 | 95th-percentile max drawdown <= 16R (8% at 0.5% risk), from 10,000 block bootstraps of the daily portfolio R series (block = 5 days, seed 20261221) |
| G6 | At spread x 1.5 and at spread x 2: PF >= 1.30 and mean R > 0 |
| H1 | Holdout, opened once: mean R beats the null, p <= 0.05, and PF >= 1.30 |

- Null for G3 and H1: keep every trade's entry time and entry price, and the levels (stop, targets, paper
  exit). Shuffle the side labels across trades, so the counts of longs and shorts stay the same; this
  stops index upward drift from counting as edge. Re-simulate each exit on the M1 bars with the same rules
  and costs. 10,000 repetitions, seed 20261221. p = (1 + count of null means >= real mean) / (1 + 10,000).
- For a shuffled trade, the stop and paper exit are the levels for its new side (long: S and R;
  short: R and S).
- Reported only (no gate): per symbol, per year, long and short separately, exit reasons, trades per year,
  the largest number of open trades at the same time, filler bars dropped.

## 7. Verification before any result is shown

- Unit tests on hand-made bars: pivot formula, signal, entry fill, each exit path (stop, each partial,
  breakeven, paper exit, opposite signal), same-bar stop priority, gap fills, NY 17:00 day boundary
  including DST changes.
- An independent re-implementation in a separate script, sharing no code. Both must match trade for
  trade on the real data: entry time, exit time of each partial, side, R (to 1e-9).
- Determinism: two runs give identical trade lists.
- A hand-check table of 10 trades (at least 1 per symbol, and at least one of each exit type), each with the
  raw bars, for the owner to check by eye.
- Only then are PF, mean R or equity shown.

## 8. Decision

- **Rescue test (one, pre-registered):** only if G5 (drawdown) is the only failed gate. Size each trade
  by book 6.5 volatility targeting: risk = 0.5% x min(1, target vol / 20-day realised vol of the portfolio
  daily R), target vol = the dev median of that series. All gates are rerun. If any edge gate (G2, G3, G4,
  G6) fails, there is no rescue.
- Any gate fails after that: shelve. Write `out/c33/VERDICT.md`. Pivot support/resistance joins the closed
  lines.
- All pass: demo forward test only, under new frozen kill rules. No `GATE_PASSED` file is written by this
  cycle; only `v17 validate` writes it. No real money.

## 9. Questions for the owner

Each has a proposed answer. Reply "approve all", or change any by number.

1. **When P is read.** Proposed: the mid open of each NY 17:00 day, one signal per day. Alternative: an
   intraday cross of C, which gives many whipsaw trades and is not clearly the paper's intent.
2. **Stop.** Proposed: S for longs, R for shorts (the paper's own levels). Alternatives: 1 x ATR(14) at
   entry; or C itself (gives a very small R distance, so costs dominate).
3. **Holding.** Proposed: hold until stop, target or paper exit; a same-direction signal keeps the trade;
   an opposite signal closes it and reverses. Alternative: one trade per day, closed at the next open
   (a time exit the paper does not state).
4. **Ladder mostly unused.** With the levels in Q2, most trades end near 1:1 at the paper exit, before the
   +1.5R partial. Accept this?
5. **Universe.** Proposed: the 7 symbols in section 4. Alternative: add NZDUSD, USDCAD, USDCHF with D1-only
   exits (stop wins if both are in the day's range), which biases results down.
6. **Swap.** Can you supply FTMO swap per lot per night (long and short) for the 7 symbols? If not, approve
   the 0.02R placeholder, stressed at 2x.
7. **Lot specs.** Can you supply the FTMO lot step, minimum lot and contract size for the 7 symbols, for the
   rounding table? Gates do not depend on them.
8. **Costs.** Are the `cost.py` spreads still your current FTMO values? Is FX commission $6 per lot round
   trip on your account type?

### Owner answers (2026-12-21): approve all

- Q1-Q5: proposed answers locked as written.
- Q6: no swap rates supplied. Locked: placeholder 0.02R per night held, times the fraction still open,
  stressed at 2x in the G6 runs. Results state that swap is a placeholder.
- Q7: no lot specs supplied. The gates do not use them. The rounding table is not produced until the owner
  supplies FTMO lot step, minimum lot and contract size; this does not block the verdict.
- Q8: `cost.py` spreads confirmed as current. FX commission $6 per standard lot (100,000 units) round
  trip, charged on FX trades.

## 10. Known limits

- Mid M1 bars from the data vendor, not FTMO's own feed. Spreads come from `cost.py`, not from FTMO's
  recorded spreads.
- The 3 indices are highly correlated, and so are the FX pairs against USD. The trade count overstates the
  number of independent bets. G5 uses the daily portfolio series to account for this.
- Up to 7 trades can be open at once (3.5% risk), which matters for FTMO's daily loss limit. The largest
  number open at once is reported.

## 11. Implementation conventions (committed before any run)

These fix details the sections above leave to the implementer. They change no rule.

Data and days
- Prices: M1 mid. `data/bars_m1_paired/` mid = (bid + ask) / 2 per field. `data/parquet/<sym>/1m/`
  already holds mid (checked 2026-12-21: USDJPY parquet close = paired (bid_c + ask_c) / 2 exactly).
- Filler bar: open = high = low = close and volume 0 (paired: bid_volume + ask_volume = 0). Dropped.
- NY day of a bar = calendar date of (bar open time in America/New_York + 7 hours). This puts Sunday
  17:00 NY into Monday, so there are no Sunday stubs. DST comes from the tz database.
- A day exists only if it has at least one non-filler bar. "Previous day" = previous existing day.
- Index symbols: first trade day 2018-04-16 (its pivot uses 2018-04-13). FX: first trade day is the
  second existing day in the data.
- Dev run uses bars up to the end of NY day 2023-12-29 only. Holdout bars are not loaded in the dev run.
  A trade still open at the last dev bar closes at that bar's close, exit reason `period_end`.

Prices, costs and levels
- Symbols use `PIP_SCALE` and `COST_MODEL` from `src/v17/backtest/cost.py`. Pip = 1 / PIP_SCALE.
  hs = half spread = spread_pips x pip / 2; sl = slippage_pips_per_side x pip.
- Every trigger compares a level with M1 mid prices. Every fill is adverse: buy = price + hs + sl,
  sell = price - hs - sl.
- Entry E: long = open + hs + sl; short = open - hs - sl, at the first bar of the day.
- Stop X: long = S of entry day, short = R of entry day. D = side x (E - X) (must be > 0).
- Targets T_k = E + side x k x D, k = 1.5, 1.75, 2.0. Fractions 0.50, 0.25, 0.25.
- Paper exit level Q: long = R, short = S of the current day.
- Long entry only if C < open < R; short only if S < open < C.

Order of events
- At the first bar of each day, for an open trade, in this order:
  1. open beyond the stop (long: open <= stop): close all at open, reason `stop`;
  2. day signal dir = sign(open - C). dir = -side: close all at open, reason `reverse`;
  3. dir = side: Q becomes today's level; if open is at or beyond Q, close all at open, reason `paper`;
  4. dir = 0: keep the trade and keep yesterday's Q.
- Then, if no trade is open, open a new one if the entry condition holds.
- Within any bar (including the first bar, after the steps above):
  - stop touched (long: low <= stop): close the rest at min(stop, open) for long, max(stop, open) for short,
    minus or plus costs. Reason `stop`, or `breakeven` if the stop is at E. The stop wins over everything
    else in that bar;
  - otherwise, levels touched (long: high >= level) fill in order of distance from E: each target in turn,
    and Q, which closes all that is left. A level the bar opened beyond fills at the open.
- After the +1.5R partial fills, the stop moves to E from the next bar on.
- An open trade at the last bar of the data closes at that bar's close: reason `period_end`.

R and money
- R = sum_k f_k x side x (fill_k - E) / D - commission / D - swap.
- FX commission, total per trade: 0.00006 price units on EURUSD, GBPUSD, AUDUSD; 0.00006 x E on USDJPY
  ($6 per 100,000 units in quote currency). Indices: 0.
- Swap: 0.02R x (fraction open) for each calendar NY day between the previous fill date and the next
  (Friday to Monday = 3). Stress runs use 0.04R.
- Daily R series for G5: each fill's R share is booked on its fill NY day; commission and swap on the
  final exit day. All existing days of the dev period are included, with zeros.

Statistics
- PF = sum of positive trade R / |sum of negative trade R|.
- G3 and H1 null: for each real trade, the trade life is simulated twice, as a long and as a short, from
  the same entry bar. The real trade's R must equal its simulated R for its real side (checked on every
  trade). Each null repetition permutes the real side labels across trades and takes the precomputed R.
  10,000 repetitions, numpy default_rng(20261221).
- G4: 10,000 resamples of trade R with replacement, same rng seed 20261221, PF 5th percentile.
- G5: 10,000 circular block bootstraps (block 5 days) of the daily R series, max drawdown of cumulative
  R, 95th percentile. Same seed.
- Stress runs are full reruns of the simulation with spread x 1.5 and x 2 (entries and exits change).

Code layout
- Main: `src/v17/setups/c33_pivot.py` (numpy, per-day slices), tests in `tests/unit/test_c33_pivot.py`.
- Independent: `scripts/check_c33_pivot.py`, a plain per-bar loop that imports nothing from the main
  module. It reads the same data files and the same `cost.py` constants (inputs, not logic).
- Runner: `scripts/run_c33_pivot.py`, output in `out/c33/`.
