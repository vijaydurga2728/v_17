# ADR 0010: Trial log and luck-bar gate

**Date:** 2026-12-23
**Status:** Accepted (owner approved 2026-12-23)

## Context

The project has tested hundreds of variants. The best of many worthless ideas looks good by luck alone. Existing
luck tests judge one cycle at a time and ignore everything tried before it.

## Decision

1. `docs/research/trial_log.csv` holds one row per cycle, with the number of variants tried.
2. `v17 validate` gets one extra requirement: OOS daily t-stat > `max(3.0, luck_bar(trials))`.
   `luck_bar(n)` is the expected best t-stat among n independent ideas with no edge (Bailey, Borwein,
   Lopez de Prado and Zhu, 2014). Code: `src/v17/validation/luck_bar.py`.
3. The t-stat uses net R summed per exit day (`daily_t_stat`), so related trades on one day count once.
4. `v17 validate` needs `--cycle cNN`. It fails, and revokes any `GATE_PASSED` file, if that cycle is not logged.
5. All existing gates stay unchanged. This one can only make a pass harder.

## Counting rules

- One variant = one rule setting on one market, or on one pooled set of markets, whose result was looked at.
- Tuning settings, rescue tests and report-only variants count. Cost-stress reruns and dev/holdout splits of the
  same rule do not.
- A cycle with no P&L run counts 0.
- Log the planned count at pre-registration, before any run. Raise it if more variants are run. Never lower it.
- `evidence`: `exact` = counted from result files or a spec; `minimum` = more may have been run; `estimate` =
  run count not recovered.

## Consequences

- c1 to c34 total 379 variants, so `luck_bar` is about 2.97 and the 3.0 floor applies. A few dozen more variants
  push the bar above 3.0.
- The formula assumes independent ideas. Many of ours are related, which makes the bar stricter than needed. The
  `minimum` rows push the other way.
- No runner writes `oos_t_stat` yet, just as none writes the other `oos_*` metrics. A missing value fails the gate.
  The next cycle's runner must compute it with `daily_t_stat`.
- `docs/RULES.md` is frozen and was not edited. Adding this as rule R53 is the owner's change to make.
