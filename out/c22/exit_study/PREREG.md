# c22 exit study — pre-registration

Written 2026-11-27, before any exit-grid outcome was computed. This is c22's single pre-registered
rescue test. Owner decisions taken before writing: trade-rate gate set to >= 0.2/day (0.8/day is
unreachable: exits cannot add trades; existing entries give 0.22/day), partial size 50%,
R = the stop distance actually used.

## Question
Does any exit design applied to the EXISTING c22 entries reach the gates below on DEV 2021-01-01..2024-12-31?

## Data and entries (unchanged)
- Slots: the 6 `CURATED_SLOTS` in `src/v17/setups/c22_silver_bullet.py` (AM XAUUSD, AM EURUSD,
  PM USA30IDXUSD, PM USA500IDXUSD, PM USATECHIDXUSD, PM EURUSD).
- Bars: `run_c22_silver_bullet.load_m1_symbol` (bid/ask M1). Calendar: `load_calendar_blackout_df`.
- Entry generation, filters, fill rule and anchor-cancel rule are copied verbatim from `run_slot_c22`.
- Parity gate on the harness: config TP 2.0R / SL 1.0R / no partial must reproduce the existing DEV
  ledger (228 trades, identical fill bar, exit bar, reason and R). If it does not, the study stops.
- HO (2025-26) is NOT opened or run.

## Exit grid (24 configs)
TP in {0.5, 0.75, 1.0, 1.25, 1.5, 2.0} R  x  SL in {1.0, 0.75} x original stop distance  x  partial {no, yes}.

- R unit = the stop distance used: d_orig = entry - SL_orig (c22 `risk_dist`); d = 1.0*d_orig or 0.75*d_orig.
  SL = entry - side*d, TP = entry + side*TP_R*d.
- Partial = yes: 50% closes at +1R (entry + side*d); the stop on the remaining 50% moves to entry (breakeven).
  When TP <= 1R the partial can never trigger before TP; those configs equal their no-partial twin and
  are still counted in the 24.
- Time exit: the existing c22 session end (16:30 NY, `SESSION_ENDS`) at that bar's close.

## Execution conventions (same as `execute_trade_m1` / `net_r`)
- Exits evaluated from the M1 bar after the fill bar. Longs exit on bid, shorts on ask.
- Bar opens beyond the stop: exit at the open. Stop and target (or partial level) touched in the same
  bar: stop wins.
- Partial: on the bar the +1R level is touched (and the stop is not), close 50% at +1R. The breakeven
  stop and the target apply to the remainder from the NEXT bar (no same-bar re-entry assumptions).
- Costs per leg via `net_r`: slippage on stop and time exits, none on target or partial limit fills;
  the commission is charged once per trade (split pro rata by size across legs).
- Trade R = size-weighted sum of leg R. Win = trade R > 0.

## Metrics (per config)
n, win rate, avg win, avg loss, PF, mean R, Sharpe per trade (mean/sd), max DD in R (cumulative R
ordered by exit time), trades/day = n / 1,044 weekdays in DEV, p_boot.

p_boot: one-sided, H0 mean R <= 0. Circular block bootstrap on the exit-time-ordered R series,
block length 10 trades, 10,000 resamples, seed 0, series centred on its mean;
p = share of resampled means >= observed mean. Bonferroni-adjusted p = min(1, 24 * p).

## Pass gates (all required)
- win rate >= 60%
- PF >= 1.3
- p_boot <= 0.05 / 24 = 0.0021 (Bonferroni over all 24 configs)
- max DD <= 16R (8% at 0.5%/trade)
- trades/day >= 0.2

## Decision rule
- If 0 configs pass: c22 is SHELVED. No further filter or exit test on c22.
- If >= 1 config passes: the best = the passing config with the highest mean R. That is a DEV-only
  result; HO is contaminated; a forward demo is still required before any FTMO money.
- Best config for reporting when none pass: the highest mean R among all 24 (reported, not promoted).

## Other outputs fixed in advance
- MFE/MAE per trade in original R (d_orig), bid/ask-correct (long: bid high/low; short: ask low/high),
  from the bar after the fill to the time-exit bar; plus first-touch order of +0.5/+1/+1.5/+2R vs -1R
  (the original stop price).
- Independent re-implementation of win/PF/DD for the best config: must match to 4 decimals.
- Hand-check of 5 best-config trades against raw M1 bars.
- FTMO Standard $10k Monte Carlo for the best config and for the original config (TP 2 / SL 1 / no partial):
  $50 per R (0.5% of initial balance); pass = +20R before total -20R or a daily -10R (day = NY date of exit);
  10,000 runs, each a random reshuffle of DEV trading days with same-day trades kept together, seed 0;
  runs that exhaust the trades are "unresolved" (not passes).
