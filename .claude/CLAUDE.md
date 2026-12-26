# CLAUDE.md — v17

<!-- Target under 200 lines. This file is context. .claude/hooks/guard.py does the blocking. -->

## Project

v17 is a local Python trading-strategy research lab plus an MT5 execution layer.
Goal: pass an FTMO $10k challenge. Windows laptop beside the MT5 terminal, no VPS.

**STATUS: no strategy has passed the validation gate.** `docs/research/trial_log.csv` lists every cycle.
There is no `data/state/GATE_PASSED` file. Do not trade live. Do not imply any
strategy is working, profitable, or close to passing.

The open problem is finding a cost-surviving edge. It is not a coding problem.

## Commands (PowerShell)

| Task | Command |
| --- | --- |
| Install | `.venv\Scripts\pip install -e ".[dev]"` |
| Tests | `.venv\Scripts\python.exe -m pytest` |
| Integration tests | `.venv\Scripts\python.exe -m pytest -m integration` |
| CLI | `.venv\Scripts\v17 --help` |
| MT5 diagnosis | `.venv\Scripts\python.exe scripts\diag_mt5.py` |

CLI verbs: `ingest`, `ingest-calendar`, `backtest`, `walkforward`, `montecarlo`,
`validate`, `paper`, `live`, `report`, `kill`. Most research runs through
`scripts/run_cNN_*.py` instead.

Python 3.11+. Tools: `ruff`, `black`, `mypy`. Load `.env` with
`load_dotenv(path, override=True)` — Windows has stale user-scope MT5 vars that
silently win otherwise.

## Architecture

M1 Data -> M2 Structure -> M3 Setups -> M5 Backtest -> M6 Gate -> [LIVE UNLOCK]
M4 Risk feeds M5 and M8. M7 MT5 Gateway -> M8 Live Runner. M9 Observability. M10 CLI.

Enforced design rules:

- M1-M6 are pure and deterministic. Side effects only in M7, M8, M9.
- Dependencies injected: clock, config, logger, data source, gateway.
- **No `datetime.now()` outside `v17.common.clock`.**
- UTC everywhere in storage. Convert to NY/London only at display and scheduling.
- MT5 calls run on one dedicated thread with a command queue. The `MetaTrader5`
  package is not thread-safe.
- Live unlock is a file: `data/state/GATE_PASSED`, written only by `v17 validate`.
  `data/state/KILL` stops new entries.

## Data traps

Full list: `.claude/rules/data-traps.md`. It loads when you touch data, setups,
backtest code, cycle scripts or specs. Two that apply everywhere:

- No overnight index-price feature before 2018-04-12 (the feed is filler).
- Holdout partitions are sacred. Open once, after the dev gate passes, never to tune.

## Research protocol (for every strategy)

1. **Pre-register** in `docs/superpowers/specs/` and commit it **before any run**.
   Lock: source, every rule, every parameter, data range, costs, gates, and what
   "shelve" means. If the source leaves a rule unstated (e.g. stop placement),
   ask the owner. Do not invent it.
2. Commit implementation conventions before the run.
3. Code with unit tests on hand-made fixtures.
4. **Independent re-implementation** (separate script) must match trade-for-trade
   on real data.
5. Hand-check table of a few trades the owner can read.
6. **Only then report results**, with run id, costs, and spread assumptions.
7. **One rescue test maximum**, pre-registered and theory-grounded. If it fails,
   shelve. No second filter.
8. Shelve means stop. Write `out/cNN/VERDICT.md`.

Do not report results before step 4 has matched. Reporting early has already
destroyed trust on this project once.

## Gates (summary; full set in `docs/RULES.md`, 52 rules)

- No lookahead in signals or fills. Entry at next bar open. Same-bar stop and
  target: the stop wins. Live/backtest parity.
- Sample: >= 200 OOS trades, >= 30 per fold.
- Edge: OOS PF >= 1.8 for "profitable" (Tier 1 gate ~PF >= 1.3). Monte Carlo
  5th-percentile PF > 1.0. 95th-percentile drawdown <= 8%.
