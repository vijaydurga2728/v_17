# v17 data and strategy inventory (2026-12-21)

Note: cycle 14 used 1990-2011 daily index data. That file is not in `data/` and its location is unconfirmed.

```text
=== v17 DATA INVENTORY (as of 2026-12-21) ===

Format: Parquet, partitioned by year (year=YYYY/part-00.parquet). Timestamps UTC (int64 ns or tz-aware).
Price source: Dukascopy-style vendor feed, not FTMO's own feed.

A) M1 bid+ask bars  -> data/bars_m1_paired/<SYM>/
   Columns: ts_utc, symbol, bid_o/h/l/c, ask_o/h/l/c, bid_volume, ask_volume, spread_mid
   US500  (USA500IDXUSD)  2015-01-01 -> 2026-10-14
   US30   (USA30IDXUSD)   2015-01-01 -> 2026-10-14
   AUDUSD                 2015-01-01 -> 2026-09-25
   USDJPY                 2015-01-01 -> 2026-09-25
   WTI    (LIGHTCMDUSD)   2015-01-01 -> 2026-11-16
   DXY    (DOLLARIDXUSD)  2017-12-01 -> 2026-11-16   (not an FTMO CFD)
   XAUUSD                 2021-01-03 -> 2026-11-20
   DE40                   2021-01-04 -> 2026-11-20

B) M1 mid bars  -> data/parquet/<SYM>/1m/
   Columns: ts, open, high, low, close, volume, spread_pips   (prices = mid)
   EURUSD                 2010-01-01 -> 2026-10-16
   GBPUSD                 2014-01-01 -> 2026-10-16
   EURGBP                 2014-01-01 -> 2026-10-16
   USDJPY                 2015-01-01 -> 2026-09-25
   US100  (USATECHIDXUSD) 2015-01-01 -> 2026-10-14

C) Daily bars (bid+ask columns)
   data/bars_d1/      UTC days (has Sunday stubs): AUDUSD, NZDUSD, USDCHF, USDJPY, US500, US100, US30 2015->2026;
                      EURUSD, USDCAD 2010->2026; GBPUSD, EURGBP 2014->2026
   data/bars_d1_ny17/ NY 17:00 close (MT5 convention): US500, US100, US30  2015-01 -> 2026-10
   data/bars_d1_fxny/ NY 17:00 close: EURUSD, USDCAD 2010->2026; GBPUSD 2014->; AUDUSD, NZDUSD, USDCHF, USDJPY 2015->
   data/bars_d1_ny/   US500 NY day 2015 -> 2026
   data/bars_d1_rth/  US500 regular session 09:30-16:00 NY (bid/ask/mid OHLC) 2015-01 -> 2026-10

D) Other bars
   data/bars_h1/  EURUSD, GBPUSD, US100   2015 -> 2026
   data/bars_m5/  AUDUSD, US500, USDJPY   2015 -> 2026

E) External
   data/external/vix/  CSV (DATE, OPEN, HIGH, LOW, CLOSE): VIX 1990->2026-12-07, VIX3M 2009->, VIX9D 2011->, VXN 2009->
   data/external/cot/  CFTC financial futures COT, zipped text, 2006 -> 2024
   data/calendar/      economic calendar JSON (ff_2021_2024.json + weekly files)
   data/external/151-trading-strategies/  book PDF + third-party repo clone (cf296c8)

DATA TRAPS
   - Index CFD overnight prices are FAKE before 2018-04-12 (16:15-02:00 NY filler). Overnight features start 2018-04-12.
   - Use NY 17:00 daily bars to match MT5. UTC dailies contain Sunday stubs.
   - No M1 data for NZDUSD, USDCAD, USDCHF.
   - Holdout convention: 2024-01-01 onward.

=== STRATEGIES TESTED: 33 cycles, 0 passes ===

c1   Silver Bullet (ICT) 6-engine, NAS100 M1 ................ SHELVED
c2   ORB reversal (naked + trend filter) ...................... SHELVED
c3   Gap fade .................................................. SHELVED
c4   Ensemble H1: TSM + 2 others on 3 instruments ............. SHELVED
c4B  RSI(2) NAS100 D1 ......... failed broker-aligned NY17 recheck (luck p 0.32, holdout DD 10.2R)
c5   FX pair trading, cointegration (1 of 28 pairs) .......... SHELVED (cointegration broke on holdout)
c6   SPX-led FX M5 ............................................ SHELVED (48/48 PF < 1.0, best 0.77)
c7   Gap continuation SPX D1 .................................. SHELVED (0/36, top PF 1.298)
c8   Donchian trend WTI / DXY D1 .............................. SHELVED (WTI best luck-test p 0.154)
c9   PDH/PDL sweep NAS100 M15 ................................. SHELVED (best PF 1.054)
c10  Intraday momentum NAS100 ................................. SHELVED (best PF 1.21, DD 21R)
c11  RSI(2) SPX / US30 ........................................ SHELVED (SPX p 0.18, US30 PF 1.01)
c12  RSI(2) 7 FX majors long+short ............................ SHELVED (0/14)
c13  Connors RSI(2) + SMA200, NAS/SPX/US30 .................... SHELVED (0/3 luck test)
c14  RSI(2) on 1991-2011 data ...... passed old data; edge decayed 70-85% by 2016-24; forward paper: 2 trades, -4.45R
c15  IBS long+short NAS/SPX ................................... DROPPED (shorts negative every period)
c16  IBS long+short 7 FX ...................................... DROPPED (0/7)
c17  Silver Bullet v2 (bugs fixed) ............................ CLOSED (0/12, PF 0.43-1.03)
c18  ICT own rules v3 (+ c18b swing stop) ..................... CLOSED (0/12, 0/12)
c19  ICT v4 full sequence, 2015-2017 .......................... CLOSED (0/12)
c20  ICT v5 + SMT/OTE/IPDA, 6 markets ......................... CLOSED (0/18)
c21  SB SMC spec (evaluated in c23) ........................... 0 trades
c22  SB exit study, multi-asset ............................... SHELVED (0/24, best PF 1.00)
c23  c21 Model A, NAS/SPX/US30 2018-2024 ...................... SHELVED (0 trades)
c24/25 SB "antigravity" / "institutional" variants ........... ICT family, closed
c26  ICT sweep-MSS-FVG + FTMO guard ........................... SHELVED (8 setups vs 200 needed)
c27  5-min ORB breakout ....................................... DROPPED before run
c28  D1 4-sleeve FTMO portfolio ............................... SHELVED (EV -$97, ann -4.3%)
c29  DE40 breakout ............................................ SHELVED (PF 1.04)
c30  D1 pairs trading ......................................... SHELVED (PF 0.35, 49 trades)
c31  VIX/VIX3M exit filter US500 .............................. FAILED (worse than random, p 0.97)
c32  ICT-NT GitHub repo, US500 2018-26 ........................ FAILED (PF 0.90, 723 trades, p 0.45)
c33  Pivot S/R (151 Strategies 3.14), 3 indices + 4 FX ........ FAILED (PF 0.91, 13,528 trades, mean -0.034R)

CLOSED LINES (do not retry without a new owner-approved hypothesis):
ICT / Silver Bullet / SMC, ORB, gap fade, IBS shorts, daily pairs, VIX filters, RSI(2) (decayed),
pivot S/R, 151-book trend rules (3.11-3.13, 10.4).

GATES: >=200 OOS trades (>=30 per fold), PF >= 1.3, MC 5th-pct PF > 1.0, 95th-pct DD <= 8%,
luck test on mean R (dev p<=0.05 + holdout p<=0.05), must still pass at spread x1.5 and x2,
>=0.3 pip slippage per side.
COSTS (FTMO): US500 0.6 pt, US100 1.4, US30 2.0; EURUSD 0.6 pip, GBPUSD 1.2, USDJPY 1.2, AUDUSD 0.8;
FX commission ~$6/lot round trip; indices $0.
```
