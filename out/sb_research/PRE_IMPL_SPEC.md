# ICT Silver Bullet AM — Pre-Implementation Research Specification

Status: **DRAFT for review. No strategy code is written until this is approved.**
Date: 2026-11-30. Benchmark: frozen c22 (`src/v17/setups/c22_silver_bullet.py`), not modified.

---

## 1. Scope and protection of existing work
- New, independent module. c22 is a **read-only benchmark**; it is not reused, edited, or overwritten.
- New code (after approval) lives under `src/v17/setups/sb_am/` and `scripts/sb_am/`.
- Research outputs under `out/sb_research/`. No existing dataset or experiment result is modified.
- Scope: ICT Silver Bullet, **NY AM 10:00–11:00 only**, America/New_York with DST (no hardcoded UTC offset).
- Account model for sizing/risk reporting: FTMO $100k 2-Step, **0.25%/trade**. No live MT5.

## 2. Data coverage audit (read-only, measured 2026-11-30)
Source: `run_c22_silver_bullet.load_m1_symbol` (paired store; EURUSD/USTEC fall back to the `.worktrees/sb-6-engine-gate` bars). Bid/ask M1.

| Instrument | First | Last | M1 rows | dup ts | non-mono | ask<bid | spread p50 / p99 / min |
|---|---|---|---|---|---|---|---|
| EURUSD | 2009-12-31 | 2026-10-16 | 6,283,914 | 0 | 15 | 155 | 0.00004 / 0.00025 / **−0.00001** |
| GBPUSD | 2014-01-01 | 2026-10-16 | 4,784,694 | 0 | 11 | 2 | 0.00009 / 0.00069 / **−0.00010** |
| USA30IDXUSD (US30) | 2014-12-31 | 2026-10-14 | 4,070,140 | 0 | 0 | 47 | 2.86 / 9.36 / **−116.98** |
| USATECHIDXUSD (US100) | 2014-12-31 | 2026-10-14 | 4,070,146 | 0 | 10 | 0 | 1.525 / 3.562 / 0.001 |
| USA500IDXUSD (US500) | 2014-12-31 | 2026-10-14 | 4,070,143 | 0 | 0 | 0 | 0.526 / 1.076 / 0.001 |
| XAUUSD | **2021-01-03** | 2026-11-20 | 2,084,652 | 0 | 0 | 0 | 0.05 / 0.18 / 0.0 |

**10:00–11:00 NY window — weekdays with ≥ 55/60 M1 bars, by year:**

| Year | EURUSD | GBPUSD | US30 | US100 | US500 | XAUUSD |
|---|---|---|---|---|---|---|
| 2015 | 259 | 259 | 261 | 261 | 261 | **0** |
| 2016 | 260 | 260 | 261 | 261 | 261 | **0** |
| 2017 | 259 | 259 | 260 | 260 | 260 | **0** |
| 2018 | 259 | 259 | 261 | 261 | 261 | **0** |
| 2019 | 259 | 259 | 261 | 261 | 261 | **0** |
| 2020 | 260 | 260 | 260 | 260 | 260 | **0** |
| 2021 | 260 | 260 | 258 | 258 | 258 | 258 |
| 2022 | 260 | 260 | 258 | 258 | 258 | 258 |
| 2023 | 259 | 259 | 256 | 256 | 256 | 257 |
| 2024 | 260 | 260 | 259 | 259 | 259 | 259 |
| 2025 | 259 | 259 | 257 | 257 | 257 | 258 |
| 2026 | 206 | 206 | 202 | 202 | 202 | 229 |

### 2.1 Data quality limitations (must carry into every experiment)
- **XAUUSD has no data before 2021.** Gold cannot be in any pre-2021 development or holdout period.
- **Crossed/odd quotes exist:** US30 has a −116.98 min spread and 47 ask<bid bars; EURUSD 155 and GBPUSD 2 ask<bid; non-monotonic rows on EURUSD (15), GBPUSD (11), USTEC (10). The loader sorts and de-dupes, but crossed bars inside a signal window could distort a sweep/FVG. The module must **drop or flag** any bar with ask<bid or non-positive spread before detection, and count how many signals touch such bars.
- **2026 is partial** (indices/FX end mid-Oct, gold mid-Nov). 2026 is not a full year.
- **Provenance:** EURUSD and USTEC come from a different worktree than the other four. Record each source path + a content hash in the run manifest.

## 3. Research baseline (c22-equivalent, re-implemented for parity)
Reproduce exactly, as a regression anchor — no silent changes:
confirmed 2/2 pivots · wick sweep · body/range ≥ 0.60 · range ≥ 1.20×ATR · same-candle displacement+MSS · displacement-associated FVG · proximal FVG entry · SL = swept extreme ± 1.5×spread · fixed 2R · same-bar SL-wins.
**Regression gate:** on the AM slots over 2021–2024, the re-implementation must reproduce c22's ledger trade-for-trade (fill bar, exit bar, reason, R to 1e-9) before any experiment runs. If it does not, stop.

## 4. Experiment matrix (one variable each; all others = baseline)

| ID | Variable | Arm 0 (baseline) | Arm 1 | Arm(s) 2+ |
|---|---|---|---|---|
| A | Sweep | wick penetration | reclaim (close back beyond level) | — |
| B | Displacement / MSS | same candle | separately confirmed (displacement, then a later close-through MSS) | — |
| C | Target | fixed 2R | nearest opposing-liquidity pool (skip if < min RR) | 1.5R, 2.5R, 3R (fixed-R sensitivity) |
| D | Order expiry | hold to 16:30 | cancel unfilled at 11:00 | — |
| E | Liquidity source | confirmed swing pivots | equal-highs/equal-lows cluster | pivots + EQH/EQL |

