# Cycle 36: Hourly gap pullback, pre-registration

**Status:** APPROVED by the owner on 2026-12-23 ("yes approved, run the test once") and FROZEN. ICT was closed again earlier that day
(cycle 35); the owner reopened it for this one test only. No code existed and no run had been made when this was committed.

**Source:** the idea of three gaps around xx:50 to xx:10 comes from a post by Mr Rapid Repricing (@RapidRepricing, 2026-12-22).
The post gives no direction, stop, target or market hours. The owner asked for our own rules, so every rule below is ours and
not his. No web source was used for them.

## Hypothesis

When US100 is already moving one way from the 09:30 open and leaves a price gap around the turn of the hour, a pullback into that
gap is a cheaper place to join the move than a random moment on the same side.

## Rules (buy; a sell is the mirror). New York time, 1-minute candles

| # | Rule | Reason |
|---|---|---|
| 1 | Market: US100 only | No commission, and the post uses Nasdaq |
| 2 | Six windows: 09:50, 10:50, 11:50, 12:50, 13:50 and 14:50, each 20 minutes long | The post's windows, inside main market hours |
| 3 | Up gap: the third candle's low is above the first candle's high | Standard definition |
| 4 | Three gaps per window: the last one completed since the previous window ended (since 09:30 for the first window), the first one inside it, and the first one in the 20 minutes after it | The post's model |
| 5 | Only buy up gaps, and only while the last closed candle is above the 09:30 open | The missing direction rule: trade with the day |
| 6 | Buy when price comes back to the middle of a gap, from xx:50 until 50 minutes later. A gap already reached before xx:50 is dropped | Entry at a price known in advance |
| 7 | Stop: 1 point under the lowest price from 30 minutes before the gap completed until entry | Beyond the recent swing, not inside the noise |
| 8 | Skip the trade if the stop is under 24 points away. That gap is then used up | Keeps the 2.4-point cost at 10% of the risk or less |
| 9 | Target: 2 times the risk | Fixed in advance, never tuned |
| 10 | One trade per window and one open trade at a time. Never add to a trade | Removes his averaging down |
| 11 | Close at 16:00 if neither level is hit. Same minute for stop and target: the stop counts | No overnight risk |

## What it needs to work

With a 2R target and costs near 0.1R, it needs about 37% winners. Entries with no skill would win about 33%.

## Evidence against it

- About 128 ICT variants have failed here. Silver Bullet, a gap inside a fixed time window, is the closest: 0 of 66 passed.
- Joining the day's move was also tested without gaps (cycle 10, intraday momentum on NAS100) and was shelved.
- 2018 to 2023 Nasdaq data has been used in many tests, so it is not fresh.
- Honest chance of passing every gate: about 2%. This is a judgement, not a calculation.

## Test

- Data, costs, development and holdout dates, gates G1 to G7 and H1, two-program match and hand-check: the same as cycle 35.
- Random entries for G3: same side, stop size, target size and exits, at a random minute from 09:50 to 15:40 on the same day when
  price is on the same side of the 09:30 open. This tests whether the gap and the time add anything to simply joining the move.
- Logged as c36 with 1 variant. One run, no rescue and no changed settings. Fewer than 200 trades stops it before profit is seen.
- If it fails, ICT and gap entries are closed, including new versions built from other posts.

## Implementation conventions (fixed before any code)

Taken unchanged from `2026-12-23-c35-ny-ssmt-prereg.md`: Nasdaq data files, dropping flat bars, New York time, trading day from 18:00,
weekday labels only, development 2018-04-16 to 2023-12-29, holdout from 2024-01-02 never loaded, cost per fill 0.7 x spread
multiplier + 0.5 points, gates G1, G2, G4 to G7 and H1, seed 20261223 with a new generator per gate. The Dow is not used.

Gaps (up gap for buys; every line is mirrored for sells)
- All prices are mid. A gap is three bars a, b, c whose start minutes are consecutive, a starting at 09:30 or later, with
  low(c) > high(a). Its middle is M = (high(a) + low(c)) / 2. Its time is the start minute of c.
- For a window starting at W, separately for each side: gap A = the latest gap with time in [W-40, W); gap B = the earliest with time in
  [W, W+20); gap C = the earliest with time in [W+20, W+40). Minutes are half open. A day without a 09:30 bar has no trades.
- A gap's touch is the first bar after c, on that day, with low <= M. Only this first touch counts. It can lead to a trade
  only if the touch bar starts in [W, W+50). Whatever the reason a touched gap is not traded, it is used up.

Entry, checked on touches in time order
- No trade if this window already has a trade, or if an earlier trade is still open. A trade counts as open up to and including its
  exit bar.
- No buy unless the close of the bar just before the touch bar is above the open of the 09:30 bar.
- Raw price P = the lower of M and the touch bar's open (sell: the higher).
- Stop X = lowest low of the bars that start from 30 minutes before the gap's time up to the bar before the touch bar, minus 1.0. Bars
  before 09:30 count. No trade if P - X < 24.
- If several gaps on the same side are touched in one bar, the one price reaches first is checked first (buy: highest M).
  If it is skipped, the next is checked.
- Entry E = P + cost. Risk D = E - X. Target T = E + 2 x D. For a sell: E = P - cost, D = X - E, T = E - 2 x D.

Exit
- Entry bar: only the stop can fill, because the target could have traded before the entry.
- Later bars that start before 16:00: stop touched, exit at the worse of X and the bar's open. Otherwise target touched, exit at
  the better of T and the bar's open. The stop is checked first.
- Otherwise the open of the first bar at or after 16:00, or the close of the day's last bar if there is none.
- Every exit pays the cost. R = side x (exit fill - E) / D.

Random entries (G3 and H1)
- Pool for each real trade: every bar of the same day that starts in [09:50, 15:40), except the real entry bar, where the close of the
  bar before is on the same side of the 09:30 open as the trade. Entry is at that bar's open, with the same distance in points from
  P to the stop. The target is again 2 x D, and the exits and costs are the same. An empty pool uses the real trade's own R.
- One repetition draws one entry per real trade and takes the mean R. 10,000 repetitions, p as in cycle 35.

Code
- Main: `src/v17/setups/c36_macro_gap.py`, tests `tests/unit/test_c36_macro_gap.py`. Second program: `scripts/check_c36_macro_gap.py`, by a
  separate agent from the two spec files only. Runner: `scripts/run_c36_macro_gap.py`, output in `out/c36/`.
- Counts only are shown until both programs match on every trade (times, side and reason exactly, prices and R to 1e-9).
