# Cycle 38 verdict: intraday pattern discovery. STOPPED at selection, nothing to validate

Date: 2026-12-26. Pre-registration: `docs/superpowers/specs/2026-12-26-c38-intraday-discovery-prereg.md` (commit 4685a04).
Run: `scripts/run_c38_discovery.py discover`, one run. All 252 patterns: `out/c38/discovery.csv`. Summary:
`out/c38/selection.json`.

## Result

Discovery period 2018-04-16 to 2020-12-31. 7 markets x 6 decision times x 3 conditions x 2 directions = 252 patterns,
78,438 trades in total, 246 to 349 a pattern for all but two. Costs from `cost.py` plus 0.3 pip a side forex commission.
Spreads are placeholders.

**0 of 252 patterns met the selection bar.** Nothing was frozen and the validation period (2021 to 2023) was not run.

| Bar | Condition | Patterns passing |
|---|---|---|
| S1 | At least 150 trades | 250 |
| S2 | Mean R above 0 in each of 2018, 2019, 2020 | 3 |
| S3 | t-stat at least 3.0 | 0 |
| S4 | Mean R above 0 at double spread | 7 |
| S5 | Positive on a sister market | 34 |

- Best t-stat: 1.42 (USDJPY, 09:30, DAY, FOLLOW: 336 trades, mean +0.060R, +0.001R at double spread).
- 15 of 252 patterns had a mean R above 0 after costs. 237 lost.
- Worst t-stat: -7.08. The most negative patterns are forex, where the cost is a large share of the stop.
- With no edge anywhere, the best of 252 would be expected near t = 2.8. The best seen is 1.42, so costs push the whole
  set below zero.

## Verification

- Unit tests `tests/unit/test_c38_discovery.py`: 6 pass.
- No second program was written. The pre-registration asks for it only for a frozen strategy, and none exists. The
  discovery table is therefore from one program and unverified by a second.

## Decision

Stopped under the pre-registration: no pattern qualified, nothing is loosened, no further pattern is tried. The validation
period and the holdout were never loaded. The 90-minute time-exit template with these three conditions joins the closed list.
