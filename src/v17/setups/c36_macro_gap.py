"""Cycle 36: hourly gap pullback on US100.

Rules: docs/superpowers/specs/2026-12-23-c36-macro-gap-prereg.md. Sells are found by negating every price, so
there is one copy of the logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import numpy as np

from v17.setups.c35_ssmt import CLOSE_1600, OPEN_0930, SLIPPAGE, SPREAD, Bars

# Session minutes: 0 = 18:00 New York time, 930 = 09:30.
WINDOWS: Final = tuple(range(950, 1251, 60))
WINDOW: Final = 20
LIVE: Final = 50
SWING: Final = 30
STOP_BUFFER: Final = 1.0
MIN_STOP: Final = 24.0
REWARD: Final = 2.0


@dataclass(frozen=True)
class Trade:
    day: np.datetime64
    side: int
    gap_ts: int
    entry_ts: int
    exit_ts: int
    reason: str
    entry: float
    stop: float
    target: float
    r: float
    distance: float  # points from the raw price to the stop


@dataclass(frozen=True)
class _Side:
    """One day seen from one side: prices are negated for sells, so every rule reads as a buy."""

    m: np.ndarray
    o: np.ndarray
    h: np.ndarray
    lo: np.ndarray
    c: np.ndarray


def _view(b: Bars, a: int, e: int, side: int) -> _Side:
    high, low = (b.h, b.lo) if side > 0 else (-b.lo, -b.h)
    return _Side(b.minute[a:e], side * b.o[a:e], high[a:e], low[a:e], side * b.c[a:e])


def _touches(v: _Side) -> list[tuple[int, float, int, int]]:
    """(touch bar, gap middle, gap bar, window) for every gap that may lead to a buy."""
    m = v.m
    i = np.arange(2, len(m))
    gaps = i[(m[i] - m[i - 2] == 2) & (m[i - 2] >= OPEN_0930) & (v.lo[i] > v.h[i - 2])]
    out = []
    for w in WINDOWS:
        chosen = [gaps[(m[gaps] >= w - 2 * WINDOW) & (m[gaps] < w)][-1:],
                  gaps[(m[gaps] >= w) & (m[gaps] < w + WINDOW)][:1],
                  gaps[(m[gaps] >= w + WINDOW) & (m[gaps] < w + 2 * WINDOW)][:1]]
        for k in np.concatenate(chosen).tolist():
            middle = float((v.h[k - 2] + v.lo[k]) / 2)
            below = v.lo[k + 1:] <= middle
            if below.any():
                j = k + 1 + int(below.argmax())
                if w <= m[j] < w + LIVE:
                    out.append((j, middle, k, w))
    return out


def _exit(v: _Side, j: int, entry: float, stop: float, cost: float) -> tuple[float, int, str]:
    """R, exit bar and reason of a buy filled in bar j. The target cannot fill in bar j."""
    risk = entry - stop
    target = entry + REWARD * risk
    late = int(np.searchsorted(v.m, CLOSE_1600))
    stopped = v.lo[j:late] <= stop
    hit = v.h[j:late] >= target
    hit[0] = False
    done = stopped | hit
    if done.any():
        x = j + int(done.argmax())
        if stopped[x - j]:
            price, reason = (stop if x == j else min(stop, v.o[x])), "stop"
        else:
            price, reason = max(target, v.o[x]), "target"
    elif late < len(v.m):
        x, price, reason = late, v.o[late], "time"
    else:
        x, price, reason = len(v.m) - 1, v.c[-1], "close"
    return float((price - cost - entry) / risk), x, reason


def run(b: Bars, first: np.datetime64, last: np.datetime64, mult: float = 1.0) -> list[Trade]:
    cost = SPREAD * mult / 2 + SLIPPAGE
    trades: list[Trade] = []
    for n in np.flatnonzero((b.days >= first) & (b.days <= last)):
        a, e = int(b.start[n]), int(b.end[n])
        at_open = int(np.searchsorted(b.minute[a:e], OPEN_0930))
        if at_open == e - a or b.minute[a + at_open] != OPEN_0930:
            continue
        views = {side: _view(b, a, e, side) for side in (1, -1)}
        events = [(j, -mid, side, k, w) for side, v in views.items() for j, mid, k, w in _touches(v)]
        busy_until, used = -1, set()
        for j, neg_mid, side, k, w in sorted(events):
            v = views[side]
            if w in used or j <= busy_until or v.c[j - 1] <= v.o[at_open]:
                continue
            price = min(-neg_mid, float(v.o[j]))
            swing = int(np.searchsorted(v.m, v.m[k] - SWING))
            stop = float(v.lo[swing:j].min()) - STOP_BUFFER
            if price - stop < MIN_STOP:
                continue
            entry = price + cost
            r, x, reason = _exit(v, j, entry, stop, cost)
            used.add(w)
            busy_until = x
            trades.append(Trade(b.days[n], side, int(b.ts[a + k]), int(b.ts[a + j]), int(b.ts[a + x]), reason,
                                side * entry, side * stop, side * (entry + REWARD * (entry - stop)), r, price - stop))
    return trades


def random_entries(b: Bars, trades: list[Trade], mult: float = 1.0) -> list[np.ndarray]:
    """For each trade, R of the same trade opened at every other allowed minute of its day."""
    cost = SPREAD * mult / 2 + SLIPPAGE
    pools = []
    for t in trades:
        n = int(np.searchsorted(b.days, t.day))
        a, e = int(b.start[n]), int(b.end[n])
        v = _view(b, a, e, t.side)
        day_open = v.o[int(np.searchsorted(v.m, OPEN_0930))]
        real = int(np.searchsorted(b.ts, t.entry_ts)) - a
        lo, hi = np.searchsorted(v.m, (WINDOWS[0], WINDOWS[-1] + LIVE))
        rs = [_exit(v, j, float(v.o[j]) + cost, float(v.o[j]) - t.distance, cost)[0]
              for j in range(int(lo), int(hi)) if j != real and v.c[j - 1] > day_open]
        pools.append(np.array(rs or [t.r]))
    return pools
