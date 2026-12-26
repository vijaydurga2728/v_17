"""Cycle 42: the owner's three rule sets (Silver Bullet, ICT 2022 Model, intraday Turtle Soup), run as written.

Rules: docs/superpowers/specs/2026-12-26-c42-three-setups-prereg.md. Every engine works on a "view" of the bars in
which the trade is a long: the short view is the price series with its sign flipped.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import numpy as np
import pandas as pd

from v17.backtest.cost import COST_MODEL

ZONE: Final = "America/New_York"
MIN: Final = 60 * 10**9
DAY: Final = 1440 * MIN
TICK: Final = 0.01
ATR_N: Final = 14
BUFFER: Final = 0.10  # target, gap and equal-level tolerance, in ATR
STOP_BUFFER = 0.10  # stop distance beyond the extreme, in ATR; Amendment 1 runs it at 1.0
DISPLACEMENT: Final = 1.5
BODY_LOOKBACK: Final = 20
RR_MIN: Final = 2.0
SHIFT_MAX: Final = 12
RECLAIM: Final = 6
ORDER_LIFE: Final = 3
MAX_PAIRS: Final = 2
TREND_MAX: Final = 0.6
SYMBOLS: Final = {"US100": "USATECHIDXUSD", "US500": "USA500IDXUSD", "US30": "USA30IDXUSD"}
SB_WINDOWS: Final = ((180, 240), (600, 660), (840, 900))
SESSIONS: Final = ((510, 660), (810, 960))


@dataclass(frozen=True)
class Bars:
    ts: np.ndarray  # open time, UTC ns
    wall: np.ndarray  # open time on the New York clock, ns
    o: np.ndarray
    h: np.ndarray
    lo: np.ndarray
    c: np.ndarray
    slot: np.ndarray
    tf: int  # minutes
    atr: np.ndarray
    tday: np.ndarray  # trading day, days since 1970
    tord: np.ndarray  # position of the trading day in the market's list
    day_first: np.ndarray
    day_last: np.ndarray


@dataclass(frozen=True)
class View:
    """Prices as a long trade sees them. side = +1 real prices, -1 flipped."""

    side: int
    o: np.ndarray
    h: np.ndarray
    lo: np.ndarray
    c: np.ndarray


@dataclass(frozen=True)
class Levels:
    """Low-side levels of a view (PDL and EQ_LOW) and the sweep events they give."""

    price: np.ndarray
    start: np.ndarray  # first bar at which the level can be used
    until: np.ndarray  # last such bar
    taken: np.ndarray  # first bar from start with low < price, or a number past the end
    by_day: list[np.ndarray]  # rows usable in each trading day
    ev_r: np.ndarray  # sweep events, sorted by r
    ev_ext: np.ndarray
    ev_s: np.ndarray


@dataclass(frozen=True)
class Trade:
    market: str
    date: str
    window: str
    side: int
    signal_ts: int
    entry_ts: int
    exit_ts: int
    order_price: float
    fill_price: float
    stop: float
    target: float
    exit_price: float
    reason: str
    r: float
    # not written to the trade file: bar positions for the random-entry test
    first_bar: int = 0
    end_bar: int = 0
    fill_bar: int = 0
    last_bar: int = 0


def cost(market: str, mult: float = 1.0) -> float:
    model = COST_MODEL[SYMBOLS[market]]
    return float(model["spread_pips"]) * mult / 2 + float(model["slippage_pips_per_side"])


def wall_clock(ts: np.ndarray) -> np.ndarray:
    index = pd.DatetimeIndex(ts.astype("datetime64[ns]"), tz="UTC").tz_convert(ZONE).tz_localize(None)
    return np.asarray(index.to_numpy().astype("datetime64[ns]").astype(np.int64))


def atr(h: np.ndarray, lo: np.ndarray, c: np.ndarray) -> np.ndarray:
    tr = h - lo
    tr[1:] = np.maximum(tr[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(lo[1:] - c[:-1])))
    out = np.full(len(h), np.nan)
    if len(h) >= ATR_N:
        a = float(tr[:ATR_N].mean())
        out[ATR_N - 1] = a
        for i in range(ATR_N, len(h)):
            a = ((ATR_N - 1) * a + tr[i]) / ATR_N
            out[i] = a
    return out


def setup_bars(ts: np.ndarray, o: np.ndarray, h: np.ndarray, lo: np.ndarray, c: np.ndarray, tf: int) -> Bars:
    """Setup bars of `tf` minutes from kept 1-minute bars (flat bars and bad spans already removed)."""
    if np.any(np.diff(ts) <= 0):
        raise ValueError("bar times must strictly increase")
    slot_all = ts // (tf * MIN)
    slot, first = np.unique(slot_all, return_index=True)
    last = np.r_[first[1:] - 1, len(ts) - 1]
    bh, bl, bc = np.maximum.reduceat(h, first), np.minimum.reduceat(lo, first), c[last]
    bts = slot * tf * MIN
    wall = wall_clock(bts)
    tday = (wall + 7 * 60 * MIN) // DAY
    days, day_first, tord = np.unique(tday, return_index=True, return_inverse=True)
    day_last = np.r_[day_first[1:] - 1, len(bts) - 1]
    return Bars(bts, wall, o[first], bh, bl, bc, slot, tf, atr(bh, bl, bc), tday, tord, day_first, day_last)


def view(b: Bars, side: int) -> View:
    return View(1, b.o, b.h, b.lo, b.c) if side > 0 else View(-1, -b.o, -b.lo, -b.h, -b.c)


def _first_below(lo: np.ndarray, start: int, until: int, price: float) -> int:
    """First bar in [start, until] with low < price, or a number past the end of the bars."""
    hit = lo[start:until + 1] < price
    k = int(np.argmax(hit)) if len(hit) else 0
    return start + k if len(hit) and hit[k] else len(lo) + 1


def _sweep(v: View, price: float, taken: int) -> tuple[int, float, int] | None:
    """(r, extreme, s) of the sweep of a level first penetrated at `taken`, if it is one."""
    s = taken
    if s >= len(v.lo) or not v.lo[s] < price - TICK:
        return None
    if v.c[s] > price:
        return s, float(v.lo[s]), s
    if s + 1 < len(v.lo) and v.c[s + 1] > price:
        return s + 1, float(min(v.lo[s], v.lo[s + 1])), s
    return None


def levels(b: Bars, v: View) -> Levels:
    lo, n, days = v.lo, len(v.lo), len(b.day_first)
    price: list[float] = []
    start: list[int] = []
    until: list[int] = []
    for k in range(1, days):
        price.append(float(lo[b.day_first[k - 1]:b.day_last[k - 1] + 1].min()))
        start.append(int(b.day_first[k]))
        until.append(int(b.day_last[k]))
    mid = lo[2:-2]
    pivot = np.flatnonzero((mid < lo[1:-3]) & (mid < lo[:-4]) & (mid <= lo[3:-1]) & (mid <= lo[4:])) + 2
    pday = b.tord[pivot]
    for k in range(days):
        a0, a1, b1 = np.searchsorted(pday, [k, k + 1, k + 2])
        if a1 == a0:
            continue
        first, second = pivot[a0:a1], pivot[a0:b1]
        close = (np.abs(lo[first][:, None] - lo[second][None, :]) <= BUFFER * b.atr[second + 2][None, :])
        close &= second[None, :] > first[:, None]
        end = int(b.day_last[min(k + 1, days - 1)])
        for i, j in zip(*np.nonzero(close), strict=True):
            p1, p2 = int(first[i]), int(second[j])
            if p2 + 3 > end:
                continue
            value = float(min(lo[p1], lo[p2]))
            if lo[p1] <= lo[p2] and lo[p1 + 1:p2 + 3].min() < value:
                continue
            price.append(value)
            start.append(p2 + 3)
            until.append(end)
    p, s, u = np.array(price), np.array(start, dtype=np.int64), np.array(until, dtype=np.int64)
    taken = np.array([_first_below(lo, int(s[i]), int(u[i]), float(p[i])) for i in range(len(p))], dtype=np.int64)
    by_day: list[list[int]] = [[] for _ in range(days)]
    events: dict[int, tuple[float, int]] = {}
    for i in range(len(p)):
        for k in range(int(b.tord[s[i]]), int(b.tord[u[i]]) + 1):
            by_day[k].append(i)
        if taken[i] < n:
            add(events, _sweep(v, float(p[i]), int(taken[i])))
    r = np.array(sorted(events), dtype=np.int64)
    return Levels(p, s, u, taken, [np.array(x, dtype=np.int64) for x in by_day], r,
                  np.array([events[int(x)][0] for x in r]), np.array([events[int(x)][1] for x in r], dtype=np.int64))


def add(events: dict[int, tuple[float, int]], sweep: tuple[int, float, int] | None) -> None:
    """Merge a sweep into the events: one event per bar r, with the lowest extreme and the earliest first bar."""
    if sweep is None:
        return
    r, ext, s = sweep
    old = events.get(r)
    events[r] = (ext, s) if old is None else (min(old[0], ext), min(old[1], s))


@dataclass(frozen=True)
class Side:
    """Everything one direction needs: its view, its sweep levels and its target levels."""

    v: View
    low: Levels  # low-side levels in this view
    high: Levels  # low-side levels of the opposite view; their price x -1 is a high-side level here


@dataclass(frozen=True)
class DayLevel:
    low: float | None  # DAY_LOW of the view
    low_taken: int
    high: float | None  # DAY_HIGH of the view
    high_taken: int


def sides(b: Bars) -> tuple[Side, Side]:
    long_view, short_view = view(b, 1), view(b, -1)
    below, above = levels(b, long_view), levels(b, short_view)
    return Side(long_view, below, above), Side(short_view, above, below)


def day_level(b: Bars, sd: Side, k: int, x: int) -> DayLevel:
    """DAY_LOW and DAY_HIGH of trading day k from the bars before bar x (all of them close by the reference time)."""
    first, last = int(b.day_first[k]), int(b.day_last[k])
    if x <= first:
        return DayLevel(None, 0, None, 0)
    low, high = float(sd.v.lo[first:x].min()), float(sd.v.h[first:x].max())
    above = sd.v.h[x:last + 1] > high
    high_taken = x + int(np.argmax(above)) if above.any() else len(sd.v.h) + 1
    return DayLevel(low, _first_below(sd.v.lo, x, last, low), high, high_taken)


def sweep_events(b: Bars, sd: Side, dl: DayLevel, x: int, end: int) -> dict[int, tuple[float, int]]:
    """Sweep events with bar r in [x, end), from PDL, EQ_LOW and the window's DAY_LOW."""
    lv = sd.low
    i0, i1 = np.searchsorted(lv.ev_r, [x, end])
    events = {int(lv.ev_r[i]): (float(lv.ev_ext[i]), int(lv.ev_s[i])) for i in range(i0, i1)}
    if dl.low is not None and dl.low_taken < len(sd.v.lo):
        sw = _sweep(sd.v, dl.low, dl.low_taken)
        if sw is not None and x <= sw[0] < end:
            add(events, sw)
    return events


