"""Cycle 37: Turtle Soup, original 1995 daily rules, on US100, US500 and US30.

Rules: docs/superpowers/specs/2026-12-26-c37-turtle-soup-daily-prereg.md. Sells are found by negating every
price, so there is one copy of the logic. A "view" below is one market seen from one side.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from typing import Final

import numpy as np
import pandas as pd

from v17.backtest.cost import COST_MODEL

SYMBOLS: Final = {"US100": "USATECHIDXUSD", "US500": "USA500IDXUSD", "US30": "USA30IDXUSD"}
MINUTE_NS: Final = 60 * 10**9
LOOKBACK: Final = 20
MIN_AGE: Final = 4
ENTRY_OFFSET: Final = 0.0005
STOP_OFFSET: Final = 0.0001
FINANCING: Final = 0.04
POOL_DAYS: Final = 60


@dataclass(frozen=True)
class Bars:
    ts: np.ndarray
    o: np.ndarray
    h: np.ndarray
    lo: np.ndarray
    c: np.ndarray
    minute: np.ndarray  # New York clock minute of each bar
    days: np.ndarray  # trading-day labels (the day starts at 17:00 New York time)
    start: np.ndarray  # first bar of each day
    end: np.ndarray  # one past the last bar of each day


@dataclass(frozen=True)
class Trade:
    market: str
    side: int
    kind: str  # "first" or "reentry"
    day: np.datetime64  # fill day
    entry_ts: int
    exit_ts: int
    reason: str  # "stop" or "end"
    entry: float  # cost included
    stop: float  # first stop, before trailing
    exit_price: float  # before cost
    nights: int
    r: float
    fill: float  # raw fill, before cost


def make_bars(ts: np.ndarray, o: np.ndarray, h: np.ndarray, lo: np.ndarray, c: np.ndarray,
              first: np.datetime64, last: np.datetime64) -> Bars:
    """Drop flat bars and bars outside weekday trading days `first`..`last`, then index by trading day."""
    wall = pd.DatetimeIndex(ts.astype("datetime64[ns]"), tz="UTC").tz_convert("America/New_York")
    local = wall.tz_localize(None).to_numpy().astype("datetime64[ns]").astype(np.int64)
    day = (local + 7 * 60 * MINUTE_NS).astype("datetime64[ns]").astype("datetime64[D]")
    keep = ~((o == h) & (h == lo) & (lo == c)) & np.is_busday(day) & (day >= first) & (day <= last)
    ts, o, h, lo, c, day, local = ts[keep], o[keep], h[keep], lo[keep], c[keep], day[keep], local[keep]
    if np.any(np.diff(ts) <= 0):
        raise ValueError("bar times must strictly increase")
    days = np.unique(day)
    return Bars(ts, o, h, lo, c, local // MINUTE_NS % 1440, days,
                np.searchsorted(day, days, "left"), np.searchsorted(day, days, "right"))


@dataclass(frozen=True)
class _View:
    side: int
    o: np.ndarray
    h: np.ndarray
    lo: np.ndarray
    c: np.ndarray
    day_lo: np.ndarray  # daily low of each trading day


def _view(b: Bars, side: int) -> _View:
    h, lo = (b.h, b.lo) if side > 0 else (-b.lo, -b.h)
    return _View(side, side * b.o, h, lo, side * b.c, np.minimum.reduceat(lo, b.start))


def _shift(x: float, side: int, pct: float) -> float:
    """Move a view price by `pct` of its real price: up for pct > 0. Buy: x * (1 + pct)."""
    return side * ((side * x) * (1 + side * pct))


def _exit(b: Bars, v: _View, j: int, stop: float) -> tuple[int, float, str]:
    """Exit bar, raw exit price and reason of a buy filled in bar j with first stop `stop`."""
    d = int(np.searchsorted(b.end, j, "right"))
    a = j
    while d < len(b.days):
        if a != j:
            stop = max(stop, _shift(float(v.day_lo[d - 1]), v.side, -STOP_OFFSET))
        hit = v.lo[a:b.end[d]] <= stop
        if hit.any():
            x = a + int(hit.argmax())
            return x, (stop if x == j else min(stop, float(v.o[x]))), "stop"
        d += 1
        a = int(b.end[d - 1])
    return len(b.ts) - 1, float(v.c[-1]), "end"


def _r(b: Bars, j: int, x: int, fill: float, stop: float, price: float, cost: float) -> tuple[float, int]:
    days = np.searchsorted(b.end, [j, x], "right")
    nights = int((b.days[days[1]] - b.days[days[0]]) / np.timedelta64(1, "D"))
    entry = fill + cost
    return (price - cost - entry - FINANCING * abs(fill) * nights / 365) / (entry - stop), nights


def _first_fill(v: _View, a: int, e: int, level: float) -> int:
    """First bar in [a, e) with high >= level, or -1."""
    hit = v.h[a:e] >= level
    return a + int(hit.argmax()) if hit.any() else -1


def run(market: str, b: Bars, mult: float = 1.0) -> list[Trade]:
    model = COST_MODEL[SYMBOLS[market]]
    cost = float(model["spread_pips"]) * mult / 2 + float(model["slippage_pips_per_side"])
    views = {side: _view(b, side) for side in (1, -1)}

    # (fill bar, buy before sell, first before re-entry, setup day, entry level)
    orders: list[tuple[int, int, int, int, float]] = []
    for side, v in views.items():
        for t in range(LOOKBACK, len(b.days)):
            window = v.day_lo[t - LOOKBACK:t]
            level = float(window.min())
            if LOOKBACK - 1 - int(np.argmax(window[::-1] == level)) > LOOKBACK - MIN_AGE:
                continue
            a, e = int(b.start[t]), int(b.end[t])
            broke = v.lo[a:e] < level
            if not broke.any():
                continue
            entry_level = _shift(level, side, ENTRY_OFFSET)
            j = _first_fill(v, a + int(broke.argmax()) + 1, e, entry_level)
            if j >= 0:
                orders.append((j, 0 if side > 0 else 1, 0, t, entry_level))
    heapq.heapify(orders)

    trades: list[Trade] = []
    busy_until = -1
    while orders:
        j, sell, again, t, level = heapq.heappop(orders)
        if j <= busy_until:
            continue
        side = -1 if sell else 1
        v = views[side]
        fill = max(level, float(v.o[j]))
        stop = _shift(float(v.lo[b.start[t]:j].min()), side, -STOP_OFFSET)
        x, price, reason = _exit(b, v, j, stop)
        r, nights = _r(b, j, x, fill, stop, price, cost)
        busy_until = x
        trades.append(Trade(market, side, "reentry" if again else "first", b.days[np.searchsorted(b.end, j, "right")],
                            int(b.ts[j]), int(b.ts[x]), reason, side * (fill + cost), side * stop, side * price, nights, r,
                            side * fill))
        last_day = min(t + 1, len(b.days) - 1)
        if not again and reason == "stop" and x < b.end[last_day]:
            k = _first_fill(v, x + 1, int(b.end[last_day]), level)
            if k >= 0:
                heapq.heappush(orders, (k, sell, 1, t, level))
    return sorted(trades, key=lambda tr: tr.entry_ts)


def random_entries(b: Bars, trades: list[Trade], mult: float = 1.0) -> list[np.ndarray]:
    """For each trade, R of the same trade opened at the same minute on the 60 days before and after."""
    if not trades:
        return []
    model = COST_MODEL[SYMBOLS[trades[0].market]]
    cost = float(model["spread_pips"]) * mult / 2 + float(model["slippage_pips_per_side"])
    views = {side: _view(b, side) for side in (1, -1)}
    pools = []
    for t in trades:
        v = views[t.side]
        j = int(np.searchsorted(b.ts, t.entry_ts))
        f = int(np.searchsorted(b.end, j, "right"))
        ratio = t.stop / t.fill
        rs = []
        for d in range(max(0, f - POOL_DAYS), min(len(b.days), f + POOL_DAYS + 1)):
            k = _same_minute(b, int(b.start[d]), int(b.end[d]), int(b.minute[j]))
            if d == f or k < 0:
                continue
            fill = float(v.o[k])
            stop = fill * ratio
            x, price, _ = _exit(b, v, k, stop)
            rs.append(_r(b, k, x, fill, stop, price, cost)[0])
        pools.append(np.array(rs or [t.r]))
    return pools


def _same_minute(b: Bars, a: int, e: int, minute: int) -> int:
    """Bar of the day [a, e) at New York clock minute `minute`, or -1."""
    hit = np.flatnonzero(b.minute[a:e] == minute)
    return a + int(hit[0]) if len(hit) else -1
