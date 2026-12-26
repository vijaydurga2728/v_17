# Cycle 39 verdict: 80% value-area rule. FAILED, shelved

Date: 2026-12-26. Pre-registration: `docs/superpowers/specs/2026-12-26-c39-value-area-80-prereg.md` (commit e30368c,
amendment 1 in commit a898a53). Run: `scripts/run_c39_value_area.py` stages trades, check, compare, gates. One gate run.
Numbers: `out/c39/gates.json`. Trades: `out/c39/main_1.0.csv`.

## Result

US100, US500 and US30 pooled, development period 2018-04-16 to 2023-12-29, 1-minute mid prices. Costs from `cost.py`:
a fill costs 1.2 points on US100, 0.6 on US500, 1.5 on US30 (half the spread plus slippage). The spreads are
placeholders, not measured on the FTMO account.

681 trades. Profit factor 0.91. Mean -0.023R a trade. Total -15.7R. Win rate 57.6%. The strategy loses money.

| Gate | Condition | Value | Result |
|---|---|---|---|
| G1 | 200 trades, 30 in each year | 681; smallest year 97 | pass |
| G2 | Profit factor >= 1.30 | 0.91 | FAIL |
| G3 | Beats random entries, p <= 0.05 | real -0.023R, random -0.045R, p 0.18 | FAIL |
| G4 | 5th-percentile profit factor > 1.0 | 0.77 | FAIL |
| G5 | 95th-percentile drawdown <= 16R | 54.2R (seen: 23.7R) | FAIL |
| G6 | Spread x 1.5 and x 2: PF >= 1.30, mean R > 0 | PF 0.87 and 0.83; mean -0.034R and -0.045R | FAIL |
| G7 | Daily t-stat > 3.12 | -0.83 | FAIL |

1 variant was tested. The holdout (2024 onward) was never loaded.

## The "80%" claim

- 305 of 681 trades (44.8%) reached the other side of the value area. Not 80%.
- The target is closer than the stop: median target 0.34% of price away, median stop 0.68%. So a win pays about half of
  what a loss costs, and 57.6% winners is not enough.

| Exit | Trades | Mean R |
|---|---|---|
| Target | 305 | +0.44 |
| Time, 16:00 | 250 | -0.13 |
| Stop | 115 | -1.03 |
| Close, no bar after 16:00 | 11 | +0.01 |

## Breakdown (reported, not gated)

| Group | Trades | Mean R |
|---|---|---|
| US100 | 227 | +0.014 |
| US500 | 241 | -0.055 |
| US30 | 213 | -0.027 |
| Buys | 364 | +0.006 |
| Sells | 317 | -0.057 |
| 2018 | 97 | -0.014 |
| 2019 | 99 | -0.186 |
| 2020 | 129 | +0.087 |
| 2021 | 113 | -0.062 |
| 2022 | 112 | +0.051 |
| 2023 | 131 | -0.044 |

Largest win +2.35R, largest loss -1.16R. Smallest random-entry pool: 65 days. No group is a result on its own; none was
pre-registered as a test.

## Verification

- Unit tests `tests/unit/test_c39_value_area.py`: 7 pass.
- Second program `scripts/check_c39_value_area.py`, written by a separate agent from the spec only: MATCH on all 681
  trades at spread x 1, x 1.5 and x 2 (market, date, side, entry time, exit time and reason exact; VAL, VAH, prices and R
  to 1e-9). `out/c39/compare.json`.
- Hand-check table: `out/c39/handcheck.md`, 10 trades.
- Price check: `out/c39/price_check.md`. US100 and US500 agree with the official index values (median close difference
  0.02%). US30 had a stuck ask price on 15 trading days in March 2020.

## Deviation from the first pre-registration

Amendment 1 removed US30 dates 2020-03-11 to 2020-03-31 and the trade day after them, because the US30 mid price is wrong
there by up to 16%. It removed 3 trades (684 to 681). It was approved by the owner and committed after the first
trade-for-trade match and before any R was computed. No gate, parameter or other date changed.

## Known quirks, left as pre-registered

- On half days (for example 2018-07-03) the rule can enter after the cash market's 13:00 close, because the spec defines
  the session by clock time. These trades are in the 11 "close" exits and the "time" exits. They were not removed.
- Value areas use time at price. Index CFD data has no real volume.

## Not verified

- The spreads against the real FTMO account.
- Prices minute by minute against a second intraday source. Only daily open, high, low and close were compared.

## Decision

Shelved under the pre-registration: one run, no rescue test, no changed settings, no second version. Value-area entries
join the closed list. `GATE_PASSED` was not written.
