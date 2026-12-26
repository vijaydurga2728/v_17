"""Cycle 42, Silver Bullet (3-minute bars): independent second program.

Written from docs/superpowers/specs/2026-12-26-c42-three-setups-prereg.md only.
It does not import the v17 package and shares no code with the main program.

Call:
    python scripts/check_c42_silver_bullet.py <output csv> --spread-mult <1.0|1.5|2.0> --fill <through|touch>

It writes the pooled trade file and prints the number of trades per market. Nothing else is printed.

Method: one plain state machine per market that walks the 3-minute bars in time order.
"""

from __future__ import annotations

import argparse
import bisect
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
YEARS = range(2018, 2024)  # 2018 to 2023 only; 2024 and later are never opened
NY = "America/New_York"

TF_MIN = 3
NS_MIN = 60_000_000_000
TICK = 0.01
ATR_N = 14
BUF = 0.10  # buffer in ATRs: gap size, equal-level tolerance, stop and target offsets
DISP_N = 20
DISP_MULT = 1.5
MIN_RR = 2.0
WINDOWS = (180, 600, 840)  # window starts in New York minutes of the day: 03:00, 10:00, 14:00
WIN_LEN = 60
X_BEFORE = 60  # X = window start - 60 minutes
EXIT_AFTER = 45  # last bar closes at or before window end + 45 minutes

MARKETS = ("US100", "US500", "US30")
SPREAD = {"US100": 1.4, "US500": 0.6, "US30": 2.0}
SLIP = {"US100": 0.5, "US500": 0.3, "US30": 0.5}

KEEP_FROM = pd.Timestamp("2018-04-12 17:00", tz=NY).value
KEEP_TO = pd.Timestamp("2023-12-29 17:00", tz=NY).value
US30_BAD_FROM = pd.Timestamp("2020-03-10 17:00", tz=NY).value
US30_BAD_TO = pd.Timestamp("2020-03-31 17:00", tz=NY).value
US30_NO_TRADE_DAY = "2020-04-01"
FIRST_DAY = "2018-04-16"
LAST_DAY = "2023-12-29"

COLUMNS = [
    "market", "date", "window", "side", "signal_ts", "entry_ts", "exit_ts",
    "order_price", "fill_price", "stop", "target", "exit_price", "reason", "r",
]


# --------------------------------------------------------------------------- data


def load_minutes(market: str) -> pd.DataFrame:
    """1-minute mid bars: columns ts (UTC ns, int64), o, h, l, c. Filtered as the spec says."""
    parts = []
    for year in YEARS:
        if market == "US100":
            path = REPO / "data" / "parquet" / "USATECHIDXUSD" / "1m" / f"year={year}" / "part-00.parquet"
            raw = pd.read_parquet(path, columns=["ts", "open", "high", "low", "close"])
            ts = pd.DatetimeIndex(raw["ts"]).tz_convert("UTC").tz_localize(None).as_unit("ns").asi8
            part = pd.DataFrame(
                {
                    "ts": ts,
                    "o": raw["open"].to_numpy(float),
                    "h": raw["high"].to_numpy(float),
                    "l": raw["low"].to_numpy(float),
                    "c": raw["close"].to_numpy(float),
                }
            )
        else:
            symbol = "USA500IDXUSD" if market == "US500" else "USA30IDXUSD"
            path = REPO / "data" / "bars_m1_paired" / symbol / f"year={year}" / "part-00.parquet"
            raw = pd.read_parquet(
                path,
                columns=["ts_utc", "bid_o", "bid_h", "bid_l", "bid_c", "ask_o", "ask_h", "ask_l", "ask_c"],
            )
            part = pd.DataFrame(
                {
                    "ts": raw["ts_utc"].to_numpy("int64"),
                    "o": (raw["bid_o"].to_numpy(float) + raw["ask_o"].to_numpy(float)) / 2,
                    "h": (raw["bid_h"].to_numpy(float) + raw["ask_h"].to_numpy(float)) / 2,
                    "l": (raw["bid_l"].to_numpy(float) + raw["ask_l"].to_numpy(float)) / 2,
                    "c": (raw["bid_c"].to_numpy(float) + raw["ask_c"].to_numpy(float)) / 2,
                }
            )
        parts.append(part)
    m1 = pd.concat(parts, ignore_index=True).sort_values("ts", kind="stable").reset_index(drop=True)
    if m1["ts"].duplicated().any():
        raise SystemExit(f"{market}: duplicate 1-minute timestamps")

    flat = (m1["o"] == m1["h"]) & (m1["h"] == m1["l"]) & (m1["l"] == m1["c"])
    keep = ~flat & (m1["ts"] >= KEEP_FROM) & (m1["ts"] < KEEP_TO)
    if market == "US30":
        keep &= ~((m1["ts"] >= US30_BAD_FROM) & (m1["ts"] < US30_BAD_TO))
    return m1[keep].reset_index(drop=True)


