"""Cycle 37 Turtle Soup (1995 daily rules): independent second implementation.

Written only from docs/superpowers/specs/2026-12-26-c37-turtle-soup-daily-prereg.md.
It imports nothing from the v17 package and shares no code with the main program.
It prints trade counts only. It never prints or sums R.

Usage:
    python scripts/check_c37_turtle_soup.py <out_csv> --spread-mult 1.0
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
YEARS = range(2018, 2024)  # development only; 2024+ files are never opened
NS_PER_DAY = 86_400_000_000_000
FIRST_DAY = int(np.datetime64("2018-04-16", "D").astype("int64"))
LAST_DAY = int(np.datetime64("2023-12-29", "D").astype("int64"))

# market -> (kind, folder, spread points, slippage points per side)
MARKETS = {
    "US100": ("mid", ROOT / "data" / "parquet" / "USATECHIDXUSD" / "1m", 1.4, 0.5),
    "US500": ("paired", ROOT / "data" / "bars_m1_paired" / "USA500IDXUSD", 0.6, 0.3),
    "US30": ("paired", ROOT / "data" / "bars_m1_paired" / "USA30IDXUSD", 2.0, 0.5),
}

ENTRY_OFFSET = 0.0005
STOP_OFFSET = 0.0001
FINANCING = 0.04
LOOKBACK = 20
MIN_AGE = 4


def load_market(kind: str, folder: Path):
    """Return ts_ns, open, high, low, close, day (days since epoch) of the kept bars."""
    parts = []
    for year in YEARS:
        path = folder / f"year={year}" / "part-00.parquet"
        if not path.exists():
            raise FileNotFoundError(f"missing data file: {path}")
        if kind == "mid":
            df = pd.read_parquet(path, columns=["ts", "open", "high", "low", "close"])
            ts = df["ts"].dt.tz_convert("UTC").dt.tz_localize(None)
            ts_ns = ts.to_numpy().astype("datetime64[ns]").astype("int64")
            o = df["open"].to_numpy(dtype="float64")
            h = df["high"].to_numpy(dtype="float64")
            lo = df["low"].to_numpy(dtype="float64")
            c = df["close"].to_numpy(dtype="float64")
        else:
            cols = ["ts_utc", "bid_o", "bid_h", "bid_l", "bid_c", "ask_o", "ask_h", "ask_l", "ask_c"]
            df = pd.read_parquet(path, columns=cols)
            ts_ns = df["ts_utc"].to_numpy(dtype="int64")
            o = (df["bid_o"].to_numpy(dtype="float64") + df["ask_o"].to_numpy(dtype="float64")) / 2
            h = (df["bid_h"].to_numpy(dtype="float64") + df["ask_h"].to_numpy(dtype="float64")) / 2
            lo = (df["bid_l"].to_numpy(dtype="float64") + df["ask_l"].to_numpy(dtype="float64")) / 2
            c = (df["bid_c"].to_numpy(dtype="float64") + df["ask_c"].to_numpy(dtype="float64")) / 2

        # Trading-day label = calendar date of (New York wall time + 7 hours).
        idx = pd.DatetimeIndex(ts_ns, tz="UTC").tz_convert("America/New_York").tz_localize(None)
        wall_ns = idx.to_numpy().astype("datetime64[ns]").astype("int64")
        day = (wall_ns + 7 * 3_600_000_000_000) // NS_PER_DAY
        weekday = (day + 3) % 7  # 1970-01-01 was a Thursday; Monday = 0
        flat = (o == h) & (h == lo) & (lo == c)
        keep = (~flat) & (weekday < 5) & (day >= FIRST_DAY) & (day <= LAST_DAY)
        parts.append((ts_ns[keep], o[keep], h[keep], lo[keep], c[keep], day[keep]))

    ts_ns, o, h, lo, c, day = (np.concatenate([p[k] for p in parts]) for k in range(6))
    order = np.argsort(ts_ns, kind="stable")
    ts_ns, o, h, lo, c, day = ts_ns[order], o[order], h[order], lo[order], c[order], day[order]
    if len(ts_ns) == 0:
        raise ValueError(f"no bars left in {folder}")
    if np.any(np.diff(ts_ns) <= 0):
        raise ValueError(f"bar times are not unique in {folder}")
    if np.any(np.diff(day) < 0):
        raise ValueError(f"trading-day labels are not ordered in {folder}")
    return ts_ns, o, h, lo, c, day


def simulate(market: str, ts_ns, o_a, h_a, l_a, c_a, day_a, cost: float) -> list[dict]:
    n = len(ts_ns)
    # Day boundaries (index into the bar arrays), one entry per trading day in this market.
    starts = np.flatnonzero(np.r_[True, day_a[1:] != day_a[:-1]])
    ends = np.r_[starts[1:] - 1, n - 1]
    labels = day_a[starts]
    n_days = len(starts)
    dhigh = np.maximum.reduceat(h_a, starts)
    dlow = np.minimum.reduceat(l_a, starts)

    o = o_a.tolist()
    h = h_a.tolist()
    lo = l_a.tolist()
    dhigh_l = dhigh.tolist()
    dlow_l = dlow.tolist()
    starts_l = starts.tolist()
    ends_l = ends.tolist()
    labels_l = labels.tolist()

    trades: list[dict] = []
    trade: dict | None = None  # the one open trade of this market
    pending: list[dict] = []  # live orders (setup orders and re-entry orders)

    def close_trade(tr: dict, i: int, d: int, price: float, reason: str) -> dict | None:
        """Record the exit. Return a re-entry order if the rules give one."""
        nights = labels_l[d] - labels_l[tr["fill_day"]]
        fin = FINANCING * tr["F"] * nights / 365
        if tr["side"] == 1:
            r = (price - cost - tr["E"] - fin) / tr["D"]
        else:
            r = (tr["E"] - price - cost - fin) / tr["D"]
        trades.append(
            {
                "market": market,
                "side": tr["side"],
                "kind": tr["kind"],
                "day": str(np.datetime64(labels_l[tr["fill_day"]], "D")),
                "entry_ts": int(ts_ns[tr["fill_bar"]]),
                "exit_ts": int(ts_ns[i]),
                "reason": reason,
                "entry": tr["E"],
                "stop": tr["X0"],
                "exit_price": price,
                "nights": int(nights),
                "r": r,
            }
        )
        t = tr["setup_day"]
        if reason == "stop" and tr["kind"] == "first" and d <= t + 1:
            last_day = min(t + 1, n_days - 1)
            return {
                "side": tr["side"],
                "kind": "reentry",
                "P": tr["P"],
                "setup_day": t,
                "start": i + 1,
                "end": ends_l[last_day],
            }
        return None

    for d in range(n_days):
        ds = starts_l[d]
        de = ends_l[d]

        # New setups of day d.
        if d >= LOOKBACK:
            win_lo = dlow[d - LOOKBACK : d]
            level = float(win_lo.min())
            low_day = d - LOOKBACK + int(np.flatnonzero(win_lo == level)[-1])
            if low_day <= d - MIN_AGE and dlow_l[d] < level:
                bb = ds + int(np.argmax(l_a[ds : de + 1] < level))
                if bb < de:
                    pending.append(
                        {"side": 1, "kind": "first", "P": level * (1 + ENTRY_OFFSET),
                         "setup_day": d, "start": bb + 1, "end": de}
                    )
            win_hi = dhigh[d - LOOKBACK : d]
            level = float(win_hi.max())
            high_day = d - LOOKBACK + int(np.flatnonzero(win_hi == level)[-1])
            if high_day <= d - MIN_AGE and dhigh_l[d] > level:
                bb = ds + int(np.argmax(h_a[ds : de + 1] > level))
                if bb < de:
                    pending.append(
                        {"side": -1, "kind": "first", "P": level * (1 - ENTRY_OFFSET),
                         "setup_day": d, "start": bb + 1, "end": de}
                    )

        if trade is None and not pending:
            continue

        for i in range(ds, de + 1):
            blocked = False  # True if a trade is open at this bar (its exit bar included)
            new_orders: list[dict] = []

            if trade is not None:
                blocked = True
                if i == ds:
                    # First bar of a day after the fill day: trail the stop first.
                    if trade["side"] == 1:
                        trade["X"] = max(trade["X"], dlow_l[d - 1] * (1 - STOP_OFFSET))
                    else:
                        trade["X"] = min(trade["X"], dhigh_l[d - 1] * (1 + STOP_OFFSET))
                x = trade["X"]
                if trade["side"] == 1:
                    if lo[i] <= x:
                        ro = close_trade(trade, i, d, min(x, o[i]), "stop")
                        trade = None
                        if ro is not None:
                            new_orders.append(ro)
                else:
                    if h[i] >= x:
                        ro = close_trade(trade, i, d, max(x, o[i]), "stop")
                        trade = None
                        if ro is not None:
                            new_orders.append(ro)

            if pending:
                # Buys are checked before sells; first entries before re-entries.
                pending.sort(key=lambda q: (-q["side"], q["kind"] != "first"))
                keep: list[dict] = []
                for od in pending:
                    if i > od["end"]:
                        continue
                    if i < od["start"]:
                        keep.append(od)
                        continue
                    p = od["P"]
                    hit = h[i] >= p if od["side"] == 1 else lo[i] <= p
                    if not hit:
                        if i < od["end"]:
                            keep.append(od)
                        continue
                    # This bar is the order's fill bar. It fills or it is cancelled.
                    if blocked or trade is not None:
                        continue
                    t = od["setup_day"]
                    t_start = starts_l[t]
                    if od["side"] == 1:
                        f = max(p, o[i])
                        x = min(lo[t_start:i]) * (1 - STOP_OFFSET)
                        e = f + cost
                        risk = e - x
                    else:
                        f = min(p, o[i])
                        x = max(h[t_start:i]) * (1 + STOP_OFFSET)
                        e = f - cost
                        risk = x - e
                    trade = {
                        "side": od["side"], "kind": od["kind"], "P": p, "setup_day": t,
                        "fill_day": d, "fill_bar": i, "F": f, "E": e, "X": x, "X0": x, "D": risk,
                    }
                    stopped = lo[i] <= x if od["side"] == 1 else h[i] >= x
                    if stopped:
                        ro = close_trade(trade, i, d, x, "stop")
                        trade = None
                        blocked = True
                        if ro is not None:
                            new_orders.append(ro)
                pending = keep

            if new_orders:
                pending.extend(q for q in new_orders if q["start"] <= q["end"])

            if trade is None and not pending:
                break

        # Orders never live past their last bar; drop anything that ended today.
        pending = [q for q in pending if q["end"] > de]

    if trade is not None:
        close_trade(trade, n - 1, n_days - 1, float(c_a[n - 1]), "end")

    return trades


def main() -> int:
    parser = argparse.ArgumentParser(description="c37 Turtle Soup independent check (counts only)")
    parser.add_argument("out_csv")
    parser.add_argument("--spread-mult", type=float, default=1.0)
    args = parser.parse_args()

    t0 = time.time()
    rows: list[dict] = []
    for market, (kind, folder, spread, slippage) in MARKETS.items():
        cost = spread * args.spread_mult / 2 + slippage
        data = load_market(kind, folder)
        trades = simulate(market, *data, cost)
        for tr in trades:
            if not math.isfinite(tr["r"]):
                raise ValueError(f"non-finite R in {market} at entry_ts {tr['entry_ts']}")
        print(f"{market}: bars {len(data[0])}, trades {len(trades)}")
        rows.extend(trades)

    cols = ["market", "side", "kind", "day", "entry_ts", "exit_ts", "reason",
            "entry", "stop", "exit_price", "nights", "r"]
    out = pd.DataFrame(rows, columns=cols).sort_values(["market", "entry_ts"], kind="stable")
    out_path = Path(args.out_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_path, index=False)
    print(f"total trades {len(out)}; wrote {out_path}; {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
