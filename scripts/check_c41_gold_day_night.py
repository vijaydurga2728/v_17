"""Cycle 41 second program: gold day/night split, long 11:00 to 02:00 New York.

Written from docs/superpowers/specs/2026-12-26-c41-gold-day-night-prereg.md only.
It does not import the v17 package and shares no code with the main program.

Call: python scripts/check_c41_gold_day_night.py <output csv> --spread-mult <1.0, 1.5 or 2.0>

Prints the number of trades and nothing else.
"""

from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

NEW_YORK = ZoneInfo("America/New_York")
UTC = dt.timezone.utc
ROOT = Path(__file__).resolve().parents[1]
YEARS = (2021, 2022, 2023)
FIRST_DAY = dt.date(2021, 1, 4)
LAST_DAY = dt.date(2023, 12, 29)

NS_PER_SECOND = 1_000_000_000
NS_PER_MINUTE = 60 * NS_PER_SECOND
SEARCH_MINUTES = 10  # bar(T) = first bar that starts in [T, T + 10 minutes)

# Placeholder costs (spec, "Data and costs"). Not measured on the FTMO account.
SPREAD_USD = 0.30
SLIPPAGE_USD = 0.05
FINANCING_PER_YEAR = 0.04
RISK_WINDOWS = 20

PRICE_COLUMNS = ["bid_o", "bid_h", "bid_l", "bid_c", "ask_o", "ask_h", "ask_l", "ask_c"]


def load_bars() -> dict[int, float]:
    """Return {bar start in UTC nanoseconds: mid open} for the bars that are kept."""
    mid_open_at: dict[int, float] = {}
    previous_ts: int | None = None
    for year in YEARS:
        path = ROOT / "data" / "bars_m1_paired" / "XAUUSD" / f"year={year}" / "data.parquet"
        frame = pd.read_parquet(path, columns=["ts_utc", *PRICE_COLUMNS])
        columns = {name: frame[name].tolist() for name in frame.columns}
        for i in range(len(frame)):
            ts = int(columns["ts_utc"][i])
            mid_o = (columns["bid_o"][i] + columns["ask_o"][i]) / 2
            mid_h = (columns["bid_h"][i] + columns["ask_h"][i]) / 2
            mid_l = (columns["bid_l"][i] + columns["ask_l"][i]) / 2
            mid_c = (columns["bid_c"][i] + columns["ask_c"][i]) / 2
            if mid_o == mid_h and mid_h == mid_l and mid_l == mid_c:
                continue  # flat bar: dropped
            if previous_ts is not None and ts <= previous_ts:
                raise ValueError(f"bar times do not strictly increase at {ts} in {path}")
            if ts % NS_PER_MINUTE != 0:
                raise ValueError(f"bar start {ts} is not on a whole minute in {path}")
            previous_ts = ts
            mid_open_at[ts] = mid_o
    return mid_open_at


def instant_ns(day: dt.date, hour: int) -> int:
    """UTC nanoseconds of hour:00 New York on the given calendar date."""
    local = dt.datetime(day.year, day.month, day.day, hour, 0, 0, tzinfo=NEW_YORK)
    as_utc = local.astimezone(UTC)
    whole_seconds = (as_utc - dt.datetime(1970, 1, 1, tzinfo=UTC)) // dt.timedelta(seconds=1)
    return whole_seconds * NS_PER_SECOND


def find_bar(mid_open_at: dict[int, float], instant: int) -> int | None:
    """Start of the first bar in [instant, instant + 10 minutes), or None."""
    for minute in range(SEARCH_MINUTES):
        candidate = instant + minute * NS_PER_MINUTE
        if candidate in mid_open_at:
            return candidate
    return None


def new_york_date(ts_ns: int) -> dt.date:
    moment = dt.datetime(1970, 1, 1, tzinfo=UTC) + dt.timedelta(seconds=ts_ns // NS_PER_SECOND)
    return moment.astimezone(NEW_YORK).date()


def count_nights(entry_ts: int, exit_ts: int) -> int:
    """Calendar dates q with entry bar start < 17:00 New York on q <= exit bar start."""
    day = new_york_date(entry_ts) - dt.timedelta(days=1)
    last = new_york_date(exit_ts) + dt.timedelta(days=1)
    nights = 0
    while day <= last:
        five_pm = instant_ns(day, 17)
        if entry_ts < five_pm <= exit_ts:
            nights += 1
        day += dt.timedelta(days=1)
    return nights


def build_windows(mid_open_at: dict[int, float]) -> list[dict]:
    last_bar_ts = max(mid_open_at)
    # No exit date can exist after the New York date of the last bar in the files.
    last_exit_date = new_york_date(last_bar_ts) + dt.timedelta(days=1)

    windows: list[dict] = []
    previous_exit_ts: int | None = None
    day = FIRST_DAY
    while day <= LAST_DAY:
        entry_instant = instant_ns(day, 11)
        entry_ts = find_bar(mid_open_at, entry_instant)
        if entry_ts is not None:
            exit_ts = None
            exit_date = day + dt.timedelta(days=1)
            while exit_date <= last_exit_date:
                exit_ts = find_bar(mid_open_at, instant_ns(exit_date, 2))
                if exit_ts is not None:
                    break
                exit_date += dt.timedelta(days=1)
            overlaps = previous_exit_ts is not None and entry_instant < previous_exit_ts
            if exit_ts is not None and not overlaps:
                windows.append(
                    {
                        "day": day,
                        "exit_day": new_york_date(exit_ts),
                        "entry_ts": entry_ts,
                        "exit_ts": exit_ts,
                        "p_in": mid_open_at[entry_ts],
                        "p_out": mid_open_at[exit_ts],
                        "nights": count_nights(entry_ts, exit_ts),
                    }
                )
                previous_exit_ts = exit_ts
        day += dt.timedelta(days=1)
    return windows


def build_trades(windows: list[dict], spread_mult: float) -> list[dict]:
    fill_cost = SPREAD_USD * spread_mult / 2 + SLIPPAGE_USD
    trades: list[dict] = []
    for i in range(RISK_WINDOWS, len(windows)):
        total = 0.0
        for earlier in windows[i - RISK_WINDOWS : i]:
            total += abs(earlier["p_out"] - earlier["p_in"])
        risk = total / RISK_WINDOWS
        window = windows[i]
        gross = window["p_out"] - window["p_in"]
        financing = FINANCING_PER_YEAR * window["p_in"] * window["nights"] / 365
        trades.append(
            {
                "day": window["day"].isoformat(),
                "exit_day": window["exit_day"].isoformat(),
                "entry_ts": window["entry_ts"],
                "exit_ts": window["exit_ts"],
                "p_in": window["p_in"],
                "p_out": window["p_out"],
                "d": risk,
                "nights": window["nights"],
                "r": (gross - 2 * fill_cost - financing) / risk,
            }
        )
    return trades


def main() -> None:
    parser = argparse.ArgumentParser(description="Cycle 41 second program (trade list only).")
    parser.add_argument("output_csv")
    parser.add_argument("--spread-mult", type=float, required=True)
    args = parser.parse_args()

    trades = build_trades(build_windows(load_bars()), args.spread_mult)
    columns = ["day", "exit_day", "entry_ts", "exit_ts", "p_in", "p_out", "d", "nights", "r"]
    frame = pd.DataFrame(trades, columns=columns)
    frame = frame.astype({"entry_ts": "int64", "exit_ts": "int64", "nights": "int64"})
    frame.to_csv(args.output_csv, index=False, float_format="%.17g")
    print(len(frame))


if __name__ == "__main__":
    main()