def target_level(b: Bars, sd: Side, dl: DayLevel, k: int, i: int, order: float) -> float | None:
    """Lowest untaken high-side level above the order price at the close of bar i."""
    lv = sd.high
    rows = lv.by_day[k]
    best: float | None = None
    if len(rows):
        ok = (lv.start[rows] <= i + 1) & (lv.until[rows] >= i) & (lv.taken[rows] > i) & (-lv.price[rows] > order)
        if ok.any():
            best = float((-lv.price[rows][ok]).min())
    if dl.high is not None and dl.high_taken > i and dl.high > order and (best is None or dl.high < best):
        best = dl.high
    return best


def plan(b: Bars, sd: Side, dl: DayLevel, k: int, i: int, order: float, stop: float, a: float) -> float | None:
    """Target price of an order decided at the close of bar i, or None when the target or rr rule forbids it."""
    level = target_level(b, sd, dl, k, i, order)
    risk = order - stop
    if level is None or not risk > 0 or np.isnan(a):
        return None
    target = level - BUFFER * a
    return target if (target - order) / risk >= RR_MIN else None


def manage(v: View, j: int, stop: float, target: float, last: int, through: bool) -> tuple[int, float, str]:
    """Exit bar, exit price and reason of a trade filled at bar j."""
    if v.lo[j] <= stop:
        return j, stop, "stop"
    reach = target + TICK if through else target
    for k in range(j + 1, last + 1):
        if v.lo[k] <= stop:
            return k, float(min(stop, v.o[k])), "stop"
        if v.h[k] >= reach:
            return k, target, "target"
    last = max(last, j)
    return last, float(v.c[last]), "time"


