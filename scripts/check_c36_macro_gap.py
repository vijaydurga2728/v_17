"""Independent checker for cycle 36 (hourly gap pullback, US100).

Written only from docs/superpowers/specs/2026-12-23-c36-macro-gap-prereg.md and the
conventions it takes from 2026-12-23-c35-ny-ssmt-prereg.md. It shares no code with the
main implementation on purpose. It writes trades and prints counts, never profit.

Usage: python scripts/check_c36_macro_gap.py OUT.csv [--spread-mult 1.0]
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "parquet" / "USATECHIDXUSD" / "1m"
YEARS = range(2018, 2024)  # 2024 onward is a sealed holdout
LOAD_END = pd.Timestamp("2023-12-30", tz="UTC")
FIRST_DAY = "2018-04-16"
LAST_DAY = "2023-12-29"

NS_PER_MIN = 60 * 10**9
MIN_PER_DAY = 24 * 60

# Minutes after New York midnight.
OPEN_0930 = 9 * 60 + 30
CLOSE_1600 = 16 * 60
WINDOWS = [h * 60 + 50 for h in range(9, 15)]

HALF_SPREAD = 0.7
SLIPPAGE = 0.5
STOP_BUFFER = 1.0
MIN_STOP = 24.0
TARGET_MULT = 2.0
SWING_MIN = 30

COLUMNS = [
    "day", "side", "gap_ts", "entry_ts", "exit_ts", "reason",
    "entry", "stop", "target", "r",
]


def load_bars() -> pd.DataFrame:
    parts = [
        pd.read_parquet(
            DATA / f"year={y}" / "part-00.parquet",
            columns=["ts", "open", "high", "low", "close"],
        )
        for y in YEARS
    ]
    bars = pd.concat(parts, ignore_index=True)
    bars = bars[bars["ts"] < LOAD_END].sort_values("ts", kind="stable")
    if bars["ts"].duplicated().any():
        raise ValueError("duplicate bar times")
    if bars.isna().any().any():
        raise ValueError("missing values in bars")
    return bars.reset_index(drop=True)


def find_gaps(side, minute, high, low):
    """All gaps of one side, in time order, as (index of bar c, middle)."""
    gaps = []
    for c in range(2, len(minute)):
        a = c - 2
        if minute[a] < OPEN_0930:
            continue
        if minute[a] >= CLOSE_1600:
            break
        if minute[c - 1] != minute[a] + 1 or minute[c] != minute[a] + 2:
            continue
        if side == 1 and low[c] > high[a]:
            gaps.append((c, (high[a] + low[c]) / 2))
        if side == -1 and high[c] < low[a]:
            gaps.append((c, (low[a] + high[c]) / 2))
    return gaps


def first_touch(side, c, middle, high, low):
    """Index of the first bar after c that reaches the middle, or None."""
    for i in range(c + 1, len(low)):
        if side == 1 and low[i] <= middle:
            return i
        if side == -1 and high[i] >= middle:
            return i
    return None


def window_gaps(gaps, minute, w):
    """Gap A (latest before the window), B and C (earliest in and after it)."""
    before = [g for g in gaps if w - 40 <= minute[g[0]] < w]
    inside = [g for g in gaps if w <= minute[g[0]] < w + 20]
    after = [g for g in gaps if w + 20 <= minute[g[0]] < w + 40]
    return before[-1:] + inside[:1] + after[:1]


def find_exit(side, entry_i, stop, target, minute, open_, high, low, close):
    """Return (bar index, raw price, reason)."""
    n = len(minute)
    for i in range(entry_i, n):
        if minute[i] >= CLOSE_1600:
            return i, open_[i], "time"
        if side == 1:
            if low[i] <= stop:
                return i, min(stop, open_[i]), "stop"
            if i > entry_i and high[i] >= target:
                return i, max(target, open_[i]), "target"
        else:
            if high[i] >= stop:
                return i, max(stop, open_[i]), "stop"
            if i > entry_i and low[i] <= target:
                return i, min(target, open_[i]), "target"
    return n - 1, close[n - 1], "close"


def day_trades(day, ts, minute, open_, high, low, close, cost):
    """Trades of one trading day. `minute` counts from New York midnight of the
    day label, so the evening before is negative."""
    at_open = [i for i in range(len(minute)) if minute[i] == OPEN_0930]
    if not at_open:
        return []
    day_open = open_[at_open[0]]
    gaps = {side: find_gaps(side, minute, high, low) for side in (1, -1)}

    trades = []
    last_exit = -1  # bar index of the latest exit
    for w in WINDOWS:
        touches = []
        for side in (1, -1):
            for c, middle in window_gaps(gaps[side], minute, w):
                t = first_touch(side, c, middle, high, low)
                if t is not None and w <= minute[t] < w + 50:
                    # Same bar: buy checks the highest middle first, sell the lowest.
                    touches.append((t, -side * middle, c, side, middle))
        touches.sort()

        for t, _, c, side, middle in touches:
            if t <= last_exit:
                continue
            if side == 1 and not close[t - 1] > day_open:
                continue
            if side == -1 and not close[t - 1] < day_open:
                continue

            swing = [i for i in range(t) if minute[i] >= minute[c] - SWING_MIN]
            if side == 1:
                price = min(middle, open_[t])
                stop = min(low[i] for i in swing) - STOP_BUFFER
            else:
                price = max(middle, open_[t])
                stop = max(high[i] for i in swing) + STOP_BUFFER
            if side * (price - stop) < MIN_STOP:
                continue

            entry = price + side * cost
            risk = side * (entry - stop)
            target = entry + side * TARGET_MULT * risk
            x, raw, reason = find_exit(
                side, t, stop, target, minute, open_, high, low, close
            )
            fill = raw - side * cost
            trades.append({
                "day": day, "side": side, "gap_ts": ts[c], "entry_ts": ts[t],
                "exit_ts": ts[x], "reason": reason, "entry": entry, "stop": stop,
                "target": target, "r": side * (fill - entry) / risk,
            })
            last_exit = x
            break  # one trade per window
    return trades


def run(bars: pd.DataFrame, spread_mult: float = 1.0) -> list[dict]:
    cost = HALF_SPREAD * spread_mult + SLIPPAGE

    flat = (
        (bars["open"] == bars["high"])
        & (bars["high"] == bars["low"])
        & (bars["low"] == bars["close"])
    )
    bars = bars[~flat]

    utc = bars["ts"].dt.tz_convert("UTC").dt.tz_localize(None)
    ts = utc.to_numpy().astype("datetime64[ns]").astype(np.int64)
    wall = bars["ts"].dt.tz_convert("America/New_York").dt.tz_localize(None)
    wall_min = wall.to_numpy().astype("datetime64[ns]").astype(np.int64) // NS_PER_MIN

    # Trading day = calendar date of New York time + 6 hours.
    label = (wall_min + 6 * 60) // MIN_PER_DAY
    minute = wall_min - label * MIN_PER_DAY
    ohlc = [bars[k].to_numpy(dtype=np.float64) for k in ("open", "high", "low", "close")]

    first = int(np.datetime64(FIRST_DAY, "D").astype(np.int64))
    last = int(np.datetime64(LAST_DAY, "D").astype(np.int64))
    trades = []
    for d in range(first, last + 1):
        if (d + 3) % 7 > 4:  # 1970-01-01 was a Thursday; 0 = Monday
            continue
        i, j = np.searchsorted(label, [d, d + 1])
        if i == j:
            continue
        trades += day_trades(
            str(np.datetime64(d, "D")),
            ts[i:j].tolist(),
            minute[i:j].tolist(),
            *[a[i:j].tolist() for a in ohlc],
            cost,
        )
    return trades


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--spread-mult", type=float, default=1.0)
    args = parser.parse_args()

    trades = run(load_bars(), args.spread_mult)
    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(trades)

    print(f"trades: {len(trades)}")
    for year in YEARS:
        print(year, sum(t["day"].startswith(str(year)) for t in trades))


if __name__ == "__main__":
    main()
