# Cycle 35 VERDICT: STOPPED, too few trades

Date: 2026-12-23. New York SSMT, US100 against US30. Rules: `docs/superpowers/specs/2026-12-23-c35-ny-ssmt-prereg.md`,
committed in `3ce8741` before any code existed.

## Decision

Development (2018-04-16 to 2023-12-29) gave 197 trades. The rule fixed before the run was: fewer than 200 stops the test.
The idea is shelved and ICT is closed again, with no changed settings and no second version (owner decision, 2026-12-23).

| Year | 2018 (part) | 2019 | 2020 | 2021 | 2022 | 2023 | Total |
|---|---|---|---|---|---|---|---|
| Trades | 17 | 21 | 33 | 52 | 38 | 36 | 197 |

126 sells and 71 buys. Gate G1 also fails on its own second condition: 2018 and 2019 are under 30 trades.

## What is known and not known

- Two separately written programs matched on all 197 trades, at spread x1, x1.5 and x2 (`compare.json`).
- The stop was decided on the count alone, before anyone looked at profit. The owner then asked for the results, shown below.
- The holdout (2024 onward) was not loaded.
- The trial log keeps this cycle at 1 variant, because counts never go down.

## Results, shown after the stop at the owner's request

Costs: 1.4 points spread and 0.5 slippage a side (`cost.py`). Files: `main_1.0.csv`, `main_1.5.csv`, `main_2.0.csv`.

| Spread | Trades | Profit factor | Mean R | Total R | Win rate | Max drawdown | Daily t-stat |
|---|---|---|---|---|---|---|---|
| x1 | 197 | 0.70 | -0.22 | -43.6 | 28.4% | 44.6R | -2.02 |
| x1.5 | 197 | 0.67 | -0.24 | -48.1 | 27.9% | 49.0R | -2.26 |
| x2 | 197 | 0.64 | -0.27 | -52.5 | 26.9% | 53.3R | -2.49 |

Mean R by year: 2018 -0.62, 2019 -0.86, 2020 -0.08, 2021 +0.30, 2022 -0.57, 2023 -0.17. Sells -0.21, buys -0.25.
Exits: 132 stops, 27 targets, 34 at 16:00, 4 at an early close. Hand-check table: `handcheck.md`.

The random-entry test and the resampling gates were not run, because the test had already stopped.