def limit_fills(v: View, j: int, order: float, through: bool) -> bool:
    return bool(v.lo[j] <= (order - TICK if through else order))


def gap(b: Bars, v: View, i: int) -> bool:
    """Bullish gap with bar3 = i."""
    if i < 2 or b.slot[i] - b.slot[i - 2] != 2:
        return False
    size = v.lo[i] - v.h[i - 2]
    return bool(size > 0 and size >= BUFFER * b.atr[i])


def displacement(v: View, j: int) -> bool:
    if j < BODY_LOOKBACK:
        return False
    body = np.abs(v.c[j - BODY_LOOKBACK:j + 1] - v.o[j - BODY_LOOKBACK:j + 1])
    return bool(body[-1] >= DISPLACEMENT * body[:-1].mean())


def _record(market: str, b: Bars, sd: Side, day: int, start_min: int, signal: int, j: int, order: float, fill: float,
            stop: float, target: float, last: int, through: bool, mult: float, first: int, end: int) -> tuple[Trade, int]:
    x, price, reason = manage(sd.v, j, stop, target, last, through)
    s = sd.v.side
    r = (price - fill - 2 * cost(market, mult)) / (order - stop)
    date = str(np.datetime64(day, "D"))
    return Trade(market, date, f"{start_min // 60:02d}:{start_min % 60:02d}", s, int(b.ts[signal]), int(b.ts[j]),
                 int(b.ts[x]), s * order, s * fill, s * stop, s * target, s * price, reason, float(r), first, end, j,
                 max(last, j)), x


