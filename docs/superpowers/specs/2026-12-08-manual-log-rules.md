# Manual demo trading log: rules

Date: 2026-12-08. Status: APPROVED by the user 2026-12-08 and frozen. No trades had been logged at commit time.

## 1. Purpose

Find out whether the user's own hand-traded decisions have an edge, before paying any FTMO fee. Basis:
`docs/research/2026-12-08-ftmo-edge-maths.md` (a real edge of about +0.10 R per trade passes most attempts;
proving it needs hundreds of trades).

## 2. How to log

- Account: MT5 demo, $10,000. Fixed risk $50 per trade (0.5%). Size each position from the stop distance.
- Log: `journal/manual_trades.csv`. Report: `.venv\Scripts\python.exe scripts\manual_log_report.py`.
- **Before** placing the order, write and save the plan columns: id, plan_time (local time, e.g.
  `2026-12-09 09:31`), instrument, setup, direction (`long`/`short`), planned_entry, stop, target,
  risk_usd, reason (one sentence: why this trade).
- After the trade closes, fill entry_time, entry_price, exit_time, exit_price, pnl_usd (the closed result
  from MT5, including spread, commission and swap) and followed_plan (`Y` if entry, stop and target were
  kept as planned, else `N`). notes is optional.
- A trade taken without a saved plan is still logged, with followed_plan `N` and reason `no plan`.
- Every trade counts. No row is deleted. Only typos are corrected, with a note saying so.
- Setup names: at most 5, chosen by the user. A new setup may be added at any time; all trades are pooled
  for the decision.
- FTMO-style limits on the demo: stop trading for the day after a $500 day loss. Keep logging if the
  account falls 10%, but note it.
- Aim for 2-3 trades a day, so 200 trades take about 3-4 months.

## 3. First check at 100 closed trades

- If mean R is 0 or below: **stop**. No FTMO attempt.
- Otherwise continue to 200.

## 4. Decision at 200 closed trades (pooled, all trades)

GO for one FTMO $10k attempt at 0.5% risk only if all hold:

| Rule | Condition |
|---|---|
| D1 | Mean R >= +0.10 |
| D2 | t = mean R / standard error >= 2.0 |
| D3 | followed_plan = `Y` on at least 90% of trades |

- If not met at 200, continue to a hard end at 400 trades or 2027-06-30, whichever comes first, then apply
  the same rules once. If still not met: stop.
- Honest note: with a typical spread of results, D2 at 200 trades needs mean R of about +0.2. Passing at
  400 trades needs about +0.14.

## 5. Limits

- Demo fills can be better than real ones; real slippage would lower R.
- Hand trading drifts: what works in month 1 may change. The pooled rule prevents picking the best period.
- These rules can only be changed before the first trade is logged, or by a written, committed deviation.
