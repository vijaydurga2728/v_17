# Academic and independent-quant evidence on mechanical Silver Bullet / FVG / liquidity-sweep rules (researched 2026-11-29)

Scope: credible, out-of-sample, after-cost evidence that a fully mechanical Silver Bullet, FVG or liquidity-sweep intraday rule reaches PF >= 1.3 on index CFDs/futures, FX majors or gold. Excluded sources (already reviewed) were not used: getalphacharts.com, quantreplay.ai, thinridge.io, wickcheck.com, s4u.pro, reddit u/Familiar-Cry3355, reddit u/ifeelichigo, pinescriptforge.com.

Budget used: 13 web searches, 17 fetch attempts (one SSRN 403, one SSRN redirect, one arXiv PDF unreadable as text).

Credibility bar (all four needed for "credible = yes"): (a) method fully disclosed incl. entry, stop, target, windows, costs; (b) OOS or walk-forward period stated; (c) >= 200 trades; (d) author not selling indicator/course/signals.

## Q1. Are there SSRN / arXiv / journal papers testing FVG, liquidity sweeps, ICT/SMC or killzone models? Results after costs, OOS?

### Takeaway
Only three relevant arXiv preprints were found (all 2026, all single-author, none peer-reviewed, none dated on or after 2026-11-19). None tests a Silver Bullet / FVG entry rule with PF reported. All three are negative or "no edge beyond trend". One SSRN FVG paper claims strong backtest numbers, but its page returned HTTP 403 and could not be verified.