def _span(b: Bars, day: int, start_min: int, end_min: int, back: int) -> tuple[int, int, int, int] | None:
    """(trading-day position, reference bar, first window bar, first bar at or after the end) for a window on a date."""
    k = int(np.searchsorted(b.tday[b.day_first], day))
    if k >= len(b.day_first) or b.tday[b.day_first[k]] != day:
        return None
    x, a, e = np.searchsorted(b.wall, [day * DAY + (start_min - back) * MIN, day * DAY + start_min * MIN,
                                       day * DAY + end_min * MIN])
    return (k, int(x), int(a), int(e)) if e > a else None


def silver_bullet(market: str, b: Bars, days: np.ndarray, mult: float = 1.0, through: bool = True,
                  sds: tuple[Side, Side] | None = None) -> list[Trade]:
    sds = sds or sides(b)
    out: list[Trade] = []
    for day in days:
        for start_min, end_min in SB_WINDOWS:
            span = _span(b, int(day), start_min, end_min, 60)
            if span is None:
                continue
            k, x, a, e = span
            last = int(np.searchsorted(b.wall, day * DAY + (end_min + 45 - b.tf) * MIN, "right")) - 1
            dls = [day_level(b, sd, k, x) for sd in sds]
            evs = [sweep_events(b, sd, dl, x, e) for sd, dl in zip(sds, dls, strict=True)]
            used = [x - 1, x - 1]  # every event with r <= this is used
            filled, first_reason, first_exit, free_at = 0, "", -1, a
            for i in range(a + 1, e):
                for w, sd in enumerate(sds):
                    if not (gap(b, sd.v, i) and displacement(sd.v, i - 1)):
                        continue
                    live = [r for r in evs[w] if used[w] < r <= i - 2]
                    if not live:
                        continue
                    r = max(live)
                    used[w] = i - 2
                    if not (filled == 0 or (filled == 1 and first_reason == "stop" and r > first_exit)):
                        continue
                    if i < free_at:
                        continue
                    extreme = evs[w][r][0]
                    order = float(sd.v.lo[i])
                    stop = extreme - STOP_BUFFER * b.atr[i]
                    target = plan(b, sd, dls[w], k, i, order, stop, float(b.atr[i]))
                    if target is None:
                        continue
                    free_at = e
                    for j in range(i + 1, e):
                        if limit_fills(sd.v, j, order, through):
                            trade, free_at = _record(market, b, sd, int(day), start_min, i, j, order, order, stop,
                                                     target, last, through, mult, a, e)
                            out.append(trade)
                            filled += 1
                            if filled == 1:
                                first_reason, first_exit = trade.reason, free_at
                            break
                        if sd.v.h[j] >= target or sd.v.lo[j] < extreme:
                            free_at = j
                            break
    return out


