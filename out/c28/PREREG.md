# Cycle 28 — D1 multi-sleeve portfolio for FTMO: pre-registration (Phase 0, DRAFT for approval)

Status: **APPROVED by user 2026-12-03 (Phase 0 decisions below). Not yet committed (commit only at the Phase 3 freeze).**
Date: 2026-12-03. Worktree `.worktrees/cycle28p`, branch `cycle28-portfolio` from `ensemble-h1-cycle4` (`665f1cf`).
Workflow: MASTER_ANTIGRAVITY_WORKFLOW §0 → §13 research + §2 feature; profitability brief applies.
Labels: **[F]** verified fact · **[A]** assumption · **[E]** estimate · **[D]** decision needed from the user.

---

## 0. FTMO rules — please confirm (fetched from ftmo.com 2026-12-02/03)

| Item | Value | Status |
|---|---|---|
| Phase 1 target | +10% of initial ($1,000) | [F] /trading-objectives/ |
| Verification target | +5% ($500) | [F] |
| Daily loss | equity (balance + open P/L ± swaps − commissions) must stay above **balance at 00:00 CE(S)T** − 5% of initial ($500). Day 1 uses initial capital. | [F] |
| Max loss | static: equity ≥ $9,000 | [F] |
| Min trading days | 4 per phase (CE(S)T day with ≥ 1 position opened); none on the funded account | [F] |
| Time limit | none in the rules (only a "No time limit" banner) | [F] |
| Profit target counts | only with all positions closed | [F] |
| Funded account | same daily and max loss; no target | [F] |
| Reward | request on day ≥ 14 after the first trade on the account, then on demand; all positions closed; min $20 closed profit; 80% split (90% with scaling) | [F] /faq/how-do-i-withdraw-my-profits/ |
| Fee refund | 2-Step: 100% fee refunded with the first reward | [F] /faq/is-the-entry-fee-refunded/ |
| Free retake | not found | [F: absent] |
| **Fee for $10k 2-Step** | **not found** (pricing widget not readable) | **[D0] please state the fee you pay** |
| Holding over weekends | allowed in both Challenge phases. **Funded Standard: must close before any break > 2 h (every weekend).** Funded Swing: allowed; leverage 1:30 | [F] /faq/can-i-hold-positions-overnight..., /faq/what-is-the-swing-account-type... |
| Account type | Swing chosen at purchase (2-Step only); Standard cannot be changed to Swing | [F] |

**[D1] Standard vs Swing.** Your brief says FTMO Standard. Every D1 sleeve here holds over weekends, which a
funded Standard account forbids. Options: **(a) Swing** (recommended), or **(b) Standard with all positions closed
by Friday 16:00 NY** (simulated in the funded stage only; this breaks multi-week holds and adds spread costs).

---

## 1. Data check (Phase 0b) — `scripts/c28/data_check.py`, outputs `out/c28/data_check.csv`, `rates_check.csv`, `swap_markup.csv`

| Series | Source | Start → end | Years | Missing weekdays | Defects |
|---|---|---|---|---|---|
| EURUSD, USDCAD | sb-6 paired M1 bid/ask | 2010-01 → 2026-10/09 | 16.7-16.8 | 10 (holidays) | none [F] |
| GBPUSD, EURGBP | same | 2014-01 → 2026-10 | 12.8 | 9 | none [F] |
| USDJPY, AUDUSD, NZDUSD, USDCHF | same | 2015-01 → 2026-09-25 | 11.7 | 8 | none [F] |
| NAS100, SPX500, US30 | paired M1 | 2015-01 → 2026-10-14 | 11.8 | 17 (US holidays) | **overnight 20:00-02:00 NY is 92-94% filler before 2018-04-12** [F]: closes are real, daily high/low miss the overnight move |
| WTI | paired M1 | 2015-01 → 2026-11 | 11.9 | 18 | 16% overnight filler before 2018 [F] |
| XAUUSD | paired M1 | 2021-01 → 2026-11 | 5.9 | 14 | **< 10 years → dropped** |
| DE40 | paired M1 | 2021-01 → 2026-11 | 5.9 | 56, max gap 35 days | **< 10 years → dropped** |
| 3-month interbank rates, 8 ccys | FRED IR3TIB01xxM156N (monthly) | 2014-01 → 2026-10 (EUR, GBP end 2026-01) | 12.8 | USD 1 month NaN | EUR/GBP forward-filled 2026-02→09 (holdout only) [F] |
| CPI for FX value | FRED OECD MEI | ends 2021-06 (JP) to 2025-04 | — | — | **does not reach 2026 → FX value sleeve dropped** [F] |
| Spreads | M1 bid/ask per minute (feed) | as above | — | — | median at 18:30 NY: EURUSD 0.9 pip, USDJPY 1.2, NAS 3.1 pt, SPX 0.6, US30 4.5, WTI 0.05 [F] |
| Commissions | FTMO symbol spec | — | — | — | **not readable from here** [A: FX $5 per lot round trip; indices/WTI $0 (FTMO blog: zero commissions on indices) — confirm on the US100/EURUSD specification] |
| Swaps | none historical | — | — | — | approximation in §2 |

