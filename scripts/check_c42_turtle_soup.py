"""Cycle 42, second program for "Turtle Soup, intraday (5-minute bars)".

Written from docs/superpowers/specs/2026-12-26-c42-three-setups-prereg.md only.
It does not import the v17 package and shares no code with the main program.

Call:
    python scripts/check_c42_turtle_soup.py <output csv> --spread-mult <float> --fill <through|touch>
        [--stop-buffer <float>]   (default 0.10; Amendment 1 uses 1.0)

It writes the pooled trade file and prints the number of trades per market. Nothing else.

Method: a short trade is handled as a long trade on mirrored prices (every price multiplied
by -1, high and low swapped). Prices are turned back before they are written.
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import math
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NY = ZoneInfo("America/New_York")
UTC = dt.timezone.utc
EPOCH = dt.datetime(1970, 1, 1, tzinfo=UTC)

YEARS = range(2018, 2024)  # 2018 to 2023 only; 2024 and later are never opened
TF_MIN = 5
MIN_NS = 60 * 1_000_000_000
TF_NS = TF_MIN * MIN_NS
TICK = 0.01
ATR_N = 14
SESSIONS = ((8, 30, 11, 0), (13, 30, 16, 0))
FIRST_DAY = dt.date(2018, 4, 16)
LAST_DAY = dt.date(2023, 12, 29)
US30_NO_TRADE_DAY = dt.date(2020, 4, 1)
NEVER = 1 << 60

MARKETS = ("US100", "US500", "US30")
SPREAD = {"US100": 1.4, "US500": 0.6, "US30": 2.0}
SLIP = {"US100": 0.5, "US500": 0.3, "US30": 0.5}


def ny_ns(year: int, month: int, day: int, hour: int, minute: int) -> int:
    """UTC nanoseconds of a New York clock time."""
    local = dt.datetime(year, month, day, hour, minute, tzinfo=NY)
    delta = local.astimezone(UTC) - EPOCH
    return (delta.days * 86400 + delta.seconds) * 1_000_000_000


KEEP_FROM = ny_ns(2018, 4, 12, 17, 0)
KEEP_TO = ny_ns(2023, 12, 29, 17, 0)
US30_DROP_FROM = ny_ns(2020, 3, 10, 17, 0)
US30_DROP_TO = ny_ns(2020, 3, 31, 17, 0)


# ---------------------------------------------------------------- data

def load_minutes(market: str):
    """Kept 1-minute mid bars: lists ts (UTC ns), open, high, low, close."""
    parts = []
    for year in YEARS:
        if market == "US100":
            path = ROOT / "data" / "parquet" / "USATECHIDXUSD" / "1m" / f"year={year}" / "part-00.parquet"
            raw = pd.read_parquet(path, columns=["ts", "open", "high", "low", "close"])
            ts = pd.DatetimeIndex(raw["ts"]).tz_convert("UTC").tz_localize(None).as_unit("ns").asi8
            frame = pd.DataFrame(
                {
                    "ts": ts,
                    "o": raw["open"].to_numpy(dtype="float64"),
                    "h": raw["high"].to_numpy(dtype="float64"),
                    "l": raw["low"].to_numpy(dtype="float64"),
                    "c": raw["close"].to_numpy(dtype="float64"),
                }
            )
        else:
            symbol = "USA500IDXUSD" if market == "US500" else "USA30IDXUSD"
            path = ROOT / "data" / "bars_m1_paired" / symbol / f"year={year}" / "part-00.parquet"
            cols = ["ts_utc", "bid_o", "bid_h", "bid_l", "bid_c", "ask_o", "ask_h", "ask_l", "ask_c"]
            raw = pd.read_parquet(path, columns=cols)
            frame = pd.DataFrame(
                {
                    "ts": raw["ts_utc"].to_numpy(dtype="int64"),
                    "o": (raw["bid_o"].to_numpy(dtype="float64") + raw["ask_o"].to_numpy(dtype="float64")) / 2,
                    "h": (raw["bid_h"].to_numpy(dtype="float64") + raw["ask_h"].to_numpy(dtype="float64")) / 2,
                    "l": (raw["bid_l"].to_numpy(dtype="float64") + raw["ask_l"].to_numpy(dtype="float64")) / 2,
                    "c": (raw["bid_c"].to_numpy(dtype="float64") + raw["ask_c"].to_numpy(dtype="float64")) / 2,
                }
            )
        parts.append(frame)
    data = pd.concat(parts, ignore_index=True).sort_values("ts", kind="stable").reset_index(drop=True)
    ts = data["ts"].tolist()
    for a, b in zip(ts, ts[1:]):
        if b <= a:
            raise SystemExit(f"{market}: 1-minute timestamps are not strictly increasing at {a}")
    opens, highs, lows, closes = (data[k].tolist() for k in ("o", "h", "l", "c"))

    out_ts, out_o, out_h, out_l, out_c = [], [], [], [], []
    for i in range(len(ts)):
        t = ts[i]
        if t < KEEP_FROM or t >= KEEP_TO:
            continue
        if market == "US30" and US30_DROP_FROM <= t < US30_DROP_TO:
            continue
        o, h, l, c = opens[i], highs[i], lows[i], closes[i]
        if o == h and h == l and l == c:
            continue
        out_ts.append(t)
        out_o.append(o)
        out_h.append(h)
        out_l.append(l)
        out_c.append(c)
    return out_ts, out_o, out_h, out_l, out_c


def make_setup_bars(ts, opens, highs, lows, closes):
    """5-minute bars: one for every slot that has at least one kept 1-minute bar."""
    b_t, b_o, b_h, b_l, b_c = [], [], [], [], []
    current = None
    for i in range(len(ts)):
        slot = (ts[i] // MIN_NS) // TF_MIN
        if slot != current:
            current = slot
            b_t.append(slot * TF_NS)
            b_o.append(opens[i])
            b_h.append(highs[i])
            b_l.append(lows[i])
            b_c.append(closes[i])
        else:
            if highs[i] > b_h[-1]:
                b_h[-1] = highs[i]
            if lows[i] < b_l[-1]:
                b_l[-1] = lows[i]
            b_c[-1] = closes[i]
    return b_t, b_o, b_h, b_l, b_c


def trading_days(bar_t):
    """Trading day of each bar = New York calendar date of (open time + 7 hours)."""
    shifted = pd.DatetimeIndex(np.asarray(bar_t, dtype="int64") + 7 * 60 * MIN_NS, tz="UTC").tz_convert(NY)
    stamps = shifted.year * 10000 + shifted.month * 100 + shifted.day
    days = []          # list of dates, in order
    day_of_bar = []    # position in `days` for every bar
    first, last = [], []
    previous = None
    for i, stamp in enumerate(stamps.tolist()):
        if stamp != previous:
            if previous is not None and stamp < previous:
                raise SystemExit("trading days are not in order")
            previous = stamp
            days.append(dt.date(stamp // 10000, (stamp // 100) % 100, stamp % 100))
            first.append(i)
            last.append(i)
        else:
            last[-1] = i
        day_of_bar.append(len(days) - 1)
    return days, day_of_bar, first, last


def wilder_atr(highs, lows, closes):
    n = len(highs)
    atr = [math.nan] * n
    tr = [0.0] * n
    for i in range(n):
        if i == 0:
            tr[i] = highs[i] - lows[i]
        else:
            tr[i] = max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1]))
    if n >= ATR_N:
        total = 0.0
        for i in range(ATR_N):
            total += tr[i]
        atr[ATR_N - 1] = total / ATR_N
        for i in range(ATR_N, n):
            atr[i] = ((ATR_N - 1) * atr[i - 1] + tr[i]) / ATR_N
    return atr


# ---------------------------------------------------------------- levels

def equal_low_levels(lows, atr, day_of_bar, day_last):
    """All EQ_LOW levels on the given low series.

    Returns parallel lists ordered by start: start (first usable bar, p2+3; the level starts at
    the close of bar p2+2), price, trading-day position of p1, and taken (first bar from start
    with low < price, searched only while the level can still be used; NEVER if none).
    """
    n = len(lows)
    low_arr = np.asarray(lows, dtype="float64")
    pivots = []
    for p in range(2, n - 2):
        v = lows[p]
        if v < lows[p - 1] and v < lows[p - 2] and v <= lows[p + 1] and v <= lows[p + 2]:
            pivots.append(p)
    last_day = len(day_last) - 1
    starts, prices, p1_days, takens = [], [], [], []
    for a in range(len(pivots)):
        p2 = pivots[a]
        band_atr = atr[p2 + 2]
        if math.isnan(band_atr):
            continue
        band = 0.10 * band_atr
        low2 = lows[p2]
        oldest_day = day_of_bar[p2] - 1
        k = a - 1
        while k >= 0:
            p1 = pivots[k]
            k -= 1
            if day_of_bar[p1] < oldest_day:
                break
            low1 = lows[p1]
            if abs(low1 - low2) > band:
                continue
            if low1 <= low2:
                price, q = low1, p1
            else:
                price, q = low2, p2
            if float(low_arr[q + 1 : p2 + 3].min()) < price:
                continue
            start = p2 + 3
            taken = NEVER
            end = day_last[min(day_of_bar[p1] + 1, last_day)]
            if start <= end:
                hits = np.nonzero(low_arr[start : end + 1] < price)[0]
                if len(hits):
                    taken = start + int(hits[0])
            starts.append(start)
            prices.append(price)
            p1_days.append(day_of_bar[p1])
            takens.append(taken)
    return starts, prices, p1_days, takens


class View:
    """Bars as one side sees them. sign = 1: real prices. sign = -1: mirrored prices."""

    def __init__(self, sign, opens, highs, lows, closes, eq_low, eq_high):
        self.sign = sign
        if sign == 1:
            self.o = np.asarray(opens, dtype="float64")
            self.h = np.asarray(highs, dtype="float64")
            self.l = np.asarray(lows, dtype="float64")
            self.c = np.asarray(closes, dtype="float64")
        else:
            self.o = -np.asarray(opens, dtype="float64")
            self.h = -np.asarray(lows, dtype="float64")
            self.l = -np.asarray(highs, dtype="float64")
            self.c = -np.asarray(closes, dtype="float64")
        # (starts, prices, p1_days, takens); prices already in this view's coordinates
        self.entry_eq = eq_low    # low-side levels of this view
        self.target_eq = eq_high  # high-side levels of this view


def session_entry_levels(view, day, day_first, day_last, sess_lo):
    """Low-side level prices of a session (PDL, DAY_LOW, EQ_LOW), one per price."""
    prices = set()
    first = day_first[day]
    if day > 0:
        pdl = float(view.l[day_first[day - 1] : day_last[day - 1] + 1].min())
        if sess_lo == first or float(view.l[first:sess_lo].min()) >= pdl:
            prices.add(pdl)
    if sess_lo > first:
        prices.add(float(view.l[first:sess_lo].min()))
    starts, eq_prices, p1_days, takens = view.entry_eq
    lo = bisect.bisect_left(starts, day_first[max(day - 1, 0)])
    hi = bisect.bisect_right(starts, sess_lo)  # started at or before X: close of bar p2+2 <= X
    for e in range(lo, hi):
        if p1_days[e] >= day - 1 and takens[e] >= sess_lo:
            prices.add(eq_prices[e])
    return prices


def target_level(view, day, day_first, day_last, sess_lo, i, order_price):
    """Lowest untaken, started high-side level above the order price at the close of bar i."""
    best = None
    first = day_first[day]
    candidates = []
    if day > 0:
        pdh = float(view.h[day_first[day - 1] : day_last[day - 1] + 1].max())
        if float(view.h[first : i + 1].max()) <= pdh:
            candidates.append(pdh)
    if sess_lo > first:
        day_high = float(view.h[first:sess_lo].max())
        if float(view.h[sess_lo : i + 1].max()) <= day_high:
            candidates.append(day_high)
    starts, eq_prices, p1_days, takens = view.target_eq
    lo = bisect.bisect_left(starts, day_first[max(day - 1, 0)])
    hi = bisect.bisect_right(starts, i + 1)  # started: bar p2+2 has closed by the close of bar i
    for e in range(lo, hi):
        if p1_days[e] >= day - 1 and takens[e] > i:
            candidates.append(eq_prices[e])
    for price in candidates:
        if price > order_price and (best is None or price < best):
            best = price
    return best


# ---------------------------------------------------------------- engine

class Proc:
    """One level in one session."""

    def __init__(self, view, price):
        self.view = view
        self.price = price                      # in view coordinates
        self.key = (view.sign, view.sign * price)  # side and real price
        self.state = "wait_b"                   # wait_b, seek_r, order, trade, done
        self.b = -1
        self.extreme = math.inf


def run_market(market, cost, touch, stop_buffer=0.10):
    ts1, o1, h1, l1, c1 = load_minutes(market)
    bar_t, opens, highs, lows, closes = make_setup_bars(ts1, o1, h1, l1, c1)
    del ts1, o1, h1, l1, c1
    days, day_of_bar, day_first, day_last = trading_days(bar_t)
    atr = wilder_atr(highs, lows, closes)

    neg_highs = [-x for x in highs]
    eq_low_real = equal_low_levels(lows, atr, day_of_bar, day_last)        # real EQ_LOW
    eq_high_mirror = equal_low_levels(neg_highs, atr, day_of_bar, day_last)  # real EQ_HIGH, prices negated

    def negated(levels):
        return (levels[0], [-p for p in levels[1]], levels[2], levels[3])

    long_view = View(1, opens, highs, lows, closes, eq_low_real, negated(eq_high_mirror))
    short_view = View(-1, opens, highs, lows, closes, eq_high_mirror, negated(eq_low_real))

    trades = []

    for day in range(len(days)):
        date = days[day]
        if date < FIRST_DAY or date > LAST_DAY:
            continue
        if market == "US30" and date == US30_NO_TRADE_DAY:
            continue
        first_of_day = day_first[day]
        pair_count = {}
        finished = set()

        for (sh, sm, eh, em) in SESSIONS:
            start_ns = ny_ns(date.year, date.month, date.day, sh, sm)
            end_ns = ny_ns(date.year, date.month, date.day, eh, em)
            sess_lo = bisect.bisect_left(bar_t, start_ns)
            sess_hi = bisect.bisect_left(bar_t, end_ns)
            if sess_lo >= sess_hi:
                continue
            if day_of_bar[sess_lo] != day or day_of_bar[sess_hi - 1] != day:
                raise SystemExit(f"{market} {date}: session bars are not in the session's trading day")
            last_bar = sess_hi - 1
            window = f"{sh:02d}:{sm:02d}"

            procs = []
            for view in (long_view, short_view):
                for price in sorted(session_entry_levels(view, day, day_first, day_last, sess_lo)):
                    proc = Proc(view, price)
                    if proc.key in finished:
                        continue
                    procs.append(proc)

            order = None     # dict: proc, P, stop, target, r, last_live
            position = None  # dict: proc, P, stop, target, r, fill, fill_bar

            def close_trade(pos, exit_bar, exit_price, reason):
                view = pos["proc"].view
                s = view.sign
                risk = pos["P"] - pos["stop"]
                r_mult = (exit_price - pos["fill"] - 2 * cost) / risk
                trades.append(
                    {
                        "market": market,
                        "date": date.isoformat(),
                        "window": window,
                        "side": s,
                        "signal_ts": bar_t[pos["r"]],
                        "entry_ts": bar_t[pos["fill_bar"]],
                        "exit_ts": bar_t[exit_bar],
                        "order_price": s * pos["P"],
                        "fill_price": s * pos["fill"],
                        "stop": s * pos["stop"],
                        "target": s * pos["target"],
                        "exit_price": s * exit_price,
                        "reason": reason,
                        "r": r_mult,
                    }
                )
                proc = pos["proc"]
                if reason == "stop":
                    proc.state = "seek_r"     # the exit bar becomes b for a new pair
                    proc.b = exit_bar
                    proc.extreme = math.inf
                else:
                    proc.state = "done"
                    finished.add(proc.key)

            for j in range(sess_lo, sess_hi):
                # ---- 1. open position (filled on an earlier bar)
                if position is not None:
                    view = position["proc"].view
                    lo_j = float(view.l[j])
                    hi_j = float(view.h[j])
                    if lo_j <= position["stop"]:
                        close_trade(position, j, min(position["stop"], float(view.o[j])), "stop")
                        position = None
                    elif (hi_j >= position["target"]) if touch else (hi_j >= position["target"] + TICK):
                        close_trade(position, j, position["target"], "target")
                        position = None
                    elif j == last_bar:
                        close_trade(position, j, float(view.c[j]), "time")
                        position = None
                # ---- 2. pending order
                elif order is not None:
                    proc = order["proc"]
                    view = proc.view
                    lo_j = float(view.l[j])
                    hi_j = float(view.h[j])
                    if hi_j >= order["P"]:
                        pos = dict(order)
                        pos["fill"] = max(order["P"], float(view.o[j]))
                        pos["fill_bar"] = j
                        order = None
                        proc.state = "trade"
                        if lo_j <= pos["stop"]:
                            close_trade(pos, j, pos["stop"], "stop")
                        elif j == last_bar:
                            close_trade(pos, j, float(view.c[j]), "time")
                        else:
                            position = pos
                    elif lo_j < order["extreme"]:
                        order = None
                        proc.state = "seek_r"   # this bar becomes b for a new pair
                        proc.b = j
                        proc.extreme = math.inf
                    elif j >= order["last_live"]:
                        order = None
                        proc.state = "done"
                        finished.add(proc.key)

                # ---- 3. levels: first break bar, then the close back above the level
                wanted = []
                for proc in procs:
                    view = proc.view
                    if proc.state == "wait_b":
                        if float(view.l[j]) < proc.price - TICK:
                            proc.state = "seek_r"
                            proc.b = j
                            proc.extreme = math.inf
                    if proc.state != "seek_r":
                        continue
                    lo_j = float(view.l[j])
                    if lo_j < proc.extreme:
                        proc.extreme = lo_j
                    close_j = float(view.c[j])
                    if not close_j > proc.price:
                        if j - proc.b >= 6:
                            proc.state = "done"
                            finished.add(proc.key)
                        continue
                    # pair found: r = j (j opens inside the session because the loop only walks session bars)
                    n_pair = pair_count.get(proc.key, 0) + 1
                    pair_count[proc.key] = n_pair
                    proc.state = "done"       # becomes "order" below if an order is created
                    finished.add(proc.key)
                    if n_pair > 2:
                        continue
                    day_open = float(view.o[first_of_day])
                    hi_day = float(view.h[first_of_day : j + 1].max())
                    lo_day = float(view.l[first_of_day : j + 1].min())
                    if close_j < day_open and abs(close_j - day_open) / (hi_day - lo_day) >= 0.6:
                        continue
                    atr_r = atr[j]
                    if math.isnan(atr_r):
                        continue
                    order_price = float(view.h[j]) + TICK
                    stop = proc.extreme - stop_buffer * atr_r  # Amendment 1: only this buffer changes
                    level = target_level(view, day, day_first, day_last, sess_lo, j, order_price)
                    if level is None:
                        continue
                    target = level - 0.10 * atr_r
                    risk = order_price - stop
                    if risk <= 0:
                        continue
                    rr = (target - order_price) / risk
                    if rr < 2.0:
                        continue
                    wanted.append((proc, order_price, stop, target))

                # ---- 4. at most one order or position per market
                if wanted and order is None and position is None:
                    wanted.sort(key=lambda w: (0 if w[0].view.sign == 1 else 1, w[0].key[1]))
                    proc, order_price, stop, target = wanted[0]
                    proc.state = "order"
                    finished.discard(proc.key)
                    order = {
                        "proc": proc,
                        "P": order_price,
                        "stop": stop,
                        "target": target,
                        "r": j,
                        "extreme": proc.extreme,
                        "last_live": min(j + 3, last_bar),
                    }
            # session over: nothing is carried to the next session
            if position is not None:
                raise SystemExit(f"{market} {date} {window}: a trade is still open after the last bar")
            for proc in procs:
                # seek_r: no bar inside the session closed back above the level
                if proc.state in ("order", "trade", "seek_r"):
                    finished.add(proc.key)
    return trades


COLUMNS = [
    "market", "date", "window", "side", "signal_ts", "entry_ts", "exit_ts",
    "order_price", "fill_price", "stop", "target", "exit_price", "reason", "r",
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output")
    parser.add_argument("--spread-mult", type=float, required=True)
    parser.add_argument("--fill", choices=("through", "touch"), required=True)
    parser.add_argument("--stop-buffer", type=float, default=0.10)
    args = parser.parse_args()

    rows = []
    for market in MARKETS:
        cost = SPREAD[market] * args.spread_mult / 2 + SLIP[market]
        trades = run_market(market, cost, args.fill == "touch", args.stop_buffer)
        trades.sort(key=lambda t: (t["entry_ts"], t["signal_ts"]))
        print(f"{market} {len(trades)}")
        rows.extend(trades)
    frame = pd.DataFrame(rows, columns=COLUMNS)
    for col in ("side", "signal_ts", "entry_ts", "exit_ts"):
        frame[col] = frame[col].astype("int64")
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out, index=False, float_format="%.17g")


if __name__ == "__main__":
    main()