def build_setup_bars(m1: pd.DataFrame) -> dict:
    """3-minute bars from the kept 1-minute bars. One bar per slot that has at least one minute."""
    ts = m1["ts"].to_numpy()
    o1 = m1["o"].to_numpy()
    h1 = m1["h"].to_numpy()
    l1 = m1["l"].to_numpy()
    c1 = m1["c"].to_numpy()
    slots, opens, highs, lows, closes = [], [], [], [], []
    cur = None
    for k in range(len(ts)):
        slot = int(ts[k]) // NS_MIN // TF_MIN
        if slot != cur:
            cur = slot
            slots.append(slot)
            opens.append(float(o1[k]))
            highs.append(float(h1[k]))
            lows.append(float(l1[k]))
            closes.append(float(c1[k]))
        else:
            if h1[k] > highs[-1]:
                highs[-1] = float(h1[k])
            if l1[k] < lows[-1]:
                lows[-1] = float(l1[k])
            closes[-1] = float(c1[k])

    open_ns = np.array(slots, dtype="int64") * TF_MIN * NS_MIN
    local = pd.DatetimeIndex(open_ns, tz="UTC").tz_convert(NY)
    local_day = (local.tz_localize(None).normalize().asi8 // (1440 * NS_MIN)).astype("int64")
    local_min = (local.hour * 60 + local.minute).to_numpy().astype("int64")
    # trading day = New York calendar date of (open time + 7 hours)
    plus7 = pd.DatetimeIndex(open_ns + 7 * 60 * NS_MIN, tz="UTC").tz_convert(NY)
    td_day = (plus7.tz_localize(None).normalize().asi8 // (1440 * NS_MIN)).astype("int64")
    return {
        "slot": slots,
        "ns": open_ns.tolist(),
        "o": opens,
        "h": highs,
        "l": lows,
        "c": closes,
        "local_day": local_day.tolist(),
        "local_min": local_min.tolist(),
        "td_day": td_day.tolist(),
    }


def wilder_atr(h: list, l: list, c: list) -> list:
    n = len(h)
    atr = [None] * n
    tr = [0.0] * n
    for i in range(n):
        if i == 0:
            tr[i] = h[i] - l[i]
        else:
            tr[i] = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
    if n >= ATR_N:
        atr[ATR_N - 1] = sum(tr[0:ATR_N]) / ATR_N
        for i in range(ATR_N, n):
            atr[i] = ((ATR_N - 1) * atr[i - 1] + tr[i]) / ATR_N
    return atr


# --------------------------------------------------------------------------- engine


class Level:
    __slots__ = ("price", "kind", "window", "p1_td")

    def __init__(self, price: float, kind: str, window: int = -1, p1_td: int = -1):
        self.price = price
        self.kind = kind  # "PD", "DAY" or "EQ"
        self.window = window  # DAY only: start minute of its window
        self.p1_td = p1_td  # EQ only: trading-day number of pivot p1


def day_text(day_number: int) -> str:
    return str(np.datetime64(int(day_number), "D"))


def run_market(
    market: str, mult: float, fill_mode: str, diag: dict, merge_taken: bool = False, stop_buffer: float = BUF
) -> list:
    bars = build_setup_bars(load_minutes(market))
    slot, ns, o, h, l, c = bars["slot"], bars["ns"], bars["o"], bars["h"], bars["l"], bars["c"]
    local_day, local_min, td_day = bars["local_day"], bars["local_min"], bars["td_day"]
    n = len(ns)
    atr = wilder_atr(h, l, c)
    body = np.abs(np.array(c) - np.array(o))
    cost = SPREAD[market] * mult / 2 + SLIP[market]
    touch = fill_mode == "touch"

    # trading-day number of each bar = position in the market's trading-day list
    td = [0] * n
    for i in range(1, n):
        td[i] = td[i - 1] if td_day[i] == td_day[i - 1] else td[i - 1] + 1

    def is_displacement(j: int) -> bool:
        if j < DISP_N:
            return False
        return float(body[j]) >= DISP_MULT * float(body[j - DISP_N:j].mean())

    def window_of(i: int) -> int:
        m = local_min[i]
        for w in WINDOWS:
            if w <= m < w + WIN_LEN:
                return w
        return -1

    # ---- state
    lows: list = []  # untaken low-side levels that have started
    highs: list = []  # untaken high-side levels that have started
    low_max = -np.inf  # highest price among `lows`
    high_min = np.inf  # lowest price among `highs`
    pend_low: list = []  # prices of low-side levels penetrated at the previous bar, not yet closed back
    pend_high: list = []
    unused_long: list = []  # (r, extreme) long sweep events not yet used
    unused_short: list = []
    piv_high: list = []  # recent pivot-high bar numbers
    piv_low: list = []
    taken_log: dict = {}  # (side, price) -> last trading-day number at which the taken level is alive

    cur_td = -1
    day_hi = None
    day_lo = None
    prev_hi = None
    prev_lo = None
    day_started: set = set()

    win_state: dict = {}  # (local day, window) -> [filled trades, last reason, last exit bar]
    order = None
    pos = None
    trades: list = []

    def note_taken(side: str, level: Level) -> None:
        # a taken PD or DAY level lives to the end of its trading day, a taken EQ level one day past p1's
        alive_to = level.p1_td + 1 if level.kind == "EQ" else cur_td
        key = (side, level.price)
        if taken_log.get(key, -1) < alive_to:
            taken_log[key] = alive_to

    def note_new(side: str, price: float, tdn: int) -> bool:
        """True when a level of the same side and price was taken earlier and is still alive at day tdn.

        Default reading: every level keeps its own start, so the new one is untaken (return value ignored).
        With --one-level-taken the new one is treated as the same, already taken, level and is not made.
        """
        if taken_log.get((side, price), -1) >= tdn:
            diag["same_price_after_taken"] = diag.get("same_price_after_taken", 0) + 1
            return merge_taken
        return False

    def close_trade(j: int, exit_price: float, reason: str) -> None:
        nonlocal pos
        p = pos
        if p["side"] == 1:
            r = (exit_price - p["fill"] - 2 * cost) / p["risk"]
        else:
            r = (p["fill"] - exit_price - 2 * cost) / p["risk"]
        state = win_state[p["wkey"]]
        state[1] = reason
        state[2] = j
        trades.append(
            {
                "market": market,
                "date": day_text(p["wkey"][0]),
                "window": f"{p['wkey'][1] // 60:02d}:{p['wkey'][1] % 60:02d}",
                "side": p["side"],
                "signal_ts": ns[p["signal"]],
                "entry_ts": ns[p["entry"]],
                "exit_ts": ns[j],
                "order_price": p["P"],
                "fill_price": p["fill"],
                "stop": p["stop"],
                "target": p["target"],
                "exit_price": exit_price,
                "reason": reason,
                "r": r,
            }
        )
        pos = None

    for j in range(n):
        # ---------------------------------------------------- A. levels that start with this bar
        if td[j] != cur_td:
            prev_hi, prev_lo = day_hi, day_lo
            cur_td = td[j]
            day_hi = None
            day_lo = None
            day_started = set()
            lows = [L for L in lows if L.kind == "EQ" and L.p1_td >= cur_td - 1]
            highs = [L for L in highs if L.kind == "EQ" and L.p1_td >= cur_td - 1]
            if prev_hi is not None:
                if not note_new("H", prev_hi, cur_td):
                    highs.append(Level(prev_hi, "PD"))
                if not note_new("L", prev_lo, cur_td):
                    lows.append(Level(prev_lo, "PD"))
            low_max = max((L.price for L in lows), default=-np.inf)
            high_min = min((L.price for L in highs), default=np.inf)
            unused_long = [e for e in unused_long if e[0] >= j - 2]
            unused_short = [e for e in unused_short if e[0] >= j - 2]

        if local_day[j] == td_day[j]:
            for w in WINDOWS:
                if w not in day_started and local_min[j] >= w - X_BEFORE:
                    day_started.add(w)
                    if day_hi is not None:  # at least one bar of T closed by X
                        if not note_new("H", day_hi, cur_td):
                            highs.append(Level(day_hi, "DAY", window=w))
                            high_min = min(high_min, day_hi)
                        if not note_new("L", day_lo, cur_td):
                            lows.append(Level(day_lo, "DAY", window=w))
                            low_max = max(low_max, day_lo)

        # ---------------------------------------------------- B. sweeps that complete at this bar (r = s + 1)
        long_ext = None
        short_ext = None
        for price in pend_low:
            if c[j] > price:
                e = min(l[j - 1], l[j])
                long_ext = e if long_ext is None else min(long_ext, e)
        for price in pend_high:
            if c[j] < price:
                e = max(h[j - 1], h[j])
                short_ext = e if short_ext is None else max(short_ext, e)
        pend_low = []
        pend_high = []

        # ---------------------------------------------------- C. levels taken or penetrated by this bar
        if l[j] < low_max:
            keep = []
            for L in lows:
                if l[j] < L.price - TICK:  # penetrated at s = j
                    note_taken("L", L)
                    if c[j] > L.price:
                        long_ext = l[j] if long_ext is None else min(long_ext, l[j])
                    else:
                        pend_low.append(L.price)
                elif l[j] < L.price:  # taken, can never be swept
                    note_taken("L", L)
                else:
                    keep.append(L)
            lows = keep
            low_max = max((L.price for L in lows), default=-np.inf)
        if h[j] > high_min:
            keep = []
            for L in highs:
                if h[j] > L.price + TICK:
                    note_taken("H", L)
                    if c[j] < L.price:
                        short_ext = h[j] if short_ext is None else max(short_ext, h[j])
                    else:
                        pend_high.append(L.price)
                elif h[j] > L.price:
                    note_taken("H", L)
                else:
                    keep.append(L)
            highs = keep
            high_min = min((L.price for L in highs), default=np.inf)
        if long_ext is not None:
            unused_long.append((j, long_ext))
        if short_ext is not None:
            unused_short.append((j, short_ext))

        # ---------------------------------------------------- D. open position or pending order on this bar
        if pos is not None:
            if pos["side"] == 1:
                if l[j] <= pos["stop"]:
                    close_trade(j, min(pos["stop"], o[j]), "stop")
                elif (h[j] >= pos["target"]) if touch else (h[j] >= pos["target"] + TICK):
                    close_trade(j, pos["target"], "target")
                elif j == pos["last"]:
                    close_trade(j, c[j], "time")
            else:
                if h[j] >= pos["stop"]:
                    close_trade(j, max(pos["stop"], o[j]), "stop")
                elif (l[j] <= pos["target"]) if touch else (l[j] <= pos["target"] - TICK):
                    close_trade(j, pos["target"], "target")
                elif j == pos["last"]:
                    close_trade(j, c[j], "time")
        elif order is not None:
            if ns[j] >= order["end_ns"]:
                order = None  # first bar that opens at or after the window end
            else:
                P = order["P"]
                if order["side"] == 1:
                    filled = (l[j] <= P) if touch else (l[j] <= P - TICK)
                    cancelled = h[j] >= order["target"] or l[j] < order["extreme"]
                else:
                    filled = (h[j] >= P) if touch else (h[j] >= P + TICK)
                    cancelled = l[j] <= order["target"] or h[j] > order["extreme"]
                if filled:  # fill wins over a cancel on the same bar
                    last = bisect.bisect_right(ns, order["end_ns"] + (EXIT_AFTER - TF_MIN) * NS_MIN) - 1
                    last = max(last, j)
                    pos = {
                        "side": order["side"], "P": P, "fill": P, "stop": order["stop"],
                        "target": order["target"], "risk": order["risk"], "signal": order["signal"],
                        "entry": j, "last": last, "wkey": order["wkey"],
                    }
                    state = win_state.setdefault(order["wkey"], [0, None, -1])
                    state[0] += 1
                    state[1] = None
                    order = None
                    # on the fill bar only the stop is checked
                    if pos["side"] == 1 and l[j] <= pos["stop"]:
                        close_trade(j, pos["stop"], "stop")
                    elif pos["side"] == -1 and h[j] >= pos["stop"]:
                        close_trade(j, pos["stop"], "stop")
                    elif j == pos["last"]:
                        close_trade(j, c[j], "time")
                elif cancelled:
                    order = None

        # ---------------------------------------------------- E. the close of this bar
        # E1. pivot at p = j - 2 is now confirmed; equal-level pairs with p2 = p start at this close
        p = j - 2
        if p >= 2 and j + 1 < n and atr[j] is not None:
            use_td = td[j + 1]  # first bar at which the new level can be used
            tol = BUF * atr[j]
            if h[p] > h[p - 1] and h[p] > h[p - 2] and h[p] >= h[p + 1] and h[p] >= h[p + 2]:
                piv_high = [q for q in piv_high if td[q] >= use_td - 1]
                for p1 in piv_high:
                    if abs(h[p1] - h[p]) <= tol:
                        if h[p1] >= h[p]:  # the higher one is p1 (also when equal)
                            price = h[p1]
                            ok = max(h[p1 + 1:j + 1]) <= price
                        else:
                            price = h[p]
                            ok = max(h[p + 1:j + 1]) <= price
                        if ok and not note_new("H", price, use_td):
                            highs.append(Level(price, "EQ", p1_td=td[p1]))
                            if price < high_min:
                                high_min = price
                piv_high.append(p)
            if l[p] < l[p - 1] and l[p] < l[p - 2] and l[p] <= l[p + 1] and l[p] <= l[p + 2]:
                piv_low = [q for q in piv_low if td[q] >= use_td - 1]
                for p1 in piv_low:
                    if abs(l[p1] - l[p]) <= tol:
                        if l[p1] <= l[p]:
                            price = l[p1]
                            ok = min(l[p1 + 1:j + 1]) >= price
                        else:
                            price = l[p]
                            ok = min(l[p + 1:j + 1]) >= price
                        if ok and not note_new("L", price, use_td):
                            lows.append(Level(price, "EQ", p1_td=td[p1]))
                            if price > low_max:
                                low_max = price
                piv_low.append(p)
        elif p >= 2 and j + 1 < n:
            # no ATR yet: pivots are still remembered, but no level can be made at this close
            if h[p] > h[p - 1] and h[p] > h[p - 2] and h[p] >= h[p + 1] and h[p] >= h[p + 2]:
                piv_high.append(p)
            if l[p] < l[p - 1] and l[p] < l[p - 2] and l[p] <= l[p + 1] and l[p] <= l[p + 2]:
                piv_low.append(p)

        # E2. signal at the close of bar i = j
        i = j
        w = window_of(i)
        if w < 0 or i < 2 or atr[i] is None:
            pass
        elif not (local_day[i - 1] == local_day[i] and window_of(i - 1) == w):
            pass
        elif not (slot[i] - slot[i - 1] == 1 and slot[i - 1] - slot[i - 2] == 1):
            pass
        else:
            side = 0
            if l[i] > h[i - 2] and l[i] - h[i - 2] >= BUF * atr[i]:
                side = 1
            elif h[i] < l[i - 2] and l[i - 2] - h[i] >= BUF * atr[i]:
                side = -1
            if side != 0 and is_displacement(i - 1):
                x_min = w - X_BEFORE
                end_min = w + WIN_LEN
                events = unused_long if side == 1 else unused_short
                good = [
                    e for e in events
                    if e[0] <= i - 2 and local_day[e[0]] == local_day[i] and x_min <= local_min[e[0]] < end_min
                ]
                if good:
                    r_bar, extreme = max(good, key=lambda e: e[0])
                    # every sweep event of this side with r <= i-2 is now used, whatever happens next
                    left = [e for e in events if e[0] > i - 2]
                    if side == 1:
                        unused_long = left
                    else:
                        unused_short = left

                    wkey = (local_day[i], w)
                    state = win_state.get(wkey)
                    allowed = (
                        state is None
                        or state[0] == 0
                        or (state[0] == 1 and state[1] == "stop" and r_bar > state[2])
                    )
                    if allowed:
                        A = atr[i]
                        if side == 1:
                            P = l[i]
                            stop = extreme - stop_buffer * A
                            cands = [
                                L.price for L in highs
                                if L.price > P
                                and (L.kind != "DAY" or L.window == w)
                                and (L.kind != "EQ" or L.p1_td >= td[i] - 1)
                            ]
                            target = (min(cands) - BUF * A) if cands else None
                            risk = P - stop
                            rr = ((target - P) / risk) if (target is not None and risk > 0) else None
                        else:
                            P = h[i]
                            stop = extreme + stop_buffer * A
                            cands = [
                                L.price for L in lows
                                if L.price < P
                                and (L.kind != "DAY" or L.window == w)
                                and (L.kind != "EQ" or L.p1_td >= td[i] - 1)
                            ]
                            target = (max(cands) + BUF * A) if cands else None
                            risk = stop - P
                            rr = ((P - target) / risk) if (target is not None and risk > 0) else None
                        if rr is not None and rr >= MIN_RR and order is None and pos is None:
                            end_ns = ns[i] + (end_min - local_min[i]) * NS_MIN
                            order = {
                                "side": side, "P": P, "stop": stop, "target": target, "risk": risk,
                                "extreme": extreme, "signal": i, "end_ns": end_ns, "wkey": wkey,
                            }

        # ---------------------------------------------------- F. running high and low of the trading day
        day_hi = h[j] if day_hi is None else max(day_hi, h[j])
        day_lo = l[j] if day_lo is None else min(day_lo, l[j])

    # which trades count: the trading day of a window is its New York date
    out = []
    for t in trades:
        if not (FIRST_DAY <= t["date"] <= LAST_DAY):
            continue
        if market == "US30" and t["date"] == US30_NO_TRADE_DAY:
            continue
        out.append(t)
    out.sort(key=lambda t: t["entry_ts"])
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("output_csv")
    ap.add_argument("--spread-mult", type=float, required=True)
    ap.add_argument("--fill", choices=("through", "touch"), required=True)
    ap.add_argument(
        "--stop-buffer", type=float, default=BUF,
        help="stop buffer in ATRs (Amendment 1); target buffer, gap size and equal-level tolerance stay 0.10",
    )
    ap.add_argument("--diag", action="store_true", help="print level diagnostics (no trade results) to stderr")
    ap.add_argument(
        "--one-level-taken",
        action="store_true",
        help="other reading of 'same side and price are one level': a new level equal to a taken live one is taken",
    )
    args = ap.parse_args()

    rows = []
    for market in MARKETS:
        diag: dict = {}
        trades = run_market(market, args.spread_mult, args.fill, diag, args.one_level_taken, args.stop_buffer)
        rows.extend(trades)
        print(f"{market} {len(trades)}")
        if args.diag:
            print(f"{market} diag {diag}", file=sys.stderr)

    frame = pd.DataFrame(rows, columns=COLUMNS)
    out_path = Path(args.output_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out_path, index=False, float_format="%.17g")


if __name__ == "__main__":
    main()
