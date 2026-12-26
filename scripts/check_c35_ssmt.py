"""Cycle 35 (New York SSMT): second, independent program.

Written only from docs/superpowers/specs/2026-12-23-c35-ny-ssmt-prereg.md. It shares no code with
the main implementation, so that a trade-for-trade match means something. It prints trade counts
only, never a result.

Usage: python scripts/check_c35_ssmt.py OUT.csv [--spread-mult 1.0]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
YEARS = range(2018, 2024)
LOAD_END = pd.Timestamp("2023-12-30 00:00", tz="UTC")  # 2024 onward is the sealed holdout
FIRST_DAY = "2018-04-16"
LAST_DAY = "2023-12-29"

MINUTE = 60_000_000_000  # nanoseconds
HOUR = 60 * MINUTE
DAY = 24 * HOUR
FIVE = 5 * MINUTE
QUARTER = 90 * MINUTE

T0930 = 9 * HOUR + 30 * MINUTE
T1155 = 11 * HOUR + 55 * MINUTE
T1200 = 12 * HOUR
T1600 = 16 * HOUR
Q3_START = 9 * HOUR
Q4_START = 10 * HOUR + 30 * MINUTE

HALF_SPREAD = 0.7
SLIPPAGE = 0.5
STOP_BUFFER = 1.0

COLUMNS = [
    "day", "side", "signal_ts", "entry_ts", "exit_ts", "reason", "entry", "stop", "target", "r",
]  # fmt: skip

Bars = dict[str, np.ndarray]


def load_nasdaq() -> Bars:
    parts = []
    for year in YEARS:
        path = ROOT / f"data/parquet/USATECHIDXUSD/1m/year={year}/part-00.parquet"
        frame = pd.read_parquet(
            path,
            columns=["ts", "open", "high", "low", "close"],
            filters=[("ts", "<", LOAD_END)],
        )
        parts.append(frame)
    df = pd.concat(parts, ignore_index=True)
    utc = df["ts"].dt.tz_localize(None).to_numpy().astype("datetime64[ns]").astype(np.int64)
    return prepare(utc, *(df[name].to_numpy(float) for name in ("open", "high", "low", "close")))


def load_dow() -> Bars:
    names = [f"{side}_{field}" for side in ("bid", "ask") for field in "ohlc"]
    parts = []
    for year in YEARS:
        path = ROOT / f"data/bars_m1_paired/USA30IDXUSD/year={year}/part-00.parquet"
        frame = pd.read_parquet(
            path, columns=["ts_utc", *names], filters=[("ts_utc", "<", LOAD_END.value)]
        )
        parts.append(frame)
    df = pd.concat(parts, ignore_index=True)
    mids = [((df[f"bid_{f}"] + df[f"ask_{f}"]) / 2).to_numpy(float) for f in "ohlc"]
    return prepare(df["ts_utc"].to_numpy(np.int64), *mids)


def prepare(utc: np.ndarray, o: np.ndarray, h: np.ndarray, low: np.ndarray, c: np.ndarray) -> Bars:
    """Drop flat bars and weekend labels; add the trading day and the New York time of day.

    `label` is the trading day as days since 1970-01-01. `tod` is nanoseconds from midnight of the
    label date, so 18:00 the evening before is -6 hours.
    """
    if not np.all(np.diff(utc) > 0):
        raise ValueError("bar times are not strictly increasing")
    if np.isnan(np.concatenate([o, h, low, c])).any():
        raise ValueError("missing prices")
    index = pd.DatetimeIndex(utc.astype("datetime64[ns]"), tz="UTC").tz_convert("America/New_York")
    ny = index.tz_localize(None).to_numpy().astype("datetime64[ns]").astype(np.int64)
    label = (ny + 6 * HOUR) // DAY
    weekday = (label + 3) % 7  # 1970-01-01 was a Thursday; Monday is 0
    flat = (o == h) & (o == low) & (o == c)
    keep = ~flat & (weekday <= 4)
    bars = {"utc": utc, "tod": ny - label * DAY, "label": label, "o": o, "h": h, "l": low, "c": c}
    return {name: values[keep] for name, values in bars.items()}


def between(day: Bars, start: int, end: int) -> slice:
    """Rows of one day whose bar starts in [start, end)."""
    return slice(*np.searchsorted(day["tod"], [start, end], side="left"))


def build_candles(day: Bars) -> list[tuple[int, float, float, float, float]]:
    """5-minute candles (start, open, high, low, close) that have at least one bar."""
    candles = []
    starts = day["tod"] // FIVE * FIVE
    i = 0
    while i < len(starts):
        end = i
        while end < len(starts) and starts[end] == starts[i]:
            end += 1
        candles.append(
            (
                int(starts[i]),
                float(day["o"][i]),
                float(day["h"][i:end].max()),
                float(day["l"][i:end].min()),
                float(day["c"][end - 1]),
            )
        )
        i = end
    return candles


def cisd_triggers(candles: list, first: int, j: int, side: int) -> bool:
    """True if candle j is the first close through the level of the current trap extreme.

    `first` is the index of the first candle of quarter Q.
    """

    def against(candle: tuple) -> bool:  # falling for a buy, rising for a sell
        return candle[4] < candle[1] if side == 1 else candle[4] > candle[1]

    def through(candle: tuple, level: float) -> bool:
        return candle[4] > level if side == 1 else candle[4] < level

    k = first
    for i in range(first, j + 1):  # ties go to the latest candle
        if side == 1 and candles[i][3] <= candles[k][3]:
            k = i
        if side == -1 and candles[i][2] >= candles[k][2]:
            k = i

    run_end = k if against(candles[k]) else k - 1
    if run_end < 0 or not against(candles[run_end]):
        return False
    run_start = run_end
    while run_start > 0 and against(candles[run_start - 1]):
        run_start -= 1
    level = candles[run_start][1]

    first_allowed = k + 1 if against(candles[k]) else k
    if j < first_allowed or not through(candles[j], level):
        return False
    return not any(through(candles[i], level) for i in range(first_allowed, j))


def find_signal(nq: Bars, dow: Bars, prev_high: float, prev_low: float) -> tuple | None:
    """First signal of the day as (side, end of candle j, trap extreme, target), or None."""
    at_0930 = between(nq, T0930, T0930 + MINUTE)
    if at_0930.start == at_0930.stop:
        return None
    session_open = nq["o"][at_0930.start]

    candles = build_candles(nq)
    for j, (start, _, _, _, close) in enumerate(candles):
        if not T0930 <= start < T1155:
            continue
        end = start + FIVE
        q_start = Q3_START if start < Q4_START else Q4_START

        nq_p, nq_q = between(nq, q_start - QUARTER, q_start), between(nq, q_start, end)
        dow_p, dow_q = between(dow, q_start - QUARTER, q_start), between(dow, q_start, end)
        minutes_p = QUARTER // MINUTE
        minutes_q = (end - q_start) // MINUTE
        enough = True
        for rows, minutes in (
            (nq_p, minutes_p),
            (dow_p, minutes_p),
            (nq_q, minutes_q),
            (dow_q, minutes_q),
        ):
            if (rows.stop - rows.start) * 10 < minutes * 8:
                enough = False
        if not enough:
            continue

        so_far = between(nq, -6 * HOUR, end)
        day_high = nq["h"][so_far].max()
        day_low = nq["l"][so_far].min()
        middle = (max(day_high, prev_high) + min(day_low, prev_low)) / 2
        first = next(i for i, candle in enumerate(candles) if candle[0] >= q_start)

        if close < session_open and close < middle:
            trap = nq["l"][nq_q].min()
            nasdaq_broke = trap < nq["l"][nq_p].min()
            dow_held = dow["l"][dow_q].min() >= dow["l"][dow_p].min()
            if nasdaq_broke and dow_held and cisd_triggers(candles, first, j, 1):
                return 1, end, float(trap), float(day_high)

        if close > session_open and close > middle:
            trap = nq["h"][nq_q].max()
            nasdaq_broke = trap > nq["h"][nq_p].max()
            dow_held = dow["h"][dow_q].max() <= dow["h"][dow_p].max()
            if nasdaq_broke and dow_held and cisd_triggers(candles, first, j, -1):
                return -1, end, float(trap), float(day_low)
    return None


def trade(nq: Bars, signal: tuple, spread_mult: float) -> dict | None:
    side, end, trap, target = signal
    cost = HALF_SPREAD * spread_mult + SLIPPAGE
    stop = trap - STOP_BUFFER if side == 1 else trap + STOP_BUFFER
    tod, o, h, low = nq["tod"], nq["o"], nq["h"], nq["l"]

    e = int(np.searchsorted(tod, end, side="left"))
    if e == len(tod) or tod[e] >= T1200:
        return None
    if not min(stop, target) < o[e] < max(stop, target):
        return None
    entry = o[e] + side * cost

    price = None
    reason = ""
    x = e
    while x < len(tod) and tod[x] < T1600:
        if side == 1:
            if low[x] <= stop:
                price, reason = min(stop, o[x]), "stop"
            elif h[x] >= target:
                price, reason = max(target, o[x]), "target"
        elif h[x] >= stop:
            price, reason = max(stop, o[x]), "stop"
        elif low[x] <= target:
            price, reason = min(target, o[x]), "target"
        if price is not None:
            break
        x += 1
    if price is None:
        if x < len(tod):
            price, reason = o[x], "time"
        else:
            x = len(tod) - 1
            price, reason = nq["c"][x], "close"

    exit_fill = price - side * cost
    risk = side * (entry - stop)
    return {
        "side": side,
        "signal_ts": int(nq["utc"][e] - tod[e] + end),  # same UTC offset all through the session
        "entry_ts": int(nq["utc"][e]),
        "exit_ts": int(nq["utc"][x]),
        "reason": reason,
        "entry": float(entry),
        "stop": float(stop),
        "target": float(target),
        "r": float(side * (exit_fill - entry) / risk),
    }


def run(nasdaq: Bars, dow: Bars, first_day: str, last_day: str, spread_mult: float) -> list[dict]:
    first_label = int(np.datetime64(first_day, "D").astype(np.int64))
    last_label = int(np.datetime64(last_day, "D").astype(np.int64))
    trades = []
    previous: Bars | None = None
    for label in np.unique(nasdaq["label"]):
        rows = slice(*np.searchsorted(nasdaq["label"], [label, label + 1]))
        nq_day = {name: values[rows] for name, values in nasdaq.items()}
        if previous is not None and first_label <= label <= last_label:
            rows = slice(*np.searchsorted(dow["label"], [label, label + 1]))
            dow_day = {name: values[rows] for name, values in dow.items()}
            signal = find_signal(
                nq_day, dow_day, float(previous["h"].max()), float(previous["l"].min())
            )
            result = trade(nq_day, signal, spread_mult) if signal is not None else None
            if result is not None:
                trades.append({"day": str(np.datetime64(int(label), "D")), **result})
        previous = nq_day
    return trades


def main() -> None:
    parser = argparse.ArgumentParser(description="Independent checker for cycle 35")
    parser.add_argument("out", type=Path)
    parser.add_argument("--spread-mult", type=float, default=1.0)
    args = parser.parse_args()

    trades = run(load_nasdaq(), load_dow(), FIRST_DAY, LAST_DAY, args.spread_mult)
    table = pd.DataFrame(trades, columns=COLUMNS)
    table.to_csv(args.out, index=False)
    print("trades per year:")
    for year, count in table["day"].str[:4].value_counts().sort_index().items():
        print(f"  {year}: {count}")
    print(f"  total: {len(table)}")


if __name__ == "__main__":
    main()