- Luck bar (ADR 0010): OOS daily t-stat > `max(3.0, luck_bar(trials))`. Log every cycle and its
  planned variant count in `docs/research/trial_log.csv` at pre-registration. Counts never go down.
- Luck test: permutation or random-entry. **Use mean R as the main statistic** —
  PF is inflated by drift in trending indices.
- Costs: real broker spread, >= 0.3 pip slippage per side, commission where it
  applies. Must still pass with spreads raised 50% and 100%.
- Pre-live: 60 days paper on the same account type, then one week dry-run against
  real MT5 with >= 95% signal match.

## FTMO constraints

Constants live in exactly one file: `src/v17/risk/ftmo_rules.py`. **Re-check them
against ftmo.com before any live use** — do not trust values quoted in chat or docs.

$10k Standard, 0.5% risk per trade ($50). Budget for 1-2 attempts only.
Prefer index CFDs (US100, US500, US30) — $0 commission. FX majors ~$6/lot round trip.
Target ~1 trade/day/instrument so the consistency rule is easy to meet.

## Never

- Never send live orders without a `GATE_PASSED` file written by `v17 validate`.
- Never lower a threshold, narrow a test window, or weaken a test to get a pass.
- Never tune on holdout data.
- Never reopen a shelved strategy without a new, written, owner-approved hypothesis.
- Never commit or log credentials. `.env` only.
- Never claim "profitable" without a run id, costs, and the full gate.
- Never add "safety" rules the source does not have. A time cap once turned GBPUSD
  wins into -2.45R losses.
- Never copy direction assumptions across asset classes. Indices drift up; FX does not.

## Known traps in this repo

- `scripts/live_ftmo_runner.py` docstring claims a "verified Cycle 22 portfolio".
  **That is false.** Cycle 22 was shelved, 0/24 exit configs passed, best PF 1.00.
  Treat the script as plumbing only.
- Check `git status` before new work. Commit or discard uncommitted work only with
  the owner's approval.
- `out/live_ftmo/state.json` and `economic_calendar.json` are runtime files, not source.
- Repo root has scratch files (`brain_scratch_compare.py`, `diagnostic.py`,
  `scratch/`, `test-output.txt`). Not part of the system.
- Do not create `__init__.py` under `tests/unit/data/calendar/` — it shadows the
  stdlib `calendar`.
- Two MT5 installs can both run `terminal64.exe`. Use `scripts/diag_mt5.py`.
- Avoid creating a `pd.Timestamp` per bar. One runner hit 13 GB RAM. Use vectorized
  nanosecond conversion.

## Closed lines of research

Do not propose these again without a new written hypothesis approved by the owner:
ICT / Silver Bullet / SMC (10 versions failed, cycles 1-3, 17-23, 26, 32),
ORB, gap fade, IBS shorts, daily pairs trading, VIX term-structure exit filters.

RSI(2) passes on 1991-2011 data but decayed 70-85% by 2016-2024. Cycle 14 is in
manual forward paper test: 2 trades, both losses (~-4.45R). Kill rules frozen in
`docs/superpowers/specs/2026-12-04-c14-forward-kill-rules.md`.

## Working style

- Report failures plainly and early. No "nearly profitable" — a strategy either
  passes every gate or it is not profitable.
- If a result looks good, your first job is to find the bug, not to celebrate it.
- State sample size and period with every statistic. A Sharpe with no N is noise.
- When testing N variants, report all N and say how many were tried.
- If I ask for something that contradicts the protocol above, say so and stop.

## References

`docs/SPEC.md` · `docs/ARCHITECTURE.md` · `docs/API.md` · `docs/RULES.md` ·
`docs/decisions/` · `docs/superpowers/specs/` · `out/cNN/VERDICT.md` ·
`docs/research/2026-12-08-ftmo-edge-maths.md` (read before proposing any new cycle)

<!-- .claude/hooks/guard.py has checks for: live trading without GATE_PASSED (rule 1),
     credentials (rule 2), frozen files and published verdicts (rule 3), holdout data
     (rule 4), failing unit tests at stop (rule 5), and cycle run/check scripts without
     a committed pre-registration and trial-log row (rule 6). -->