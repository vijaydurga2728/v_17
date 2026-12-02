# Data audit — overnight filler bars in index CFD feeds

Date: 2026-12-03. Found during cycle 26 (`2026-12-02-cycle26-verdict.md`).

## Finding

Measured as the share of M1 bars whose bid OHLC repeats the previous bar exactly, by NY time window:

| Feed | 20:00-02:00 NY | 02:00-08:00 | 10:00-15:00 |
|---|---|---|---|
| NAS100 `USATECHIDXUSD` (sb-6 dev/holdout, `data/parquet`) | 100% 2015-2017, 29% 2018, ~0% after | 1-3% | 1-3% |
| SPX `USA500IDXUSD` (`bars_m1_paired`) | 83-99% 2015-2017, 37% 2018, 12% 2019, <=3% after | <=11% | <=5% |
| US30 `USA30IDXUSD` (`bars_m1_paired`) | 76-100% 2015-2017, 29% 2018, ~0% after | <=3% | <=3% |
| WTI `LIGHTCMDUSD` | 9-26% 2015-2019 | <=3% | <=4% |
| DXY `DOLLARIDXUSD` | 34% 2017, <=11% after | 32% 2017 | 22% 2017 |
| FX majors, XAUUSD (2021+), DE40 (2021+) | <=5% | <=1% | <=2% |

Index cutover: the last day with a fully filled 20:00-02:00 window is **2018-04-11** for NAS100, SPX and US30
(2019-04-19 is also filled, but it was Good Friday). Before that, the feed repeats the last price from about
16:15 NY until 02:00 NY: the Asian session, overnight H1/H4 candles and the overnight part of 17:00-NY daily
bars are not real prices.

## Permanent rule

Any feature that uses index prices between 16:15 and 02:00 NY (Asian range, overnight highs/lows, H1/H4
structure, 17:00-NY daily high/low, overnight gaps measured from the 18:00 open) uses NAS100/SPX/US30 data from
**2018-04-12 onwards only**. RTH-only features (09:30-16:00) and close-only daily features are unaffected.
DXY before 2018 is too sparse in every window.

## Past cycles

| Cycle | Data / window | Uses overnight index data before 2018-04-12? | Verdict changes? |
|---|---|---|---|
| c1 SB 6-engine | EURUSD/GBPUSD/NAS100 | NAS London-KZ refs, possibly | No (shelved) |
| c2 ORB fade, c3 gap fade | NAS100 RTH, D1 EMA filter | No (RTH and closes) | No |
| c4B/c11/c13 RSI2 | NY-17 D1, dev 2018-2024 | Closes only; Jan-Apr 2018 overlap | No |
| c6 SPX-led FX | SPX M5 2015+ | SPX signal flat overnight 2015-2018-04 | No (all PF < 1) |
| c7 gap continuation SPX | RTH D1 09:30-16:00 | No | No |
| c8 Donchian WTI/DXY | UTC D1 | WTI 9-26% overnight filler; DXY 2018+ | No (MCPT fail) |
| c9 PDH/PDL sweep NAS M15 | dev 2015-2022 | PDH/PDL possibly missing overnight extremes 2015-2018-04 | Unlikely (best PF 1.05) |
| c10 intraday momentum | NAS RTH | No | No |
| c14/c15 RSI2/IBS | tuning on broker NY-17 D1 2016+ | IBS uses daily high/low: tuning 2016-2018-04 distorted | No (exams on separate daily CSVs failed) |
| c17/c18 SB | dev 2018-2024 | Asia refs Jan-Apr 2018 | No |
| **c19 v4 full ICT** | **exam 2015-2017 on NAS/SPX** | **Yes, if Asia pools were used as draw-on-liquidity or sweep levels** | No: the 2015-2017 "near" slots (SPX AM PF 1.68 n=8) also lost on clean 2018-2026 (PF 0.72) |
| c20 v5 ICT | 2018-2026 | Jan-Apr 2018 | No |
| c21/c23 SB SMC | dev 2018-2024 (context from 2017-11) | Asia refs Nov 2017-Apr 2018 | No (0 trades) |
| c22, c24, c25 | 2021+ | No | No |
| c26 ICT FTMO | IS 2015-2023-03 | Yes, 2015-2018-04 | No: clean-period count 6 orders vs 200 |

No past verdict changes. c19's 2015-2017 index exam is the only result that should not be cited as evidence;
c9 and the c14/c15 tuning windows are partly affected.