def model_2022(market: str, b: Bars, days: np.ndarray, mult: float = 1.0, through: bool = True,
               sds: tuple[Side, Side] | None = None) -> list[Trade]:
    sds = sds or sides(b)
    out: list[Trade] = []
    n = len(b.ts)
    pivots = []
    for sd in sds:  # latest pivot high of the view at or before each bar
        h = sd.v.h
        mid = h[2:-2]
        is_pivot = np.zeros(n, dtype=bool)
        is_pivot[2:-2] = (mid > h[1:-3]) & (mid > h[:-4]) & (mid >= h[3:-1]) & (mid >= h[4:])
        pivots.append(np.maximum.accumulate(np.where(is_pivot, np.arange(n), -1)))
    for day in days:
        for start_min, end_min in SESSIONS:
            span = _span(b, int(day), start_min, end_min, 60)
            if span is None:
                continue
            k, x, a, e = span
            dls = [day_level(b, sd, k, x) for sd in sds]
            shifts = []
            for w, sd in enumerate(sds):
                for r, (extreme, s) in sweep_events(b, sd, dls[w], x, e).items():
                    p = int(pivots[w][s - 3]) if s >= 3 else -1
                    if p < 0:
                        continue
                    for m in range(r + 1, min(r + SHIFT_MAX, e - 1, n - 1) + 1):
                        if sd.v.lo[m] < extreme:
                            break
                        if sd.v.c[m] > sd.v.h[p]:
                            if m >= a:
                                shifts.append((m, -r, w, extreme))
                            break
            filled, first_exit, free_at = 0, -1, a
            for m, neg_r, w, extreme in sorted(shifts):
                r, sd = -neg_r, sds[w]
                if m < free_at or filled >= 2 or (filled == 1 and m <= first_exit):
                    continue
                a0 = float(b.atr[m])
                stop = extreme - STOP_BUFFER * a0
                cands = [i for i in range(r + 2, min(m + 1, n - 1) + 1)
                         if gap(b, sd.v, i) and (filled == 0 or i > first_exit)]
                order, target = None, 0.0
                i = m
                while True:  # close of bar i, then bar i + 1
                    if i == m + 1 and not cands:
                        free_at = i
                        break
                    half = (extreme + float(sd.v.h[r:i + 1].max())) / 2
                    valid = [g for g in cands if g <= i and sd.v.lo[g] <= half]
                    order = None
                    if valid:
                        g = min(valid, key=lambda q: (sd.v.lo[q], q))
                        price = float(sd.v.lo[g])
                        planned = plan(b, sd, dls[w], k, i, price, stop, a0)
                        if planned is not None:
                            order, target = price, planned
                    j = i + 1
                    if j >= e or j >= n:
                        free_at = j
                        break
                    if order is not None and limit_fills(sd.v, j, order, through):
                        trade, free_at = _record(market, b, sd, int(day), start_min, i, j, order, order, stop, target,
                                                 e - 1, through, mult, a, e)
                        out.append(trade)
                        filled += 1
                        if filled == 1:
                            first_exit = free_at
                        break
                    if sd.v.lo[j] < extreme or (order is not None and sd.v.h[j] >= target):
                        free_at = j
                        break
                    i = j
    return out


