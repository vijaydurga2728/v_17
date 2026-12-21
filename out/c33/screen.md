# Cycle 33 — Phase 1 screen of "151 Trading Strategies"

Date: 2026-12-21. Read-only screen. No code, no backtest.

Source: Kakushadze & Serur (2018), SSRN 3247865, PDF at
`data/external/151-trading-strategies/151_trading_strategies.pdf` (text extracted with pdftotext).
Cross-check repo: https://github.com/ThewindMom/151-trading-strategies, commit
`cf296c8e5fdefa7e4557781eba931258c02cbc61` (2026-10-24), cloned read-only to
`data/external/151-trading-strategies/repo/`. Not installed, not run. 93 strategy files.

Data in this repo (FTMO-tradable symbols):

| Symbol | Data from | To |
| --- | --- | --- |
| US500, US100, US30 | 2015-01 (overnight-based features: 2018-04-12) | 2026-10 |
| EURUSD, USDCAD | 2010-01 | 2026-09/10 |
| GBPUSD, EURGBP | 2014-01 | 2026-10 |
| AUDUSD, NZDUSD, USDCHF, USDJPY | 2015-01 | 2026-09 |
| WTI | 2015-01 | 2026-11 |
| DXY (not FTMO-tradable as CFD here) | 2017-12 | 2026-11 |
| XAUUSD, DE40 | 2021-01 | 2026-11 |
| External: VIX, COT | see `data/external/` | |

Not available: single stocks, ETFs, bonds, options, futures curves, interest rates, CDS, MBS,
real estate, weather, crypto, fundamentals, news.

## Important finding about the source

The book is a catalogue. It gives formulas and literature references. It gives **no backtest
results** for any strategy. So no strategy has "paper evidence" to replicate. Each prior below comes
from the cited literature and from earlier v17 cycles, not from the book.

## Screening table

Drop codes: **NT** = not tradable as an FTMO CFD; **ND** = data missing; **CL** = closed line;
**RS** = repeats a shelved cycle; **OV** = sizing overlay, no entry signal; **XS** = needs a large
cross-section (hundreds of assets) that 12 CFDs cannot supply; **HF** = needs sub-second execution.

Chapter 2 (2.2-2.57, 56 options strategies): excluded by the prompt (options).

