---
paths:
  - "src/v17/data/**"
  - "src/v17/setups/**"
  - "src/v17/backtest/**"
  - "scripts/run_c*"
  - "scripts/check_c*"
  - "docs/superpowers/specs/**"
  - "data/**"
---

# Data traps (each has already caused a wrong result)

1. **Fake overnight index prices before 2018-04-12.** NAS100/SPX/US30 feeds repeat
   the last price ~16:15 to 02:00 NY. Any feature using overnight index prices
   (Asian range, overnight H1/H4 structure, 17:00 daily H/L, 18:00 gaps) must start
   2018-04-12 or later. RTH-only and close-only features may use earlier data.
2. **Daily bar convention.** UTC dailies include Sunday stubs. MT5 brokers use NY
   17:00 closes. Backtest and live must use the same convention.
3. **Check session times on any new symbol.** DE40/XAU had a timezone bug (cycle 29).
4. **Some spreads in `cost.py` are placeholders.** Verify against the real FTMO
   account before trusting any result.
5. **Holdout partitions are sacred.** Open a holdout once, after the dev gate
   passes, never to tune.
6. **US30 paired file: ask is stuck 2020-03-10 to 2020-03-31.** The mid is wrong by
   up to 16%. Drop those dates or use bid.