Rules: each experiment changes only its variable. All arms are logged (Restriction §8: no deleting negative results). No arm is combined with another until each has a standalone result. Arm C-liquidity-target is the c22b rebuild's rule; its prior isolated result (DEV 2021–24: 11 trades, PF 0.85) is on record and will be reproduced, not re-derived.

## 5. Chronological split — the critical decision
The guide proposed 2015–2020 dev / 2021–2023 val / 2024–2026 OOS. **Do not adopt it blindly** (guide §5). Two facts override it:
1. **XAUUSD has no pre-2021 data**, so gold cannot be developed or held out before 2021.
2. **Researcher-seen periods** (look-ahead at the human level): c22 work has already looked at results on **2015–2017** (c22 OOS run), **2021–2024** (c22 DEV), **2025–2026** (c22 HO). The only indices/FX years never looked at are **2018–2020**.

**Recommended split (for review):**
- **Development:** 2015–2017 + 2021–2024 (already seen; fine for building/choosing arms).
- **Validation:** 2025–2026 (seen once; used to pick the single configuration to lock).
- **Final untouched OOS:** **2018–2020**, indices + FX only (never looked at). **XAUUSD excluded from OOS** (no data). Opened exactly once, after the config is frozen and pre-registered.
- Consequence: gold is dev/validation only and never contributes to the clean OOS verdict. Stated as a limitation up front.

This is the honest arrangement given the data. If you prefer the guide's literal split, say so and I will note the contamination it carries.

## 6. Engineering requirements
- Event-driven state machine: `WAIT_SESSION → WAIT_SWEEP → WAIT_DISPLACEMENT → WAIT_MSS → WAIT_FVG → WAIT_FILL → OPEN → CLOSED`, with per-state entry/exit/timeout/invalidation and a transition-reason log. No backward jumps; no retrospective FVG.
- Zero-lookahead enforcement (pivots usable only after right-confirmation; re-use the c22 real-time-replay audit).
- Machine-readable rejection codes: `NO_LIQUIDITY, NO_SWEEP, NO_DISPLACEMENT, NO_MSS, NO_FVG, FVG_INVALIDATED, ENTRY_NOT_FILLED, TARGET_TOO_CLOSE, RISK_LIMIT, BAD_BAR`.
- Realistic bid/ask fills; configurable slippage + commission per instrument.
- Reproducible config + dataset hashes in a per-run manifest.
- Deterministic (seeded) throughout.

### Module layout (created only after approval)
```
src/v17/setups/sb_am/   detectors (liquidity, sweep, displacement, mss, fvg), state_machine, entry, exits
scripts/sb_am/          run_experiment.py, data_audit.py, report.py
tests/unit/sb_am/       one test file per detector + test_no_lookahead + test_benchmark_regression
out/sb_research/        PRE_IMPL_SPEC.md (this), data_audit.csv, experiments/<id>/<arm>/..., manifests
```

## 7. Test plan
- **Detector unit tests** (synthetic bars): liquidity, sweep (both variants), displacement, MSS, FVG boundaries + formation time, entry price, SL.
- **test_no_lookahead:** every field used at time `now` derives from bars with ts ≤ now (mirror-gate audit).
- **test_benchmark_regression:** baseline reproduces the c22 AM ledger exactly (§3).
- **Phase A** detector validation vs hand-checked charts (≥ 10 per detector) before any backtest.
- **Phase B** baseline backtest on one instrument, then expand.
- **Phase C** validation split, then **one** pre-registered OOS open.
- **Phase D** robustness: spread/slippage sensitivity, threshold perturbation, Monte Carlo trade-order, performance after removing best N trades, walk-forward.

## 8. Reporting template (every experiment, every arm)
trade count · win % · PF · expectancy R · max DD (R and %) · longest losing streak · MAE/MFE · monthly + yearly table · per-instrument · per-arm · rejection-reason distribution · cost-sensitivity · parameter stability. Losing and no-trade periods included. Negative results kept.

## 9. Acceptance criteria — pre-registered, frozen before the OOS open
A configuration passes only if, on the **2018–2020 untouched OOS**, it meets all of:
- PF ≥ 1.3
- block-bootstrap p ≤ 0.05 (one-sided, mean R > 0, 10-trade blocks, 10k resamples, seed 0)
- max DD ≤ 16R (= 4.0% at 0.25%/trade; inside FTMO's 10%)
- ≥ 0.2 trades/day across the AM slots
No change to rules after seeing the OOS (Restriction §8). If 0 configs pass, the module is shelved and reported as such.

## 10. Honest expectation (not a gate, stated for transparency)
Per this session's prior evidence — c22 PF 1.00 (2021–24), −23.7R on 2015–2017, 24 exit designs best PF 1.00, liquidity-target rebuild PF 0.85, direction pick 47–49% hit, random-entry parity, and no credible external OOS source ≥ PF 1.3 — I expect this module to also land **PF < 1.3** on the untouched OOS. I will build it cleanly and report whatever it shows, pass or fail, with negatives kept.

## 11. Open decisions for you before implementation
1. **Split:** approve the §5 recommended split (2018–2020 as clean OOS, gold excluded from OOS), or require the guide's literal 2015–2020 dev / 2024–2026 OOS (with its contamination noted)?
2. **Instruments:** all six, or FX + indices only (dropping gold for consistency across periods)?
3. **Experiment order:** run A–E as five standalone single-variable studies on the dev period first, before any validation/OOS? (Recommended: yes.)
4. **Scope of first slice:** build and validate the baseline + experiment A only, review, then proceed? (Recommended: yes — one vertical slice first.)