Rules applied: a sleeve needs ≥ 10 years of clean, broker-aligned D1 **closes** for its signals [A: closes are the
only price input of every surviving sleeve]. Index high/low before 2018-04-12 is used only for the FTMO worst-case
check, with the adjustment in §6b.

---

## 2. Swap approximation (Phase 0c)

Current quotes from the only reachable broker, IC Markets demo (2026-12-03) [F]; FTMO quotes [A: assumed similar].

- **FX:** nightly swap = (rate_base − rate_quote)/365 on notional for a long, mirror for a short, minus a markup.
  Implied markup per side from current quotes: EURUSD 1.05, GBPUSD 1.10, USDJPY 1.04, AUDUSD 0.34, NZDUSD 1.24,
  USDCAD 0.98, USDCHF 1.59, EURGBP 1.21 %/yr; **base case 1.1 %/yr per side** (median) [E]. Wednesday ×3.
  Rates: FRED monthly 3-month rates, value of the month before (no look-ahead).
- **Indices (historical, time-varying):** nightly financing on notional = long: −(USD 3-month rate(t) + 5.0 %)/365;
  short: −(5.0 % − USD 3-month rate(t))/365, floored at a 0.5 %/yr cost. rate(t) = FRED monthly value of the month
  before t. The 5.0 % markup is fitted to today's quotes (USTEC long −9.0 %/yr, short −0.9 %/yr; US500 long −10.8,
  short −1.1, with USD 3-month 4.12 %) [F quotes, A markup constant over time]. Friday ×3.
- **WTI:** current quotes are roll-driven (long +18 %/yr, short −40 %/yr) and not modelable historically.
  Model: both sides pay USD rate + 5.0 %/yr [A, conservative]. Friday ×3.
- **Sensitivity:** 2× markup (FX 2.2 %, indices/WTI 10 %). Gates are judged under stressed costs (+1 tick
  slippage per side); the 2× swap run is reported, not gated.

---

## 3. Sleeves

All parameters are the literature defaults; no tuning. Contaminated = rule or parameters tested in cycles 1-27.

| # | Sleeve | Rule | Source / theory | Status |
|---|---|---|---|---|
| C1 | FX carry with trend filter | Month-end: rank USD, EUR, GBP, JPY, AUD, NZD, CAD, CHF by 3-month rate. Long the top 2, short the bottom 2, each expressed against USD through the 7 USD pairs (USD itself in top/bottom → its leg is taken against the opposite group, i.e. no position for that slot). A leg is held only if its pair's close is on the carry side of the 200-day SMA. Hold 1 month. | Lustig & Verdelhan (2007); Menkhoff, Sarno, Schmeling & Schrimpf (2012, JF "Carry trades and global FX volatility"); trend filter vs carry crashes, Burnside, Eichenbaum & Rebelo (2011) | **Clean** |
| C2 | FX cross-sectional momentum | Month-end: rank the 7 USD-quoted currencies by past 1-month excess return (spot change + rate differential). Long the top 2, short the bottom 2 vs USD. Hold 1 month. | Menkhoff, Sarno, Schmeling & Schrimpf (2012, JFE "Currency momentum strategies"), 1-month/1-month portfolio | **Clean** |
| C3 | Turn of the month, indices long only | Long NAS100, SPX500, US30 from the close of the last trading day of the month to the close of the 3rd trading day of the next month. | Ariel (1987); Lakonishok & Smidt (1988); McConnell & Xu (2008): equity returns concentrated around month turn (pension/payroll flows) | **Clean** |
| C4 | 10-month SMA timing, long only | Month-end: long NAS100, SPX500, US30, WTI if close > 10-month SMA of month-end closes, else flat. | Faber (2007, "A Quantitative Approach to Tactical Asset Allocation") | **Clean** (rule never run here); trend family |
| X1 | Time-series momentum 12-1 | Month-end: each of the 12 markets long if the 12-month return excluding the last month > 0, else short. Hold 1 month. | Moskowitz, Ooi & Pedersen (2012); Hurst, Ooi & Pedersen (2017) | **Contaminated**: c4B ran 252/21 TSM on EURUSD, GBPUSD, NAS100 D1 |
| X2 | RSI(2) long only | Close > SMA(200) and RSI(2) < 10 → buy at the close; exit on close > SMA(5); 10-day time cap. NAS100, SPX500, US30. | Connors & Alvarez (2009) | **Contaminated**: c4B, c11, c13, c14 |

