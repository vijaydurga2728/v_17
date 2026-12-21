# Cycle 34 VERDICT: STOPPED — measurement limitation

Date: 2026-12-21. Hypothesis H1 (conditional overnight reversal at the European open after negative closing
order imbalance; Boyarchenko, Larsen & Whelan, RFS 2023 / NY Fed SR917; follow-up Liberty Street
Economics, July 2026). Specification: `docs/superpowers/specs/2026-12-21-c34-overnight-drift-spec.md`.
Audit: `docs/research/2026-12-21-c34-audit-and-hypotheses.md`.

## Decision

The owner stopped the cycle (option C) before any signal or return was computed. No backtest was run, so
there is no PF, no trade list and no gate table. Nothing was learned about whether the effect exists in
our instruments.

## Limitation recorded

- The paper's conditioning variable, RSV_close, needs exchange **trades** signed by aggressor side (quote
  rule: trades at the ask are buys, at the bid sells) over 15:15-16:15 ET.
- v17 data cannot supply it:
  - The US500, US30 and US100 data is a Dukascopy-style CFD **quote** feed: no trade prints, prices or
    aggressor flags.
  - `bid_volume` and `ask_volume` are cast to int64 by the loader (`src/v17/data/c6_pipeline.py`). In
    US500 15:15-16:15 ET 2022 (14,997 minutes) every value is 0 or 1, and bid = ask in 97.8% of minutes.
  - US100 has a single unsigned `volume` column.
- A price-based proxy was offered and declined. It would be a different hypothesis, close to the closed
  reversal families.

## Other evidence against the idea (from the sources, not from our data)

- After ES bid-ask costs, the unconditional 2:00-3:00 strategy had Sharpe -0.5 in 2004-2020. The
  conditional strategy had Sharpe 1.1, on an ES spread of about 0.5 bp. Our US500 CFD round trip costs
  about 2.5 bp.
- The 2026 follow-up reports that the unconditional window is flat in 2021-2025, and that the
  imbalance-return link has "broken down", with a much narrower spread between bins.

## What would reopen it

Only a new, owner-approved hypothesis with CME-sourced ES trade data carrying aggressor side for at least
2018-2026, after checking the vendor's cost and licence. Even then the prior is low (see above).

## Status

No `GATE_PASSED`. No MT5 execution. No sealed experiment modified.
