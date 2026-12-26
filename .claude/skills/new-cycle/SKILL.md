---
name: new-cycle
description: Use when the owner proposes a new strategy, hypothesis, paper, or rule set to test in v17, says "new cycle" or "cycle NN", or asks to pre-register, run, verify, or shelve a research cycle. Fire before writing any strategy code or running any backtest.
---

# New research cycle

A cycle is one pre-registered test of one idea. The expected outcome is a failed gate; 42 cycles have failed or
stopped. The job is a verdict the owner can trust, not a pass.

`.claude/CLAUDE.md` holds the protocol and the gates. This skill holds the order of work, the file layout, and the
mistakes already made.

## Order of work (each step gates the next)

1. **Screen.** Read `docs/research/2026-12-08-ftmo-edge-maths.md` and the "Closed lines of research" list. If the idea
   is a closed line or a second version of a shelved cycle, say so and stop unless the owner gives a new written
   hypothesis.
2. **Pre-register.** Next cycle id = last row of `docs/research/trial_log.csv` plus one. Copy
   `templates/prereg.md` to `docs/superpowers/specs/<YYYY-MM-DD>-c<NN>-<slug>-prereg.md` and fill every section.
   Every setting the source does not state goes in the "silent" table and is decided by the owner. Ask; do not invent.
3. **Log and freeze.** Add the row to `docs/research/trial_log.csv` with the planned variant count (outcome
   `PENDING`). Get the owner's approval of the file, then commit the spec and the log row together, before any code.
   The commit needs the owner's go-ahead.
4. **Main program.** `src/v17/setups/c<NN>_<slug>.py`, unit tests on hand-made fixtures in
   `tests/unit/test_c<NN>_<slug>.py`, runner `scripts/run_c<NN>_<slug>.py`, output in `out/c<NN>/`.
5. **Count step.** Print trade counts only. Fewer than the sample gate: stop and write the verdict as STOPPED.
6. **Second program.** Dispatch the `reimplementer` agent with the spec path, the script path
   `scripts/check_c<NN>_<slug>.py`, and the call signature. Give it nothing else: no results, no main-program code,
   no hints about expected counts.
7. **Compare.** Every trade must match on the fields and tolerances the spec names. On a mismatch, find which program
   departs from the spec. If the spec is ambiguous, that is an amendment: write it, get approval, commit, then rerun.
8. **Hand-check table.** A few trades the owner can follow by eye in `out/c<NN>/handcheck.md`.
9. **Gates, once.** Only now are R and profit figures shown.
10. **Verdict.** Copy `templates/VERDICT.md` to `out/c<NN>/VERDICT.md`. Update the trial-log outcome. Add a memory
    entry. If failed: shelved means stop.

## Enforced by the hook

`.claude/hooks/guard.py` rule 6 blocks `python scripts/run_c<NN>_*.py` and `check_c<NN>_*.py` until cycle NN has a
committed, unmodified spec (drafts do not count) and a trial-log row. An amendment must be committed before the next
run. If the hook blocks, the fix is to finish step 3, never to rename the script or call it another way.

## Gotchas (each one has happened here)

- **Results before MATCH.** Reporting early destroyed trust once. No R, PF, or win rate before step 7 passes.
- **Invented rules.** A time cap that the source did not have turned GBPUSD wins into -2.45R losses.
- **Second rescue.** One rescue test, pre-registered as an amendment before it runs. A second filter is a new cycle
  that needs a new hypothesis.
- **Variant count.** Every variant, touch-fill report, and rescue run counts in `trial_log.csv`. Counts never go down.
- **Overnight index data before 2018-04-12** is filler. Any overnight feature starts on or after that date.
- **Daily bars.** UTC dailies have Sunday stubs; MT5 uses 17:00 New York closes. State which one the spec uses.
- **New symbol.** Check session times in the file before trusting any clock rule (DE40/XAU bug, cycle 29).
- **Costs.** Several spreads in `cost.py` are placeholders. Say which cost figures are measured and which are not.
- **Holdout.** Opened once, after every dev gate passes. A coverage check that touches holdout files must be
  disclosed in the spec and may read times and spreads only.
- **US30 ask** is stuck 2020-03-10 to 2020-03-31. Drop those dates or use bid.
- **Luck test statistic.** Mean R, not PF. Index drift inflates PF.
- **Shared code is shared bugs.** The second program must not import `v17`.
- **Memory.** One `pd.Timestamp` per bar took a runner to 13 GB. Convert nanoseconds in vectors.
- **PF near 1.3 looks like a near miss.** It is a fail. Report it as a fail.
