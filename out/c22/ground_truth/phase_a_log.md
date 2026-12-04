# c22 ground truth — Phase A log (2026-11-29)

Goal: >= 20 publicly posted Silver Bullet trades with date, window, instrument, direction, entry, SL (TP/outcome wanted)
on instruments/dates our M1 data covers. Result: **0 valid trades. Phase B not run.**

Budget used: 15 searches (of 40), 26 pages fetched (of 80). Stopped early: the last 3 searches surfaced no new source type.

Data coverage checked first: USATECH/USA30/USA500 M1 2015-01 → 2026-10-14; EURUSD 2010 → 2026-10-16;
GBPUSD 2014 → 2026-10-16; XAUUSD 2021-01 → 2026-11-20.

## Pages read and why rejected (none states date + window + direction + entry + SL in text)

| Source | Posted | Has | Missing | Timing |
|---|---|---|---|---|
| tradingview NQ1! u6zHaTOF "NQ London killzone sliver bullet 9/1" | 2024-01-09 | short, "London kill zone" | date, clock time, entry, SL | recap |
| tradingview EURUSD n0gUjPes "SB Strategy EURUSD AUDUSD 03/12/2024" | 2024-12-04 | date, 10:00-11:00 EST, sell, SL hit | entry/SL prices ("10 pips stop") | recap |
| tradingview NQU2024 twViv6i3 "NQ premarket Sep 12" | 2024-09-13 | — | no trade described | — |
| tradingview NQ1! 94pNAb4p "NQ 129th session recap" | 2025-01-28 | short, "4 min into open", 3RR win | date, prices; not an SB window | recap |
| tradingview NAS100USD ESMsdcj3 "London Session Silver Bullet" | 2023-06-23 | long tag, TP hit | window, prices | post-result |
| tradingview NAS100USD AdvnQp7o "SB opportunity G/U and Nas" | 2023-06-22 | "16:15 UTC+2", outcomes | direction, prices | mixed |
| tradingview NAS100 k1ApQcdl "SB central standard time" | 2025-10-09 | 2pm NY window, 10/8/25 | direction, prices | recap |
| substack zerosumnasdaq "Thursday 17 July NQ recap" | 2025-07-17 | — | times, prices | recap |
| tradingview EURUSD oTVy8hyb "EU Short LDN Silver Bullet" | 2023-07-18 | short, target 1.2039, loss | entry, SL | recap |
| tradingview EURUSD eQx7FFKc "SB Strategy 26/11/2024" | 2024-11-27 | date, 10:00/10:30 EST, outcomes | entry/SL prices | recap |
| tradingview NAS100USD xQ2wEMyG "London Silver bullet Trade" | 2023-06-23 | "09:15 UTC+2", target reached | date, direction, prices | recap |
| tradingview EURUSD W60RtjEK "Trade Journal 3" | 2023-09-14 | % results | prices, times; not SB | recap |
| tradingview EURUSD yNGhs9CQ "EURUSD Short 2:1 RR" | 2022-08-04 | date, short, entry 1.01831, SL 1.02102 (live) | entry time/window; not labelled SB | realtime |
| tradingview EURUSD I1SL1k8m "Silver Bullet Trade" | 2023-06-09 | sell | prices, time | recap |
| tradingview GBPUSD Yaou6Hpx "GBPUSD short" | 2023-05-21 | short, 1:1 20 pips | date, prices, time | — |
| tradingview US30 miwqFFeW "SB US30 wrap-up (in profit)" | 2024-07-01 | short, profit | date, time, prices | recap |
| t.me/s/mudtomargin (public Telegram preview) | — | channel header only | no messages rendered | — |
| tradingview idea listings /ideas/silverbullet, /ideas/ictsilverbullet (+page-2) | — | ~10 SB idea cards on our instruments | no prices or publish dates on cards | — |
| it.tradingview US100 s2ZlnedI "10AM-11AM SB 06-04-2023" | — | — | HTTP 404 | — |

Source types also searched with no usable result: ICT's own X posts (not fetchable without login), Reddit, ForexFactory,
BabyPips (generic ICT threads, no SB trades with prices), Medium, Substack, GitHub trade logs (only algorithmic backtests,
not human trades), XAUUSD SB recaps.

## Observations
- Public SB posts are overwhelmingly recaps; prices live in chart images or are omitted. Only one post (yNGhs9CQ) had
  a live entry + SL in text, and it was not labelled Silver Bullet and had no entry time.
- Several third-party mechanical backtests surfaced again (e.g. TradingView "Silver Bullet [GBB]", NQ/ES/YM/GC 2011-2026)
  reporting the model unprofitable after costs; not used as ground truth (algorithmic, not human trades).
