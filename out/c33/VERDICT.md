# Cycle 33 VERDICT: SHELVED

Date: 2026-12-21. Strategy: pivot support and resistance, Kakushadze & Serur (2018) section 3.14.
Pre-registration: `docs/superpowers/specs/2026-12-21-c33-pivot-prereg.md` (frozen `7427770`, conventions
`d23e66e`). Run id: `out/c33/dev_base` (stress: `out/c33/dev_spread1.5`, `out/c33/dev_spread2`).

## Verification (done before any result was computed)

- 15 unit tests on hand-made bars pass. Full suite: 893 passed, 2 skipped, 1 xfailed.
- Independent re-implementation (`scripts/check_c33_pivot.py`, per-bar loop, no shared code):
  **MATCH** on all 13,528 dev trades: side, entry time, exit time, exit reason, fill count, and R
  (max difference 0.0). `out/c33/dev_base/compare.json`.
- Determinism: a second run gave byte-identical trade files.
- Hand-check table of 12 trades with raw bars: `out/c33/dev_base/handcheck.md`. Pivot, entry, stop, exit
  and R were recomputed by hand for each; all agree.
- Null precompute check: every real trade's R equals its re-simulated R for its real side.

## Costs used

`cost.py` FTMO spreads (US500 0.6, US100 1.4, US30 2.0 points; EURUSD 0.6, GBPUSD 1.2, USDJPY 1.2,
AUDUSD 0.8 pips). Slippage per fill 0.3 (US100, US30: 0.5). FX commission $6 per lot round trip.
Swap: **placeholder** 0.02R per night (0.04R in stress runs); no real FTMO swap rates were supplied.

## Dev gates (7 symbols pooled; indices 2018-04-16 to 2023-12-29, FX 2010/2014/2015 to 2023-12-29)

| Gate | Value | Threshold | Result |
|---|---|---|---|
| G1 trades | 13,528; fewest in a year 228 (2012) | >= 200, >= 30 per year | pass |
| G2 PF | 0.907 | >= 1.30 | **fail** |
| G3 mean R vs side-shuffled null | -0.034R vs null -0.060R, p 0.0005 | p <= 0.05 | pass (see note) |
| G4 bootstrap PF 5th percentile | 0.880 | > 1.0 | **fail** |
| G5 drawdown 95th percentile | 654R (actual max 489R) | <= 16R | **fail** |
| G6 spread x1.5 | PF 0.863, mean -0.051R | PF >= 1.30, mean > 0 | **fail** |
| G6 spread x2 | PF 0.840, mean -0.060R | PF >= 1.30, mean > 0 | **fail** |

Note on G3: the strategy loses money (-0.034R per trade). It only loses less than trading the same
entries on the wrong side. That is not an edge. Passing G3 alone means nothing when G2, G4 and G6 fail.

Reported only: per symbol, 6 of 7 lose (US30 PF 1.08, +0.027R on 1,299 trades; not a pass and not to be
picked out afterwards). Longs -0.022R (7,073), shorts -0.047R (6,455). Exits: paper 7,566, stop 3,919,
reverse 2,039, period end 3, breakeven 1.

## What was tried

One configuration, as pre-registered. No variants. Number of strategies tested from the book: 1 of 95
screened (`out/c33/screen.md`).

## Decision

- Edge gates G2, G4 and G6 fail. The pre-registered rescue test (volatility targeting) is allowed only when
  G5 is the only failure, so **no rescue test is run**.
- **Shelved.** Pivot support/resistance joins the closed lines.
- The holdout (2024-01-01 onward) was **not opened**.
- No `GATE_PASSED` file. No live or demo trading.
