# All cycles — idea family, instrument, data used, best result (as of 2026-12-03)

Source: project memory notes and cycle verdict docs. "Not in memory" = no verified record; check the branch.
Index data before 2018-04-12 has fake overnight prices (`2026-12-03-data-audit-overnight-filler.md`).

| Cycle | Idea family | Instrument(s) | Data range used | Best result | Verdict |
|---|---|---|---|---|---|
| 1 | ICT Silver Bullet (6 engines) | EURUSD, GBPUSD, NAS100 | 2015-2024 | PF 0.67 | Shelved |
| 2 | ORB **fade** (+ trend-filter rescue) | NAS100 M1 | 2015-2024 (WF OOS 2018-2024) | PF 1.14 / 1.20 | Shelved |
| 3 | Overnight gap fade | NAS100 | 2015-2024 | PF 0.94 | Shelved |
| 4 / 4B | RSI(2) long; TSM; Donchian H1 | NAS100 D1 (+ ensemble) | dev 2018-2024, holdout 2025-2026 | dev luck p=0.32; holdout PF 3.68, DD 10.2R | Shelved |
| 5 | FX pair trading | FX | not in memory | not in memory | — |
| 6 | SPX-led FX (M5) | AUDUSD, USDJPY, SPX | 2015+ | PF 0.77 | Shelved |
| 7 | Gap continuation | SPX RTH D1 | 2015-2023 (holdout 2024-2026 sealed) | PF 1.298 long-only | Shelved |
| 8 | Donchian trend | WTI, DXY D1 | WTI 2015-2023, DXY 2018-2023 | WTI PF 3.26, MCPT p=0.154 | Shelved |
| 9 | PDH/PDL sweep reversal | NAS100 M15 | 2015-2022 (holdout 2023-2026 sealed) | PF 1.054 | Shelved |
| 10 | Intraday momentum (Gao, Baltussen, Zarattini) | NAS100 RTH | 2015-2022 | Z PF 1.21; 0.98 at +1 pt | Shelved |
| 11 | RSI(2) | SPX, US30 D1 | 2018-2024 | SPX PF 1.44, p=0.18 | Shelved |
| 12 | RSI(2) long + short | 7 FX majors D1 | not in memory | 0/14 | Shelved |
| 13 | Connors RSI(2) + SMA200 | NAS100, SPX, US30 | 2018-2024 | SPX PF 1.65, p=0.28 | Shelved |
| 14 | RSI(2) on fresh data | NAS, SPX daily CSVs | tune 2016-2024; exam 1991-2011 | passes 1991-2011; edge down 70-85% by 2016-2024 | Forward paper test since 2026-11-17 |
| 15 | IBS long + short | NAS, SPX | tune 2016-2021; exams 1991-2011, 2022-now | NAS recent PF 1.19 | Dropped |
| 16 | IBS | 7 FX majors | not in memory | 0/7 | Dropped |
| 17 / 18 / 18b | Silver Bullet v2, v3, swing stop | NAS, SPX, FX | dev 2018-2024; holdout 2025-2026-10 | PF <= 1.03; holdout 0.97 | Closed |
| 19 | Full ICT sequence v4 | NAS, SPX, EURUSD | **2015-2017 (do not cite: fake overnight data)**; EURUSD 2010-2014 | 0/12 | Closed |
| 20 | ICT v5 + SMT/OTE/IPDA | US30 + 5 FX | 2018-2026 | 0/18; 2-23 trades per slot | Closed |
| 21 / 23 | SB SMC spec | NAS, SPX, US30 | 2018-2024 | 0 trades | Shelved |
| 22 | SB live multi-asset | indices | dev 2021-2024; holdout 2025-2026 (already viewed) | PF 1.00 | Shelved |
| 24 | HTF OB / LTF FVG; SB variant | indices | 2021-2024 | not in memory | — |
| 25 | SB institutional / open drive | SPX, US30 | 2021-2024 dev + OOS | not in memory | — |
| 26 | ICT FTMO spec | NAS100 | IS 2015-2023-03 | 8 setups vs 200 | Shelved, ICT closed |

## What is untested

- **Idea:** ORB **breakout continuation** (not fade) has no P&L test here. An outside replication on index CFDs
  2015-2026 (MQL5 blog 776235) reports NQ gross +0.131R, net +0.002R at 2.5 pt cost.
- **Data no cycle has touched:** DE40 (2021+), XAUUSD M1 (2021+), FX majors 2025-2026 (partly). NAS/SPX/US30 for
  every year are seen by at least one cycle; 2023-04 to 2026-10 NAS has had no ORB-breakout P&L run.
- **Number of tries:** about 26 cycles and over 150 configurations. Any new backtest p-value must be read against
  that.
