# Cycle 31 verdict: VIX term-structure filter on long US500, FAILED

Date: 2026-12-08. Pre-registration: `docs/superpowers/specs/2026-12-08-c31-vix-filter-prereg.md`
(commits `acac344` rules, `42e5969` conventions; both before any run).

## Verification

- Independent implementation `scripts/check_c31_vix.py` (spec and raw files only) matches every daily row for
  US500, US100 and US30, base and stress: same days and positions, largest difference 2.2e-16.
- 20 switch days rechecked from the raw CBOE files and bars: ratio from the previous VIX close, return equal
  to 1e-12.
- 6 unit tests pass (`tests/unit/test_c31_vix.py`).

## Gates (US500, 2015-01-01 to 2026-10-14, L = 1.0)

| Gate | Value | Pass |
|---|---|---|
| G0 flat episodes >= 20 | 72 | yes |
| G1 circular-shift p <= 0.0016 | 0.97 | no |
| G2 filtered DD <= 0.6 x unfiltered | 43.1% vs 39.3% | no |
| G3 stress Sharpe >= unfiltered and >= 0.30 | 0.13 vs 0.33 | no |
| G4 non-negative years >= 8 of 11 | 8 | yes |
| G5 FTMO pass >= 50%, breach <= 10% | 43.7% pass, 56.3% breach | no |

## Facts

- Base Sharpe: filtered 0.34, buy-and-hold 0.50. Total simple return: filtered +55%, buy-and-hold +103%.
- The filter was flat on 226 of 3,057 days, in 72 episodes, with 145 switches.
- Circular-shift null median Sharpe 0.47: placing the same flat periods at random dates did better than
  placing them by the VIX signal in 97% of shifts.
- Worse years with the filter: 2018 (-19.9% vs -9.0%) and 2022 (-38.2% vs -22.8%). The filter exited after
  falls and missed the rebounds, as the pre-registration warned.
- Report only: the same pattern on US100 (Sharpe 0.50 vs 0.68) and US30 (0.23 vs 0.39). Buy-and-hold US500
  itself fails G5 (47.7% pass, 52.3% breach). At L = 0.5 the filtered series passes 56.6% but breaches 35.7%.

## Decision

5 of 6 decision gates fail, and the signal is worse than random timing. Recommendation: shelve, no rescue test.
VIX term structure as a one-day-lagged daily exit filter does not help long index exposure on this data.