### Cited Findings
- **Mesfin, "Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures: A Systematic Falsification Study", arXiv 2605.04004.** v1 5 May 2026, v2 13 Jul 2026, v3 15 Sep 2026. — [arXiv](https://arxiv.org/abs/2605.04004)
  - Rules tested: 14 OHLCV signal families on MNQ (named: Opening Range Breakout long, VVG classifier reversal, gap continuation short, plus two positive controls "RTH Confluence Signal" and "London Session Signal B"). No FVG or sweep signal named on the abstract page.
  - Data: 947 trading days of 5-minute MNQ data, 2021-2025.
  - OOS: expanding-window walk-forward; OOS years 2023, 2024, 2025. Pass criteria: OOS net T >= 2.0, >= 30 trades per fold, positive net after friction, year-consistent, permutation p < 0.001.
  - Costs: 2.0-point friction floor ("instrument-appropriate friction"); per-side figure not given on the page.
  - Results: "None passed all five." 11 families had gross 0.07-1.50 points, below the 2.0-point floor. ORB long T = 0.88; VVG reversal T = 1.26; gap continuation short gross +16.53 pts, T = 1.46, failed stability and sample minimum. Positive controls: RTH Confluence OOS T = 3.11, mean net +11.82 pts, N = 196; London Session Signal B OOS T = 4.30, mean net +4.09 pts, N = 247, p = 0.000025. PF not reported.
  - Credible: **partial / no for this question.** The method is walk-forward with costs, and the author sells nothing visible. But no FVG/SB rule is tested, PF is not reported, and the control signals are not defined on the abstract page.
  - [uncertain] A search snippet (not a fetched page) said a "liquidity grab" reversal (pierce of a session extreme, then close back inside) was tested on MNQ 2021-2025. The snippet said the edge was destroyed with a one-bar delay and was year-unstable (2022 and 2023 near zero or negative). The arXiv v1 PDF was fetched but its text could not be extracted, so this is unverified. — [arXiv PDF v1](https://arxiv.org/pdf/2605.04004v1)
- **Mesfin, "A Validated Volatility-Volume-Gap Classifier for Regime Identification in MNQ Intraday Data", arXiv 2605.11423.** v1 12 May 2026, v3 16 Sep 2026. — [arXiv](https://arxiv.org/abs/2605.11423)
  - Classifier fires on ~4.4% of sessions (40 days); 77.6% of those days reverse from the intraday peak before close. 8 directional configurations tested, none passed. Best: T = 1.46, mean net +7.80 pts, 127 OOS trades. Year split for the best: 2024 mean +40.74 pts, 2025 mean -42.48 pts. PF not reported. No sweep/FVG rule.
  - Credible: **no** for this question (not an SB/FVG rule; < 200 OOS trades; costs not stated on the page).
- **Taylor, "Evaluating the Predictive Validity of ICT's Accumulation-Manipulation-Distribution (AMD) Model on CME E-Mini NASDAQ-100 Futures", arXiv 2610.35887.** v1 7 Sep 2026. — [arXiv](https://arxiv.org/abs/2610.35887)
  - Rules: Asia accumulation, London false breakout (manipulation), NY delivery; strict mechanical version with a 9:40 NY entry window; conditioned on daily trend regime.
  - Data: NQ 15-minute OHLCV (Databento), Jan 2022 to Jul 2026; N = 484 manipulation-signal days. Signal fires on 44% of days.
  - Results: 57% of valid signals reach full target before the 9:40 entry window opens. Trend-aligned signals 62-71% correct (Cohen's h 0.23-0.43). Counter-trend signals 25-30% correct (h 0.42-0.53). Robust across 5-20 pt breach thresholds. Conclusion: "no directional information beyond the daily trend regime was observed."
  - OOS: none described in the abstract. Costs: not mentioned. PF / return: not reported.
  - Credible: **no** for this question (no OOS, no costs, no PF). It is the only academic-format ICT test found, and it is negative on ICT-specific information.
- **Bindra, "Multi-Asset A/A+ Momentum Fair Value Gap Strategy", SSRN abstract 6725880.** Date unknown. — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6725880)
  - Fetch returned **HTTP 403**. A search-engine summary (not the fetched page) reported 473 trades, 78% win rate, 2% max drawdown. [uncertain] Instruments, period, OOS, costs and PF are all unverified.
  - Credible: **cannot assess (not fetched).** Do not rely on it.
- No SSRN, journal (Journal of Trading, JPM) or Google-Scholar-indexed peer-reviewed study testing FVG, liquidity sweeps or SMC as a trading rule was found in three targeted searches. — searches: "fair value gap backtest arXiv", "\"smart money concepts\" SSRN backtest", "\"Inner Circle Trader\" empirical study paper", domain-restricted searches on arxiv/ssrn/sciencedirect/researchgate/tandfonline/wiley.

### Inferences
- The academic record on ICT/SB/FVG is thin and very new (2026 preprints only). Every item found is negative, or explains its result by trend regime alone.
- No academic source reports PF >= 1.3 OOS after costs for any SB, FVG or sweep rule.

### Gaps
- The Bindra SSRN paper could not be read (403). Its figures stay unverified.
- The full Mesfin text (the 14 families, the "liquidity grab" definition, the control-signal rules) could not be extracted from the PDF.
- The Taylor AMD paper body (cost and trade-level results) was not read; only the abstract page was fetched.

## Q2. Independent quant blogs or GitHub repos with code that replicate SB / FVG rules with costs and OOS? Exact numbers?

### Takeaway
The strongest independent Silver Bullet replication found (Silver Bullet [GBB], open source, 16 years of ES/NQ/YM/GC 1-minute data, with costs) reports that the model **lost money after costs in all 92 hour-market combinations**. The one FVG placebo study found **no edge versus matched placebo zones**. The only PF >= 1.3 figures come from sources that fail the credibility bar: contaminated OOS, hidden code, or no OOS.

### Cited Findings
- **Silver Bullet [GBB]** (TradingView, author GoodBadBitcoin, open source). Dated "Oct 13", year not shown [uncertain; 2025 or 2026; the data runs to 2026]. — [TradingView](https://www.tradingview.com/script/teL2dDvS-Silver-Bullet-GBB/)
  - Rules (NY time): windows 03-04, 10-11, 14-15, plus an "Hour Scan" of every hour 18:00-16:00. Sweep is a wick at least 1 tick through an untouched level (swing, Asia/London H/L, PDH/PDL, prior-hour range). Displacement FVG uses a middle-candle body >= 1.0 x ATR(14) and a gap >= 0.1 x ATR and 2 ticks. Entry is a limit at the gap's near edge; it fills only if traded through by 1 tick. Stop is 1 tick beyond the sweep extreme. Target is the nearest untouched opposite liquidity; the setup is skipped if the target is < 1.5R; otherwise the target is 2R. Time stop at window end + 60 min. A same-bar stop+target counts as a stop. One trade per window.
  - Instruments/data: ES, NQ, YM, GC futures, Sierra Chart 1-minute, 2011-2026 (~16 yrs).
  - Costs: 2 ticks slippage + $4.50 commission per round trip.
  - OOS: "held-out years" are mentioned for the stop-variant choice, but the period is not defined.
  - Results: ~1 in 4 trades wins; ~73% of filled trades hit the stop. **Lost money after costs in all 92 hour-market combinations**; flat to negative before costs. SB hours look better only because they have wider ranges. Against comparably volatile hours they were no better on ES/NQ/YM. GC 10:00 beat comparable hours but still lost money. Of armed setups that never filled, 70-76% reached target first (a fill/adverse-selection effect). n trades and PF are not stated.
  - Credible: **no on the strict bar** (n and PF not stated; OOS undefined). It is the most rigorous and fully disclosed independent SB replication found, sells nothing, and is negative.
- **"Fair Value Gap (FVG) Statistics with Placebo Control"** (TradingView, author algolego, open source). Dated "12 Aug" [uncertain year, likely 2026; the results window ends 2026-08-01]. — [TradingView](https://de.tradingview.com/script/Kbq3WncE-Fair-Value-Gap-FVG-Statistics-with-Placebo-Control/)
  - Method: 3-bar FVG; entry at the close of the touch bar; symmetric barriers (ATR- or zone-scaled); time limit; a bar touching both barriers counts as a loss. Placebo zones are matched on height, direction and distance.
  - Data: crypto, currencies, equity-index futures; 5m/30m/1H; main table 30m, 2025-01-01 to 2026-08-01; two non-overlapping periods; 14 measurements.
  - Results: raw hit rates 49.5% (crypto) vs 51.4% (currencies). Real minus placebo < ~1 pp in all tests; none of 14 significant; largest 1.49 SE. **Pooled real minus placebo -0.04 pp (95% CI ~-1.2 to +1.1 pp).**
  - Costs: none. Not a PF test. Credible: **no on the strict bar** (no costs, no PF, not an SB rule). It is strong evidence that the FVG touch itself carries no information.
- **Backtrex, "Does the ICT kill zone fair value gap strategy work on GBP/USD?"** Backtest run 2026-10-02; no publication date. — [Backtrex](https://backtrex.com/en/backtests/ict-kill-zone-fvg-gbp-usd)
  - Rules: GBP/USD M15; NY AM kill zone 12:00-15:00 UTC; first touch of an FVG with EMA50 filter; SL 30 pips, TP 60 pips.
  - Data: 2016-10-02 to 2026-10-01. Costs: 0.02% commission per side; no spread/slippage. OOS: none.
  - Results: **1,009 trades, PF 0.80, win rate 33.89%, -30.3% total**; every year negative (2017-2025 range -0.1% to -7.1%).
  - Credible: **no** (no OOS; vendor of a backtesting app, not signals). The result is negative.
- **Backtrex, "Does the ICT fair value gap strategy work on the Nasdaq?"** Run 2026-10-02. — [Backtrex](https://backtrex.com/en/backtests/ict-fair-value-gap-nasdaq)
  - Rules: NAS100 M15, long only; 1H bullish FVG touched in the last 12 bars; M15 bullish engulfing; 4H close > EMA50; SL 100 pts, TP 300 pts. Costs 0.02%/side. OOS: none.
  - Results: **852 trades, PF 1.08, WR 27% (break-even 25%), +37.7% vs buy-and-hold +527.2%**, max DD -23.7%. 2022 -17.3%, 2025 -4.6%, 2026 YTD -2.0%.
  - Credible: **no** (no OOS; not a killzone/SB rule). PF < 1.3.
- **"I Backtested 25,000 ICT Silver Bullet Trades"**, Gistly summary of a YouTube video, by "Adam S.", 2026-09-15. The original channel is not named. — [gist.ly](https://gist.ly/youtube-summarizer/i-backtested-25000-ict-silver-bullet-trades)
  - Claims: 25,000 random configurations; 16 yrs NQ/ES 1-minute data; >10 million simulated trades; costs (commission + slippage) included; same-minute stop+target counts as a loss; 2-year untouched holdout; ES "cold run". Funnel: 9,481 graded, 6,190 profitable after costs, 1,614 after luck correction, 420 after the ES cold run (1.7% of all configurations). Best survivor +$455,000 on 1 contract over the 2-year holdout; the author partly attributes this to a bull market. Most-profitable versions WR ~52%. **PF not stated.**
  - Credible: **no** (secondary summary; exact rules and code not disclosed; PF not given; selecting the best of 25,000 configurations inflates holdout results). It conflicts with GBB, which found all 92 combos negative after costs. The two use different rule sets.
- **EdgeSweep MNQ** (TradingView, lyon188, **protected source**). Published ~2026-08-01, updated 2026-08-09. — [TradingView](https://de.tradingview.com/script/YKvJIY5W-EdgeSweep-MNQ/)
  - Rules: sweep of PDL/PDH, London, Asia, prior-week or 60m pivot levels, then reclaim, then FVG/MSS/displacement confirmation; day-of-week and time filters (Wednesday excluded; 10:00-13:59 ET shorts, 10:30-11:59 ET longs); partial at TP1, then breakeven. MNQ 5m, "five-year" test with no dates.
  - Results: Max Profit Final **461 trades, WR 52.1%, PF 1.33**; Quality Final **393 trades, PF 1.37**; v13.19 333 trades, PF 1.405. Period splits (Max Profit): dev PF 1.18, validation PF 1.17, final PF 2.11. The author states the final period "can no longer be considered a completely untouched out-of-sample test." The author also says the unfiltered sweep model "showed no profitable edge by itself." Costs: "included"; amounts not given.
  - Credible: **no** (contaminated OOS, by the author's admission; hidden code; many variants rejected during development; promotes an "AutoProp" product). It is the only PF >= 1.3 sweep figure found, and it fails the bar.
- **dev.to, "ICT Order Block + FVG strategy in Pine Script v5"**, isabelle dubuis, posted Apr 30 (2026 per profile), edited May 14. — [dev.to](https://dev.to/isabelle_dubuis_d858453d7/ict-order-block-fvg-strategy-in-pine-script-v5-backtest-results-full-code-l5c)
  - Rules: OB retest with displacement > 2 x ATR(14); EMA200 trend filter; SL = OB extreme ± 0.3 ATR; TP 3R; H1, 2 years. Costs 0.05% commission + 2 slippage. OOS: none.
  - Results: BTCUSDT 312 trades PF 1.42; EURUSD 184 trades PF 1.18; **XAUUSD 247 trades PF 1.61**; SP500 142 trades PF 1.09.
  - The published code computes the FVG but **never uses it in entries**, so the post does not test an FVG rule. Not a killzone/SB rule.
  - Credible: **no** (no OOS; 2-year in-sample; code-description mismatch).
- **hindsight-finance / Silver-Bullet-AM-Session** (GitHub, free, research-only). Updated 2026-05-11 per the org page. — [GitHub org](https://github.com/hindsight-finance); [repo](https://github.com/hindsight-finance/Silver-Bullet-AM-Session)
  - Rules summary: 9:00 ET hourly H/L; 1-minute sweep 10-11 ET; displacement, then FVG/OB/breaker entry; stop beyond sweep; target opposite side; BE at 3R; MIN_RR 2.5. Config shows no commission/slippage; no data period; **no results published** on the page.
  - Credible: **no** (no results, no costs, no OOS).
- Quantpedia / Robot Wealth / Alvarez / QuantStart: no FVG, ICT or Silver Bullet study surfaced in a targeted search. — search "quantpedia OR robotwealth \"fair value gap\" OR \"ICT\" backtest" returned no pages from those sites.

### Inferences
- The independent, open, cost-inclusive tests (GBB SB on futures; Backtrex FVG on GBP/USD; FVG placebo study) all point the same way: no edge, or a loss after costs.
- Every PF >= 1.3 figure found (EdgeSweep 1.33-1.40; dev.to XAUUSD 1.61 and BTC 1.42) fails at least two credibility criteria.
- GBB's 70-76% "unfilled setups reached target" is a fill-selection effect: the trades that would have won are the ones that do not fill. This fits a negative realized PF.

### Gaps
- No source reported a PF for a mechanical SB rule on NQ/ES with a clean OOS and >= 200 trades.
- No source found for FX-major or XAUUSD SB/killzone tests with OOS (only Backtrex GBP/USD, no OOS, PF 0.80).
- GBB's trade counts and PF figures are not on the page. Its exact publication year is not shown.
- The original YouTube source behind the "25,000 trades" Gistly summary was not identified.

## Q3. Any new replications since 2026-11-19?

### Takeaway
None found. No fetched source is dated on or after 2026-11-19. The latest-dated relevant items are Backtrex (run 2026-10-02), Taylor AMD arXiv (2026-09-07), Mesfin arXiv v3 (2026-09-15/16) and the Gistly summary (2026-09-15).

### Cited Findings
- Latest dates seen: Backtrex GBP/USD and NAS100 runs 2026-10-02 — [Backtrex GBP/USD](https://backtrex.com/en/backtests/ict-kill-zone-fvg-gbp-usd), [Backtrex NAS100](https://backtrex.com/en/backtests/ict-fair-value-gap-nasdaq); Taylor arXiv v1 2026-09-07 — [arXiv](https://arxiv.org/abs/2610.35887); Mesfin arXiv v3 2026-09-15 — [arXiv](https://arxiv.org/abs/2605.04004).
- GBB "Oct 13" and algolego "12 Aug" are undated by year [uncertain]; neither is after 2026-11-19 in any reading. — [GBB](https://www.tradingview.com/script/teL2dDvS-Silver-Bullet-GBB/), [algolego](https://de.tradingview.com/script/Kbq3WncE-Fair-Value-Gap-FVG-Statistics-with-Placebo-Control/)

### Inferences
- The evidence picture has not changed since the cycle 23 verdict on 2026-11-19. The new-to-us sources found here (GBB, Backtrex, the FVG placebo study, the Mesfin and Taylor arXiv papers) all support the shelve decision. None contradicts it with credible numbers.

### Gaps
- The search engine may index recent TradingView, GitHub and arXiv items late. Items from the last ~10 days may exist and not be indexed yet.
- The stop condition was reached: the last two search rounds (killzone/time-of-day; liquidity-sweep academic) yielded no SB/FVG test with OOS PF.

## Summary table

| Source | Date | Rule | Instr / period | OOS | Costs | n | PF / result | Credible |
|---|---|---|---|---|---|---|---|---|
| Silver Bullet [GBB] | Oct 13 [yr?] | Full SB (sweep+FVG+liq target) | ES/NQ/YM/GC 1m 2011-2026 | "held-out years", undefined | 2 tick + $4.50 RT | n/s | Loss after costs in 92/92 hour-markets; ~25% WR | No (strict); best negative evidence |
| FVG placebo (algolego) | 12 Aug [~2026] | FVG touch vs placebo | crypto/FX/index fut, 5m-1H, 2025-26 | 2 periods | none | n/s | real-placebo -0.04 pp | No |
| Backtrex GBP/USD | run 2026-10-02 | killzone FVG | GBPUSD M15 2016-26 | none | 0.02%/side | 1,009 | PF 0.80 | No |
| Backtrex NAS100 | run 2026-10-02 | 1H FVG + engulf | NAS100 M15 2016-26 | none | 0.02%/side | 852 | PF 1.08 | No |
| Gistly "25,000 SB" | 2026-09-15 | SB variants | NQ/ES 1m 16y | 2y holdout | yes | >10M sims | PF n/s; 420/25,000 survive | No |
| EdgeSweep MNQ | 2026-08-01/09 | sweep+reclaim+FVG | MNQ 5m ~5y | contaminated | yes, unquantified | 333-461 | PF 1.33-1.40 | No |
| dev.to OB+FVG | 2026-04-30 | OB (FVG unused) | BTC/EURUSD/XAU/SPX H1 2y | none | 0.05% + 2 slip | 142-312 | PF 1.09-1.61 | No |
| Mesfin arXiv 2605.04004 | v3 2026-09-15 | 14 OHLCV families | MNQ 5m 2021-25 | walk-forward 2023-25 | 2-pt floor | n/s | 0/14 pass | Partial; not SB |
| Mesfin arXiv 2605.11423 | v3 2026-09-16 | gap/vol classifier | MNQ 5m 2021-25 | expanding window | n/s | 127 OOS | 0/8 pass | No |
| Taylor arXiv 2610.35887 | 2026-09-07 | ICT AMD | NQ 15m 2022-26 | none | none | 484 days | no info beyond trend | No |
| Bindra SSRN 6725880 | ? | FVG momentum | ? | ? | ? | 473 [unverified] | 78% WR [unverified] | Not fetched (403) |
| hindsight-finance repo | 2026-05-11 | SB AM | NQ 1m | none | none | n/s | no results | No |

n/s = not stated.
