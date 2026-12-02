# Cycle 26 verdict — SHELVE at the setup count. ICT closed for good.

Date: 2026-12-02. Pre-registration: `docs/superpowers/specs/2026-12-02-cycle26-prereg.md` (frozen `1873252`).
Run: `PYTHONPATH=src python scripts/c26/setup_count.py` → `out/c26/count/{funnel.json,days.csv,setups.csv}`.

## Result

The frozen default rules produce **8 orders** on the in-sample period (2015-01-01 .. 2023-03-31, 2,061 valid
days). The kill rule (§6) is fewer than 200. Verdict: **SHELVE**. No P&L test was run. The OOS period was never
loaded.

Per pre-reg §0 the cycle 23 commitment was never broken. ICT is closed for good; there is no c27 ICT variant.

## Funnel (days whose best kill zone reached each stage)

| Stage | Days |
|---|---|
| Valid days | 2,061 (15 early-close days excluded) |
| Bias OK (B2-B6) | 1,352 (780 long, 572 short) |
| A live reference level at KZ open | 1,330 |
| Sweep (S1) | 845 |
| MSS with displacement (M1-M3) | 101 |
| FVG found (F1-F3) | 38 |
| Order (R:R >= 2, stop bounds) | 8 |

Per kill zone, final reasons:

| Reason | London | NY AM |
|---|---|---|
| no live level (taken before KZ) | 250 | 86 |
| no sweep | 501 | 844 |
| no MSS (sweep too deep or MSS expired) | 553 | 365 |
| no FVG | 29 | 36 |
| stop out of bounds / R:R < 2 / no target | 15 | 17 |
| order | 4 | 4 |

The dominant loss after a sweep is S2: 819 sweeps ran more than 1.0 × ATR(M15) past the level before any
MSS (41 more expired after 12 M5 bars). Orders by year: 2017 1, 2018 1, 2020 2, 2021 3, 2022 1.

## Verification done

- Independent recount of KZ breaches (no engine code): London 601, NY AM 422 — exact match with the engine.
  Breaches whose depth stays within 1 × ATR(M15) for the whole KZ: London 100, NY AM 105, which bounds the
  engine's MSS stage (48 / 57) from above as expected.
- Hand-check of 10 random "no sweep" KZs on M5 charts (`out/c26/count/charts/`, not committed): 10 of 10
  correct — the live level was never traded through inside the KZ. Also checked 1 "too deep" and 1 order
  chart: both match the rules.
- c21 unit tests (72) and the new DST clock tests (8, pre-reg C1) pass.

## Data finding (recorded, does not change the verdict)

The NAS100 feed has no real quotes from about 16:15 to 02:00 NY before mid-2018: every M1 bar from 20:00 to
02:00 repeats the last price (100% repeated bars in every month checked from 2015-06 to 2018-03; 0% from
2018-06). In those years the Asian range is a single price, and H1/H4 candles overnight are flat, so the
London setup and the bias rules are not meaningful before mid-2018. Restricted to clean data
(2018-06-01 .. 2023-03-31, 1,207 valid days; exact feed cutover found later is 2018-04-12, see 2026-12-03-data-audit-overnight-filler.md) the count is **6 orders** (London 4, NY AM 2) — about 1.3 per
year. At that rate the full 11.8-year history would give roughly 15, far below 200. The verdict holds
with or without the early years.

Not verified: detector unit tests on synthetic data (only the clock has unit tests); the count rests on the
independent breach recount and the chart hand-check.
