# Cycle 42 rescue test verdict: FAILED, cycle closed

Date: 2026-12-26. Rules: Amendment 1 of `docs/superpowers/specs/2026-12-26-c42-three-setups-prereg.md` (commit
`facbc12`, before any code for this test). First-run verdict: `out/c42/VERDICT.md`.

## What was tested

The same three setups, markets, period, costs and fills as the first run, with one change chosen by the owner: the stop
buffer raised from 0.10 x ATR to 1.0 x ATR. This is the single rescue test project rule 7 allows. The data had already
been seen with the first stop. The cycle now counts 8 trials; the t-stat needed is 3.128.

## Verification

- The three second programs received the same change from their separate agents and matched the main program on every
  trade at spread x1, x1.5 and x2 (`<setup>/compare.json`). With the default buffer each second program reproduces its
  first-run file byte for byte.
- Gates run once per setup (`<setup>/gates.json`), hand-check tables in `<setup>/handcheck.md`.

## Results (through fills, spread x1)

| | Silver Bullet | 2022 Model | Turtle Soup |
|---|---|---|---|
| Trades (first run) | 1,431 (1,976) | 186 (296) | 1,409 (2,835) |
| Profit factor (first run) | 0.48 (0.21) | not computed | 0.88 (0.79) |
| Mean R (first run) | -0.549 (-1.977) | not computed | -0.071 (-0.163) |
| Total R | -785.3 | not computed | -99.7 |
| Win rate | 31.7% | not computed | 38.8% |
| Profit factor before costs | 0.97 | not computed | 1.11 |

| Gate | Needed | Silver Bullet | 2022 Model | Turtle Soup |
|---|---|---|---|---|
| G1 trades | 200, and 30 a year | 1,431 (min 174): pass | 186: STOPPED | 1,409 (min 196): pass |
| G2 profit factor | >= 1.30 | 0.48: FAIL | - | 0.88: FAIL |
| G3 beats random entries | p <= 0.05 | p 0.619: FAIL | - | p 0.0005: pass |
| G4 5th-pct profit factor | > 1.0 | 0.41: FAIL | - | 0.79: FAIL |
| G5 95th-pct drawdown | <= 16R | 1,003R: FAIL | - | 198R: FAIL |
| G6 spread x1.5 / x2 | PF >= 1.30 | 0.41 / 0.36: FAIL | - | 0.83 / 0.78: FAIL |
| G7 daily t-stat | > 3.128 | -6.24: FAIL | - | -1.91: FAIL |

- 2022 Model: 186 pooled trades, under the 200 minimum, and three years under 30 (2018: 24, 2019: 29, 2023: 29). The
  wider stop makes fewer orders pass the 2.0 reward-to-risk rule. It stopped at the count; no profit figure was computed.
- Silver Bullet: the wider stop removes most of the damage from tiny stops (smallest stop distance now 0.027 points,
  worst trade -57R) and the setup still loses before any cost (PF 0.97) and still does not beat random entries.
- Turtle Soup: loses less (-0.071R against -0.163R). Entries still beat random entries with the same stop and target
  distances. The edge before costs is +0.055R, 1.23 times one round-trip cost, against the 3 times the project asks.
  After costs it lost in 5 of 6 years. US30 alone averaged +0.011R on 446 trades; that is one of three markets in a
  failed pooled test and is not a finding.

## Decision

Failed. Cycle 42 is closed. Silver Bullet, the ICT 2022 Model and intraday Turtle Soup entries stay closed. No other
stop value, minimum stop, single market, variant or timeframe may be run on these rules without a new written
owner-approved hypothesis. The holdout was not opened. `GATE_PASSED` was not written.

## Not verified

- FTMO spreads. Turtle Soup's result depends on them: before costs it is slightly positive, after placeholder costs it
  is negative. No cost level was tested other than x1, x1.5 and x2 of the placeholders.
- The Silver Bullet and 2022 Model engines rest on the trade-for-trade match, not on end-to-end unit tests.
