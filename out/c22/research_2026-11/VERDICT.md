# VERDICT: Silver Bullet / FVG / liquidity-sweep evidence since 2026-11-19

Research date: 2026-11-29. Built from the notes in `research_notes/Silver Bullet evidence since November/`. The full report is `reports/Silver Bullet evidence since November.md`. Sources cited in the 2026-11-19 review are not re-cited here.

## (a) Answer

**NO.** No source found, dated before or after 2026-11-19, shows a mechanical Silver Bullet / FVG / liquidity-sweep intraday rule reaching PF >= 1.3 on index CFDs/futures, FX majors or gold while meeting all four criteria: full rule and cost disclosure, a stated OOS or walk-forward period, n >= 200, and an author who sells nothing. 0 of ~30 items met the bar. No item was dated on or after 2026-11-19. The newest were dated 2026-11-08 and 2026-11-13.

## (b) Evidence table

### Credible items

None.

### NON-CREDIBLE / vendor list

| source | rules | data | OOS? | costs? | n | PF | credible yes/no + reason |
|---|---|---|---|---|---|---|---|
| [Silver Bullet [GBB]](https://www.tradingview.com/script/teL2dDvS-Silver-Bullet-GBB/) (open source) | Sweep of untouched liquidity, opposite FVG in window, limit at near edge, stop 1 tick beyond sweep, target nearest opposing liquidity (skip < 1.5R, else 2R), time stop window end + 60 min; 03-04 / 10-11 / 14-15 NY + Hour Scan | ES/NQ/YM/GC 1m, 2011-2026 | Only "held-out years" for a stop variant; not defined | Yes: 2 ticks + $4.50 RT | Not stated | Not stated; net loss in 92/92 hour-market combos; ~25% WR; ~73% of fills hit stop | No: n and PF not stated, OOS undefined. Best-disclosed independent replication found, and NEGATIVE. Date "Oct 13", year [uncertain] |
| [Backtrex liquidity sweep](https://backtrex.com/en/blog/liquidity-sweep-strategy-backtest-results) | H1 sweep of equal H/L >= 3 pips, displacement body >= 70%, FVG midpoint retest, SL 5 pips beyond, TP opposite liquidity min 1:1.5; 02-05 / 07-10 UTC | EURUSD + XAUUSD H1, 2019-2024 | Yes: IS 2019-22 (956, PF 1.66); OOS 2023-24 (291, PF 1.71) | NOT disclosed | 1,247 | 1.68 combined (EURUSD 1.63, XAUUSD 1.75); all-session 3,891 trades PF 1.21, DD -26.7% | No: costs/spread undisclosed; vendor sells the backtest platform; not SB NY windows |
| [EdgeSweep MNQ](https://de.tradingview.com/script/YKvJIY5W-EdgeSweep-MNQ/) (protected) | Sweep of PDH/PDL/London/Asia/week/60m pivot + reclaim + FVG/MSS; day/time filters; partial TP1 then BE | MNQ 5m, "five-year", no dates | Contaminated (author's admission); dev 1.18 / val 1.17 / final 2.11 | "Included", amounts not given | 461 / 393 / 333 | 1.33 / 1.37 / 1.405 | No: hidden code, contaminated OOS, promotes "AutoProp"; unfiltered sweep "showed no profitable edge by itself" |
| [dev.to OB + FVG](https://dev.to/isabelle_dubuis_d858453d7/ict-order-block-fvg-strategy-in-pine-script-v5-backtest-results-full-code-l5c) | OB retest after > 2xATR displacement, EMA200, SL OB -0.3 ATR, TP 3R; FVG computed but NOT used | BTC/EURUSD/XAUUSD/SP500 H1, "2 years" | No | 0.05% + 2 slip | 312 / 184 / 247 / 142 | 1.42 / 1.18 / 1.61 / 1.09 | No: no OOS, undated period, not an FVG rule in code |
| [NQ CISD London 2R](https://www.tradingview.com/script/JQJf42H0/) | Sweep + CISD + displacement, 2R, entries 09-10 Warsaw, flat 12:00 | NQ1! 1m, 2026-05-01 to 2026-10-31 | No: "not an independently validated out-of-sample track record" | $3/side + 1 tick | 124 | 1.45 | No: n < 200, chosen period; prior 6-month test lost $5,357 |
| [Gistly "25,000 SB trades"](https://gist.ly/youtube-summarizer/i-backtested-25000-ict-silver-bullet-trades) | Grid of SB variants (sweep, displacement, FVG, stop, windows, bias, MSS) | NQ/ES 1m, 16 yrs | 2-yr holdout + ES cold run | Stated, amounts not given | >10M simulated; 420/25,000 configs survive (1.7%) | Not stated; best +$455,000 on 1 contract | No: secondary AI summary, unnamed creator, rules undisclosed, best-of-25k selection; 10-11 window "trended slightly negative" |
| [Backtrex kill-zone FVG GBPUSD](https://backtrex.com/en/backtests/ict-kill-zone-fvg-gbp-usd) | First FVG touch 12-15 UTC, EMA50, SL 30 / TP 60 pips; no sweep | GBPUSD M15, 2016-10 to 2026-10 | No | 0.02%/side, no spread | 1,009 | 0.80 (-30.3%) | No: vendor, no OOS; NEGATIVE |
| [Backtrex FVG Nasdaq](https://backtrex.com/en/backtests/ict-fair-value-gap-nasdaq) | 1H FVG + M15 engulf + 4H > EMA50, long only, SL 100 / TP 300 pts | NAS100 M15, 2016-10 to 2026-10 | No | 0.02%/side | 852 | 1.08 (+37.7% vs B&H +527.2%) | No: vendor, no OOS, PF < 1.3 |
| [FVG placebo (algolego)](https://de.tradingview.com/script/Kbq3WncE-Fair-Value-Gap-FVG-Statistics-with-Placebo-Control/) | FVG touch vs matched placebo zones | Crypto/FX/index futures 5m-1H, 2025-01 to 2026-08 | 2 non-overlapping periods | None | Not stated | Not a PF test; real-placebo -0.04 pp (CI ~-1.2 to +1.1) | No: no costs/PF; strong evidence that the FVG touch carries no information |
| [Taylor arXiv 2610.35887](https://arxiv.org/abs/2610.35887) | ICT AMD, 9:40 NY entry | NQ 15m, 2022-01 to 2026-07 | None | None | 484 signal days | Not reported | No: no OOS/costs/PF; "no directional information beyond the daily trend regime" |
| [Mesfin arXiv 2605.04004](https://arxiv.org/abs/2605.04004) | 14 OHLCV families (no FVG/SB named) | MNQ 5m, 2021-2025 | Walk-forward, OOS 2023-25 | 2.0-pt floor | Not stated | Not reported; "None passed all five" | No: not an SB/FVG rule; "liquidity grab" result [uncertain] (snippet only) |
| [Take Profit app](https://takeprofitapp.com/en/learn/ict-silver-bullet-strategy) | Daily bias + 10-11 ET sweep + FVG retest | 5-min, "250 trading days 2024-2025" | No | No | 134 / 187 / 156 / 121 | 2.81 EURUSD / 3.41 NAS100 / 2.18 XAUUSD / 2.04 GBPUSD | No: VENDOR (app + broker affiliate), no costs, n < 200, discretionary bias |
| [cTrader SilverBullet-MARSV2](https://ctrader.com/products/3687) | EMA trend + sweep + 3-candle FVG, 10:00 NY only | XAU/US100/US500/EURUSD M5 | No | No | Not stated | 1.16, DD 23% | No: VENDOR, no n/period/costs |
| [hindsight-finance repo](https://github.com/hindsight-finance/Silver-Bullet-AM-Session) / [TTrades video](https://videohighlight.com/v/o0v4KQxZbpU) | 09:00 range, 10-11 sweep, FVG/OB/breaker, min RR 2.5, BE 3R | NQ FX Replay, ~45 days | No | No | 15 | Not stated (+44.4%) | No: n = 15; video creator sells course/indicator/prop affiliate (identity [uncertain]) |
| [Bindra SSRN 6725880](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6725880) | FVG momentum | Unknown | Unknown | Unknown | 473 [uncertain] | Not stated; 78% WR [uncertain] | Cannot assess: HTTP 403; figures from a search summary only |
| VENDOR, no results: [ICT SB Backtest (MarkLeRoy)](https://www.tradingview.com/script/SuBXi3p8-ICT-Silver-Bullet-Backtest/), [Killzones SMT+IFVG](https://in.tradingview.com/script/qOrye4Ka-Killzones-SMT-IFVG-detector), [RivetAlgo](https://in.tradingview.com/script/1AzSHSZK-RivetAlgo-IFVG-Liquidity-Strategy/), [FVGC](https://www.tradingview.com/script/ONfaExYp-FVGC-Backtest/), [LudwigICT cTrader](https://ctrader.com/products/1731), [Pineify](https://pineify.app/tradingview/strategies/silver-bullet), [Backtrex SB guide](https://backtrex.com/en/blog/ict-silver-bullet-strategy-trading-guide), [Sweep+FVG Reversal](https://id.tradingview.com/script/hLeJU01Q-Sweep-FVG-Reversal-Strategy/) | Various | Various | No | Some | None | None | No: no measured n/PF; invite-only, sold, or concept-only |

## (c) Decision

**c22 / Silver Bullet stays permanently closed.**

## (d) Non-ICT families with credible published OOS evidence (FTMO $10k, 0.5%/trade, 10% max, 5% daily)

1. Diversified time-series momentum, 67 futures 1880-2016, OOS vs literature, net of simulated costs: https://fairmodel.econ.yale.edu/ec439/hurst.pdf. Caveat: DD "up to 25%" at 10% vol (> FTMO 10%). Multi-asset monthly portfolio, not single-instrument. Per-asset evidence "weak" (https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:3:p:774-794). Overlaps cycle 8 Donchian.
2. G10 FX carry, 1976-2013, EQ SR 0.91, 3.96%/yr: https://business.columbia.edu/sites/default/files-efs/pubfiles/6378/Daniel.Hodrick.Lu.Carry%20Trade.Critical%20Finance%20Review.2017.pdf. Caveat: long sample but no post-publication split. Net of costs [uncertain]. Worst DD 12.0% EQ / 21.5% SPD (> 10%). Broker CFD swaps differ. No repo overlap.
3. Intraday momentum (last 30 min), 60+ futures 1974-2020, stable in both subsamples: https://www3.nd.edu/~zda/intramom.pdf. Caveat: GROSS ("we do not consider transaction costs"), SR 1.73 at ~4% vol. Gao variant "disappears" OOS (https://ideas.repec.org/a/wly/jfutmk/v42y2022i12p2218-2234.html). Direct overlap with shelved cycle 10 (PF 0.98 at +1 pt).
4. Not credible enough to rank: ORB on index CFDs is net ~0 (NQ +0.002R, others negative; blog, https://www.mql5.com/en/blogs/post/776235; overlaps cycle 2). Zarattini SPY noise-area has no held-out sample and 25% MDD. FX momentum on majors is "basically nonexistent after transaction costs". Gold autumn seasonality reversed after publication.
5. Haircut every published edge: 26% lower OOS and 58% lower post-publication (https://Www.Gwern.net/doc/economics/2016-mclean.pdf).

## (e) What this does not prove

- It does not prove that no profitable SB/FVG rule exists. It shows only that no public, credible, after-cost OOS evidence was found by 2026-11-29.
- Search indexing lags. TradingView, GitHub or arXiv items from the last ~10 days may exist and not be indexed yet.
- Several sources could not be read in full: NexusFi and NinjaTrader forums (403/404), Bindra SSRN (403), Mesfin PDF text, Taylor full body, GBB's linked video, and the hindsight-finance report.html. Their content is unverified.
- GBB and Backtrex numbers are as published, not re-run by this project. Fetched pages were tool-summarised.
- Discretionary ICT trading, meaning the "next draw on liquidity" judgement, is not tested by any mechanical source and is outside this verdict.
- The non-ICT list is not an endorsement. No family shown has after-cost OOS evidence on a single index CFD, FX major or gold that fits FTMO's 10% / 5% limits.
