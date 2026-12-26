"""Cycle 38: intraday pattern discovery on three indices and four forex pairs.

Rules: docs/superpowers/specs/2026-12-26-c38-intraday-discovery-prereg.md. A pattern is market x decision time x
condition x direction. Raw trades do not depend on costs, so they are found once and priced afterwards.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import numpy as np

from v17.backtest.cost import COST_MODEL
from v17.setups.c37_turtle_soup import Bars

# market -> (symbol, size of one pip or point, commission in pips a side)
MARKETS: Final = {
    "US100": ("USATECHIDXUSD", 1.0, 0.0), "US500": ("USA500IDXUSD", 1.0, 0.0), "US30": ("USA30IDXUSD", 1.0, 0.0),
    "EURUSD": ("EURUSD", 1e-4, 0.3), "GBPUSD": ("GBPUSD", 1e-4, 0.3), "USDJPY": ("USDJPY", 1e-2, 0.3),
    "AUDUSD": ("AUDUSD", 1e-4, 0.3),
}
GROUPS: Final = (("US100", "US500", "US30"), ("EURUSD", "GBPUSD", "USDJPY", "AUDUSD"))
TIMES: Final = (180, 270, 480, 570, 660, 840)  # New York clock minutes: 03:00 ... 14:00
CONDITIONS: Final = ("LEG", "DAY", "RANGE")
DIRECTIONS: Final = ("FOLLOW", "FADE")
DAY_START: Final = 1020  # 17:00
HOLD: Final = 90
GRACE: Final = 5
EXIT_WINDOW: Final = 30
DAY_MIN_AGE: Final = 180
HISTORY: Final = 20


@dataclass(frozen=True)
class Raw:
    """One trade before costs. `size` is the stop distance S; prices are mid."""

    market: str
    time: int
    condition: str
    direction: str
    day: np.datetime64
    side: int
    entry_ts: int
    exit_ts: int
    reason: str  # "stop", "time" or "close"
    fill: float
    size: float
    exit_price: float


def cost(market: str, mult: float = 1.0) -> float:
    """Price cost of one fill: half the spread, slippage and commission."""
    symbol, pip, commission = MARKETS[market]
    model = COST_MODEL[symbol]
    return (float(model["spread_pips"]) * mult / 2 + float(model["slippage_pips_per_side"]) + commission) * pip


def r_multiple(t: Raw, mult: float = 1.0) -> float:
    c = cost(t.market, mult)
    return (t.side * (t.exit_price - t.fill) - 2 * c) / (t.size + c)


def _exit(b: Bars, sm: np.ndarray, j: int, end: int, last: int, limit: int, side: int, stop: float) -> tuple[int, float, str]:
    """Exit bar, price and reason for a trade filled in bar j. Bars [j, end) are the holding window."""
    hit = b.lo[j:end] <= stop if side > 0 else b.h[j:end] >= stop
    if hit.any():
        x = j + int(hit.argmax())
        worse = min(stop, float(b.o[x])) if side > 0 else max(stop, float(b.o[x]))
        return x, (stop if x == j else worse), "stop"
    if end < last and sm[end] < limit:
        return end, float(b.o[end]), "time"
    return end - 1, float(b.c[end - 1]), "close"


def run(market: str, b: Bars, first: np.datetime64, times: tuple[int, ...] = TIMES) -> list[Raw]:
    """Every pattern's trades on trading days from `first` on. Earlier days only build the 20-day histories."""
    sm = (b.minute - DAY_START) % 1440  # minutes since the trading day began
    day_hi, day_lo = np.maximum.reduceat(b.h, b.start), np.minimum.reduceat(b.lo, b.start)
    out: list[Raw] = []
    for time in times:
        at = (time - DAY_START) % 1440
        moves: dict[str, list[float]] = {"LEG": [], "DAY": []}
        ranges: list[float] = []
        for d in range(len(b.days)):
            a, e = int(b.start[d]), int(b.end[d])
            j = a + int(np.searchsorted(sm[a:e], at))
            if j >= e or sm[j] >= at + GRACE:
                continue
            end = a + int(np.searchsorted(sm[a:e], at + HOLD))
            size = float(np.median(ranges[-HISTORY:])) if len(ranges) >= HISTORY else None
            ranges.append(float(b.h[j:end].max() - b.lo[j:end].min()))
            if j == a or sm[j - 1] < at - GRACE:
                continue
            p = float(b.c[j - 1])
            signals: dict[str, int] = {}
            k = a + int(np.searchsorted(sm[a:e], at - HOLD)) - 1
            found = {"LEG": p / float(b.c[k]) - 1 if k >= a and sm[k] >= at - HOLD - GRACE else None,
                     "DAY": p / float(b.o[a]) - 1 if sm[a] <= at - DAY_MIN_AGE else None}
            for name, m in found.items():
                if m is None:
                    continue
                past = moves[name]
                if len(past) >= HISTORY and m != 0 and abs(m) >= float(np.median(past[-HISTORY:])):
                    signals[name] = 1 if m > 0 else -1
                past.append(abs(m))
            if d > 0 and (p > day_hi[d - 1] or p < day_lo[d - 1]):
                signals["RANGE"] = 1 if p > day_hi[d - 1] else -1
            if size is None or b.days[d] < first:
                continue
            fill = float(b.o[j])
            exits = {side: _exit(b, sm, j, end, e, at + HOLD + EXIT_WINDOW, side, fill - side * size) for side in (1, -1)}
            for name, signal in signals.items():
                for direction in DIRECTIONS:
                    side = signal if direction == "FOLLOW" else -signal
                    x, price, reason = exits[side]
                    out.append(Raw(market, time, name, direction, b.days[d], side, int(b.ts[j]), int(b.ts[x]), reason,
                                   fill, size, price))
    return out
