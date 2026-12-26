# Cycle 37 verdict: Turtle Soup, 1995 daily rules. FAILED, shelved

Date: 2026-12-26. Pre-registration: `docs/superpowers/specs/2026-12-26-c37-turtle-soup-daily-prereg.md` (commit 5a62972).
Run: `scripts/run_c37_turtle_soup.py`, one run, results in `out/c37/gates.json`.

## Result

Development only, trading days 2018-04-16 to 2023-12-29, US100 + US500 + US30 pooled, 454 trades.
Costs: spread 1.4 / 0.6 / 2.0 points, slippage 0.5 / 0.3 / 0.5 points a side, financing 4% a year. Spreads are placeholders.

| Gate | Needed | Got | Pass |
|---|---|---|---|
| G1 trades | >= 200, >= 30 a year | 454, smallest year 52 | yes |
| G2 profit factor | >= 1.30 | 0.60 | no |
| G3 mean R against random entries | p <= 0.05 | -0.372R against -0.151R, p = 0.88 | no |
| G4 5th-percentile profit factor | > 1.0 | 0.40 | no |
| G5 95th-percentile drawdown | <= 16R | 278R (actual 214R) | no |
| G6 spread x1.5 and x2 | PF >= 1.30 | 0.58 and 0.57 | no |
| G7 daily t-stat | > 3.0 | -2.67 | no |

Total -168.9R. Winners 11.2%. The rule did worse than random entries on the same side with the same stop size and exit.

## Detail (no gate)

- Markets, mean R: US100 -0.53 (155 trades), US30 -0.43 (167), US500 -0.11 (132).
- Sides: sells -0.44 (276), buys -0.27 (178). First entries -0.45 (260), re-entries -0.27 (194).
- Years: 2018 -0.75, 2019 -0.76, 2020 -0.94, 2021 +0.25, 2022 -0.20, 2023 +0.23.
- Median first stop 0.17% of price. Median hold 0 nights: most trades are stopped on the fill day.
- Largest single trade +24.9R, smallest -3.7R. Losses beyond -1R come from costs on small stops and from gaps.

## Verification

- Second program `scripts/check_c37_turtle_soup.py`, written by a separate agent from the pre-registration only: all 454
  trades match at spread x1, x1.5 and x2 (`out/c37/compare.json`).
- Hand-check table: `out/c37/handcheck.md`. Unit tests: `tests/unit/test_c37_turtle_soup.py`, 11 pass.

## Decision

Shelved under the pre-registration: no rescue test, no changed settings, no second version. The holdout was never loaded.
Daily failed-break entries join the closed list. The ICT 2022 Model and Silver Bullet stay closed.
