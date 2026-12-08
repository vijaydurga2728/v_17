# Cycle 32: ICT-NT replication on US500, pre-registration

Date: 2026-12-08. Status: APPROVED by the user 2026-12-08 and frozen. No profit or loss run had been made at commit time.
One run, no tuning, no rescue test. The user reopened ICT for this single test (2026-12-08).

## 0. Claim under test and prior evidence

- Source: https://github.com/islero/ICT-NT, commit `14f0251`, MIT licence. `ICTStrategy` (daily bias +
  market structure + daily liquidity pools + multi-timeframe Turtle Soup + 2R target), settings from
  `notebooks/ict_strategy_backtest.ipynb`.
- Claim: ES futures (single contract ESZ5), 2025-01-01 to 2025-10-20, 79 trades, PF 1.34, win rate 35%.
- Problems found before any run:
  - The README says +$4,056; the notebook's saved output for the same 79 trades says +$605.
  - About +0.16 R per trade on 79 trades is about 0.9 standard errors from zero.
  - ESZ5 was a thin back-month contract for most of that period.
  - Nine earlier ICT versions in this project failed (cycles 1, 17-21, 23, 26).
- Prior chance of passing every gate: about 3%.

## 1. Method

- Their code runs **unchanged** inside an isolated virtual environment (Python 3.12, NautilusTrader
  1.221.0, the version they pin). Their 125 unit tests pass there.
- Strategy settings: exactly the notebook's `config` dict, with only the instrument and bar types renamed
  to our instrument. `money_management_type` FIXED_LOT, `fixed_lot` 10 (size does not matter: results are
  measured in R).
- Instrument: a Nautilus `Equity` `US500.SIM`, price increment 0.001, size increment 1, USD; venue `SIM`,
  netting, margin account, starting balance 100,000,000 USD (so no order is ever rejected for margin).
- Bars: 1-minute LAST bars built from our US500 mid prices, (bid + ask) / 2 for open, high, low, close;
  volume = bid_volume + ask_volume, minimum 1. Bar timestamp = minute open + 1 minute (bar close).
- Their code uses no session times or time zones, so no conversion is needed.

## 2. Data

- `data/bars_m1_paired/USA500IDXUSD`, from 2018-04-12 (index CFD overnight quotes before that date are filler,
  see project notes) to the last bar (about 2026-10-14).
- Dropped: flat filler bars (bid open = high = low = close and both volumes 0). Count reported.
- The engine starts at 2018-03-12 for warm-up; trades opened before 2018-04-12 are discarded.

## 3. Trades, costs and R

- A trade = one position from the engine's positions report. Entry = average open fill price; exit =
  average close fill price; side from the position.
- Initial stop = trigger price of the first `STOP_LOSS` order submitted with the entry.
  R distance = |entry - initial stop|. Trades with R distance <= 0 are counted and excluded.
- Costs added after the run, in points: entry and exit each pay half the recorded spread (ask - bid) of
  their fill minute, plus slippage. Base slippage 0.25 points per side; stress: spread x 2, slippage 0.5.
- R = (side x (exit - entry) - costs) / R distance.

## 4. Gates (all must pass)

| Gate | Condition |
|---|---|
| G1 | Base PF >= 1.30 |
| G2 | At least 200 trades |
| G3 | Mean R beats random direction, p <= 0.0016 (0.05 divided by 32 cycles) |
| G4 | Stress PF >= 1.15 |
| G5 | Positive total R in at least 5 of the 7 full years 2019-2025 |
| G6 | Base max drawdown <= 30 R (on closed trades in exit order) |

- Target: their entry rule sets target = signal-bar close +/- 2 x |signal-bar close - stop|, where the signal
  bar is the last bar closed when the entry order was submitted. Target distance = |target - entry fill|.
- G3 null: for every trade, keep entry minute, entry price, R distance and target distance; choose the
  direction at random; exit at the
  first 1-minute mid bar touching stop or target (stop first if both), at the stop or target price; same
  costs. 10,000 repetitions, seed 20261208. p = (1 + count of random means >= real mean) / (1 + 10,000).
- Check of that simulator: run with the real directions; it must give the same exit minute (within 1 minute)
  as the engine for at least 90% of trades. If not, G3 is reported but marked "simulator mismatch" and the
  cycle cannot pass.
- Reported only: their period 2025-01-01 to 2025-10-20; long and short separately; exit reasons; trades per
  year; filler bars dropped.

## 5. Verification before any result is shown

- Determinism: two full runs give identical trade lists.
- 20 trades checked by hand against raw bars: a daily high or low was taken before entry, the stop sits
  beyond the sweep extreme plus 4 points, the target is about 2R, and fills match the bars.
- An independent re-implementation is not feasible (about 3,000 lines of rules); the simulator check in
  section 4 and the hand check replace it. This is weaker verification than cycles 29-31.

## 6. Decision

- Any gate fails: ICT-NT is rejected and ICT is closed again.
- All pass: demo forward test only, under new frozen kill rules. No real money.

## 7. Known limits

- US500 cash CFD, not ES futures: same index, small basis and session differences.
- Our mid bars replace their LAST trade bars; their engine fills market orders on bar data its own way.
- Costs are added after the run, so the strategy cannot react to them.
