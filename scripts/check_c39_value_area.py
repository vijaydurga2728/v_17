"""Cycle 39 check program: independent second implementation of the 80% value-area rule.

Written from docs/superpowers/specs/2026-12-26-c39-value-area-80-prereg.md only
(section "Implementation conventions"). It imports nothing from the v17 package and
shares no code with the main program. Its only job is to produce a trade list that
is compared trade-for-trade with the main program.

It prints trade counts only. It computes no performance summary.

Usage:
    python scripts/check_c39_value_area.py <out_csv> --spread-mult 1.0
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]

# Development data only. The year=2024+ files are never opened.
YEARS = (2018, 2019, 2020, 2021, 2022, 2023)
FIRST_DAY = np.datetime64("2018-04-16", "D").astype(np.int64)  # days since 1970-01-01
LAST_DAY = np.datetime64("2023-12-29", "D").astype(np.int64)

NS_MIN = 60 * 10**9
NS_DAY = 24 * 60 * NS_MIN
T_0930 = (9 * 60 + 30) * NS_MIN
T_0935 = (9 * 60 + 35) * NS_MIN
T_1600 = 16 * 60 * NS_MIN
T_1630 = (16 * 60 + 30) * NS_MIN
PERIOD_NS = 30 * NS_MIN
N_PERIODS = 13  # [09:30, 10:00) ... [15:30, 16:00)
ENTRY_WINDOW_NS = 5 * NS_MIN
MIN_VA_BARS = 300
VA_SHARE = 0.70

# name, folder, file kind, spread (points), slippage per side (points)
MARKETS = (
    ("US100", "data/parquet/USATECHIDXUSD/1m", "mid", 1.4, 0.5),
    ("US500", "data/bars_m1_paired/USA500IDXUSD", "paired", 0.6, 0.3),
    ("US30", "data/bars_m1_paired/USA30IDXUSD", "paired", 2.0, 0.5),
)

# Amendment 1: the US30 ask price is stuck from 2020-03-10 20:01 to 2020-03-31 19:59
# New York. Bad dates (New York dates, both ends included) have no trade and give no
# value area. They stay in the day list. US100 and US500 have no bad dates.
BAD_DAY_RANGES = {
    "US30": (
        int(np.datetime64("2020-03-11", "D").astype(np.int64)),
        int(np.datetime64("2020-03-31", "D").astype(np.int64)),
    ),
}

COLUMNS = [
    "market", "day", "side", "entry_ts", "exit_ts", "reason", "val", "vah",
    "fill", "entry", "stop", "target", "exit_price", "r",
]


def load_market(folder: str, kind: str) -> dict[str, np.ndarray]:
    """Load 2018..2023 mid bars and keep only the bars the rules can use.

    Returns arrays sorted by time: ts (UTC ns), day (New York date as days since
    1970-01-01), tod (New York time of day in ns), o, h, l, c.
    Kept bars: Monday to Friday, New York date inside the development period,
    start time in [09:30, 16:30), and not flat (open = high = low = close).
    """
    ts_parts, o_parts, h_parts, l_parts, c_parts = [], [], [], [], []
    for year in YEARS:
        path = REPO / folder / f"year={year}" / "part-00.parquet"
        if not path.exists():
            raise FileNotFoundError(f"missing data file: {path}")
        if kind == "mid":
            df = pd.read_parquet(path, columns=["ts", "open", "high", "low", "close"])
            ts = df["ts"].astype("datetime64[ns, UTC]").astype("int64").to_numpy()
            o = df["open"].to_numpy(dtype=np.float64)
            h = df["high"].to_numpy(dtype=np.float64)
            l = df["low"].to_numpy(dtype=np.float64)
            c = df["close"].to_numpy(dtype=np.float64)
        else:
            df = pd.read_parquet(
                path,
                columns=["ts_utc", "bid_o", "bid_h", "bid_l", "bid_c",
                         "ask_o", "ask_h", "ask_l", "ask_c"],
            )
            ts = df["ts_utc"].to_numpy(dtype=np.int64)
            o = (df["bid_o"].to_numpy(dtype=np.float64) + df["ask_o"].to_numpy(dtype=np.float64)) / 2
            h = (df["bid_h"].to_numpy(dtype=np.float64) + df["ask_h"].to_numpy(dtype=np.float64)) / 2
            l = (df["bid_l"].to_numpy(dtype=np.float64) + df["ask_l"].to_numpy(dtype=np.float64)) / 2
            c = (df["bid_c"].to_numpy(dtype=np.float64) + df["ask_c"].to_numpy(dtype=np.float64)) / 2
        ts_parts.append(ts)
        o_parts.append(o)
        h_parts.append(h)
        l_parts.append(l)
        c_parts.append(c)

    ts = np.concatenate(ts_parts)
    o = np.concatenate(o_parts)
    h = np.concatenate(h_parts)
    l = np.concatenate(l_parts)
    c = np.concatenate(c_parts)

    order = np.argsort(ts, kind="stable")
    ts, o, h, l, c = ts[order], o[order], h[order], l[order], c[order]
    if np.any(np.diff(ts) <= 0):
        raise ValueError(f"bar times are not unique in {folder}")

    # New York wall-clock time, vectorised (time zone database, DST aware).
    local = (
        pd.DatetimeIndex(ts.astype("datetime64[ns]"), tz="UTC")
        .tz_convert("America/New_York")
        .tz_localize(None)
    )
    local_ns = local.as_unit("ns").asi8
    day = local_ns // NS_DAY
    tod = local_ns - day * NS_DAY
    weekday = (day + 3) % 7  # 1970-01-01 was a Thursday; Monday = 0

    keep = (
        (day >= FIRST_DAY) & (day <= LAST_DAY)
        & (weekday < 5)
        & (tod >= T_0930) & (tod < T_1630)
    )
    flat = (o == h) & (h == l) & (l == c)
    keep &= ~flat

    out = {"ts": ts[keep], "day": day[keep], "tod": tod[keep],
           "o": o[keep], "h": h[keep], "l": l[keep], "c": c[keep]}
    for name in ("o", "h", "l", "c"):
        if not np.all(np.isfinite(out[name])):
            raise ValueError(f"non-finite {name} price in {folder}")
    return out


def value_area(first_open: float, lows: np.ndarray, highs: np.ndarray) -> tuple[float, float]:
    """VAL and VAH of one day from its cash-session bars (time at price)."""
    w = first_open * 0.0001
    lo_bin = np.floor(lows / w).astype(np.int64)
    hi_bin = np.floor(highs / w).astype(np.int64)
    base = int(lo_bin.min())
    n_bins = int(hi_bin.max()) - base + 1

    counts = np.zeros(n_bins, dtype=np.int64)
    for a, b in zip((lo_bin - base).tolist(), (hi_bin - base).tolist()):
        counts[a:b + 1] += 1

    total = int(counts.sum())
    need = VA_SHARE * total
    peak = int(np.argmax(counts))  # first maximum = lowest of the busiest bins
    z_lo = z_hi = peak
    z_sum = int(counts[peak])
    while z_sum < need:
        has_up = z_hi + 1 < n_bins
        has_dn = z_lo - 1 >= 0
        if not has_up and not has_dn:
            break
        if has_up and has_dn:
            up = int(counts[z_hi + 1])
            dn = int(counts[z_lo - 1])
            if up > dn:
                z_hi += 1
                z_sum += up
            elif dn > up:
                z_lo -= 1
                z_sum += dn
            else:
                z_hi += 1
                z_lo -= 1
                z_sum += up + dn
        elif has_up:
            z_hi += 1
            z_sum += int(counts[z_hi])
        else:
            z_lo -= 1
            z_sum += int(counts[z_lo])

    val = (z_lo + base) * w
    vah = (z_hi + base + 1) * w
    return val, vah


def run_market(name: str, bars: dict[str, np.ndarray], cost: float) -> list[dict]:
    """All trades of one market. cost = c, the cost of one fill in points."""
    cash = bars["tod"] < T_1600
    ts = bars["ts"][cash]
    day = bars["day"][cash]
    tod = bars["tod"][cash]
    o = bars["o"][cash]
    h = bars["h"][cash]
    l = bars["l"][cash]
    c = bars["c"][cash]

    # First bar of each date that starts in [16:00, 16:30), for the "time" exit.
    post = ~cash
    post_day = bars["day"][post]
    post_ts = bars["ts"][post]
    post_o = bars["o"][post]
    post_first: dict[int, int] = {}
    for i, d in enumerate(post_day.tolist()):
        if d not in post_first:
            post_first[d] = i

    # Day list = dates with at least one cash-session bar.
    days, starts = np.unique(day, return_index=True)
    ends = np.append(starts[1:], len(day))

    bad_range = BAD_DAY_RANGES.get(name)

    def is_bad(d: int) -> bool:
        return bad_range is not None and bad_range[0] <= d <= bad_range[1]

    trades: list[dict] = []
    for i in range(1, len(days)):
        if is_bad(int(days[i])):
            continue  # a bad date has no trade
        if is_bad(int(days[i - 1])):
            continue  # a bad date gives no value area, so today has no yesterday zone
        ys, ye = int(starts[i - 1]), int(ends[i - 1])  # yesterday
        if ye - ys < MIN_VA_BARS:
            continue
        val, vah = value_area(float(o[ys]), l[ys:ye], h[ys:ye])

        s, e = int(starts[i]), int(ends[i])  # today
        if tod[s] >= T_0935:
            continue
        day_open = float(o[s])
        if day_open < val:
            side = 1
        elif day_open > vah:
            side = -1
        else:
            continue

        # Which periods are inside the zone.
        period = (tod[s:e] - T_0930) // PERIOD_NS
        inside = [False] * N_PERIODS
        for k in range(N_PERIODS):
            idx = np.nonzero(period == k)[0]
            if len(idx) == 0:
                continue
            last_close = float(c[s + int(idx[-1])])
            inside[k] = val <= last_close <= vah

        # Signal = first inside period directly after an inside period.
        signal = -1
        for k in range(1, N_PERIODS):
            if inside[k - 1] and inside[k]:
                signal = k
                break
        if signal < 0 or signal == N_PERIODS - 1:
            continue

        signal_end = T_0930 + (signal + 1) * PERIOD_NS
        j = s + int(np.searchsorted(tod[s:e], signal_end, side="left"))
        if j >= e or tod[j] >= signal_end + ENTRY_WINDOW_NS:
            continue

        fill = float(o[j])
        low_before = float(l[s:j].min())
        high_before = float(h[s:j].max())
        if side == 1:
            if high_before >= vah:
                continue
            target = vah
            stop = low_before * 0.9999
            if not (stop < fill < target):
                continue
            entry = fill + cost
            risk = entry - stop
        else:
            if low_before <= val:
                continue
            target = val
            stop = high_before * 1.0001
            if not (target < fill < stop):
                continue
            entry = fill - cost
            risk = stop - entry

        # Walk the trade.
        exit_price = None
        exit_ts = None
        reason = None
        if side == 1:
            if l[j] <= stop:
                exit_price, exit_ts, reason = stop, int(ts[j]), "stop"
            else:
                for m in range(j + 1, e):
                    if l[m] <= stop:
                        exit_price, exit_ts, reason = min(stop, float(o[m])), int(ts[m]), "stop"
                        break
                    if h[m] >= target:
                        exit_price, exit_ts, reason = max(target, float(o[m])), int(ts[m]), "target"
                        break
        else:
            if h[j] >= stop:
                exit_price, exit_ts, reason = stop, int(ts[j]), "stop"
            else:
                for m in range(j + 1, e):
                    if h[m] >= stop:
                        exit_price, exit_ts, reason = max(stop, float(o[m])), int(ts[m]), "stop"
                        break
                    if l[m] <= target:
                        exit_price, exit_ts, reason = min(target, float(o[m])), int(ts[m]), "target"
                        break

        if reason is None:
            d = int(days[i])
            if d in post_first:
                p = post_first[d]
                exit_price, exit_ts, reason = float(post_o[p]), int(post_ts[p]), "time"
            else:
                exit_price, exit_ts, reason = float(c[e - 1]), int(ts[e - 1]), "close"

        if side == 1:
            r = (exit_price - cost - entry) / risk
        else:
            r = (entry - exit_price - cost) / risk

        trades.append({
            "market": name,
            "day": str(np.datetime64(int(days[i]), "D")),
            "side": side,
            "entry_ts": int(ts[j]),
            "exit_ts": exit_ts,
            "reason": reason,
            "val": val,
            "vah": vah,
            "fill": fill,
            "entry": entry,
            "stop": stop,
            "target": target,
            "exit_price": exit_price,
            "r": r,
        })
    return trades


def main() -> int:
    parser = argparse.ArgumentParser(description="Cycle 39 check program (independent trade list).")
    parser.add_argument("out_csv", type=Path)
    parser.add_argument("--spread-mult", type=float, default=1.0)
    args = parser.parse_args()
    if not np.isfinite(args.spread_mult) or args.spread_mult < 0:
        parser.error("--spread-mult must be a finite number >= 0")

    t0 = time.perf_counter()
    all_trades: list[dict] = []
    counts: dict[str, int] = {}
    for name, folder, kind, spread, slippage in MARKETS:
        bars = load_market(folder, kind)
        cost = spread * args.spread_mult / 2 + slippage
        trades = run_market(name, bars, cost)
        counts[name] = len(trades)
        all_trades.extend(trades)

    df = pd.DataFrame(all_trades, columns=COLUMNS)
    if len(df) and not np.all(np.isfinite(df["r"].to_numpy(dtype=np.float64))):
        raise ValueError("non-finite R in the trade list")
    df = df.sort_values(["market", "entry_ts"], kind="stable").reset_index(drop=True)

    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out_csv, index=False)

    print(f"spread multiplier: {args.spread_mult}")
    for name, _, _, _, _ in MARKETS:
        print(f"{name}: {counts[name]} trades")
    print(f"pooled: {len(df)} trades")
    print(f"written: {args.out_csv}")
    print(f"runtime: {time.perf_counter() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
