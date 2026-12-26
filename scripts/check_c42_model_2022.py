"""Cycle 42, second program for the setup "2022 Model (5-minute bars)".

Written from docs/superpowers/specs/2026-12-26-c42-three-setups-prereg.md only.
It shares no code with the main program. It walks the 5-minute bars of each
market once, in time order, as a state machine.

Call:
    python scripts/check_c42_model_2022.py <output csv> --spread-mult <float> --fill <through|touch>
        [--stop-buffer <float, default 0.10>]

It writes the pooled trade file and prints the number of trades per market.
It prints no performance number.

Short trades are handled as the mirror of long trades: the short side runs the
long rules on negated prices (open, high, low, close -> -open, -low, -high,
-close). Prices are negated back when a trade is written.
"""

from __future__ import annotations

import argparse
import bisect
import heapq
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
NY = "America/New_York"
YEARS = range(2018, 2024)  # 2018 to 2023 only; later years are never opened
TICK = 0.01
TF_MIN = 5
NS_MIN = 60_000_000_000
NS_BAR = TF_MIN * NS_MIN

# market -> (kind, folder, spread, slippage)
MARKETS = {
    "US100": ("mid", "data/parquet/USATECHIDXUSD/1m", 1.4, 0.5),
    "US500": ("paired", "data/bars_m1_paired/USA500IDXUSD", 0.6, 0.3),
    "US30": ("paired", "data/bars_m1_paired/USA30IDXUSD", 2.0, 0.5),
}
MARKET_ORDER = ["US100", "US500", "US30"]

# session start, session end, in minutes after New York midnight; X = start - 60
SESSIONS = [(8 * 60 + 30, 11 * 60, "08:30"), (13 * 60 + 30, 16 * 60, "13:30")]

FIRST_DAY = "2018-04-16"
LAST_DAY = "2023-12-29"


def ny_ns(text: str) -> int:
    """UTC nanoseconds of a New York wall-clock time."""
    return int(pd.Timestamp(text, tz=NY).tz_convert("UTC").tz_localize(None).to_datetime64().astype("datetime64[ns]").astype("int64"))