def turtle_soup(market: str, b: Bars, days: np.ndarray, mult: float = 1.0, through: bool = True,
                sds: tuple[Side, Side] | None = None) -> list[Trade]:
    sds = sds or sides(b)
    out: list[Trade] = []
    for day in days:
        pairs: dict[tuple[int, float], int] = {}
        for start_min, end_min in SESSIONS:
            span = _span(b, int(day), start_min, end_min, 0)
            if span is None:
                continue
            k, _, a, e = span
            first = int(b.day_first[k])
            dls = [day_level(b, sd, k, a) for sd in sds]
            # level state: [view, real price, view price, state, b, r, extreme, order, stop, target]
            states = []
            for w, sd in enumerate(sds):
                lv = sd.low
                rows = lv.by_day[k]
                rows = rows[(lv.start[rows] <= a) & (lv.until[rows] >= a) & (lv.taken[rows] >= a)]
                prices = set(lv.price[rows].tolist())
                if dls[w].low is not None:
                    prices.add(dls[w].low)
                states += [[w, sd.v.side * p, p, "wait", -1, -1, 0.0, 0.0, 0.0, 0.0] for p in prices]
            states.sort(key=lambda st: (st[0], st[1]))
            free_at = a
            for j in range(a, e):
                for st in states:  # the live order first: fill, cancel by a new low, or end of life
                    if st[3] != "order" or j <= st[5]:
                        continue
                    sd = sds[st[0]]
                    if sd.v.h[j] >= st[7]:
                        fill = float(max(st[7], sd.v.o[j]))
                        trade, free_at = _record(market, b, sd, int(day), start_min, st[5], j, st[7], fill, st[8],
                                                 st[9], e - 1, through, mult, a, e)
                        out.append(trade)
                        st[3], st[4] = ("pair", free_at) if trade.reason == "stop" else ("done", -1)
                    elif sd.v.lo[j] < st[6]:
                        st[3], st[4] = "pair", j
                        free_at = j
                    elif j == st[5] + ORDER_LIFE:
                        st[3] = "done"
                        free_at = j
                for st in states:  # then breaks, closes back and new orders, in the fixed order
                    sd = sds[st[0]]
                    v = sd.v
                    if st[3] == "wait" and v.lo[j] < st[2] - TICK:
                        st[3], st[4] = "pair", j
                    if st[3] != "pair" or j < st[4]:
                        continue
                    if not v.c[j] > st[2]:
                        if j == st[4] + RECLAIM:
                            st[3] = "done"
                        continue
                    st[3] = "done"
                    key = (st[0], st[2])
                    pairs[key] = pairs.get(key, 0) + 1
                    if pairs[key] > MAX_PAIRS:
                        continue
                    extreme = float(v.lo[st[4]:j + 1].min())
                    span_hl = float(v.h[first:j + 1].max() - v.lo[first:j + 1].min())
                    if v.c[j] < v.o[first] and abs(v.c[j] - v.o[first]) / span_hl >= TREND_MAX:
                        continue
                    order = float(v.h[j]) + TICK
                    stop = extreme - STOP_BUFFER * b.atr[j]
                    target = plan(b, sd, dls[st[0]], k, j, order, stop, float(b.atr[j]))
                    if target is None or j < free_at:
                        continue
                    st[3], st[5], st[6], st[7], st[8], st[9] = "order", j, extreme, order, stop, target
                    free_at = e
    return out


ENGINES: Final = {"silver_bullet": (3, silver_bullet), "model_2022": (5, model_2022), "turtle_soup": (5, turtle_soup)}


def random_rs(market: str, b: Bars, t: Trade, mult: float = 1.0) -> np.ndarray:
    """R of the trade entered at the open of every other bar of its window, with the same stop and target distance."""
    v = view(b, t.side)
    risk = abs(t.order_price - t.stop)
    reach = abs(t.target - t.order_price)
    out = []
    for q in range(t.first_bar, min(t.end_bar, t.last_bar + 1)):
        if q == t.fill_bar:
            continue
        entry = float(v.o[q])
        _, price, _ = manage(v, q, entry - risk, entry + reach, t.last_bar, True)
        out.append((price - entry - 2 * cost(market, mult)) / risk)
    return np.array(out)
