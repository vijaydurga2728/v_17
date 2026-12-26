# Cycle 42 verdict: all three setups FAILED, shelved

Date: 2026-12-26. Rules: `docs/superpowers/specs/2026-12-26-c42-three-setups-prereg.md` (draft commit `41f4aef`, approved
unchanged and frozen in `4837ae9`, before any code). Source rules: the owner's file,
`docs/superpowers/specs/2026-12-26-c42-three-setups-rules.json`. Three closed lines were reopened by owner decision.
Five trials logged. One run per setup, no rescue test.

## What was tested

Default rules of the owner's file on US100, US500 and US30 pooled, 2018-04-16 to 2023-12-29: Silver Bullet on 3-minute
bars (windows 03:00, 10:00, 14:00 New York), the ICT 2022 Model on 5-minute bars and intraday Turtle Soup on 5-minute
bars (sessions 08:30-11:00 and 13:30-16:00). Mid prices; each fill pays half the spread plus slippage from `cost.py`
(spread 1.4 / 0.6 / 2.0 points, slippage 0.5 / 0.3 / 0.5 points). The spreads are placeholders, not FTMO values. Limit
orders need a 1-tick trade-through. The 2-losses-a-day stop and the news block of the file were dropped by owner decision.

## Verification

- Main program `src/v17/setups/c42_three_setups.py`; 9 unit tests pass (shared pieces and one Turtle Soup trade; the
  Silver Bullet and 2022 Model engines have no end-to-end unit test).
- Three second programs, each written by a separate agent from the pre-registration only: MATCH on every trade of every
  setup at spread x1, x1.5, x2 and with touch fills (`<setup>/compare.json`). All three matched on the first comparison.
- Hand-check tables: `<setup>/handcheck.md`. Gates run once per setup (`<setup>/gates.json`).
- Disclosure: the agent that wrote the 2022 Model second program saw the R of 2 trades while checking a file header.

## Results (through fills, spread x1)

| | Silver Bullet | 2022 Model | Turtle Soup |
|---|---|---|---|
| Trades | 1,976 | 296 | 2,835 |
| Profit factor | 0.21 | 0.64 | 0.79 |
| Mean R | -1.977 | -0.266 | -0.163 |
| Median R | -1.126 | -1.058 | -1.071 |
| Total R | -3,905.6 | -78.8 | -460.8 |
| Win rate | 26.6% | 30.1% | 32.1% |
| Profit factor before costs | 0.92 | 0.84 | 1.08 |
| Mean R before costs | -0.056 | -0.095 | +0.047 |

| Gate | Needed | Silver Bullet | 2022 Model | Turtle Soup |
|---|---|---|---|---|
| G1 trades | 200, and 30 a year | 1,976 (min 239): pass | 296 (min 36): pass | 2,835 (min 387): pass |
| G2 profit factor | >= 1.30 | 0.21: FAIL | 0.64: FAIL | 0.79: FAIL |
| G3 beats random entries | p <= 0.05 | p 0.761: FAIL | p 0.098: FAIL | p 0.0005: pass |
| G4 5th-pct profit factor | > 1.0 | 0.11: FAIL | 0.49: FAIL | 0.73: FAIL |
| G5 95th-pct drawdown | <= 16R | 8,177R: FAIL | 125R: FAIL | 635R: FAIL |
| G6 spread x1.5 / x2 | PF >= 1.30 | 0.17 / 0.14: FAIL | 0.59 / 0.55: FAIL | 0.73 / 0.67: FAIL |
| G7 daily t-stat | > 3.127 | -1.83: FAIL | -3.15: FAIL | -4.56: FAIL |

Touch fills (reported, no gate): Silver Bullet 2,002 trades, PF 0.24; 2022 Model 298 trades, PF 0.65.

## Reading

- Silver Bullet. The file sets no smallest stop distance. 149 trades have a stop less than 1 point from the order (the
  smallest is 0.0006 points), so the fill cost alone is many R: 101 trades lost more than 3R and the worst lost 2,125R
  (US500, 2020-09-18). These trades drive the mean. The other 1,875 trades average -0.355R, and the setup loses before
  any cost (PF 0.92). It does not beat random entries in the same window (p 0.761).
- 2022 Model. It loses before costs (PF 0.84) and does not beat random entries (p 0.098). Its t-stat of -3.15 is as far
  below zero as the gate asks a real edge to be above it.
- Turtle Soup. Its entries beat random entries with the same stop and target distances (random mean -0.532R, p 0.0005).
  That is the only gate besides the trade count that any setup passed. The edge before costs is +0.047R, 0.59 of one
  round-trip cost, against the 3 times the cost the project asks for. After costs it loses 0.163R a trade, in every
  year, in both sessions, on both sides and on all three markets.
- Target exits are a minority in all three (193 of 1,976; 26 of 296; 342 of 2,835).

## Decision

All three shelved. Silver Bullet, the ICT 2022 Model and intraday failed-break (Turtle Soup) entries are closed again.
Not run and not allowed without a new written owner-approved hypothesis: the nine variants in the owner's file, other
timeframes, single markets, single sessions, a smallest stop distance, the news filter, and any change to a
`course_choice` number. The holdout (2024-01-02 onward) was not opened by any program. `GATE_PASSED` was not written.

## Not verified

- FTMO spreads, tick sizes and minimum lots. A lower real cost would improve these figures; Silver Bullet and the 2022
  Model lose with no cost at all, and Turtle Soup would need a cost near one third of the placeholder to break even.
- The Silver Bullet and 2022 Model engines rest on the trade-for-trade match alone, not on end-to-end unit tests.
- Whether the owner's file states the three methods as their teachers intend. It was run as given.
- The public test figures quoted in the owner's file.
