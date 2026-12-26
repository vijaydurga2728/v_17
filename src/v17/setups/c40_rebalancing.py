"""Cycle 40: trading ahead of fund rebalancing on US500.

Rules: docs/superpowers/specs/2026-12-26-c40-rebalancing-flow-prereg.md. The signal comes from daily SPY and IEF
adjusted closes; trades are placed on US500 at the first bar after 16:01 New York and held to the next such bar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import numpy as np
import pandas as pd

from v17.backtest.cost import COST_MODEL

SYMBOL: Final = "USA500IDXUSD"
MINUTE_NS: Final = 60 * 10**9
TARGET: Final = 0.60
RANGES: Final = np.arange(26) / 1000  # threshold ranges 0%, 0.1%, ..., 2.5%
SCALE: Final = 0.015
WEEK: Final = 5  # last business days of a month that use the calendar signal
LAG: Final = 4  # first business day of a month looks this many business days back
OPEN: Final = 570  # 09:30
CLOSE: Final = 960  # 16:00
TRADE_FROM: Final = 961  # 16:01
TRADE_TO: Final = 970  # 16:10
MIN_BARS: Final = 300
LOOKBACK: Final = 20
FINANCING: Final = 0.04
SHIFT_MARGIN: Final = 20


@dataclass(frozen=True)
class Signal:
    day: np.ndarray  # business days, datetime64[D]
    threshold: np.ndarray
    calendar: np.ndarray
    month_end: np.ndarray
    weight: np.ndarray
    side: np.ndarray


@dataclass(frozen=True)
class Prices:
    trade_day: np.ndarray  # dates with a trade bar
    trade_ts: np.ndarray
    trade_open: np.ndarray
    range_day: np.ndarray  # dates with a session range
    session_range: np.ndarray


@dataclass(frozen=True)
class Intervals:
    """One row per pair of consecutive tradable days, flat intervals included."""

    day: np.ndarray
    next_day: np.ndarray
    index: np.ndarray  # row of `day` in the signal
    side: np.ndarray
    entry_ts: np.ndarray
    exit_ts: np.ndarray
    p_in: np.ndarray
    p_out: np.ndarray
    d: np.ndarray
    nights: np.ndarray


@dataclass(frozen=True)
class Trade:
    day: np.datetime64
    next_day: np.datetime64
    side: int
    entry_ts: int
    exit_ts: int
    p_in: float
    p_out: float
    d: float
    threshold: float
    calendar: float
    month_end: int
    weight: float
    opened: int
    closed: int
    nights: int
    r: float


def _drift(w: np.ndarray | float, rs: float, rb: float) -> np.ndarray | float:
    return w * (1 + rs) / (w * (1 + rs) + (1 - w) * (1 + rb))


def signal(day: np.ndarray, stock: np.ndarray, bond: np.ndarray) -> Signal:
    """Rebalancing signals and trade direction for each business day, from adjusted closes."""
    n = len(day)
    _, first_row, inverse, counts = np.unique(day.astype("datetime64[M]"), return_index=True, return_inverse=True,
                                              return_counts=True)
    position = np.arange(n) - first_row[inverse]
    from_end = counts[inverse] - 1 - position
    rs, rb = stock[1:] / stock[:-1] - 1, bond[1:] / bond[:-1] - 1
    cal = np.full(n, TARGET)
    thr = np.full((n, len(RANGES)), TARGET)
    for t in range(1, n):
        cal[t] = _drift(TARGET if from_end[t - 1] == 0 else cal[t - 1], rs[t - 1], rb[t - 1])
        base = np.where(np.abs(thr[t - 1] - TARGET) >= RANGES, TARGET, thr[t - 1])
        thr[t] = _drift(base, rs[t - 1], rb[t - 1])
    calendar = cal - TARGET
    threshold = (thr - TARGET).mean(axis=1)
    month_end = np.where(from_end < WEEK, np.sign(-calendar), 0.0)
    first = np.flatnonzero((position == 0) & (np.arange(n) >= LAG))
    month_end[first] = np.sign(calendar[first - LAG])
    weight = 0.5 * (-threshold / SCALE) + 0.5 * month_end
    return Signal(day, threshold, calendar, month_end.astype(np.int64), weight, np.sign(weight).astype(np.int64))


def prices(ts: np.ndarray, o: np.ndarray, h: np.ndarray, lo: np.ndarray, c: np.ndarray) -> Prices:
    """Trade bar and cash-session range of each New York date. Flat bars are dropped."""
    keep = ~((o == h) & (h == lo) & (lo == c))
    ts, o, h, lo = ts[keep], o[keep], h[keep], lo[keep]
    if np.any(np.diff(ts) <= 0):
        raise ValueError("bar times must strictly increase")
    wall = pd.DatetimeIndex(ts.astype("datetime64[ns]"), tz="UTC").tz_convert("America/New_York")
    local = wall.tz_localize(None).to_numpy().astype("datetime64[ns]").astype(np.int64)
    date = local.astype("datetime64[ns]").astype("datetime64[D]")
    minute = local // MINUTE_NS % 1440

    late = (minute >= TRADE_FROM) & (minute < TRADE_TO)
    trade_day, first = np.unique(date[late], return_index=True)
    rows = np.flatnonzero(late)[first]

    cash = (minute >= OPEN) & (minute < CLOSE)
    range_day, start, count = np.unique(date[cash], return_index=True, return_counts=True)
    span = np.maximum.reduceat(h[cash], start) - np.minimum.reduceat(lo[cash], start)
    full = count >= MIN_BARS
    return Prices(trade_day, ts[rows], o[rows], range_day[full], span[full])


def intervals(sig: Signal, px: Prices, first: np.datetime64, last: np.datetime64) -> Intervals:
    """Consecutive tradable days from `first` to `last` with the side held between them."""
    row = np.searchsorted(px.trade_day, sig.day)
    has_bar = (row < len(px.trade_day)) & (px.trade_day[np.minimum(row, len(px.trade_day) - 1)] == sig.day)
    seen = np.searchsorted(px.range_day, sig.day, "right")  # session ranges on dates up to and including the day
    ok = np.flatnonzero(has_bar & (seen >= LOOKBACK) & (sig.day >= first) & (sig.day <= last))
    d = np.array([np.median(px.session_range[k - LOOKBACK:k]) for k in seen[ok]])
    p, ts, day = px.trade_open[row[ok]], px.trade_ts[row[ok]], sig.day[ok]
    return Intervals(day[:-1], day[1:], ok[:-1], sig.side[ok][:-1], ts[:-1], ts[1:], p[:-1], p[1:], d[:-1],
                     (day[1:] - day[:-1]).astype(np.int64))


def cost(mult: float = 1.0) -> float:
    model = COST_MODEL[SYMBOL]
    return float(model["spread_pips"]) * mult / 2 + float(model["slippage_pips_per_side"])


def _results(iv: Intervals, side: np.ndarray, fill_cost: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """R, opened and closed for every interval under `side`. Rows with side 0 are not trades."""
    opened = np.r_[True, side[1:] != side[:-1]]
    closed = np.r_[side[1:] != side[:-1], True]
    financing = FINANCING * iv.p_in * iv.nights / 365
    r = (side * (iv.p_out - iv.p_in) - fill_cost * opened - fill_cost * closed - financing) / iv.d
    return r, opened, closed


def run(sig: Signal, iv: Intervals, mult: float = 1.0) -> list[Trade]:
    r, opened, closed = _results(iv, iv.side, cost(mult))
    return [Trade(iv.day[i], iv.next_day[i], int(iv.side[i]), int(iv.entry_ts[i]), int(iv.exit_ts[i]), float(iv.p_in[i]),
                  float(iv.p_out[i]), float(iv.d[i]), float(sig.threshold[k]), float(sig.calendar[k]),
                  int(sig.month_end[k]), float(sig.weight[k]), int(opened[i]), int(closed[i]), int(iv.nights[i]),
                  float(r[i]))
            for i, k in enumerate(iv.index) if iv.side[i] != 0]


def shifted_means(iv: Intervals, mult: float = 1.0) -> np.ndarray:
    """Mean R when the side list is moved k places in a circle, for every k from the margin to n - 1 - margin."""
    n = len(iv.side) + 1  # tradable days
    means = []
    for k in range(SHIFT_MARGIN, n - SHIFT_MARGIN):
        side = np.roll(iv.side, k)
        r, _, _ = _results(iv, side, cost(mult))
        means.append(r[side != 0].mean())
    return np.array(means)
