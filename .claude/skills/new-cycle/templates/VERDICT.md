# Cycle NN verdict: <PASSED DEV GATE | FAILED, shelved | STOPPED>

Date: YYYY-MM-DD. Rules: `docs/superpowers/specs/<file>` (commit `<hash>`, frozen before any code).
<k> variants, <n> runs, <rescue test used or not>.

## What was tested

<Rule in two sentences. Market, period, costs with "measured" or "placeholder" on each figure, definition of 1R.>

## Verification

- Main program `<path>`; <n> unit tests pass.
- Second program `<path>`, written by a separate agent from the pre-registration only: <MATCH on all N trades |
  MISMATCH, with detail> (`compare.json`).
- Hand-check table: `handcheck.md`.
- The gates were run <once> (`gates.json`).

## Result

<N> trades (<per year or fold>). Profit factor <x>. Mean <x>R. Total <x>R. Win rate <x>%.

| Gate | Needed | Got | Result |
|---|---|---|---|
| G1 | | | |

Reported without a gate
- <Before costs, per year, per weekday, extremes.>

## Reading

<What the numbers say, in plain words. No "nearly".>

## Decision

<Shelved / stopped / demo forward test. What joins the closed list. What second versions were not run. Whether the
holdout was opened. Whether `GATE_PASSED` was written.>

## Not verified

- <Costs, source figures, data substitutions, any disclosed holdout touch.>
