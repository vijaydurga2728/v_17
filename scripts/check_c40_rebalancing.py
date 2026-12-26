"""Cycle 40 second program: independent check of the rebalancing-flow test on US500.

Written from docs/superpowers/specs/2026-12-26-c40-rebalancing-flow-prereg.md only.
It does not import the v17 package and shares no code with the main program.

Usage (from the project root):
    python scripts/check_c40_rebalancing.py <out_csv> --spread-mult <float>

It writes one row per trade and prints trade counts only. R is written to the file
but never printed or summarised here.

Readings chosen where the spec text leaves a choice:
1. Flat bars: a bar is dropped when its four MID values are equal (not bid and ask
   separately).
2. Flat bars are dropped first. The trade bar and the count of 300 session bars both
   use the bars that are left.
3. Session ranges are taken on any New York calendar date from 2018-01-02 that has
   one, whether or not that date is a row of the SPY/IEF files.
4. nights = date(next_day) - date(day) in calendar days.
5. Day 0 of the list (2010-01-04) has no C[t-4]; its M is 0. Outside the test period.
6. Trades per year are counted by `day` (the entry day).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import math
from datetime import date
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SIGNAL_DIR = ROOT / "data" / "external" / "rebalancing"
BARS_DIR = ROOT / "data" / "bars_m1_paired" / "USA500IDXUSD"
BAR_YEARS = (2018, 2019, 2020, 2021, 2022, 2023)  # holdout years are never opened

SHA256 = {
    "SPY": "0515b6c3f23f1fe4862679bec1a04fd4094e7252bf34602d8c993f231bd00fa3",
    "IEF": "e04a15e632317dd4224a4713933df1df80feb4cbba994d96aaf19f2888c858ab",
}
FIRST_SIGNAL_DAY = "2010-01-04"
LAST_SIGNAL_DAY = "2023-12-29"
SIGNAL_ROWS = 3522

TARGET = 0.60
RANGES = [k / 1000 for k in range(26)]  # d = 0, 0.001, ..., 0.025
THRESHOLD_SCALE = 0.015
MONTH_END_DAYS = 5
FIRST_DAY_LAG = 4

DEV_START = "2018-04-16"
DEV_END = "2023-12-29"
RANGE_START = "2018-01-02"  # earliest date whose session range may feed D
RANGE_COUNT = 20
MIN_SESSION_BARS = 300

SPREAD_POINTS = 0.6
SLIPPAGE_POINTS = 0.3
FINANCING_RATE = 0.04

MIN_NS = 60_000_000_000
DAY_NS = 86_400_000_000_000
TRADE_FROM, TRADE_TO = 16 * 60 + 1, 16 * 60 + 10  # [16:01, 16:10) New York
SESSION_FROM, SESSION_TO = 9 * 60 + 30, 16 * 60  # [09:30, 16:00) New York

COLUMNS = [
    "day", "next_day", "side", "entry_ts", "exit_ts", "p_in", "p_out", "d",
    "threshold", "calendar", "month_end", "weight", "opened", "closed", "nights", "r",
]


def sign(x: float) -> int:
    if x > 0:
        return 1
    if x < 0:
        return -1
    return 0


# --------------------------------------------------------------------------- signal


def read_adjclose(name: str) -> tuple[list[str], list[float]]:
    path = SIGNAL_DIR / f"{name}.csv"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != SHA256[name]:
        raise ValueError(f"{path} SHA-256 is {digest}, the spec names {SHA256[name]}")
    days: list[str] = []
    values: list[float] = []
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            days.append(row["day"])
            values.append(float(row["adjclose"]))
    return days, values


def build_signal() -> dict[str, list]:
    """Return per business day: day, C, T, M, W, side."""
    days, spy = read_adjclose("SPY")
    days_ief, ief = read_adjclose("IEF")
    if days != days_ief:
        raise ValueError("SPY and IEF do not hold the same day list")
    if len(days) != SIGNAL_ROWS or days[0] != FIRST_SIGNAL_DAY or days[-1] != LAST_SIGNAL_DAY:
        raise ValueError("signal files do not match the day list the spec describes")
    if any(a >= b for a, b in pairwise(days)):
        raise ValueError("signal days are not strictly increasing")

    n = len(days)
    month = [d[:7] for d in days]
    is_last = [t == n - 1 or month[t + 1] != month[t] for t in range(n)]
    is_first = [t == 0 or month[t - 1] != month[t] for t in range(n)]
    # in_last5[t]: day t is one of the last 5 rows of its calendar month
    in_last5 = [False] * n
    left = 0
    for t in range(n - 1, -1, -1):
        if is_last[t]:
            left = MONTH_END_DAYS
        if left > 0:
            in_last5[t] = True
            left -= 1

    def drift(w: float, rs: float, rb: float) -> float:
        return w * (1.0 + rs) / (w * (1.0 + rs) + (1.0 - w) * (1.0 + rb))

    cal_w = [TARGET] * n
    thr_w = [[TARGET] * n for _ in RANGES]
    for t in range(1, n):
        rs = spy[t] / spy[t - 1] - 1.0
        rb = ief[t] / ief[t - 1] - 1.0
        base = TARGET if is_last[t - 1] else cal_w[t - 1]
        cal_w[t] = drift(base, rs, rb)
        for k, d in enumerate(RANGES):
            prev = thr_w[k][t - 1]
            base = TARGET if abs(prev - TARGET) >= d else prev
            thr_w[k][t] = drift(base, rs, rb)

    cal = [w - TARGET for w in cal_w]
    thr = [sum(thr_w[k][t] - TARGET for k in range(len(RANGES))) / len(RANGES) for t in range(n)]

    month_end = [0] * n
    for t in range(n):
        if in_last5[t]:
            month_end[t] = sign(-cal[t])
        elif is_first[t] and t >= FIRST_DAY_LAG:
            month_end[t] = sign(cal[t - FIRST_DAY_LAG])

    weight = [0.5 * (-thr[t] / THRESHOLD_SCALE) + 0.5 * month_end[t] for t in range(n)]
    side = [sign(w) for w in weight]
    return {"day": days, "C": cal, "T": thr, "M": month_end, "W": weight, "side": side}


# --------------------------------------------------------------------------- prices


def load_mid_bars() -> pd.DataFrame:
    """US500 mid bars 2018-2023 with flat bars dropped, plus New York date and minute."""
    fields = ["o", "h", "l", "c"]
    cols = ["ts_utc"] + [f"bid_{f}" for f in fields] + [f"ask_{f}" for f in fields]
    parts = [
        pd.read_parquet(BARS_DIR / f"year={y}" / "part-00.parquet", columns=cols)
        for y in BAR_YEARS
    ]
    raw = pd.concat(parts, ignore_index=True)
    ts = raw["ts_utc"].to_numpy(dtype="int64")
    if ts.size == 0 or np.any(np.diff(ts) <= 0):
        raise ValueError("bar times are not strictly increasing")

    mid = {f: (raw[f"bid_{f}"].to_numpy() + raw[f"ask_{f}"].to_numpy()) / 2.0 for f in fields}
    if not all(np.isfinite(mid[f]).all() for f in fields):
        raise ValueError("bar file holds a price that is not finite")
    flat = (mid["o"] == mid["h"]) & (mid["h"] == mid["l"]) & (mid["l"] == mid["c"])
    keep = ~flat

    local = pd.to_datetime(ts, unit="ns", utc=True).tz_convert("America/New_York").tz_localize(None)
    local_ns = local.asi8
    day_num = local_ns // DAY_NS  # days since 1970-01-01 of the New York calendar date
    minute = (local_ns - day_num * DAY_NS) // MIN_NS  # minute of the New York day

    return pd.DataFrame(
        {
            "ts": ts[keep],
            "day_num": day_num[keep],
            "minute": minute[keep],
            "o": mid["o"][keep],
            "h": mid["h"][keep],
            "l": mid["l"][keep],
        }
    )


def day_number(day: str) -> int:
    return date.fromisoformat(day).toordinal() - date(1970, 1, 1).toordinal()


def trade_bars(bars: pd.DataFrame) -> dict[int, tuple[int, float]]:
    """New York date number -> (UTC start in ns, mid open) of its first bar in [16:01, 16:10)."""
    window = bars[(bars["minute"] >= TRADE_FROM) & (bars["minute"] < TRADE_TO)]
    first = window.drop_duplicates("day_num", keep="first")  # bars are in time order
    rows = zip(
        first["day_num"].to_numpy(), first["ts"].to_numpy(), first["o"].to_numpy(), strict=True
    )
    return {int(d): (int(t), float(o)) for d, t, o in rows}


def session_ranges(bars: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Sorted New York date numbers that have a session range, and the ranges."""
    window = bars[(bars["minute"] >= SESSION_FROM) & (bars["minute"] < SESSION_TO)]
    grouped = window.groupby("day_num", sort=True).agg(
        bars=("h", "size"), high=("h", "max"), low=("l", "min")
    )
    enough = grouped["bars"] >= MIN_SESSION_BARS
    grouped = grouped[enough & (grouped.index >= day_number(RANGE_START))]
    ranges = (grouped["high"] - grouped["low"]).to_numpy(dtype="float64")
    return grouped.index.to_numpy(dtype="int64"), ranges