KEEP_FROM = ny_ns("2018-04-12 17:00")
KEEP_TO = ny_ns("2023-12-29 17:00")
US30_DROP_FROM = ny_ns("2020-03-10 17:00")
US30_DROP_TO = ny_ns("2020-03-31 17:00")
US30_NO_TRADE_DAY = "2020-04-01"


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------
def load_minutes(market: str):
    kind, folder, _, _ = MARKETS[market]
    parts = []
    for year in YEARS:
        path = REPO / folder / f"year={year}" / "part-00.parquet"
        if kind == "mid":
            df = pd.read_parquet(path, columns=["ts", "open", "high", "low", "close"])
            ts = df["ts"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy().astype("datetime64[ns]").astype("int64")
            out = pd.DataFrame(
                {
                    "ts": ts,
                    "o": df["open"].to_numpy(float),
                    "h": df["high"].to_numpy(float),
                    "l": df["low"].to_numpy(float),
                    "c": df["close"].to_numpy(float),
                }
            )
        else:
            cols = ["ts_utc", "bid_o", "bid_h", "bid_l", "bid_c", "ask_o", "ask_h", "ask_l", "ask_c"]
            df = pd.read_parquet(path, columns=cols)
            out = pd.DataFrame(
                {
                    "ts": df["ts_utc"].to_numpy("int64"),
                    "o": (df["bid_o"].to_numpy(float) + df["ask_o"].to_numpy(float)) / 2,
                    "h": (df["bid_h"].to_numpy(float) + df["ask_h"].to_numpy(float)) / 2,
                    "l": (df["bid_l"].to_numpy(float) + df["ask_l"].to_numpy(float)) / 2,
                    "c": (df["bid_c"].to_numpy(float) + df["ask_c"].to_numpy(float)) / 2,
                }
            )
        parts.append(out)
    m1 = pd.concat(parts, ignore_index=True).sort_values("ts", kind="stable").reset_index(drop=True)
    if m1["ts"].duplicated().any():
        raise SystemExit(f"{market}: duplicate 1-minute timestamps")
    if m1[["o", "h", "l", "c"]].isna().any().any():
        raise SystemExit(f"{market}: missing prices")

    flat = (m1["o"] == m1["h"]) & (m1["h"] == m1["l"]) & (m1["l"] == m1["c"])
    keep = ~flat & (m1["ts"] >= KEEP_FROM) & (m1["ts"] < KEEP_TO)
    if market == "US30":
        keep &= ~((m1["ts"] >= US30_DROP_FROM) & (m1["ts"] < US30_DROP_TO))
    return m1[keep].reset_index(drop=True)


def make_setup_bars(m1: pd.DataFrame):
    """5-minute bars from the kept 1-minute bars, one per slot that has a bar."""
    ts = m1["ts"].to_numpy()
    slot = (ts // NS_MIN) // TF_MIN
    first = np.flatnonzero(np.r_[True, slot[1:] != slot[:-1]])
    last = np.r_[first[1:] - 1, len(ts) - 1]
    slots = slot[first]
    o = m1["o"].to_numpy()[first]
    h = np.maximum.reduceat(m1["h"].to_numpy(), first)
    low = np.minimum.reduceat(m1["l"].to_numpy(), first)
    c = m1["c"].to_numpy()[last]
    open_ns = slots * NS_BAR
    return slots, open_ns, o, h, low, c


def trading_days(open_ns: np.ndarray):
    """Trading day of a bar = New York date of (open time + 7 hours)."""
    idx = pd.DatetimeIndex(open_ns + 7 * 60 * NS_MIN, tz="UTC").tz_convert(NY).tz_localize(None).normalize()
    dates = idx.to_numpy().astype("datetime64[D]")
    uniq, td = np.unique(dates, return_inverse=True)
    if np.any(np.diff(td) < 0):
        raise SystemExit("trading days not in time order")
    return uniq, td


def session_times(day_dates: np.ndarray):
    """For each trading day: UTC ns of X, start and end of both sessions."""
    base = pd.DatetimeIndex(day_dates.astype("datetime64[ns]"))
    out = []
    for start_min, end_min, _ in SESSIONS:
        row = []
        for minutes in (start_min - 60, start_min, end_min):
            local = base + pd.Timedelta(minutes=minutes)
            utc = local.tz_localize(NY).tz_convert("UTC").tz_localize(None)
            row.append(utc.to_numpy().astype("datetime64[ns]").astype("int64").tolist())
        out.append(row)
    return out  # out[k][0|1|2][day index]


def wilder_atr(h, low, c):
    n = len(h)
    atr = [None] * n
    tr = [0.0] * n
    for i in range(n):
        if i == 0:
            tr[i] = h[i] - low[i]
        else:
            tr[i] = max(h[i] - low[i], abs(h[i] - c[i - 1]), abs(low[i] - c[i - 1]))
    if n >= 14:
        atr[13] = sum(tr[0:14]) / 14
        for i in range(14, n):
            atr[i] = (13 * atr[i - 1] + tr[i]) / 14
    return atr


# --------------------------------------------------------------------------
# One side of the market, seen as "long"
# --------------------------------------------------------------------------
class View:
    """Prices as the long rules see them. sign=+1 real prices, -1 negated."""

    def __init__(self, sign, o, h, low, c):
        self.sign = sign
        if sign == 1:
            self.O, self.H, self.L, self.C = list(o), list(h), list(low), list(c)
        else:
            self.O = [-x for x in o]
            self.H = [-x for x in low]
            self.L = [-x for x in h]
            self.C = [-x for x in c]
        self.Hnp = np.array(self.H)
        self.high_heap = []  # untaken high-side levels: (price, seq, last usable trading day)
        self.low_heap = []  # untaken low-side levels: (-price, seq, last usable trading day)
        self.pivots = []  # confirmed pivot highs, bar positions, ascending
        self.pending = []  # (level price, s): penetrated at s, close[s] not above
        self.event = None  # (first bar, extreme) of the sweep event at this bar
        self.day_acc = [None, None]  # running DAY_HIGH per session
        self.other = None


def run_market(market: str, spread_mult: float, fill: str, stop_buffer: float = 0.10):
    _, _, spread, slip = MARKETS[market]
    cost = spread * spread_mult / 2 + slip
    through = fill == "through"

    m1 = load_minutes(market)
    slots, open_ns_np, o, h, low, c = make_setup_bars(m1)
    del m1
    n = len(slots)
    day_dates, td_np = trading_days(open_ns_np)
    sess = session_times(day_dates)
    atr = wilder_atr(list(h), list(low), list(c))

    slot = slots.tolist()
    open_ns = open_ns_np.tolist()
    td = td_np.tolist()

    long_v = View(1, o, h, low, c)
    short_v = View(-1, o, h, low, c)
    long_v.other, short_v.other = short_v, long_v
    views = [long_v, short_v]

    seq = [0]

    def add_high_level(v: View, price: float, expire: int):
        """A high-side level of view v. It is a low-side level of the other view."""
        seq[0] += 1
        heapq.heappush(v.high_heap, (price, seq[0], expire))
        # other view: low-side level with price -price; max-heap key = -(-price)
        heapq.heappush(v.other.low_heap, (price, seq[0], expire))

    def bullish_gap(v: View, i: int):
        """near_edge of the bullish gap at i in view v, or None."""
        if i < 2 or atr[i] is None:
            return None
        if slot[i - 1] != slot[i - 2] + 1 or slot[i] != slot[i - 1] + 1:
            return None
        size = v.L[i] - v.H[i - 2]
        if v.L[i] > v.H[i - 2] and size >= 0.10 * atr[i]:
            return v.L[i]
        return None

    def session_of(i: int):
        """Session index k whose [X, end) holds the open of bar i, else None."""
        d = td[i]
        t = open_ns[i]
        for k in (0, 1):
            if sess[k][0][d] <= t < sess[k][2][d]:
                return k
        return None

    def is_last_session_bar(i: int, end_ns: int) -> bool:
        return i + 1 >= n or open_ns[i + 1] >= end_ns

    raids = []  # waiting for a shift bar
    setup = None  # the market's active setup (dict) or None
    sess_trades = {}  # (day index, k) -> list of trade dicts
    trades = []

    def close_trade(tr, i, price, reason):
        tr["exit_bar"] = i
        tr["exit_v"] = price
        tr["reason"] = reason

    def close_step(st, i):
        """Close of bar i >= m while the setup is active and unfilled.

        Returns False if the setup ends here."""
        v = st["view"]
        r, m = st["r"], st["m"]
        st["order"] = None
        if i == m:
            for g in range(r + 2, m + 1):
                ne = bullish_gap(v, g)
                if ne is not None and g > st["after_bar"]:
                    st["cands"].append((ne, g))
        elif i == m + 1:
            ne = bullish_gap(v, i)
            if ne is not None and i > st["after_bar"]:
                st["cands"].append((ne, i))
            if not st["cands"]:
                return False
        leg_high = max(v.H[r : i + 1])
        half = (st["extreme"] + leg_high) / 2
        best = None
        for ne, g in st["cands"]:
            if g <= i and ne <= half:
                if best is None or ne < best[0] or (ne == best[0] and g < best[1]):
                    best = (ne, g)
        if best is None:
            return True
        price = best[0]
        d = td[i]
        level = None
        for lv_price, _, expire in v.high_heap:
            if expire >= d and lv_price > price:
                if level is None or lv_price < level:
                    level = lv_price
        if level is None:
            return True
        target = level - 0.10 * st["A"]
        risk = price - st["stop"]
        if risk <= 0:
            return True
        rr = (target - price) / risk
        if rr < 2.0:
            return True
        st["order"] = (price, target, i)
        return True

    cur_first = 0
    prev_first = None
    day_created = [False, False]

    for i in range(n):
        d = td[i]
        t_open = open_ns[i]

        # ---- new trading day: PDH / PDL start with its first bar ----------
        if i == 0 or d != td[i - 1]:
            prev_first, cur_first = (cur_first if i > 0 else None), i
            for v in views:
                v.high_heap = [x for x in v.high_heap if x[2] >= d]
                heapq.heapify(v.high_heap)
                v.low_heap = [x for x in v.low_heap if x[2] >= d]
                heapq.heapify(v.low_heap)
                v.day_acc = [None, None]
            day_created = [False, False]
            if prev_first is not None:
                for v in views:
                    add_high_level(v, max(v.H[prev_first:i]), d)

        # ---- DAY_HIGH / DAY_LOW of each session start at X -----------------
        for k in (0, 1):
            if day_created[k]:
                continue
            x_ns = sess[k][0][d]
            if t_open >= x_ns:
                day_created[k] = True
                for v in views:
                    if v.day_acc[k] is not None:
                        add_high_level(v, v.day_acc[k], d)
            elif t_open + NS_BAR <= x_ns:
                for v in views:
                    if v.day_acc[k] is None or v.H[i] > v.day_acc[k]:
                        v.day_acc[k] = v.H[i]

        # ---- the active setup on this bar ----------------------------------
        if setup is not None:
            v = setup["view"]
            tr = setup["trade"]
            if tr is None:
                order = setup["order"]
                setup["order"] = None
                if t_open >= setup["end_ns"]:
                    setup = None
                elif order is not None and (v.L[i] <= order[0] - TICK if through else v.L[i] <= order[0]):
                    tr = {
                        "view": v,
                        "d": setup["d"],
                        "k": setup["k"],
                        "signal_bar": order[2],
                        "fill_bar": i,
                        "price": order[0],
                        "stop": setup["stop"],
                        "target": order[1],
                        "exit_bar": None,
                    }
                    setup["trade"] = tr
                    sess_trades.setdefault((setup["d"], setup["k"]), []).append(tr)
                    trades.append(tr)
                    if v.L[i] <= tr["stop"]:
                        close_trade(tr, i, tr["stop"], "stop")
                    elif is_last_session_bar(i, setup["end_ns"]):
                        close_trade(tr, i, v.C[i], "time")
                    if tr["exit_bar"] is not None:
                        setup = None
                elif v.L[i] < setup["extreme"]:
                    setup = None
                elif order is not None and v.H[i] >= order[1]:
                    setup = None
            else:
                if v.L[i] <= tr["stop"]:
                    close_trade(tr, i, min(tr["stop"], v.O[i]), "stop")
                elif v.H[i] >= tr["target"] + TICK if through else v.H[i] >= tr["target"]:
                    close_trade(tr, i, tr["target"], "target")
                elif is_last_session_bar(i, setup["end_ns"]):
                    close_trade(tr, i, v.C[i], "time")
                if tr["exit_bar"] is not None:
                    setup = None

        # ---- levels taken and swept by this bar -----------------------------
        for v in views:
            hi, lo, cl = v.H[i], v.L[i], v.C[i]
            done = []  # (s, extreme) of sweeps complete at this bar
            for price, s in v.pending:
                if cl > price:
                    done.append((s, min(v.L[s], lo)))
            v.pending = []
            heap = v.high_heap
            while heap and heap[0][0] < hi:
                heapq.heappop(heap)
            heap = v.low_heap
            while heap and -heap[0][0] > lo:
                neg_price, _, expire = heapq.heappop(heap)
                price = -neg_price
                if expire >= d and lo < price - TICK:
                    if cl > price:
                        done.append((i, lo))
                    else:
                        v.pending.append((price, i))
            if done:
                v.event = (min(x[0] for x in done), min(x[1] for x in done))
            else:
                v.event = None

        # ---- raids waiting for their shift bar -------------------------------
        shifted = []
        if raids:
            still = []
            for rd in raids:
                v = rd["view"]
                if v.L[i] < rd["extreme"]:
                    continue
                if v.C[i] > rd["s_high"]:
                    if rd["start_ns"] <= t_open < rd["end_ns"] and i - rd["r"] <= 12:
                        shifted.append(rd)
                    continue
                if i - rd["r"] >= 12 or t_open >= rd["end_ns"]:
                    continue  # no later bar can be a valid shift bar
                still.append(rd)
            raids = still

        # ======================= close of bar i ===============================
        # ---- pivot at i-2 is confirmed; EQ levels start at this close -------
        p = i - 2
        if p >= 2:
            for v in views:
                H = v.H
                hp = H[p]
                if hp > H[p - 1] and hp > H[p - 2] and hp >= H[p + 1] and hp >= H[p + 2]:
                    if i + 1 < n and atr[i] is not None:
                        d_next = td[i + 1]
                        tol = 0.10 * atr[i]
                        for p1 in reversed(v.pivots):
                            if td[p1] < d_next - 1:
                                break
                            h1 = H[p1]
                            if abs(h1 - hp) <= tol:
                                if h1 >= hp:
                                    price, q = h1, p1
                                else:
                                    price, q = hp, p
                                if v.Hnp[q + 1 : i + 1].max() > price:
                                    continue
                                add_high_level(v, price, td[p1] + 1)
                    v.pivots.append(p)

        # ---- sweep events complete at this bar become raids ------------------
        k = session_of(i)
        if k is not None:
            for v in views:
                if v.event is None:
                    continue
                first_s, extreme = v.event
                pos = bisect.bisect_right(v.pivots, first_s - 3) - 1
                if pos < 0:
                    continue
                raids.append(
                    {
                        "view": v,
                        "r": i,
                        "extreme": extreme,
                        "s_high": v.H[v.pivots[pos]],
                        "d": d,
                        "k": k,
                        "start_ns": sess[k][1][d],
                        "end_ns": sess[k][2][d],
                    }
                )

        # ---- the active, unfilled setup at this close ------------------------
        if setup is not None and setup["trade"] is None and i > setup["m"]:
            if not close_step(setup, i):
                setup = None

        # ---- raids whose shift bar is this bar --------------------------------
        if shifted:
            shifted.sort(key=lambda rd: (-rd["r"], -rd["view"].sign))
            rd = shifted[0]
            done_trades = sess_trades.get((rd["d"], rd["k"]), [])
            ok = setup is None and len(done_trades) < 2
            after_bar = -1
            if ok and len(done_trades) == 1:
                after_bar = done_trades[0]["exit_bar"]
                ok = i > after_bar
            if ok and atr[i] is not None:
                a0 = atr[i]
                setup = {
                    "view": rd["view"],
                    "r": rd["r"],
                    "m": i,
                    "extreme": rd["extreme"],
                    "stop": rd["extreme"] - stop_buffer * a0,
                    "A": a0,
                    "d": rd["d"],
                    "k": rd["k"],
                    "end_ns": rd["end_ns"],
                    "after_bar": after_bar,
                    "cands": [],
                    "order": None,
                    "trade": None,
                }
                if not close_step(setup, i):
                    setup = None

    # ---- trade rows ----------------------------------------------------------
    rows = []
    for tr in trades:
        if tr["exit_bar"] is None:
            raise SystemExit(f"{market}: a trade never exited")
        date = str(day_dates[tr["d"]])
        if date < FIRST_DAY or date > LAST_DAY:
            continue
        if market == "US30" and date == US30_NO_TRADE_DAY:
            continue
        sign = tr["view"].sign
        risk = tr["price"] - tr["stop"]
        rows.append(
            {
                "market": market,
                "date": date,
                "window": SESSIONS[tr["k"]][2],
                "side": sign,
                "signal_ts": open_ns[tr["signal_bar"]],
                "entry_ts": open_ns[tr["fill_bar"]],
                "exit_ts": open_ns[tr["exit_bar"]],
                "order_price": sign * tr["price"],
                "fill_price": sign * tr["price"],
                "stop": sign * tr["stop"],
                "target": sign * tr["target"],
                "exit_price": sign * tr["exit_v"],
                "reason": tr["reason"],
                "r": (tr["exit_v"] - tr["price"] - 2 * cost) / risk,
            }
        )
    rows.sort(key=lambda x: x["entry_ts"])
    return rows


COLUMNS = [
    "market",
    "date",
    "window",
    "side",
    "signal_ts",
    "entry_ts",
    "exit_ts",
    "order_price",
    "fill_price",
    "stop",
    "target",
    "exit_price",
    "reason",
    "r",
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("output_csv")
    ap.add_argument("--spread-mult", type=float, required=True)
    ap.add_argument("--fill", choices=["through", "touch"], required=True)
    ap.add_argument("--stop-buffer", type=float, default=0.10)  # Amendment 1: stop buffer multiple only
    args = ap.parse_args()

    all_rows = []
    for market in MARKET_ORDER:
        rows = run_market(market, args.spread_mult, args.fill, args.stop_buffer)
        print(f"{market}: {len(rows)} trades")
        all_rows.extend(rows)

    df = pd.DataFrame(all_rows, columns=COLUMNS)
    for col in ("side", "signal_ts", "entry_ts", "exit_ts"):
        df[col] = df[col].astype("int64")
    out = Path(args.output_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, float_format="%.17g")


if __name__ == "__main__":
    main()
