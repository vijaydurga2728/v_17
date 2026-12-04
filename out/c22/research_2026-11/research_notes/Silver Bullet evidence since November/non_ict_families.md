# Non-ICT systematic strategy families with published OOS / after-cost evidence (FTMO-relevant)

Scope: index futures/CFDs, FX majors, gold; intraday or swing. FTMO frame: $10k, 0.5% risk/trade, 10% max total loss, 5% daily loss.
Budget used: 13 web searches, 25 fetches (several fetches failed: SSRN 403, Alpha Architect 403, Nottingham 403, lhpedersen.com expired cert, Reading eprints DNS failure, Nasdaq timeout). Several PDFs were fetched as binary and read with local `pdftotext`; exhibit tables that are images in those PDFs could not be read, so those figures are listed as gaps.

Repo-overlap legend (from project memory, not from web sources): cycle 2 ORB (shelved), cycle 7 gap continuation SPX D1 (shelved), cycle 8 Donchian WTI/DXY (shelved), cycle 10 intraday momentum NAS100 "G/B/Z" (shelved, PF 1.21, DD 21R; PF 0.98 at +1pt cost), cycles 11-16 RSI2/IBS mean reversion on indices/FX (shelved), cycle 6 SPX-led FX (shelved).

Summary evidence list (8 families):

| # | Family | Best primary source fetched | OOS / post-pub evidence | Costs in source | Headline figures | Repo overlap |
|---|---|---|---|---|---|---|
| 1 | Diversified time-series momentum (1/3/12-month, 67 futures, 10% vol target) | Hurst, Ooi, Pedersen, JPM 2017 | Yes: 1880-1984 is OOS vs Moskowitz et al. 2012; contested by Huang et al. JFE 2020 | Yes: simulated t-costs + 2/20 fees | Drawdowns "up to 25%"; vol target 10%; return/Sharpe tables unreadable (images) | Partial (cycle 8 Donchian, single-market) |
| 2 | Market intraday momentum (rest-of-day return predicts last 30 min) | Baltussen, Da, Lammers, Martens, JFE 2021 | Holds in 1974-1999 and 2000-2020 subsamples; Rosa 2022 finds OOS disappearance for Gao variant | No (gross); "positive net Sharpe" at 1 tick in S&P futures, asserted, not tabulated | Equity futures rROD: 6.86%/yr, vol 3.96%, SR 1.73, hit 0.55 (gross) | Yes, direct (cycle 10) |
| 3 | First-half-hour intraday momentum (Gao et al.) | Gao, Han, Li, Zhou, JFE 2018 (abstract only) + Li, Sakkas, Urquhart, JFM 2022 (abstract) + Rosa, JFM 2022 (abstract) | Mixed: OOS significant in "most" of 16 countries vs "disappears" OOS (Rosa) | Not in fetched abstracts | No figures fetched | Yes, direct (cycle 10) |
| 4 | Noise-area intraday momentum on SPY with trailing stop + vol sizing | Zarattini, Aziz, Barbon "Beat the Market" (2024/25) | No OOS split; single backtest 2007-2024 | Yes: $0.0035/share commission + $0.001/share slippage (SPY ETF costs) | Net 19.6%/yr, vol 14.3%, SR 1.33, MDD 25%, leverage up to 4x | Yes (cycle 10 "Z") |
| 5 | Opening-range breakout (5-min ORB) | Zarattini, Barbon, Aziz (2024) stocks-in-play; independent CFD replication of Zarattini & Aziz (2023) | No academic OOS; replication on 5 index CFDs 2015-2026 | Yes in both | Index-CFD replication: gross +0.04 to +0.15R/trade, net -0.08 to +0.002R/trade | Yes (cycle 2 ORB) |
| 6 | FX carry (G10) | Daniel, Hodrick, Lu, CFR 2017 | Long sample 1976-2013; no post-pub split | Not netted in main results [uncertain] | EQ carry 3.96%/yr, SR 0.91; worst DD 12.0% (EQ), 21.5% (SPD) | None |
| 7 | FX cross-sectional momentum | Menkhoff, Sarno, Schmeling, Schrimpf, JFE 2012 | 1976-2010; developed-only subset fails after costs | Yes: bid-ask (full, 75%, 50%) | Best ~10% p.a. gross drops to ~4% net (48 currencies); "basically nonexistent after transaction costs" for 15 developed currencies | None, but FX majors only = dead |
| 8 | Gold seasonality (autumn effect) | Potrykus & Augustynowicz, IJME 2024 (post-publication retest of Baur 2013) | Yes: post-publication sample 2010-2022 reverses the effect | None | Sept/Nov significant 1981-2010; post-2010 Sept negative (10% level) | None |
| - | Overnight vs intraday drift | Lou, Polk, Skouras FMG DP 961 (2026) - quarterly predictor, not a trading rule | Not a tradeable intraday rule in fetched text | Not fetched | None usable | Partial (cycle 7 gap) |
| - | Post-publication decay (meta) | McLean & Pontiff, JF 2016 | 97 predictors | n/a | -26% OOS, -58% post-publication | n/a |

