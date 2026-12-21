# Cycle 32 verdict: ICT-NT replication on US500, FAILED

Date: 2026-12-08. Pre-registration: `docs/superpowers/specs/2026-12-08-c32-ictnt-replication-prereg.md`
(commit `e99e710`, before any run). Code under test: https://github.com/islero/ICT-NT commit `14f0251`,
run unchanged in an isolated NautilusTrader 1.221.0 environment (their 125 unit tests pass there).

## Verification

- Determinism: two full runs give the same 723 trades.
- Exit simulator agrees with the engine's exit minute on 95.2% of trades (bar: 90%).
- 20 random trades checked against raw bars: every stop sits exactly 4 points beyond a recent bar extreme,
  every trade followed a sweep of the prior day's high or low; 17 of 20 fills lie inside their bars. The
  other 3: two are averaged prices of merged double entries (46 of 723 trades), one is an engine fill at the
  stop price although the bar opened 7.8 points beyond it (gap-through stop, see below).
- Instrument setup needed `min_quantity` (their exit rule reads it); no strategy code or setting changed.

## Gates (US500 mid bars, 2018-04-12 to 2026-10-14, costs added after the run)

| Gate | Value | Pass |
|---|---|---|
| G1 base PF >= 1.30 | 0.90 | no |
| G2 trades >= 200 | 723 | yes |
| G3 random-direction p <= 0.0016 | 0.45 | no |
| G4 stress PF >= 1.15 | 0.78 | no |
| G5 positive years >= 5 of 7 (2019-2025) | 3 | no |
| G6 base max DD <= 30 R | 64.4 R | no |

## Facts

- Base: 723 trades, total -50.9 R, mean -0.07 R, win rate 35%. Stress: -124.4 R.
- Longs -14.7 R (PF 0.94); shorts -36.2 R (PF 0.86).
- Random direction averages -0.076 R per trade, about the same as the strategy's -0.070 R: the signal's
  direction adds nothing.
- Their own period (2025-01-01 to 2025-10-20): **77 trades** here against their 79, so the signals replicate
  closely; PF **0.88** here against their claimed 1.34. Their own notebook output (+$605) already disagreed
  with their README (+$4,056).
- Engine optimism: 34 stop exits gapped through the stop but were filled at the stop price. Filling those at
  the bar open (report only) gives PF 0.89 and -59.5 R.
- Trades per year 52-102; median stop 11.7 points.

## Decision

5 of 6 gates fail; ICT-NT is rejected and ICT is closed again, as pre-registered. No rescue test.