| Sec | Strategy | FTMO instrument | Overlap / closed line | Bars | Trades/yr (est.) | Unstated rules | Keep/drop |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3.1 | Price momentum | stocks | — | monthly | — | — | drop: NT, XS |
| 3.2 | Earnings momentum | stocks | — | quarterly | — | — | drop: NT, ND |
| 3.3 | Value | stocks | — | monthly | — | — | drop: NT, ND |
| 3.4 | Low-volatility anomaly | stocks | — | monthly | — | — | drop: NT, XS |
| 3.5 | Implied volatility | stocks + options | — | monthly | — | — | drop: NT, ND |
| 3.6 | Multifactor portfolio | stocks | — | monthly | — | — | drop: NT, XS |
| 3.7 | Residual momentum | stocks | — | monthly | — | — | drop: NT, XS |
| 3.8 | Pairs trading | stocks (or index pairs) | c5, c30 | daily | — | — | drop: CL (daily pairs) |
| 3.9 | Mean-reversion, single cluster | stocks | — | daily | — | — | drop: XS |
| 3.10 | Mean-reversion, weighted regression | stocks | — | daily | — | — | drop: XS |
| 3.11 | Single moving average | indices, FX, gold, oil | c8 (trend family) | D1 | ~4-8 per symbol | T, MA type, stop | keep (low rank) |
| 3.12 | Two moving averages | indices, FX, gold, oil | c8 (trend family) | D1 | ~6-10 per symbol | stop; T, T' given only as "e.g. 10/30" | **keep — top 3** |
| 3.13 | Three moving averages | indices, FX, gold, oil | c8 (trend family) | D1 | ~6-10 per symbol | stop; T1/T2/T3 "e.g. 3/10/21" | keep (near-duplicate of 3.12) |
| 3.14 | Support and resistance (pivot) | indices, FX | none | D1 | ~200-250 per symbol | stop; whether P is the open or intraday price | **keep — top 3** |
| 3.15 | Channel (Donchian bounce) | indices, FX | c8 Donchian (breakout); RSI2/IBS long-side reversal (c11-c16) | D1 | ~5-15 per symbol | T, stop, exit | drop: RS (reversal on FX dead c12/c16; index reversal decayed c13/c14) |
| 3.16 | Event-driven M&A | stocks | — | event | — | — | drop: NT, ND |
| 3.17 | KNN single-stock | stocks (could port) | — | daily | — | features, k, horizon | drop: rules mostly owner-defined |
| 3.18 | Stat-arb optimisation | stocks | — | daily | — | — | drop: XS |
| 3.19 | Market-making | any | — | tick | — | — | drop: HF |
| 3.20 | Alpha combos | stocks | — | daily | — | — | drop: XS |
| 4.1 | Sector momentum rotation | sector ETFs | — | monthly | — | — | drop: NT |
| 4.2 | Alpha rotation | ETFs | — | monthly | — | — | drop: NT |
| 4.3 | R-squared | ETFs/funds | — | monthly | — | — | drop: NT, ND |
| 4.4 | Mean-reversion (IBS, ETF cross-section) | ETFs | c15/c16 IBS | daily | — | — | drop: CL |
| 4.5 | Leveraged ETFs | LETFs | — | daily | — | — | drop: NT |
| 4.6 | Multi-asset trend following | ETFs (port to 12 CFDs) | c4 TSM | monthly | ~12-24 rebalances | T, weights, how it maps to $50/trade | drop: portfolio weights, not trades; overlaps 10.4 |
| 5.2-5.15 | Fixed income (14 strategies) | bonds, CDS, swaps | — | — | — | — | drop: NT, ND |
| 6.2 | Cash-and-carry | index + futures | — | — | — | — | drop: NT, ND |
| 6.3 | Dispersion trading | index + stock options | — | — | — | — | drop: NT |
| 6.4 | Intraday ETF arbitrage | two ETFs on one index | — | tick | — | — | drop: NT, HF |
| 6.5 | Volatility targeting | indices | — | weekly | — | — | drop: OV (rescue candidate only) |
| 7.2-7.6 | Volatility (5 strategies) | VIX futures, ETNs, options, var swaps | c31 | — | — | — | drop: CL, NT |
| 8.1 | FX MAs with HP filter | 7 FX majors | trend family | monthly | ~1-3 per pair | lambda, T1, T2, one-sided filter (two-sided HP filter looks ahead) | drop: too few trades (~100 total in 11 yrs) |
| 8.2 | FX carry (incl. 8.2.1 HML) | FX | — | monthly | — | — | drop: ND (no rate data); FTMO swaps not carry |
| 8.3 | Dollar carry | FX | — | monthly | — | — | drop: ND |
| 8.4 | Momentum + carry combo | FX | — | monthly | — | — | drop: ND |
| 8.5 | FX triangular arbitrage | FX | — | tick | — | — | drop: HF |
| 9.1-9.6 | Commodities (6 strategies) | commodity futures cross-section | c31 (COT loader) | monthly | — | — | drop: XS, ND (only WTI and gold) |
| 10.1 | Hedging with futures | — | — | — | — | — | drop: not a return strategy |
| 10.2 | Calendar spread | futures curves | — | — | — | — | drop: ND |
| 10.3 | Contrarian futures (incl. 10.3.1) | 12 CFDs cross-section | RSI2/IBS reversal | weekly | ~52 rebalances | weights, vol scaling | drop: portfolio weights, not trades; 12 assets is a thin cross-section |
| 10.4 | Trend following (TSMOM) | 12 CFDs | c4 TSM | monthly | ~12 rebalances x 12 | T, vol window, how weights map to $50/trade, stop | **keep — top 3 (with a mapping question)** |
| 11.2-11.7 | Structured (6) | CDOs, MBS | — | — | — | — | drop: NT |
| 12.1-12.2 | Convertibles (2) | convertibles | — | — | — | — | drop: NT |
| 13.1-13.2 | Tax arbitrage (2) | munis, dividends | — | — | — | — | drop: NT |
| 14.1-14.4 | Misc (4) | inflation swaps, TIPS, weather, power | — | — | — | — | drop: NT |
| 15.1-15.3 | Distressed (3) | distressed debt/stocks | — | — | — | — | drop: NT |
| 16.2-16.6 | Real estate (5) | REITs, property | — | — | — | — | drop: NT |
| 17.2-17.6 | Cash (5) | cash, repo, pawn, loans | — | — | — | — | drop: NT (17.2, 17.6 also illegal) |
| 18.2-18.3 | Crypto ANN, sentiment (2) | crypto | — | — | — | — | drop: NT at FTMO here, ND |
| 19.2 | Fundamental macro momentum | country indices, bonds | — | quarterly | — | — | drop: ND (macro data), XS |
| 19.3 | Global macro inflation hedge | commodities basket | — | monthly | — | — | drop: ND |
| 19.4 | Global fixed income | bond ETFs | — | monthly | — | — | drop: NT |
| 19.5 | Trading on economic announcements (FOMC days) | US500, US100, US30 | none | D1 | 8 per symbol | which announcements; entry time | keep (fails sample gate on count) |
| 20, 21 | Infrastructure, generalities | — | — | — | — | — | not strategies |