## Time-series momentum / trend following: headline OOS evidence and drawdowns

### Takeaway
Diversified trend following (many futures across 4 asset classes) has the strongest long-horizon OOS evidence of any family here, net of simulated costs, but its drawdowns reach about 25% at a 10% vol target, and a 2020 JFE paper argues the per-asset predictability is statistically weak. It is a multi-asset monthly-rebalanced portfolio, not an intraday/single-instrument prop strategy.

### Cited Findings
- Rule: "equal-weighted combination of 1-month, 3-month, and 12-month time-series momentum strategies for the 67 markets" (29 commodities, 11 equity indices, 15 bond markets, 12 currency pairs), January 1880 to December 2016; combined portfolio has "an annualized ex ante volatility target of 10% annualized." — [Hurst, Ooi, Pedersen, JPM Fall 2017 (Yale-hosted PDF)](https://fairmodel.econ.yale.edu/ec439/hurst.pdf)
- Costs: transaction costs "based on recent estimates of average transaction costs in each of the four asset classes"; costs "assumed to be twice as high from 1993 to 2002 and six times as high from 1880 to 1992"; fees simulated as "a 2% management fee and a 20% performance fee" with high-water mark. — [Hurst et al. 2017](https://fairmodel.econ.yale.edu/ec439/hurst.pdf)
- OOS claim: "the first 10 decades of data is out-of-sample evidence relative to the literature, and the performance remains strong during this period"; strategy "consistently profitable throughout the past 137 years." — [Hurst et al. 2017](https://fairmodel.econ.yale.edu/ec439/hurst.pdf)
- Drawdowns: "the strategy has experienced significant drawdowns, losing up to 25%, over extended time periods" (gross of fee, net of cost). — [Hurst et al. 2017](https://fairmodel.econ.yale.edu/ec439/hurst.pdf)
- Lagging the signal one month: performance "naturally deteriorates with the lagging, especially for the shorter-term signals." — [Hurst et al. 2017](https://fairmodel.econ.yale.edu/ec439/hurst.pdf)
- Crisis behaviour: performed better in bear markets but "the difference is only marginally significant"; best in low-correlation environments. — [Hurst et al. 2017](https://fairmodel.econ.yale.edu/ec439/hurst.pdf)
- Counter-evidence: asset-by-asset regressions "show little evidence of TSM, both in-sample and out-of-sample"; pooled t-stat below bootstrap critical values; a strategy based on historical sample means "produces nearly identical performance"; "Overall, the evidence on TSM is weak." — [Huang, Li, Wang, Zhou, JFE 2020 (EconPapers)](https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:3:p:774-794)
- Post-2010 weakness: AQR attributes lower returns in the 2010s to "muted moves across global markets," with little evidence of a permanent structural change; no numbers on the fetched page. — [AQR, Babu et al., "You Can't Always Trend When You Want" (JPM 2020)](https://www.aqr.com/Insights/Research/Journal-Article/You-Cant-Always-Trend-When-You-Want)
- AQR summary page for the century paper gives no Sharpe/drawdown figures; cites Moskowitz, Ooi, Pedersen 2012 profitability since 1985. — [AQR page](https://www.aqr.com/Insights/Research/Journal-Article/A-Century-of-Evidence-on-Trend-Following-Investing)

### Inferences
- The edge documented is a portfolio-level diversification effect across ~67 markets. A single instrument (e.g. NAS100 or XAUUSD alone) inherits the weaker per-asset evidence that Huang et al. question. The repo's single-market Donchian WTI/DXY failure (cycle 8) fits this.
- FTMO fit is poor: a 25% peak-to-trough drawdown at 10% vol means a vol target near 3-4% would be needed to keep DD under FTMO's 10% cap, which shrinks returns well below the 10% profit target over any challenge window. Drawdowns lasting "extended time periods" conflict with challenge time frames.
- Monthly rebalancing with 0.5% risk per trade is not the sizing model these papers use (vol-targeted continuous positions).

### Gaps
- Exhibit 1 (annualized gross/net returns and Sharpe by decade) and Exhibit 8 (10 largest drawdowns table) are images in the PDF; exact Sharpe and return figures could not be extracted.
- Moskowitz, Ooi, Pedersen 2012 PDF fetch failed (expired certificate); no direct figures from it.
- No fetched source quantifies post-2010 TSMOM Sharpe (a secondary search snippet claimed 0.05 vs 0.28, not verified, excluded).

## Intraday momentum (Gao et al. 2018; Baltussen et al. 2021; replications; decay)

### Takeaway
Last-30-minute intraday momentum is well replicated gross across 60+ futures and 1974-2020, but the average per-trade gross edge is tiny (a few basis points), the main JFE paper explicitly excludes transaction costs, and one OOS study finds the Gao signal disappears. The repo already tested this family on NAS100 (cycle 10) and it failed after a 1-point cost bump.

### Cited Findings
- Baltussen et al.: "over 60 futures on equities, bonds, commodities, and currencies between 1974 and 2020"; "The return during the last 30 minutes before the market close is positively predicted by the return during the rest of the day"; "reverts over the next days"; linked to gamma hedging by options market makers and leveraged ETFs. — [Baltussen, Da, Lammers, Martens, JFE 142 (2021) author copy](https://www3.nd.edu/~zda/intramom.pdf)
- Strategy figures (Table 6, Dec 1974 - May 2020, 1/N per asset class, gross): equity index futures rROD timing: avg ret 6.86%, std 3.96%, SR 1.73, success 0.55; rONFH (Gao-style first-half-hour) timing: 4.21%, 3.95%, SR 1.07, success 0.55; Always Long last half hour SR 0.11. Asset-class SR range "between 0.87 and 1.73". — [Baltussen et al. 2021](https://www3.nd.edu/~zda/intramom.pdf)
- Costs: "Note that we do not consider transaction costs. Given that trading on market intraday momentum requires frequent rebalancing, the strategy as presented might not be exploitable to many investors after accounting for transaction costs." Authors assert S&P 500 futures "yields a positive net Sharpe ratio when we assume transaction cost equal to a tick" (no table given in the fetched text). — [Baltussen et al. 2021](https://www3.nd.edu/~zda/intramom.pdf)
- Time stability: subsamples 1974-1999 and 2000-2020 "are similar"; rROD beats rONFH in both. — [Baltussen et al. 2021](https://www3.nd.edu/~zda/intramom.pdf)
- Gao et al.: S&P 500 ETF 1993-2013, first half-hour return (from prior close) "predicts the last half-hour return"; stronger on volatile, high-volume, recession and macro-news days; also in 10 other ETFs. — [Gao, Han, Li, Zhou, JFE 2018 (EconPapers)](https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:2:p:394-414)
- OOS failure: Rosa (2022) tests the OOS performance of "the overnight return predicts the return of the last half-hour of trading" and finds the predictability disappears in the OOS period; a thresholded strategy outperforms an always-active one. — [Rosa, J. Futures Markets 42(12) 2022 (IDEAS)](https://ideas.repec.org/a/wly/jfutmk/v42y2022i12p2218-2234.html)
- International replication: 16 developed markets; ITSM "economically sizable and statistically significant both in- and out-of-sample in most countries"; no costs or figures in abstract. — [Li, Sakkas, Urquhart, J. Financial Markets 57 (2022) (IDEAS)](https://ideas.repec.org/a/eee/finmar/v57y2022ics138641812100001x.html)
- Practitioner variant: SPY "Noise Area" breakout with trailing stop, 2007-early 2024: base version total 178%, IRR 6.2%, vol 10.9%, SR 0.61, MDD 21%, worst day -10.33%; with current-band+VWAP stop: IRR 9.7%, vol 7.7%, SR 1.24, MDD 12%; with dynamic vol sizing (leverage capped 4x): total 1,985%, IRR 19.6%, vol 14.3%, SR 1.33, MDD 25%, daily hit ~43%. Costs $0.0035/share commission + $0.001/share slippage (slippage measured on >1,000 live IB trades, >$50M notional). — [Zarattini, Aziz, Barbon, "Beat the Market" (Feb 2025 version)](https://alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content)
- The same paper reports Sharpe ~1.50 for VIX above 6 and 3.50 above VIX 40 (regime dependence); it contains a Q&A defending against "over-optimized" but has no held-out sample. — [Zarattini et al. 2025](https://alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content)

### Inferences
- Gross edge per trade: 6.86%/yr over roughly 250 trades/yr is roughly 2.7 bp per trade on equity futures (my arithmetic, not stated in paper). Any CFD round-trip cost of the same order (spread + swap-free intraday) would remove most of it. This matches the repo's cycle 10 outcome (PF 0.98 at +1pt).
- The 1.73 Sharpe is at ~4% vol on a 1/N basket of 17 equity futures; single-index (NAS100) results will be noisier.
- Zarattini's SPY version is a single in-sample backtest with SPY share-based costs (about 1 bp per side at SPY prices), uses up to 4x leverage, and has a 25% MDD; at FTMO's 10% cap this would need roughly 1/2.5 of the reported size [inference].
- Post-publication decay is not directly measured for this family; Rosa's OOS failure is the only fetched direct evidence and points to decay or regime dependence.

### Gaps
- Gao et al. full-text Sharpe/OOS R2 figures not fetched (SSRN blocked); only abstract used.
- Li-Sakkas-Urquhart full text (period, cost-adjusted figures) not accessible (403 / DNS failure).
- No fetched source tested this family on index CFDs with retail CFD spreads.

## ORB, overnight/intraday drift, short-term mean reversion, FX carry + trend, gold seasonality

### Takeaway
ORB: published gains rely on stocks-in-play selection or leverage; an independent index-CFD replication finds the gross edge reproduces but is zero/negative net of spread. FX: G10 carry has a long record (SR ~0.9, worst DD 12-21%) but is a monthly multi-currency portfolio; FX momentum on developed currencies is dead after costs. Gold autumn seasonality reversed after publication. Overnight drift: no tradeable after-cost evidence fetched. Short-term mean reversion: not researched within budget (already shelved in repo).

### Cited Findings
- ORB on stocks: 5-min ORB, >7,000 US stocks 2016-2023, $0.0035/share commission, $25k start, 4x leverage cap. Base ORB across all stocks: total 29%, IRR 3.2%, vol 6.6%, SR 0.48, MDD 13% (S&P 500 SR 0.78). Restricted to top-20 "Stocks in Play" (relative volume): total 1,637%, IRR 41.6%, vol 14.8%, SR 2.81, MDD 12%. — [Zarattini, Barbon, Aziz, "A Profitable Day Trading Strategy For The U.S. Equity Market" (SSRN 4729284)](https://www.alexandria.unisg.ch/server/api/core/bitstreams/3c2989c4-688d-4d78-8a71-f02690990d51/content)
- Same paper restates its earlier QQQ/TQQQ result: "a 5-minute ORB on TQQQ would have earned... 1,484% between 2016 and 2023" vs passive QQQ. — [Zarattini et al. 2024](https://www.alexandria.unisg.ch/server/api/core/bitstreams/3c2989c4-688d-4d78-8a71-f02690990d51/content)
- Independent CFD replication of Zarattini & Aziz 5-min ORB (first-candle direction, stop at opposite extreme, 10R or close), Jan 2015 - Jun 2026, costs per trade NQ 2.5, SPX 0.8, Dow 4.0, DAX 2.5, FTSE 1.5 points. Gross R/trade: NQ +0.147, SPX +0.113, Dow +0.041, DAX +0.100, FTSE +0.069. Net: NQ +0.002 (t 0.0), SPX -0.081, Dow -0.081, DAX -0.038, FTSE -0.079. Paper's own figure cited there: +0.13R, 24% hit, 33%/yr on QQQ at 4x with no spread/slippage. Source is a blog post, not peer reviewed; data vendor not named [uncertain]. — [MQL5 blog replication](https://www.mql5.com/en/blogs/post/776235)
- The SSRN abstract page for Zarattini & Aziz (SSRN 4416622) returned 403; not read. — [SSRN 4416622](https://papers.ssrn.com/abstract=4416622)
- Overnight: Lou, Polk, Skouras (FMG DP 961, May/July 2026): "Smoothed past overnight market returns strongly negatively forecast the quarterly close-to-close excess return on the market." This is a quarterly equity-premium predictor, not an intraday rule with costs. — [Lou, Polk, Skouras, FMG DP 961](https://www.fmg.ac.uk/sites/default/files/2026-07/DP961.pdf)
- G10 carry: "our baseline carry trade has an annualized Sharpe ratio of 0.78 over the 1976:02-2013:08 sample period"; USD-based mean annual returns 2.10% (SR 0.47, OPT), 3.96% (SR 0.91, EQ), 6.60% (SR 1.31, SPD). Worst drawdown EQ 12.0% (93 days peak-to-trough; next 10.8%, 9.6%, 7.8%); SPD 21.5% (162 days), 10 drawdowns > 8.2%; EQ-D$ 17.4% (114 days). Dollar-neutral carry is "highly negatively skewed" with "considerable downside risk." — [Daniel, Hodrick, Lu, Critical Finance Review 2017](https://business.columbia.edu/sites/default/files-efs/pubfiles/6378/Daniel.Hodrick.Lu.Carry%20Trade.Critical%20Finance%20Review.2017.pdf)
- Same paper on costs: examines monthly-rebalanced carry; notes traders can adjust "with minimal transaction costs"; fetched text did not show a net-of-cost table [uncertain]. — [Daniel, Hodrick, Lu 2017](https://business.columbia.edu/sites/default/files-efs/pubfiles/6378/Daniel.Hodrick.Lu.Carry%20Trade.Critical%20Finance%20Review.2017.pdf)
- FX momentum: 1976-2010, up to 48 currencies; up to 10% p.a. winner-minus-loser spread; with full bid-ask, best strategy "drop[s] from nearly 10% to about 4% p.a."; for 15 developed countries, "momentum returns are much smaller and basically nonexistent after transaction costs"; "very effective limits to arbitrage." — [Menkhoff, Sarno, Schmeling, Schrimpf, JFE 106 (2012)](https://faculty.washington.edu/ss1110/IF/Sarno%20Currency%20Momentum%20JFE%20%281%29.pdf)
- Gold seasonality: LBMA spot, daily, 1981-2022. Baur sample (1981-2010): September (1% level) and November (5% level) positive and significant. Post-publication (Dec 2010 - Jul 2022): January positive (5%), September negative (10% level), November negative not significant; Chow-test break p ~ 0.027; full sample: no significant monthly effect; no trading costs or strategy test. — [Potrykus & Augustynowicz, IJME 60(3) 2024](https://reference-global.com/article/10.2478/ijme-2024-0011?tab=article)

### Inferences
- ORB on index CFDs: the only fetched CFD-cost test says net zero, matching the repo's shelved cycle 2. The large published ORB numbers come from single-stock selection (stocks in play) or 3x/4x leveraged ETFs, neither of which maps onto FTMO index CFDs.
- G10 carry DDs (12-21.5% at ~4-5% vol for EQ/SPD) exceed FTMO's 10% total-loss cap unless scaled down; returns per year (2-7%) are far below a 10% challenge target in 30 days. Carry also requires holding overnight swaps, which on CFDs are broker-set, not interbank forward points [inference].
- FX majors-only momentum fails after costs in the primary source; no case for testing it.
- Gold monthly seasonality is a textbook case of post-publication reversal; not worth testing.

### Gaps
- No credible after-cost source for an overnight-drift trading rule on index futures/CFDs was fetched (Alpha Architect and Nasdaq pages failed).
- Short-term mean reversion in index futures: not researched (budget); repo already shelved RSI2/IBS families, so low priority.
- No fetched source combines FX carry and trend with net-of-cost, post-2013 results on G10 only.

## Post-publication decay (McLean & Pontiff 2016) relevance

### Takeaway
Published predictors lose about a quarter of their return out-of-sample and over half after publication; strategies with higher in-sample returns decay more. Apply a 50%+ haircut to any published intraday/ORB edge before costs.

### Cited Findings
- "We study the out-of-sample and post-publication return predictability of 97 variables... Portfolio returns are 26% lower out-of-sample and 58% lower post-publication. The out-of-sample decline is an upper bound estimate of data mining effects. We estimate a 32% (58%-26%) lower return from publication-informed trading. Post-publication declines are greater for predictors with higher in-sample returns." — [McLean & Pontiff, Journal of Finance 71(1) 2016](https://Www.Gwern.net/doc/economics/2016-mclean.pdf)
- Evidence is for cross-sectional US stock predictors, not futures/FX timing rules. — [McLean & Pontiff 2016](https://Www.Gwern.net/doc/economics/2016-mclean.pdf)
- Concrete decay examples in this list: gold autumn effect reversal post-2010 ([Potrykus & Augustynowicz 2024](https://reference-global.com/article/10.2478/ijme-2024-0011?tab=article)); Gao-style intraday momentum disappearing OOS ([Rosa 2022](https://ideas.repec.org/a/wly/jfutmk/v42y2022i12p2218-2234.html)); trend-following weak 2010s, attributed by AQR to muted moves rather than decay ([AQR 2020](https://www.aqr.com/Insights/Research/Journal-Article/You-Cant-Always-Trend-When-You-Want)).

### Inferences
- Applying a 58% haircut to Baltussen's gross equity-futures 6.86%/yr leaves about 2.9%/yr before any CFD costs (arithmetic only; the haircut is from a different asset class).
- Overall verdict across fetched sources: no family found has published, after-cost, out-of-sample evidence on single-instrument index CFDs, FX majors or gold that fits FTMO's 10%/5% drawdown limits. The strongest evidence (diversified multi-asset trend, G10 carry) is portfolio-level, low-return-per-month, with drawdowns of 12-25% at its native risk level. Most intraday families (intraday momentum, ORB, gap/overnight, short-term mean reversion) overlap families the repo already shelved.

### Gaps
- No decay study specific to futures/FX timing strategies was fetched.
- McLean-Pontiff numbers are relative declines in long-short equity portfolios; transfer to intraday index rules is an assumption.
