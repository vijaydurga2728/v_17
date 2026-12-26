"""Cycle 39: the 80% value-area rule on US100, US500 and US30.

Rules: docs/superpowers/specs/2026-12-26-c39-value-area-80-prereg.md. Sells are found by negating every price where
that is exact; the value area itself is computed once on real prices.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import numpy as np
import pandas as pd

from v17.backtest.cost import COST_MODEL

SYMBOLS: Final = {"US100": "USATECHIDXUSD", "US500": "USA500IDXUSD", "US30": "USA30IDXUSD"}
MINUTE_NS: Final = 60 * 10**9
OPEN: Final = 570  # 09:30
CLOSE: Final = 960  # 16:00
PERIOD: Final = 30
GRACE: Final = 5
MIN_BARS: Final = 300
BIN: Final = 0.0001
SHARE: Final = 0.70
STOP_OFFSET: Final = 0.0001
POOL_DAYS: Final = 60
# Spec amendment 1: the US30 ask price is stuck on these New York dates, so the mid price is wrong.
BAD_DATES: Final = {"US30": (np.datetime64("2020-03-11"), np.datetime64("2020-03-31"))}


@dataclass(frozen=True)
class Bars:
    ts: np.ndarray
    o: np.ndarray
    h: np.ndarray
    lo: np.ndarray
    c: np.ndarray
    minute: np.ndarray  # New York clock minute
    days: np.ndarray  # New York dates with at least one cash-session bar
    start: np.ndarray  # first bar of each date (any hour)
    end: np.ndarray  # one past the last bar of each date


@dataclass(frozen=True)
class Trade:
    market: str
    day: np.datetime64
    side: int
    entry_ts: int
    exit_ts: int
    reason: str
    val: float
    vah: float
    fill: float
    entry: float
    stop: float
    target: float
    exit_price: float
    r: float


def make_bars(ts: np.ndarray, o: np.ndarray, h: np.ndarray, lo: np.ndarray, c: np.ndarray,
              first: np.datetime64, last: np.datetime64) -> Bars:
    """Drop flat bars and bars outside weekday New York dates `first`..`last`; index by date."""
    wall = pd.DatetimeIndex(ts.astype("datetime64[ns]"), tz="UTC").tz_convert("America/New_York")
    local = wall.tz_localize(None).to_numpy().astype("datetime64[ns]").astype(np.int64)
    day = local.astype("datetime64[ns]").astype("datetime64[D]")
    keep = ~((o == h) & (h == lo) & (lo == c)) & np.is_busday(day) & (day >= first) & (day <= last)
    ts, o, h, lo, c, day, local = ts[keep], o[keep], h[keep], lo[keep], c[keep], day[keep], local[keep]
    if np.any(np.diff(ts) <= 0):
        raise ValueError("bar times must strictly increase")
    minute = local // MINUTE_NS % 1440
    days = np.unique(day[(minute >= OPEN) & (minute < CLOSE)])
    return Bars(ts, o, h, lo, c, minute, days, np.searchsorted(day, days, "left"), np.searchsorted(day, days, "right"))


def _session(b: Bars, d: int) -> tuple[int, int]:
    """First cash-session bar of day d and one past the last."""
    a, e = int(b.start[d]), int(b.end[d])
    lo, hi = np.searchsorted(b.minute[a:e], (OPEN, CLOSE))
    return a + int(lo), a + int(hi)


def value_area(o: float, h: np.ndarray, lo: np.ndarray) -> tuple[float, float]:
    """VAL and VAH of a cash session from time at price. `o` is the session's first open."""
    w = o * BIN
    low_bin = np.floor(lo / w).astype(np.int64)
    high_bin = np.floor(h / w).astype(np.int64)
    base = int(low_bin.min())
    edge = np.zeros(int(high_bin.max()) - base + 2, dtype=np.int64)
    np.add.at(edge, low_bin - base, 1)
    np.add.at(edge, high_bin - base + 1, -1)
    count = np.cumsum(edge)[:-1]
    need = SHARE * float(count.sum())
    bottom = top = int(np.argmax(count))
    total = int(count[bottom])
    while total < need:
        above = int(count[top + 1]) if top + 1 < len(count) else -1
        below = int(count[bottom - 1]) if bottom > 0 else -1
        if above >= below:
            top += 1
            total += above
        if below >= above:
            bottom -= 1
            total += below
    return (base + bottom) * w, (base + top + 1) * w


def _signal_end(minute: np.ndarray, close: np.ndarray, val: float, vah: float) -> int | None:
    """Clock minute at which the second of two consecutive inside periods ends, or None."""
    before = False
    for start in range(OPEN, CLOSE - PERIOD, PERIOD):
        last = int(np.searchsorted(minute, start + PERIOD)) - 1
        inside = last >= 0 and minute[last] >= start and val <= close[last] <= vah
        if inside and before:
            return start + PERIOD
        before = inside
    return None


