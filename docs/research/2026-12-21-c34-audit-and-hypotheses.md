# Cycle 34 — Stage 1 audit and Stage 2 hypotheses

Date: 2026-12-21. Read-only. No signal was computed and no data was examined for returns.

## Stage 1 — What we know

### Repository
- Pipeline: M1 data -> structure -> setups -> backtest -> gate -> live unlock (`data/state/GATE_PASSED`,
  absent). MT5 execution exists but stays locked.
- 33 cycles, 0 passes. Inventory: `docs/research/2026-12-21-data-and-strategy-inventory.md`.
- Verification standard that works: pre-registration commit, unit tests on hand-made bars, independent
  re-implementation matched trade for trade, hand-check table, then results (c33 reached it in one day).

### What 33 failures teach
1. Every family tested was public, price-only, and daily or intraday on liquid CFDs. After FTMO costs,
   such rules land at PF 0.8-1.05. Gross edges of public rules are smaller than our cost per trade.
2. Cost per trade is the binding constraint. Round-trip cost: about 1.2 points on US500 (0.6 spread
   + 2 x 0.3 slippage), about 1.8-2.4 pips on FX majors including commission. Any edge must be several
   times this per trade.
3. The edge-maths note: FTMO itself needs only +0.05 to +0.10R per trade, but proving that needs 800 to
   3,100 trades. Proof, not the FTMO bar, is the hard part.
4. Long-only index results are inflated by upward drift. Nulls must be long-only random timing.

### Holdout contamination audit
The 2024-01-01+ convention is **not pristine** for US indices:
- c31 (VIX filter) and c32 (ICT-NT) ran US500 to the last bar (2026-10), with no holdout.
- c29 (DE40) used 2021-2026 in full. c11 opened a 2025+ holdout on SPX/US30; c4B opened the NAS100
  holdout.
- FX 2024+ was opened in earlier RSI2/IBS FX cycles (c12, c16) and the c30 pairs run.

So 2024-2026 has been **seen**, though never for the signals proposed below. Choosing a hypothesis after
looking at those years can leak information. Treatment for cycle 34:
- 2024-01-01 onward is a "used-but-not-for-this-signal" holdout. It is weaker evidence than a true holdout,
  and is reported as such.
- The only **genuinely unseen** evidence is forward data after the pre-registration date. A pass on the
  historical gates therefore leads to forward paper trading (CLAUDE.md: 60 days), never directly to money.

### Data suitability (verified this session)
- US index M1 data is valid overnight only from 2018-04-12. Overnight hypotheses therefore have about
  5.7 dev years (2018-04 to 2023-12) and about 2.8 holdout years.
- FX M1 data: EURUSD from 2010, GBPUSD from 2014, USDJPY/AUDUSD from 2015. No M1 data for NZDUSD,
  USDCAD, USDCHF.
- Economic calendar file covers only 2021-2024. Event studies before 2021 would need official schedules.
- Prices are vendor mid or bid/ask, not FTMO's own feed. Costs come from `cost.py` (FTMO dashboard values).
  Swap rates are unknown.

## Stage 2 — Five hypotheses (none tested)

| # | Hypothesis | Economic mechanism | Instrument / window | Dev trades (est.) | Main threat | Verdict |
|---|---|---|---|---|---|---|
| H1 | **Overnight drift at the European open, conditional on prior-day selling** (Boyarchenko, Larsen & Whelan, "The Overnight Drift", NY Fed Staff Report 917 / RFS 2023) | Dealers absorb end-of-day sell imbalances and carry the inventory overnight. When European liquidity arrives they lay it off, and a risk premium accrues in a short window. | US500 and US100, about 02:00-03:30 ET, long only | ~250/yr unconditional; conditional subset ~80-120/yr -> ~450-700 dev | Cost: 1.2 points round trip versus an effect of a few points; possible decay after publication | **Selected** |
| H2 | Month-end FX hedge rebalancing into the London 4pm fix (Melvin & Prins 2015) | Foreign holders of US equities rehedge USD exposure at month end, and the flow is predictable from the month's US equity return. | EURUSD (2010+), GBPUSD, USDJPY, AUDUSD; hours before the month-end fix | 12/yr per pair; ~168 independent events in dev | Too few independent events for the 200-trade gate; 2015 fix-window reform | Rejected: sample |
| H3 | Turn-of-month equity flows (Etula et al. 2020, "Dash for cash") | Institutional cash needs around payment dates cause selling before and buying after the turn of the month. | US500 close to close, days -1 to +3 | ~108 per index in dev | Sample below 200; long-only drift confound | Rejected: sample |
| H4 | Macro-announcement premium: FOMC, CPI, NFP (Savor & Wilson 2013; Lucca & Moench 2015) | Equity risk premium is paid on announcement days for bearing macro risk. | US500, announcement days | ~40/yr | Calendar data only 2021-2024; published decay (pre-FOMC drift faded after 2015) | Rejected: data and decay |
| H5 | VIX-conditioned short-horizon FX liquidity-provision reversal (Nagel 2012) | Liquidity providers earn more when volatility is high, and prices overshoot then revert. | FX majors M1-M5 | Thousands | Retail spread exceeds the liquidity-provision profit; close to the reversal family already closed | Rejected: cost, closed-family risk |

### Why H1
- **Not a closed family.** Gap fade and gap continuation trade the reaction after the RTH open. H1 holds
  only during a pre-open window and never trades the gap reaction. No RSI, IBS, pivot, ICT, ORB, pairs or
  trend rule is involved.
- **A specific, falsifiable mechanism** (dealer inventory), with a conditional prediction: the drift should
  be larger after selling into the prior close. If the conditional and unconditional windows show the same
  return, the mechanism is wrong.
- **Data fits:** US500/US100 M1 bid/ask overnight is valid from 2018-04-12. The window does not cross the
  17:00 NY rollover, so there is no swap cost.
- **Frequency:** daily, so the sample can reach the hundreds.

### What would kill H1 before any trading rule
1. The window's mean return after costs is not positive in the conditional state.
2. The conditional effect is no larger than the unconditional window (the mechanism fails).
3. The window does not beat long-only random windows of equal length (drift, not edge).
4. The effect comes from one year, or from one of the two indices only.

### Honest prior
About 5%. The mechanism and the peer-reviewed evidence are the strongest of any v17 candidate, but the
published effect is about a few basis points a day, and our round-trip cost is about 2-3 basis points on
US500. The conditional state must at least triple the effect to survive costs.

### Next steps if the owner approves H1
1. Get the paper's exact window, conditioning variable and results. The paper is public as NY Fed Staff
   Report 917. Rules come from the paper, not from memory.
2. Pre-register: window, condition, stop rule (unstated rules go to the owner), the owner's exit ladder or
   a window-end exit, costs, gates, nulls, and the treatment of the contaminated holdout. Commit before any
   run.
3. Build, verify (independent re-implementation, hand check), then report all gates.
4. If H1 fails, the protocol says stop. No second hypothesis is substituted.
