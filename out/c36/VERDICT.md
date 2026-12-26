# Cycle 36 VERDICT: FAILED, shelved

Date: 2026-12-23. Hourly gap pullback on US100. Rules: `docs/superpowers/specs/2026-12-23-c36-macro-gap-prereg.md`, committed in
`4217548` before any code existed. One run, 1 variant. Two separately written programs matched on every trade at spread x1, x1.5 and
x2. Costs: 1.4 points spread and 0.5 slippage a side. Development 2018-04-16 to 2023-12-29. Holdout not loaded.

| Gate | Needed | Result | Pass |
|---|---|---|---|
| G1 trades | >= 200, and >= 30 a year | 2,515, lowest year 218 | yes |
| G2 profit factor | >= 1.30 | 1.005 | **no** |
| G3 beats random entries | p <= 0.05 | p 0.0001 (random mean -0.081R) | yes |
| G4 5th-percentile profit factor | > 1.0 | 0.93 | **no** |
| G5 95th-percentile drawdown | <= 16R | 113.5R (actual 85.2R) | **no** |
| G6 spread x1.5 / x2 | PF >= 1.30, mean R > 0 | 0.98 / 0.96, both means negative | **no** |
| G7 daily t-stat | > 3.0 | 0.11 | **no** |

Mean R +0.003, total +6.9R, win rate 41.3%. By year: 2018 -0.01, 2019 -0.13, 2020 -0.06, 2021 +0.02, 2022 +0.09, 2023 +0.01.
Buys +0.05, sells -0.05. Exits: 1,218 stops, 471 targets, 811 at 16:00, 15 at an early close.

## Reading

- The rule breaks even after costs. A slightly wider spread makes it a loser.
- G3 says that waiting for the pullback was better than joining the move at a random minute of the same day, by about 0.08R. Part
  of that can come from the method: the rule fills at a limit price, random entries at the market. It is not an edge after costs.
- Buys against sells, or 2022 alone, were seen after the fact. They are not grounds for a new version.

## Decision

Shelved with no rescue. ICT and gap entries are closed, including new versions built from other posts, as agreed in the rules.