def _exit(b: Bars, j: int, e: int, late: int, side: int, stop: float, target: float) -> tuple[int, float, str]:
    """Exit bar, raw price and reason. Bars [j, e) are the rest of the cash session; `late` is one past the date's last bar."""
    o, h, lo = b.o[j:e], b.h[j:e], b.lo[j:e]
    stopped = lo <= stop if side > 0 else h >= stop
    hit = h >= target if side > 0 else lo <= target
    hit[0] = False
    done = stopped | hit
    if done.any():
        k = int(done.argmax())
        if stopped[k]:
            worse = min(stop, float(o[k])) if side > 0 else max(stop, float(o[k]))
            return j + k, (stop if k == 0 else worse), "stop"
        return j + k, (max(target, float(o[k])) if side > 0 else min(target, float(o[k]))), "target"
    if e < late and b.minute[e] < CLOSE + PERIOD:
        return e, float(b.o[e]), "time"
    return e - 1, float(b.c[e - 1]), "close"


def _bad(market: str, days: np.ndarray) -> np.ndarray:
    """True for the dates of `days` that have no usable prices in this market."""
    first, last = BAD_DATES.get(market, (np.datetime64("NaT"), np.datetime64("NaT")))
    return (days >= first) & (days <= last)


def _cost(market: str, mult: float) -> float:
    model = COST_MODEL[SYMBOLS[market]]
    return float(model["spread_pips"]) * mult / 2 + float(model["slippage_pips_per_side"])


def _r(side: int, fill: float, stop: float, price: float, cost: float) -> float:
    entry = fill + side * cost
    return (side * (price - entry) - cost) / (side * (entry - stop))


def run(market: str, b: Bars, mult: float = 1.0) -> list[Trade]:
    cost = _cost(market, mult)
    trades: list[Trade] = []
    area: tuple[float, float] | None = None
    bad = _bad(market, b.days)
    for d in range(len(b.days)):
        a, e = _session(b, d)
        usable = e - a >= MIN_BARS and not bad[d]
        yesterday, area = area, (value_area(float(b.o[a]), b.h[a:e], b.lo[a:e]) if usable else None)
        if yesterday is None or bad[d] or b.minute[a] >= OPEN + GRACE:
            continue
        val, vah = yesterday
        first = float(b.o[a])
        side = 1 if first < val else -1 if first > vah else 0
        if side == 0:
            continue
        at = _signal_end(b.minute[a:e], b.c[a:e], val, vah)
        if at is None:
            continue
        j = a + int(np.searchsorted(b.minute[a:e], at))
        if j >= e or b.minute[j] >= at + GRACE:
            continue
        fill = float(b.o[j])
        if side > 0:
            target, stop, touched = vah, float(b.lo[a:j].min()) * (1 - STOP_OFFSET), bool((b.h[a:j] >= vah).any())
        else:
            target, stop, touched = val, float(b.h[a:j].max()) * (1 + STOP_OFFSET), bool((b.lo[a:j] <= val).any())
        if touched or not (side * stop < side * fill < side * target):
            continue
        x, price, reason = _exit(b, j, e, int(b.end[d]), side, stop, target)
        trades.append(Trade(market, b.days[d], side, int(b.ts[j]), int(b.ts[x]), reason, val, vah, fill, fill + side * cost,
                            stop, target, price, _r(side, fill, stop, price, cost)))
    return trades


def random_entries(market: str, b: Bars, trades: list[Trade], mult: float = 1.0) -> list[np.ndarray]:
    """For each trade, R of the same trade opened at the same minute on the 60 days before and after."""
    cost = _cost(market, mult)
    pools = []
    bad = _bad(market, b.days)
    for t in trades:
        d = int(np.searchsorted(b.days, t.day))
        clock = int(b.minute[np.searchsorted(b.ts, t.entry_ts)])
        rs = []
        for q in range(max(0, d - POOL_DAYS), min(len(b.days), d + POOL_DAYS + 1)):
            a, e = _session(b, q)
            j = a + int(np.searchsorted(b.minute[a:e], clock))
            if q == d or bad[q] or j >= e or b.minute[j] != clock:
                continue
            fill = float(b.o[j])
            stop, target = fill * (t.stop / t.fill), fill * (t.target / t.fill)
            _, price, _ = _exit(b, j, e, int(b.end[q]), t.side, stop, target)
            rs.append(_r(t.side, fill, stop, price, cost))
        pools.append(np.array(rs or [t.r]))
    return pools
