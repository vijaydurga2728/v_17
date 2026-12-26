# Cycle 40 verdict: trading ahead of fund rebalancing on US500. FAILED, shelved

Date: 2026-12-26. Pre-registration: `docs/superpowers/specs/2026-12-26-c40-rebalancing-flow-prereg.md` (commit d650898).
Run: `scripts/run_c40_rebalancing.py` stages trades, check, compare, gates. One gate run. Numbers: `out/c40/gates.json`.
Trades: `out/c40/main_1.0.csv`.

## Result

US500, 2018-04-16 to 2023-12-29, one position every day in the direction of the Harvey-Mazzoleni-Melone combined signal
(built from SPY and IEF daily adjusted closes), entered at the first bar from 16:01 New York and held to the next day's
bar. No stop. 1R = the 20-day median session range. Costs: 0.6 points a fill, paid only when the direction changes
(279 changes), plus financing of 4% a year every night. The spread is a placeholder, not measured on the FTMO account.

1,425 trades on 1,426 tradable days. Profit factor 0.98. Mean -0.007R a trade. Total -10.0R. Win rate 47.9%.
The strategy does not make money.

| Gate | Condition | Value | Result |
|---|---|---|---|
| G1 | 200 trades, 30 in each year | 1,425; smallest year 177 | pass |
| G2 | Profit factor >= 1.30 | 0.98 | FAIL |
| G3 | Beats shifted signals, p <= 0.05 | real -0.007R, shifted -0.042R, p 0.052 (1,386 shifts) | FAIL |
| G4 | 5th-percentile profit factor > 1.0 | 0.87 | FAIL |
| G5 | 95th-percentile drawdown <= 16R | 88.4R (seen: 40.3R) | FAIL |
| G6 | Spread x 1.5 and x 2: PF >= 1.30, mean R > 0 | PF 0.98 and 0.97; mean -0.009R and -0.010R | FAIL |
| G7 | Daily t-stat > 3.12 | -0.27 | FAIL |

1 variant was tested. The holdout (2024 onward) was never loaded.

## What the numbers say

- Before any cost the rule earned +0.017R a trade, profit factor 1.05. That is far below the paper's Sharpe ratio of
  1.11; here the yearly Sharpe ratio after costs is -0.11. Financing and 279 direction changes turn the small gross gain
  into a small loss.
- The signal did a little better than the same pattern of buys and sells placed at shifted dates (p 0.052). That is just
  outside the 0.05 gate and is one test; it is not evidence of an edge that survives costs.
- The rule sold on 1,063 of 1,425 days. Sells lost, buys gained.

| Group | Trades | Mean R |
|---|---|---|
| Buys | 362 | +0.082 |
| Sells | 1,063 | -0.037 |
| Month-end part active | 403 | -0.023 |
| Other days | 1,022 | -0.001 |
| 2018 | 177 | -0.034 |
| 2019 | 249 | -0.058 |
| 2020 | 251 | -0.019 |
| 2021 | 251 | -0.036 |
| 2022 | 250 | +0.079 |
| 2023 | 247 | +0.018 |

With a full round trip charged every day: profit factor 0.90, mean -0.038R. Largest win +5.50R, largest loss -5.11R (no
stop, as pre-registered). No group is a result on its own; none was pre-registered as a test. "Buys only" in particular
is the index's own upward drift and may not be taken as a finding.

## Verification

- Unit tests `tests/unit/test_c40_rebalancing.py`: 6 pass.
- Second program `scripts/check_c40_rebalancing.py`, written by a separate agent from the spec only: MATCH on all 1,425
  trades at spread x 1, x 1.5 and x 2 (dates, side, bar times, flags and nights exact; prices, D, signals and R to
  1e-9). `out/c40/compare.json`.
- Hand-check table: `out/c40/handcheck.md`, 7 trades.
- Inputs: SPY and IEF files match the SHA-256 values in the pre-registration. US500 prices were checked against official
  values in `out/c39/price_check.md`.

## Readings both programs made the same way (the spec did not spell them out)

- Flat bars are dropped before the trade bar and the 300-bar count are taken. Effect: 4 days trade at 16:02, 6 half
  days are not tradable, and 3 full days (2018-07-23, 2019-12-23, 2019-12-26) have no session range of their own.
- 12 business days have no trade bar (half days); the open position is carried over them.

## Not verified

- The FTMO spread and financing rate, and whether a short position pays or receives financing. Shorts were charged.
- IEF and SPY stand in for the futures used in the paper. The paper trades stocks against bonds; this test traded
  stocks only.
- The period is inside the paper's own sample, so this is a failed replication on CFD prices after costs, not a test on
  new data.

## Decision

Shelved under the pre-registration: one run, no rescue test, no changed settings, no second version. The month-end-only
version and a buys-only version are second versions and are not run. Rebalancing-flow entries join the closed list.
`GATE_PASSED` was not written.
