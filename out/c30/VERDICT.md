# Cycle 30 verdict: daily pairs trading (distance method), FAILED

Date: 2026-12-08. Pre-registration: `docs/superpowers/specs/2026-12-08-c30-pairs-prereg.md`
(commits `1b4eca0` rules, `df28c16` conventions; both before any run).

## Verification

- Independent implementation `scripts/check_c30_pairs.py` (written from the spec only) matches all 49 trades in
  base and stress: same days, sides, exit reasons; largest R difference 4.4e-16.
- 21 trades rechecked from raw bars: signal at >= 2 sigma, exit after zero cross, R equal to 1e-9.
- 15 unit tests pass (`tests/unit/test_c30_pairs.py`).

## Gates (pooled P1 AUDUSD/NZDUSD, P2 EURUSD/GBPUSD, P3 US500/US30; 2016-01 to 2026-09/10)

| Gate | Value | Pass |
|---|---|---|
| G1 base PF >= 1.30 | 0.35 | no |
| G2 trades >= 100 | 49 | no |
| G3 random-direction p <= 0.0017 | 0.144 | no |
| G4 daily MTM max DD <= 28R | 23.6R | yes |
| G5 stress PF >= 1.15 | 0.07 | no |
| G6 positive years >= 7 of 10 | 1 (2022) | no |
| G7 FTMO both phases >= 50%, breach <= 10% | 0.0% pass, 1.3% breach | no |

## Facts

- Base: 49 trades, total -21.8R, mean -0.45R, win rate 31%. Stress: total -73.3R.
- Per pair total R: P1 -3.9, P2 -3.1, P3 -14.9 (13 of 14 trades lost).
- 35 of 49 trades never converged and were closed at the period end. The spreads did not revert inside 6 months.
- Worst trade: P3 2020-03-13 to 2020-03-16, -5.08R. The spread crossed zero on the fill day (one-day wait), then
  moved back against the position while March 2020 index spreads were wide.
- Random direction gives mean -0.58R, so costs and non-convergence lose money either way; the signal's direction
  adds only +0.14R per trade, not significant.
- 2026 partial (5 trades): +0.38R. Report only.

## Decision

All-gate pass required; 6 of 7 fail. Recommendation: shelve. No rescue test proposed: base PF 0.35 and 1 positive
year in 10 leave no theory-grounded single change that could plausibly reach PF 1.30.