Counts: 95 non-options strategy entries in the book (sub-variants 8.2.1 and 10.3.1 folded in).
Survivors after drops: 6 (3.11, 3.12, 3.13, 3.14, 10.4, 19.5). 3.11 and 3.13 are near-duplicates
of 3.12. 19.5 cannot reach 200 trades: about 94 FOMC days in 2015-2026, times 3 highly correlated
indices, which gives about 280 trades that behave like about 94.

## Conflict with the owner's exit rule

The locked exit (1R stop; 50% at 1.5R, 25% at 1.75R, 25% at 2R) caps every winner at 1.69R.
Trend rules (3.11-3.13, 10.4) earn their edge, where it exists, from rare large winners (5R+).
Capping at 2R removes most of that edge by design. Mean-reverting or target-based rules (3.14)
fit a capped exit much better. This is a decision for the owner, not a tuning choice.

## Top 3 with priors

Prior = my estimate of the chance of passing every dev gate and the holdout, before any run.

| Rank | Sec | Strategy | Instruments | Est. trades in test | Prior | Main reason for doubt |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 3.14 | Pivot support/resistance, long and short | US500, US100, US30, 7 FX majors, D1 NY 17:00 | ~10,000+ (indices from 2018-04-12) | ~3% | Pivot evidence is mostly intraday FX order clustering (Osler 2000/2003), not daily; paper target (R/S) is near the entry, so cost per trade is large relative to the move |
| 2 | 3.12 | Two MAs, 10/30 (paper's example), long and short | 3 indices, 7 FX, WTI (gold, DE40 from 2021) | ~1,000-1,300 | ~2% | MA rules on liquid markets decayed after the 1990s; c8 Donchian (same family) failed MCPT; 2R cap cuts trend winners |
| 3 | 10.4 | Time-series momentum (sign of past return, vol-scaled) | same 11-13 CFDs | ~1,500 monthly position-months | ~2% | TSMOM weak since 2009; 12 assets vs 58 in the source study; portfolio weights do not map cleanly to $50-risk trades with a 1R stop |

Honest summary: no candidate has a prior above about 3%. The book adds no new evidence. Shelving the
cycle now is a reasonable choice.
