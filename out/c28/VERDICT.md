# Cycle 28 verdict — SHELVE (2026-12-03)

D1 multi-sleeve portfolio (C1 carry+trend, C2 FX momentum, C3 turn-of-month, C4 Faber 10-month SMA; add-ons
X1 TSMOM, X2 RSI2). Pre-registered in `PREREG.md`. The holdout (2022-01-01 → 2026-09-25) was **never loaded**.
Nothing was committed. Freezing the spec only follows a DEV pass.

## Verification (Phase 1, before any result)
- Independent plain-loop re-implementation (`scripts/c28/reference_check.py`): targets of all 6 sleeves are
  identical on every date and instrument (C1 21,896, C2 21,896, C3 9,384, C4 12,512, X1 37,536, X2 9,384 cells, 0 differ).
- Hand-check: 12/12 trades per sleeve MATCH (fill prices, σ, units, gross, commission, financing);
  tables in `out/c28/verify/handcheck_*.csv`.
- Open-risk cap ≤ 3 % on every entry day; 130 scaled entry days are all filled to exactly 3 %.
- Accounting: final equity − (10k + Σ trade P&L) = −1.8e−10.
- FTMO simulator: hand-built rule tests, plus a scalar per-path loop that matches the vectorised simulator on
  2,400 paths. No-lookahead perturbation test passes on 5 cut dates. 36 unit tests pass.

## DEV results (headline, stressed costs +1 tick, worst-case breach, fee $170 assumed, 5,000 paths, seed 20261203)
| r | DEV-A P(breach) wc | DEV-B P(pass both) | baseline (i) | DEV-B EV [90 %] | break-even fee |
|---|---|---|---|---|---|
| 0.25 % | 78.0 % | 12.3 % | 7.2 % | −$114 [−118, −110] | $43 |
| 0.50 % = 0.75 % = 1.00 % (the 3 % cap binds) | 81.9 % | 15.4 % | 7.7 % | −$97 [−102, −92] | $58 |

There is no feasible r: every grid setting has DEV-A worst-case P(breach) above 40 %. Headline DEV-A+B annual
return is −4.3 %, max DD −35.6 %. Per-sleeve DEV-A+B PF: C1 0.20, C2 0.68, C3 0.99, C4 0.70. Holm p = 1.0 for all
4 clean sleeves. Mean pairwise sleeve correlation is 0.11 (the sleeves are uncorrelated, but none has an edge).
The margin check passes: max gross leverage at r = 1 % is 3.8× (limit 30×).

## Rescue D2 (drawdown throttle, run once as declared)
Chosen r = 0.25 %. Gate results:

| Gate | Value | Threshold | Baseline | Result |
|---|---|---|---|---|
| G1 | 0.4 % | 15.2 % | 0.2 % | FAIL |
| G2 | EV −$169, lower 90 % bound −$170 | > 0 | −$170 | FAIL |
| G3 | PF 0.85 | 1.15 | 1.0 | FAIL |
| G4 | mean daily −0.01 %, p = 0.94 | p < 0.05 | 0 | FAIL |

Verdict: **SHELVE**. Do not open the holdout.