Dropped before any result: Turtle 55/20 Donchian (rule family tested in c4B and c8, redundant with X1), FX value
(no CPI through 2026), any XAUUSD/DE40 sleeve (< 10 years).

- **Headline portfolio = C1 + C2 + C3 + C4** (4 clean sleeves). **Full portfolio = C1-C4 + X1 + X2** (6). Both
  are reported; gates use the headline.
- Known cost risk [E]: C3 and C4 hold long index CFDs; at ~9-11 %/yr financing, C4 (multi-month holds) is likely
  to lose most of the equity premium to swaps. C1 earns rate differentials of 1-4 % minus a ~1.1 % markup per side.

---

## 4. Data split (final dates)

- Warm-up only: 2015-01-01 → 2015-12-31 (200-day SMA, 10-month SMA, 12-1 momentum, vol estimates). No trades.
- **DEV-A: 2016-01-01 → 2019-12-31** (choose the risk setting only).
- **DEV-B: 2020-01-01 → 2021-12-31** (confirmation, no re-choosing).
- **HOLDOUT: 2022-01-01 → 2026-09-25** (common last FX date). Never loaded, plotted or summarised until the frozen
  spec is committed. Code guard: the loader raises on any date ≥ 2022-01-01 unless a `--holdout` flag is passed
  together with the frozen spec hash.
- Exposure [F]: index closes 2018-2026 were used by contaminated-sleeve cycles (c4B, c11, c13, c14, c22); FX 2015-2024
  by c4B/c12/c16. No clean sleeve has been run anywhere.

---

## 5. Portfolio construction

- Equal risk budget per sleeve (headline: 25 % each; full: 1/6 each).
- Volatility targeting: position notional = (risk unit r × equity) / (2 × σ_daily), σ_daily = 60-day EWMA
  (λ = 0.94) of daily close-to-close returns, **from data up to the prior close**. Within a sleeve, r is split
  equally across that sleeve's open positions.
- **Risk unit r** = the grid value (§8) per position: a 2-σ daily move on one position costs r % of equity.
- Cap on total open risk: Σ (notional × 2 × σ_daily) ≤ 3 % of equity; new or rebalanced positions are scaled down
  pro rata when the cap binds.
- No look-ahead: signals and sizes use closes up to t−1; orders fill at 18:30 NY on t (after the rollover spread
  spike) at the M1 ask (buy) / bid (sell). Unit test: appending or altering bars after t leaves every signal and
  size at ≤ t unchanged.
- Correlation: rolling 60-day pairwise correlation of sleeve daily returns, reported (matrix + time series); never
  used to filter.

---

## 6. FTMO simulator

a) Daily equity path: balance + open P/L (marked at the NY-17 close) ± swaps − commissions; max loss $9,000 static;
   targets +10 % / +5 % counted only after closing all positions; ≥ 4 trading days per phase; no time limit in
   the rules — the simulator stops each phase at 252 trading days and counts "still running" as not passed [A].
   On reaching the target, all positions are closed at the next 18:30 NY fill.
