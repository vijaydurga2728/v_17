# Cycle 41 verdict: FAILED, shelved

Date: 2026-12-26. Rules: `docs/superpowers/specs/2026-12-26-c41-gold-day-night-prereg.md` (commit `171775f`, frozen
before any code). One variant, one run, no rescue test.

## What was tested

Buy XAUUSD at 11:00 New York, sell at 02:00 New York on the next day that trades, every day, no stop (Donati and Jung,
2019). Development period 2021-01-04 to 2023-12-29. Costs: 0.30 USD spread and 0.05 USD slippage per fill (0.40 USD a
round trip) and 4% a year financing for each 17:00 held past. All three cost figures are placeholders, not FTMO values.
1R = the mean absolute move of the 20 windows before the trade (mean 6.93 USD).

## Verification

- Main program `src/v17/setups/c41_gold_day_night.py`; 9 unit tests pass.
- Second program `scripts/check_c41_gold_day_night.py`, written by a separate agent from the pre-registration only:
  MATCH on all 751 trades at spread x1, x1.5 and x2 (`compare.json`).
- Hand-check table: `handcheck.md`.
- The gates were run once (`gates.json`).

## Result

751 trades (2021: 238, 2022: 257, 2023: 256). Profit factor 0.96. Mean -0.024R. Total -17.7R. Win rate 49.3%.

| Gate | Needed | Got | Result |
|---|---|---|---|
| G1 trades | 200, and 30 a year | 751, smallest year 238 | pass |
| G2 profit factor | >= 1.30 | 0.96 | FAIL |
| G3 beats random start times | p <= 0.05 | p 0.159 (null mean -0.066R, 10,000 draws) | FAIL |
| G4 5th-percentile profit factor | > 1.0 | 0.81 | FAIL |
| G5 95th-percentile drawdown | <= 16R | 98.2R (actual maximum 65.4R) | FAIL |
| G6 spread x1.5 and x2 | PF >= 1.30, mean R > 0 | 0.91 and 0.87; -0.047R and -0.071R | FAIL |
| G7 daily t-stat | > 3.12 | -0.46 | FAIL |

Reported without a gate
- Before costs: profit factor 1.17, mean +0.084R, +0.63 USD a trade. Costs are 0.40 USD plus about 0.34 USD financing
  a trade, more than the gross gain.
- Without financing: profit factor 1.04, mean +0.021R.
- Per year: 2021 +0.008R, 2022 -0.092R, 2023 +0.015R.
- Per entry weekday: Monday +0.019R (148), Tuesday -0.190R (152), Wednesday -0.011R (152), Thursday +0.118R (152),
  Friday -0.054R (147).
- Other start times: every one of the 47 shifted starts with more than 50 trades has a negative mean R (-0.006R to
  -0.179R). The 11:00 start ranks near the top of them but is not separable from chance (p 0.159).
- Largest R +7.44 (2023-12-13), smallest -5.99 (2021-06-16). Yearly Sharpe ratio -0.26.

## Reading

The window's gross gain of about 3 basis points a night matches the source's shrunken 2013-18 figure. It does not cover
a retail round trip and one night of financing. The gain before costs is itself not statistically distinguishable from
a gold position started at a random time.

## Decision

Shelved. Gold time-of-day entries join the closed list. Other hours, the short leg, skipping Fridays, a stop, and a
window that avoids the 17:00 financing charge are second versions and were not run. The holdout (2024-01-02 onward) was
not opened by either program. `GATE_PASSED` was not written.

## Not verified

- FTMO XAUUSD spread, slippage and swap. A lower real cost would raise these figures; no cost level tested here passes.
- The source's figures (read by a research agent, not checked a second time).
- Spot CFD prices stand in for the COMEX futures of the source.
- Before pre-registration a coverage check opened the 2024-2026 gold files and read times and spreads only.
