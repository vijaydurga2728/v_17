# Cycle 29 verdict: DE40 range breakout FAILS. Retired.

Date: 2026-12-04. Pre-registration commit `3316d54`. One run, no tuning, no rescue test.
Data: IC Markets DE40 M1, 2021-01-04 to 2026-11-20, broker time corrected in the loader.

## Gates

| Gate | Result | Required | Pass |
|---|---|---|---|
| G1 base PF | 1.04 | >= 1.30 | FAIL |
| G2 trades | 1,386 | >= 200 | pass |
| G3 random-entry p | 0.0007 | <= 0.002 | pass |
| G4 base max drawdown | 21.7R | <= 28R | pass |
| G5 stress PF | 0.94 | >= 1.15 | FAIL |
| G6 positive full years 2021-2025 | 4 of 5 | >= 4 | pass |
| G7 FTMO simulation: both phases passed / 10% limit hit | 25.5% / 14.4% | >= 50% / <= 10% | FAIL |

Runs that neither passed nor hit the limit within 1,500 days count as not passed.

## Detail

- Base: +22.2R total, +0.016R per trade, win rate 45.7%. Stress: -36.2R.
- Years (R): 2021 -14.9, 2022 +9.1, 2023 +11.5, 2024 +13.4, 2025 +12.8, 2026 to 11-20 -9.7.
- After publication (2026-06-10 on, 93 trades): PF 0.83, -6.4R. Too small to judge alone.
- Long PF 1.07, short PF 1.01. Exits: 854 time, 405 stop, 127 target.
- The breakout beats random entries (random mean -0.038R), but the margin over costs is too small to trade.

## Verification

- 16 unit tests pass.
- Independent implementation: 0 mismatches on 1,386 trades, base and stress.
- 22 sampled base trades re-derived from raw bars: 22 match.
- G3 and G7 were computed by one implementation only.

## Limits

Data lies inside the source's own period. FTMO GER40 costs were not verified. Eligible days 1,408; weekdays
skipped for missing range data 70.

## Defect found

`scripts/ingest_gold_dax.py` converts broker time with `Europe/Helsinki`; the server runs on New York + 7 hours.
Stored DE40 and XAUUSD bars are one hour off in the US/EU daylight-saving mismatch weeks. Not fixed.

## Decision (pre-registered)

Retire. Intraday research for FTMO ends.
