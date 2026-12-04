# RSI2 forward paper test: kill rules

**Status:** APPROVED as written by the user on 2026-12-04, and frozen.
Written before the missed bars after 2026-11-18 were replayed. Approved after the replay results were seen.
SHA-256 of the proposed version, taken before the replay:
`b5802561c752bd17552f53651ef5de266a4fdbc15ed19a36677449019689cc4e`

Adds to `2026-11-17-c14-forward-paper-test.md`. The strategy, markets, costs, success rule and money rule
in that file are unchanged.

## How R is counted

- One R = 1% of the signal-day close (the engine's `r_dist`). The strategy has no stop, so a trade can lose
  more than 1R.
- Both markets are combined into one trade list.
- Drawdown = fall from the highest running total of R. The running total is closed trades in exit-date order,
  plus open trades marked at the latest closed bar. It is checked after each poll.

## Decisions

| # | Condition | Decision |
|---|---|---|
| K1 | Drawdown reaches 15R, at any trade count | Retire. At 0.5% risk this is about 7.5% of the account, near FTMO's 10% maximum loss. |
| K2 | 30 closed trades: average R <= 0 | Retire. |
| K3 | 30 closed trades: average R not above random buying over the same period | Retire. |
| K4 | Fewer than 30 closed trades by 2028-05-31 | Retire: the evidence arrives too slowly to use. |
| P1 | 30 closed trades, K2 and K3 not triggered, K1 never triggered | Pass. This permits a separate FTMO risk-sizing check. It does not permit paying a fee by itself. |
| - | Anything else | Keep collecting. Change nothing. |

## Fixed behaviour

- No change to entry, exit, markets, costs or these limits during the test. A change starts a new test with a
  trade count of zero.
- No second chance after K1 to K4: no added filter, no parameter retune.
- Missed days are replayed by the engine (demo ADR 001) and their trades count. The rules are mechanical, so a
  late poll gives the same trades. Each poll's UTC time is stored in `equity_curve.jsonl`.
- If a gap is ever longer than the 400 daily bars the poll loads, the test is invalid.

## Routine

Once per trading day, with MT5 open and logged in to the demo account (manual, no scheduled task):

```
cd c:\personal\v_17
.venv\Scripts\python.exe scripts\demo_poll_mt5.py
```

## Not built yet

The random-buying comparison (K3) and the running drawdown (K1) have no script. They must be computed before
any decision.