# --------------------------------------------------------------------------- trades


def build_trades(spread_mult: float) -> tuple[int, list[dict]]:
    signal = build_signal()
    bars = load_mid_bars()
    trade_bar = trade_bars(bars)
    range_days, ranges = session_ranges(bars)

    # tradable days: business days in the development period with a trade bar and a D
    tradable: list[dict] = []
    for t, day in enumerate(signal["day"]):
        if day < DEV_START or day > DEV_END:
            continue
        num = day_number(day)
        if num not in trade_bar:
            continue
        upto = int(np.searchsorted(range_days, num, side="right"))
        if upto < RANGE_COUNT:
            continue
        ts, price = trade_bar[num]
        tradable.append(
            {
                "t": t,
                "day": day,
                "num": num,
                "ts": ts,
                "p": price,
                "d": float(np.median(ranges[upto - RANGE_COUNT:upto])),
                "side": signal["side"][t],
            }
        )

    cost = SPREAD_POINTS * spread_mult / 2.0 + SLIPPAGE_POINTS
    n = len(tradable)
    trades: list[dict] = []
    for i in range(n - 1):  # interval from tradable[i] to tradable[i + 1]
        here, nxt = tradable[i], tradable[i + 1]
        side = here["side"]
        if side == 0:
            continue
        opened = 1 if i == 0 or tradable[i - 1]["side"] != side else 0
        closed = 1 if i == n - 2 or nxt["side"] != side else 0
        nights = nxt["num"] - here["num"]
        gross = side * (nxt["p"] - here["p"])
        financing = FINANCING_RATE * here["p"] * nights / 365.0
        r = (gross - cost * opened - cost * closed - financing) / here["d"]
        if not math.isfinite(r):
            raise ValueError(f"R is not finite on {here['day']}")
        t = here["t"]
        trades.append(
            {
                "day": here["day"],
                "next_day": nxt["day"],
                "side": side,
                "entry_ts": here["ts"],
                "exit_ts": nxt["ts"],
                "p_in": here["p"],
                "p_out": nxt["p"],
                "d": here["d"],
                "threshold": signal["T"][t],
                "calendar": signal["C"][t],
                "month_end": signal["M"][t],
                "weight": signal["W"][t],
                "opened": opened,
                "closed": closed,
                "nights": nights,
                "r": r,
            }
        )
    return n, trades


def write_trades(path: Path, trades: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(COLUMNS)
        for trade in trades:
            values = (trade[c] for c in COLUMNS)
            writer.writerow([repr(v) if isinstance(v, float) else v for v in values])


def main() -> None:
    parser = argparse.ArgumentParser(description="Cycle 40 second program (counts only).")
    parser.add_argument("out_csv", type=Path)
    parser.add_argument("--spread-mult", type=float, default=1.0)
    args = parser.parse_args()
    if not math.isfinite(args.spread_mult) or args.spread_mult < 0:
        parser.error("--spread-mult must be a finite number >= 0")

    tradable_days, trades = build_trades(args.spread_mult)
    write_trades(args.out_csv, trades)

    print(f"tradable days: {tradable_days}")
    print(f"trades: {len(trades)}")
    for year in sorted({t["day"][:4] for t in trades}):
        print(f"  {year}: {sum(1 for t in trades if t['day'][:4] == year)}")
    print(f"buys: {sum(1 for t in trades if t['side'] == 1)}")
    print(f"sells: {sum(1 for t in trades if t['side'] == -1)}")


if __name__ == "__main__":
    main()
