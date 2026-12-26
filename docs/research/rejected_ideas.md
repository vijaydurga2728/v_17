# Rejected ideas

Ideas that did not clear the entry bar in `.claude/skills/new-cycle/SKILL.md` and were not pre-registered.

- The bar (owner decision, 2026-12-26): net edge per trade above zero, and an estimated chance of passing every gate
  of at least 20%.
- Every entry here was screened by arithmetic alone, from the source's published figures and the cost assumptions.
  No project price data was opened and no return was computed. That is why these ideas are not trials and have no
  row in `docs/research/trial_log.csv`.
- If any return was looked at for an idea, it does not belong here. Log it as a trial.
- An entry is not a closed line of research. The idea may come back with a new written hypothesis or new figures;
  add a new entry or pre-register it, and leave the old entry as it is.

## Entry format

```markdown
## YYYY-MM-DD: <idea in one line>

- Source: <author, title, date, link>
- Gross edge per trade: <value, and the period of the source it comes from>
- Round-trip cost: <spread, slippage, commission, financing; measured or placeholder>
- Net edge per trade: <price units and R>
- Expected trades: <N in the development period>
- Expected daily t-stat: <t>, against a required <t_req> at <k> trials
- Evidence against: <decay, source's own costs, how the rule was chosen>
- Estimated chance of passing every gate: <x%>
- Reason rejected: <net edge <= 0 | estimate under 20% | both>
```

## Entries

None yet.