b) Daily loss exactly as FTMO: floor = balance at 00:00 CE(S)T − $500. Checked two ways:
   - closing-price check (equity at the close);
   - **worst case (gates)**: all open positions marked at that day's adverse extreme at the same time (low for
     longs, high for shorts). For index days before 2018-04-12 the adverse extreme is widened to
     close_{t−1} ± max(observed excursion, 1.0 × the 2019-2021 median ratio of overnight excursion to daily
     range × daily range) [A: compensates for the missing overnight quotes; documented, applied identically in
     every run].
   Both P(breach) values are reported; gates use the worst case.
c) Funded stage: 6 months (126 trading days) after passing Verification; a breach ends the account (no reset);
   reward requested on the first day ≥ 14 trading days after the first funded trade when closed profit ≥ $20,
   then every 14 days [A: FTMO allows any day ≥ 14; a 14-day cadence is assumed]; payout = 80 % of profit since
   the last reward; the fee is refunded with the first reward. [D1] decides whether funded positions must be
   closed before weekends.
Unit tests: hand-built equity paths hitting exactly: daily floor (incl. a day that closes positive but breaches
intraday in the worst case), max loss, target with < 4 days (not passed) and with 4 days, target hit with open
positions (not passed until closed), reward timing, refund, breach ends funded account.

---

## 7. Monte Carlo

- Stationary block bootstrap (Politis & Romano 1994) of DEV daily portfolio **records** (return, worst-case drop,
  trade-open flag, positions-open flag) — each day's worst-case drop travels with its return.
- ≥ 5,000 paths per setting; seed **20261203** recorded.
- Mean block length: Politis-White (2004) automatic selection on the DEV daily portfolio returns, floored at 5 and
  capped at 63 trading days; the chosen value and the autocorrelation function (lags 1-40) are reported. 10 and
  42 reported as sensitivity.
- Reported per setting: P(pass Phase 1), P(pass both), P(breach before pass), median days to pass,
  P(≥ 1 payout within 3 months funded), expected total payout over 6 months funded,
  **EV per attempt = E[payout] − fee + E[refund]** (fee from [D0]); 90 % bootstrap interval of EV (percentile,
  2,000 resamples of the path outcomes).

## 7a. Zero-edge baseline (run before any strategy result is shown)

At each risk setting, the same Monte Carlo on:
(i) zero-mean daily returns with the portfolio's daily volatility and worst-case-drop profile (portfolio records
    with the DEV mean return subtracted from every day, drops shifted by the same amount);
(ii) the portfolio's DEV records with each day's sign randomly flipped (drop flipped consistently: the day's
    adverse excursion is taken from the opposite side of the record).
Report baseline P(pass both) and EV. G1 compares against baseline (i) [A: (ii) reported].

## 8. Risk grid

r ∈ {0.25, 0.50, 0.75, 1.00} % per position. Choose ONE on DEV-A: highest EV per attempt subject to worst-case
P(breach before pass) ≤ 40 %. Confirm on DEV-B without re-choosing. Funded stage uses the same r.

## 9. Gates (fixed now; headline portfolio; stressed costs = +1 tick per side)

| Gate | Window | Rule |
|---|---|---|
| G1 | DEV-B | P(pass both) ≥ baseline (i) P(pass both) at the same r + 15 percentage points |
| G2 | DEV-B | EV per attempt > 0 AND lower bound of its 90 % bootstrap interval > 0 |
| G3 | DEV-B | portfolio PF > 1.15 (closed positions across sleeves, after costs) |
| G4 | DEV-A+B | portfolio mean daily return > 0 with p < 0.05 (stationary block bootstrap, same block length; 10,000 resamples, H0 mean = 0 by recentring) |
| info | DEV-A+B | per-sleeve Holm-adjusted p-values (not a gate) |
| H1 | HOLDOUT | EV per attempt point estimate > 0 |
| H2 | HOLDOUT | portfolio PF > 1.10 |
| H3 | HOLDOUT | annualised return and max DD inside the 5-95 % band of DEV bootstrap windows of the same length |

Fail any → shelve. **Rescue (at most one, declared before running):** a single change to portfolio construction
only. [D2] Pre-declared now (recommended): replace equal-risk-per-sleeve with inverse-volatility weights of sleeve
returns (60-day lookback). No changes to sleeve rules, the sleeve set or gates.

## 10. Honest probability [E]

