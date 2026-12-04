# Community replications, open-source backtests and vendor claims: mechanical ICT Silver Bullet / FVG / liquidity-sweep intraday strategies

Research date: 2026-11-29. Budget used: 12 web searches, 28 page fetches. Excluded sources (getalphacharts, quantreplay, thinridge, wickcheck, s4u.pro, the two reddit users, pinescriptforge) were not cited.
Method note: all page content came through a fetch tool that summarises pages. Numbers below are as the tool returned them from the fetched page. Items marked [uncertain] could not be confirmed at primary source.

Credibility bar, applied strictly: (a) method fully disclosed (entry, stop, target, windows, costs); (b) OOS or walk-forward stated; (c) n >= 200 trades; (d) author not selling indicator/course/signals/prop/backtest service. An item must pass all four.

## Q0. Master table (all items found)

| # | Source | Date | Rules (short) | Instruments / period | OOS? | Costs? | n | PF / net | Credible? Reason |
|---|---|---|---|---|---|---|---|---|---|
| 1 | [Silver Bullet [GBB]](https://id.tradingview.com/script/teL2dDvS-Silver-Bullet-GBB/) (GoodBadBitcoin, open-source) | "13 Okt", year not shown; data to 2026, so likely 2026-10-13 [uncertain] | Sweep of untouched liquidity, opposite FVG in same window, limit at gap near edge, stop 1 tick beyond sweep extreme, target nearest opposing liquidity (skip if < 1.5R, else 2R if none), time stop window end + 60 min, max 17:00, 1 trade/window. Windows 03-04, 10-11, 14-15 NY; "Hour Scan" mode = every hour 18:00-16:00 | ES, NQ, YM, GC futures, Sierra Chart 1-min, 2011-2026 | Only "held-out years" for a stop-placement variant; no OOS for main model | Yes: 2 ticks slippage + $4.50 RT | Not stated | Not stated; loses after costs in 92/92 hour x market combos; ~1 in 4 wins; ~73% of fills hit stop | NO (n and PF not stated, no OOS). But rules + costs fully disclosed and no product sold. Best-quality negative replication found. |
| 2 | [ICT Silver Bullet Backtest](https://www.tradingview.com/script/SuBXi3p8-ICT-Silver-Bullet-Backtest/) (MarkLeRoy / Mark4ex, open-source) | "Oct 16", year not shown (page (c) 2026) [uncertain] | 3-candle FVG inside window, entry on retrace to FVG 50%, stop at candle/FVG boundary + tick buffer, trail 2xATR(14) after 1.5R, optional fixed TP 1:1-1:4. Windows 03-04, 10-11, 14-15 NY | Suggests NQ/MNQ, ES/MES, GC/MGC; no tested period | No | Not stated | Not stated | Not stated | NO: no results at all. Author linked to "Silver Bullet Quant Terminal" and has Premium badge; whether he sells is unclear. |
| 3 | [hindsight-finance/Silver-Bullet-AM-Session](https://github.com/hindsight-finance/Silver-Bullet-AM-Session) + [strategy.md](https://raw.githubusercontent.com/hindsight-finance/Silver-Bullet-AM-Session/main/strategy.md) | repo updated 2026-05-11; design doc dated 2026-02-26 | Mark 09:00 ET hourly H/L; 10-11 ET 1-min sweep of one side; displacement body > 1.5xATR(20), body >= 70% range; enter FVG (min 0.3xATR)/OB/breaker; stop beyond sweep; target opposite range side; min RR 2.5; BE at 3R | NQ 1-min; reference results = FX Replay, ~45 trading days July-mid-Aug (year not stated) | No | Not stated | 15 | +44.4% total (+23.5% Jul, +16.93% Aug partial), avg RR ~5:1; no PF/win rate | NO: n = 15, no costs, no OOS. Reference figures match the TTrades video (item 9), so it codes a vendor's model and repeats the vendor's numbers. |
| 4 | [Gistly summary "I Backtested 25,000 ICT Silver Bullet Trades"](https://gist.ly/youtube-summarizer/i-backtested-25000-ict-silver-bullet-trades) (summary by "Adam S." of an unnamed YouTube video) | 2026-09-15 (summary) | Grid over sweep, displacement, FVG entry, stop, gap size, windows (03-04, 10-11, 14-15), 15-min bias, MSS, daily bias, 1 vs 5-min gaps. Same-bar stop+target = loss | NQ + ES 1-min, 16 years; last 2 years held out; ES "cold run" | Yes: 2-year holdout (strong bull market, per summary) | Stated included, amounts not given | 25,000 configs, >10 million simulated trades | Funnel: 9,481 configs with 100+ trades; 6,190 profitable after costs; 1,614 passed luck correction; 420 passed ES cold run; 1.7% overall survive. Best survivor +$455,000 on 1 contract in 2-yr holdout; "As Traded" loose version +$251,000. Profitable versions centre ~52% win; top performers 34-48%; 10-11 window "trended slightly negative"; sweep was the only rule that consistently added edge. PF not reported | NO: secondary AI summary; creator unnamed; cost amounts and full rules not disclosed; selling status unknown. [uncertain] Huge multiple-testing search; 2-yr holdout picked from 25k configs. |
| 5 | [NQ CISD London 2R / Boxy](https://www.tradingview.com/script/JQJf42H0/) (Bystry1991, open-source) | "Nov 8", year not shown; test ends 2026-10-31 so 2026-11-08 | Liquidity sweep + change in state of delivery + displacement; SL/TP 2R; entries 09:00-10:00 Europe/Warsaw, 1 trade/London session; flat by 12:00 | NQ1! 1-min, 2026-05-01 to 2026-10-31 | No; author says "selected historical research result, not an independently validated out-of-sample track record"; an earlier 6-month test lost $5,357 | Yes: $3/side/contract + 1 tick | 124 | PF 1.45, win 42.74%, net +$12,651 on $10k, max DD $5,753 | NO: n < 200, no OOS, explicitly cherry-picked period; prior period lost. |
| 6 | [Backtrex "Liquidity Sweep Strategy: 5-Year Backtest Results"](https://backtrex.com/en/blog/liquidity-sweep-strategy-backtest-results) | published 2026-10-03, updated 2026-11-13 | H1 sweep of equal H/L by >= 3 pips; displacement body >= 70% within 2 candles; FVG (H1/M15) midpoint retest entry; SL 5 pips beyond swept level; TP nearest opposite liquidity, min 1:1.5; kill zones 02-05 and 07-10 UTC; 1% risk; close[1] signals | EURUSD + XAUUSD H1, 2019-2024 (2024 partial) | Yes: IS 2019-2022 (956 trades, PF 1.66); OOS 2023-2024 (291 trades, PF 1.71) | NOT disclosed | 1,247 (EURUSD 743, XAUUSD 504) | Combined PF 1.68, win 53.2%, +54.1%, max DD -14.3%; EURUSD PF 1.63 +48.7%; XAUUSD PF 1.75 +61.2%; 2022 -8.1%. All-session version: 3,891 trades, PF 1.21, DD -26.7% | NO: costs/spread not disclosed; vendor sells the backtesting platform (content marketing). Also: H1 with M15 FVG and "kill zone" UTC hours are not ICT Silver Bullet NY windows. |
| 7 | [Backtrex ICT Kill Zone FVG GBP/USD](https://backtrex.com/en/backtests/ict-kill-zone-fvg-gbp-usd) | run date 2026-10-02 | First touch of FVG in NY AM kill zone 12-15 UTC, 50-EMA filter, fixed 30-pip SL / 60-pip TP; NO sweep, NO MSS | GBPUSD 15-min, 2016-10-02 to 2026-10-01 | No | Yes: 0.02%/side | 1,009 | PF 0.80, win 33.89%, -30.3% (CAGR -3.5%), max DD -33.5% | NO: vendor (sells backtest app), no OOS. Negative result; not full SB. |
| 8 | [Backtrex ICT FVG Nasdaq](https://backtrex.com/en/backtests/ict-fair-value-gap-nasdaq) | run date 2026-10-02 | 1H bullish FVG zone, 15-min bullish engulfing trigger, 4H close > 50-EMA, long only, 100-pt SL / 300-pt TP | NAS100/USD, 2016-10-03 to 2026-10-01 | No | Yes: 0.02%/side | 852 | PF 1.08, win 27%, +37.7% vs buy-hold +527.2%, max DD -23.7%; no profit in last 3 years | NO: vendor, no OOS. Not Silver Bullet (no window, no sweep). |
| 9 | [TTrades video summary "ICT Silver Bullet Strategy - No Daily Bias / With Backtest!"](https://videohighlight.com/v/o0v4KQxZbpU) | date not shown | NQ AM 10-11 sweep of 9:00 range, FVG/OB/breaker | NQ, FX Replay, ~45 days Jul-mid-Aug | No | No | 15 | +44.4% | NO: n = 15, no costs; creator sells course, mentorship, indicator, prop-firm affiliate links. Channel identity inferred from links [uncertain]. |
| 10 | [Take Profit app, ICT Silver Bullet article](https://takeprofitapp.com/en/learn/ict-silver-bullet-strategy) | updated 2026-04-17 | Daily bias + sweep in 10-11 ET + displacement FVG + FVG retest; stop beyond sweep; target nearest opposing liquidity | 5-min, "250 trading days 2024-2025" | No | No | 134 / 187 / 156 / 121 | See non-credible list | NO (vendor). |
| 11 | [cTrader SilverBullet-MARSV2 cBot](https://ctrader.com/products/3687) (seller Melle) | v1.0 March 2026 | EMA trend, sweep of prior swing, 3-candle FVG, trades only at 10:00 NY, market order | XAUUSD, US100, US500, EURUSD M5 | No | No | Not stated | PF 1.16, max DD 23% | NO (vendor, no n/period). |
| 12 | [Killzones SMT + IFVG detector](https://in.tradingview.com/script/qOrye4Ka-Killzones-SMT-IFVG-detector) (eliran5060, invite-only) | pub 2025-09-14, updated "May 1" | Killzone sweep + NQ/ES SMT + 3-bar IFVG + confirmation close; fixed 40-pt TP; staged stop | NQ/ES 1-5 min, 2025-06-16 to 2025-09-14 | No; defaults retuned to "improve performance" | Yes: $1.25/side + 2 ticks | Not stated | Not stated | NO: no results, ~3 months, sold via Whop. |
| 13 | [RivetAlgo IFVG Liquidity Strategy](https://in.tradingview.com/script/1AzSHSZK-RivetAlgo-IFVG-Liquidity-Strategy/) (invite-only) | "Jun 1", year not shown | Sweep + MSS + IFVG + session filter | NQ/MNQ | No | 0.62 comm + 6 ticks | Not stated | Not stated | NO: no results; sold via rivetalgo.com. |
| 14 | [FVGC Backtest](https://www.tradingview.com/script/ONfaExYp-FVGC-Backtest/) (dylanando, invite-only; model credited to "Capital Complex") | "Jun 14", likely 2026 [uncertain] | Retrace, FVG tap, engulf; skip if opposing FVG | NQ/MNQ | No | No | Not stated | Not stated | NO: no results; invite-only "Get strategy". |
| 15 | [Sweep + FVG Reversal [Strategy]](https://id.tradingview.com/script/hLeJU01Q-Sweep-FVG-Reversal-Strategy/) (DoruGavrila) | "2 Nov", year not shown | Swing sweep with body >= 0.8xATR, FVG >= 0.15xATR within 10 bars, signal close below higher low. Author: "no entry trigger, no stop and no target" | Not stated | No | No | none | none | NO: concept/alert only, not a backtest. |
| 16 | [dev.to ICT Order Block + FVG Pine v5](https://dev.to/isabelle_dubuis_d858453d7/ict-order-block-fvg-strategy-in-pine-script-v5-backtest-results-full-code-l5c) | posted Apr 30 (2026 per profile) | OB retrace after >2xATR displacement, EMA200 trend, SL OB-0.3ATR, TP 3R. FVG computed but NOT used in entries | BTCUSDT, EURUSD, XAUUSD, SP500 1H, "2 years" | No | 0.05% + 2 ticks | 312 / 184 / 247 / 142 | PF 1.42 / 1.18 / 1.61 / 1.09 | NO: no OOS, period undated, only BTC/XAU > 200; not an FVG/SB rule in practice. |
| 17 | [cTrader "Silver Bullet by LudwigICT"](https://ctrader.com/products/1731) | v1.0 Aug 2025 | Indicator (swings, daily/weekly levels) | Forex, XAUUSD, NAS100 | No | No | none | none; only seller aggregates "60.07K pips won", 130 sales | NO: vendor, no backtest. |
| 18 | [Backtrex SB guide](https://backtrex.com/en/blog/ict-silver-bullet-strategy-trading-guide); [Pineify SB page](https://pineify.app/tradingview/strategies/silver-bullet) | 2026-07-04; verified 2026-10-20 | Rule descriptions only | n/a | n/a | n/a | none | none | NO: no measured results; both sell tools. |

Result: **0 of 18 items pass all four credibility criteria.**

## Q1. Open-source TradingView strategy scripts with published stats and disclosed rules

### Takeaway
The two named scripts publish no trade count or PF. GBB discloses full rules and costs and reports the model is net negative in all 92 hour x market combinations (ES/NQ/YM/GC, 2011-2026). MarkLeRoy reports no results. The only open-source TV script with full stats (NQ CISD London) has 124 trades, PF 1.45, no OOS, and a losing prior period.

### Cited Findings
- GBB rules: sweep of untouched liquidity, opposite FVG in same window, limit at gap near edge, stop one tick beyond sweep extreme, target nearest opposing liquidity, skip if < 1.5R, 2R if none, time stop window end + 60 min "never past 17:00", one trade per window; windows "LDN 03:00-04:00, AM 10:00-11:00 and PM 14:00-15:00" — [Silver Bullet [GBB]](https://id.tradingview.com/script/teL2dDvS-Silver-Bullet-GBB/)
- GBB data and costs: ES, NQ, YM, GC Sierra Chart 1-min 2011-2026; 2 ticks slippage + $4.50 per round trip — [Silver Bullet [GBB]](https://id.tradingview.com/script/teL2dDvS-Silver-Bullet-GBB/)
- GBB results: model lost money after costs in 92 of 92 hour-market combinations; about one trade in four wins; ~73% of filled trades hit the stop; no total n or PF stated; "held-out years" mentioned only for a stop-placement variant that improved ES/NQ but stayed unprofitable; the description calls it "a tool for studying the Silver Bullet, not a buy or sell signal" — [Silver Bullet [GBB]](https://id.tradingview.com/script/teL2dDvS-Silver-Bullet-GBB/)
- GBB author links a YouTube channel for "Free indicators & honest backtests"; no product sale stated — [Silver Bullet [GBB]](https://id.tradingview.com/script/teL2dDvS-Silver-Bullet-GBB/)
- MarkLeRoy: FVG 50% retrace entry, 2xATR(14) trail after 1.5R, optional TP 1:1-1:4; no period, costs, n, PF, win rate or OOS reported — [ICT Silver Bullet Backtest](https://www.tradingview.com/script/SuBXi3p8-ICT-Silver-Bullet-Backtest/)
- NQ CISD London 2R: NQ1! 1-min 2026-05-01 to 2026-10-31, $3/side + 1 tick, 124 closed trades, win 42.74%, PF 1.45, net +$12,651 on $10k, max DD $5,753; earlier six-month test lost $5,357; "not an independently validated out-of-sample track record" — [NQ CISD London 2R](https://www.tradingview.com/script/JQJf42H0/)
- Invite-only sweep/IFVG scripts (Killzones SMT+IFVG, RivetAlgo, FVGC) publish costs or rules but no trade count, PF or win rate — [Killzones](https://in.tradingview.com/script/qOrye4Ka-Killzones-SMT-IFVG-detector), [RivetAlgo](https://in.tradingview.com/script/1AzSHSZK-RivetAlgo-IFVG-Liquidity-Strategy/), [FVGC](https://www.tradingview.com/script/ONfaExYp-FVGC-Backtest/)

### Inferences
- GBB is the closest independent replication to the project's c21-c23 SB work: similar rules, real futures data, realistic costs, and a negative result. It agrees with the project's own 0-trade / PF < 1 SB findings. It still fails the bar because n and PF are not given.
- On TradingView, scripts that report positive stats are short-window, in-sample, or invite-only. Open-source scripts with long histories report negative or no results.

### Gaps
- GBB total trade count and PF per market were not on the fetched page. The linked YouTube video was not found (1 search tried).
- Publish years of GBB, MarkLeRoy, Sweep+FVG and FVGC are not shown on the pages.
- Strategy Tester panels (List of Trades) are not in page text and were not accessed.

## Q2. GitHub repos with Silver Bullet backtest code and results

### Takeaway
hindsight-finance has an SB AM-session repo, but its only stated results are 15 trades over ~45 days (+44.4%). No costs, no OOS. Those figures match a vendor video (TTrades). No GitHub repo with a credible SB/FVG result was found.

### Cited Findings
- Org lists Silver-Bullet-AM-Session (updated 2026-05-11), ict-cameron-scalp-model (NQ 30-sec, updated 2026-03-28), navi-trades-model (iFVG, updated 2026-03-06); no results on the org page — [hindsight-finance](https://github.com/hindsight-finance)
- Repo rules: 09:00 ET hourly range, 10-11 ET sweep, displacement body > 1.5xATR(20) and >= 70% of range, FVG min 0.3xATR, min RR 2.5, BE at 3R, 1% risk; costs and data period not stated in README — [Silver-Bullet-AM-Session](https://github.com/hindsight-finance/Silver-Bullet-AM-Session)
- Reference results: FX Replay NQ, ~45 trading days July to mid-August, 15 trades, avg RR ~5:1, July +23.5%, Aug partial +16.93%, total +44.4%; no costs, win rate, PF or OOS; source says sample is limited — [strategy.md](https://raw.githubusercontent.com/hindsight-finance/Silver-Bullet-AM-Session/main/strategy.md)
- The same 15-trade, +44.4% figures appear in a summary of a TTrades-linked video whose description promotes a paid course, mentorship, indicator and prop-firm affiliate links — [videohighlight summary](https://videohighlight.com/v/o0v4KQxZbpU)

### Inferences
- The repo's report.html/trades.csv (not fetched) may contain the repo's own run on longer data. Its README did not quote those numbers.

### Gaps
- report.html and trades.csv were not fetched (budget). ict-cameron-scalp-model and navi-trades-model were not opened (not Silver Bullet; ICT-adjacent).
- No direct GitHub code search was run.

## Q3. Forum threads (NinjaTrader, NexusFi, Futures.io) with systematic tests

### Takeaway
No forum thread with systematic SB numbers was retrieved. The NinjaTrader thread could not be loaded, and NexusFi returned 403.

### Cited Findings
- NinjaTrader forum thread "ict silver bullet testing" (id 1257881) 301-redirects to discourse.ninjatrader.com, and the redirected URL returned 404 — [forum.ninjatrader.com thread](https://forum.ninjatrader.com/forum/ninjatrader-8/indicator-development/1257881-ict-silver-bullet-testing)
- NexusFi thread p=905139 returned HTTP 403 — [NexusFi](https://nexusfi.com/showthread.php?p=905139)

### Inferences
- Search snippets (not fetched content, so not cited as fact) suggested the NT thread holds one reply and no results, and that the NexusFi thread is a 2022 discussion. Neither looks likely to hold a systematic test.

### Gaps
- Forum content is unverified because both sites blocked access. Futures.io was not separately searched (it redirects to NexusFi).

## Q4. Vendor and marketing claims (NON-CREDIBLE list)

### Takeaway
Vendor claims of PF 2.0-3.4 and win rates of 57-64% come with no costs, no OOS, no trade logs, and n < 200 per instrument. Independent or open-source tests on longer data show PF around 0.8-1.1, or a net loss.

### Cited Findings (claimed numbers; why each fails)
- **Take Profit app** (updated 2026-04-17): NY SB 10-11 ET, 5-min, "250 trading days 2024-2025". EURUSD 134 setups, 81 wins, 60.4%, RR 1:2.3, PF 2.81. NAS100 187, 119, 63.6%, 1:2.5, PF 3.41. XAUUSD 156, 89, 57.1%, 1:2.1, PF 2.18. GBPUSD 121, 70, 57.9%, 1:2.0, PF 2.04. AI bias filter claimed "+~5-8%" win rate with no data. Fails: sells app (signals, Premium) and earns Vantage broker affiliate fees; no costs; no OOS; every instrument n < 200; "strict filtering" undefined; discretionary daily bias; no trade list — [takeprofitapp.com](https://takeprofitapp.com/en/learn/ict-silver-bullet-strategy)
- **Backtrex liquidity sweep** (2026-10-03, updated 2026-11-13): PF 1.68, OOS PF 1.71 on 291 trades, EURUSD+XAUUSD H1. Fails: sells backtest platform; costs/spread not disclosed; at H1 an undisclosed spread on XAUUSD/EURUSD can be material — [Backtrex](https://backtrex.com/en/blog/liquidity-sweep-strategy-backtest-results)
- **cTrader SilverBullet-MARSV2 cBot** (v1.0 March 2026): PF 1.16, max DD 23%; no n, period or costs; header says "Tested on BlackBull" but text says results "are from FTMO" — [cTrader 3687](https://ctrader.com/products/3687)
- **cTrader Silver Bullet by LudwigICT**: no backtest; seller aggregates "60.07K pips won", 130 sales, unmeasured — [cTrader 1731](https://ctrader.com/products/1731)
- **TTrades-linked video**: 15 trades, +44.4% over ~45 days; sells course, indicator, prop affiliate links — [videohighlight](https://videohighlight.com/v/o0v4KQxZbpU)
- **Invite-only TV scripts** (Killzones SMT+IFVG via Whop; RivetAlgo via rivetalgo.com; FVGC "Get strategy"): no published n/PF — [Killzones](https://in.tradingview.com/script/qOrye4Ka-Killzones-SMT-IFVG-detector), [RivetAlgo](https://in.tradingview.com/script/1AzSHSZK-RivetAlgo-IFVG-Liquidity-Strategy/), [FVGC](https://www.tradingview.com/script/ONfaExYp-FVGC-Backtest/)
- **Pineify / Backtrex SB guide**: no measured results. The Backtrex guide sets thresholds only (win > 45%, PF > 1.4, DD < 8%, 50-100 setups) — [Pineify](https://pineify.app/tradingview/strategies/silver-bullet), [Backtrex guide](https://backtrex.com/en/blog/ict-silver-bullet-strategy-trading-guide)

### Inferences
- Vendor positive claims vs independent negatives: Take Profit NAS100 PF 3.41 (n=187, no costs) vs GBB net-negative on NQ/ES/YM/GC in all 92 hour x market combinations with $4.50 RT + 2 ticks. The gap is consistent with costs, discretionary filters and selection.
- The 25k-config study (item 4) is the only large-scale positive-leaning claim with a holdout. With 25,000 configs searched, a 2-year bull-market holdout, unstated cost amounts and an unnamed creator, it does not show a tradable edge. Its own finding that the textbook 10-11 window "trended slightly negative" agrees with GBB.

### Gaps
- No items published on or after 2026-11-19 were found. Newest dated items: NQ CISD London (2026-11-08), Backtrex liquidity sweep update (2026-11-13), Sweep+FVG Reversal ("2 Nov", year not shown).
- Original YouTube source of the 25k study not identified (2 searches). Whether it is GBB's channel is unknown [uncertain]. GBB and the 25k study both use ~15-16 years of NQ/ES 1-min data and talk of honest/luck-corrected backtests, but there is no evidence linking them.
- Stop rule: the last two search rounds (GBB video, Quant Terminal, Nov-2026 SB) turned up nothing new, so research stopped.
