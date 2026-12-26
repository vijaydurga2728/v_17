# Cycle NN pre-registration: <one-line rule>

Date: YYYY-MM-DD. Status: DRAFT, not yet approved. (After approval: "frozen before any code. Owner approved ...".)

## Hypothesis

<What should be true, and compared with what null.>

## Source

<Author, title, date, link. Who read it and how closely. Sample and figures the source reports.>

## Rules the source states

- <Quoted or closely paraphrased. Nothing added.>

## Settings where the source is silent or cannot be followed

| Setting | Value | Decided by |
|---|---|---|
| Stop | | owner |
| Risk unit (1R) | | owner |
| Spread and slippage | | owner |
| Market / substitute instrument | | owner |
| Development period | | owner |

## Evidence against this idea

- <Decay, costs in the source, data-mining risk, power arithmetic done before the run.>
- Net edge per trade after costs: <value in price units and in R> (gross <g>, round-trip cost <c>, financing <f>).
- Expected trades: <N>. Expected daily t-stat: <t>, against a required t-stat of <t_req> at <k> trials.
- Estimated chance of passing every gate: <x%>. Entry bar: at least 20%, and net edge above zero.

## Data and costs

- Prices: <exact paths, columns, years. Both programs read these files and no others.>
- Checks done before this file, without computing any return: <list>.
- Disclosure of any holdout file touched: <none, or what was read>.
- Costs per fill: <formula>. Measured on the FTMO account or placeholder: <which>.

## Test conditions that will not change

- All gates in `docs/RULES.md` and the luck bar in ADR 0010 apply. None is lowered.
- Logged in `docs/research/trial_log.csv` as cNN with <k> variants when this file is committed.
- Count trades first, without looking at profit. Fewer than 200 trades stops the test there.
- A second, separately written program must match every trade before any result is reported.
- Rescue test: <none, or the one theory-grounded rescue, stated now>.
- If it fails: <what joins the closed list; what counts as a second version>.

## Gates (all must pass on the development trades)

| Gate | Condition |
|---|---|
| G1 | At least 200 trades, and at least 30 in every <fold / year> |
| G2 | Profit factor >= 1.30 |
| G3 | Mean R beats <null>, p <= 0.05 |
| G4 | 5th-percentile profit factor > 1.0 over 10,000 resamples |
| G5 | 95th-percentile maximum drawdown <= 16R (8% at 0.5% risk) |
| G6 | At spread x 1.5 and x 2: profit factor >= 1.30 and mean R > 0 |
| G7 | Daily t-stat > max(3.0, luck bar) with this cycle's variant count (ADR 0010) |
| H1 | Holdout <range>, opened once, only if G1 to G7 pass |

- Passing means a demo forward test only. "Profitable" also needs profit factor >= 1.8. This cycle never writes
  `GATE_PASSED`.
- Reported without a gate: <per year, per weekday, before costs, ...>.

## Implementation conventions (fixed before any code)

<Precise enough that two people who never talk produce the same trades: price field, bar selection, time zone,
entry and exit bar, same-bar stop and target (stop wins), tie-breaks, rounding, random seeds and draw order.>

Code
- Main: `src/v17/setups/cNN_<slug>.py`, tests in `tests/unit/test_cNN_<slug>.py`. Second program:
  `scripts/check_cNN_<slug>.py`, written by a separate agent from this file only. Runner:
  `scripts/run_cNN_<slug>.py`, output in `out/cNN/`.
- Trade file columns: <list, with units>.
- Match rule: <which fields exactly, which to what tolerance>.
- The second program is called as `python scripts/check_cNN_<slug>.py <output csv> <options>`.

## Not verified

- <Every cost, source figure, and data property taken on trust.>