**About 5 %** that the headline portfolio passes every gate. Reasons:
- G1 (beat a zero-edge portfolio by 15 points of two-phase pass rate) needs a Sharpe of roughly 1+ over DEV-B;
  published Sharpe of these sleeves is 0.3-0.8 each before CFD costs [E].
- Index financing at ~9-11 %/yr long removes most of C3/C4's equity premium; FX markup ~1.1 %/yr per side halves
  carry [E from current quotes].
- DEV-B is only 2 years (2020-2021): wide sampling error.
- Every related single-market test here failed (trend c4B, RSI2 c11/c13) [F].

## 11. Build plan (after approval)

Phase 1 (TDD, one at a time): NY-17 D1 builder for FX/WTI (reuse `scripts/build_d1_cache.py` pattern) → rates
loader → C1 → C2 → C3 → C4 → X1 → X2 → portfolio sizer → FTMO simulator. Each sleeve: independent
re-implementation + hand-check table of ≥ 10 trades, MATCH before any result. Reuse from `ensemble-h1-cycle4`:
`risk/ftmo_rules.py`, `risk/daily_guard.py`, `risk/sizing.py`, `backtest/fills.py`, `setups/rsi2_*`,
`setups/tsm_*`, `validation/*`.
Phase 2: baseline first → per-sleeve stats → correlation → portfolio → Monte Carlo on DEV-A → choose r →
DEV-B → G1-G4.
Phase 3: commit the frozen spec (hash recorded here) → open the holdout once → H1-H3 → verdict.

## Phase 0 decisions (user, 2026-12-03)

- **D0 fee:** user deferred the fee. EV uses an **assumed fee of $170** [A] and every EV is also reported as
  E[payout] and as the **break-even fee** F* = E[payout] / (1 − P(≥ 1 payout)) (fee refunded with the first reward).
- **D1:** **Swing** account. Margin check at 1:30: report the maximum gross notional / equity per day (all
  instruments) at the highest grid setting; flag any day above 30× [A: per-instrument Swing leverage for indices
  and WTI not found; 30× used for all].
- **D2 rescue (declared, construction only):** drawdown throttle — when equity is more than 4 % below its
  high-water mark, halve the risk unit r; restore full r at a new high-water mark. Run only if a gate fails, once.
- **D3:** FX commission $5 per 100,000 base units round trip; indices and WTI $0. The 2× cost stress applies.
- Index financing modelled historically (above). WTI stays at the conservative flat model.
- Sleeves C1-C4 (headline) and X1-X2 (add-ons) and the §4 dates approved.

## Implementation clarifications (fixed before any result)

- **Risk unit:** each sleeve has budget B = 4r; each position in sleeve s uses B / N_s, N_s = the sleeve's maximum
  number of simultaneous positions (C1 4, C2 4, C3 3, C4 4, X1 12, X2 3). Position notional = (B / N_s) × equity
  / (2 σ_daily). Size is set at entry and held (no daily resizing); the 3 % open-risk cap scales the new position.
- **FTMO day:** the NY-17:00 session is used as the FTMO day [A: Prague midnight = 18:00 NY except in US/EU DST
  mismatch weeks; fills happen at 18:30 NY, after both].
- **Daily-loss base in the bootstrap:** start-of-day equity stands in for start-of-day balance [A: records lose
  continuity when resampled]; the historical (non-bootstrapped) simulation uses the true balance.
- **Target and rewards:** on reaching the target (with ≥ 4 trading days) the path closes at that close, no extra
  cost [A]. Funded rewards: payout = 80 % × (equity − $10,000) when ≥ $20, then the account resets to $10,000.
- Spread at entry/exit = the M1 bid/ask at 18:30 NY; stressed costs add 1 tick per side (FX 0.00001 / JPY 0.001,
  indices 0.01, WTI 0.001).

## Decisions needed (answered above)

- **[D0]** Fee for the $10k 2-Step challenge you will buy (and currency).
- **[D1]** Funded account type: Swing (recommended) or Standard with Friday-flat.
- **[D2]** Rescue test: inverse-volatility sleeve weights (recommended), or another single construction change.
- **[D3]** Commission assumption FX $5 per lot round trip, indices/WTI $0 — accept, or give the FTMO spec values.
- Approve the sleeve set (C1-C4 headline, X1-X2 contaminated add-ons) and the dates in §4.
