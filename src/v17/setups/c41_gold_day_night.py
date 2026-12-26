"""Cycle 41: gold day/night split. Long XAUUSD from 11:00 to 02:00 New York, every day, no stop.

Rules: docs/superpowers/specs/2026-12-26-c41-gold-day-night-prereg.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import numpy as np
import pandas as pd

SYMBOL: Final = "XAUUSD"
ZONE: Final = "America/New_York"
MINUTE_NS: Final = 60 * 10**9
DAY_NS: Final = 1440 * MINUTE_NS
ENTRY: Final = 660  # 11:00
EXIT: Final = 120  # 02:00
ROLLOVER: Final = 1020  # 17:00
WAIT: Final = 10 * MINUTE_NS  # a bar must start within this long after its instant
LOOKBACK: Final = 20
SPREAD: Final = 0.30  # USD, placeholder
SLIPPAGE: Final = 0.05  # USD per fill, placeholder
FINANCING: Final = 0.04
STEP: Final = 30 * MINUTE_NS
OFFSETS: Final = 47


@dataclass(frozen=True)
class Bars:
    ts: np.ndarray  # UTC start, ns
    open: np.ndarray  # mid open


@dataclass(frozen=True)
class Windows:
    """One row per 11:00-to-02:00 window, including the first ones that have no D."""

    day: np.ndarray  # datetime64[D], New York date of entry
    exit_day: np.ndarray
    entry_at: np.ndarray  # instant of 11:00 New York on `day`
    exit_at: np.ndarray  # instant of 02:00 New York on `exit_day`
    entry_ts: np.ndarray  # start of the entry bar
    exit_ts: np.ndarray
    p_in: np.ndarray
    p_out: np.ndarray
    nights: np.ndarray
    d: np.ndarray  # NaN for the first LOOKBACK windows


@dataclass(frozen=True)
class Trade:
    day: np.datetime64
    exit_day: np.datetime64
    entry_ts: int
    exit_ts: int
    p_in: float
    p_out: float
    d: float
    nights: int
    r: float


def bars(ts: np.ndarray, o: np.ndarray, h: np.ndarray, lo: np.ndarray, c: np.ndarray) -> Bars:
    """Mid bars with flat bars (open = high = low = close) dropped."""
    keep = ~((o == h) & (h == lo) & (lo == c))
    ts = ts[keep]
    if np.any(np.diff(ts) <= 0):
        raise ValueError("bar times must strictly increase")
    return Bars(ts, o[keep])


def _ns(index: pd.DatetimeIndex) -> np.ndarray:
    """Wall-clock ns of a time-zone-aware index, in its own zone."""
    return np.asarray(index.tz_localize(None).to_numpy().astype("datetime64[ns]").astype(np.int64))


def instant(day: np.ndarray, minute: int) -> np.ndarray:
    """UTC ns of a New York wall-clock minute on each date."""
    wall = pd.DatetimeIndex(day.astype("datetime64[ns]") + np.timedelta64(minute, "m"))
    return _ns(wall.tz_localize(ZONE, nonexistent="shift_forward", ambiguous=False).tz_convert("UTC"))


def find(b: Bars, at: np.ndarray) -> np.ndarray:
    """Row of the first bar that starts in [at, at + 10 minutes), or -1."""
    row = np.searchsorted(b.ts, at)
    ok = (row < len(b.ts)) & (b.ts[np.minimum(row, len(b.ts) - 1)] < at + WAIT)
    return np.where(ok, row, -1)


def _rollover_date(ts: np.ndarray) -> np.ndarray:
    """Day number of the last 17:00 New York at or before each instant."""
    wall = _ns(pd.DatetimeIndex(ts.astype("datetime64[ns]"), tz="UTC").tz_convert(ZONE))
    return np.asarray((wall - ROLLOVER * MINUTE_NS) // DAY_NS)


def nights(entry_ts: np.ndarray, exit_ts: np.ndarray) -> np.ndarray:
    """Number of 17:00 New York instants after `entry_ts` and not after `exit_ts`."""
    return np.asarray(_rollover_date(exit_ts) - _rollover_date(entry_ts))


def cost(mult: float = 1.0) -> float:
    return SPREAD * mult / 2 + SLIPPAGE


def windows(b: Bars, first: np.datetime64, last: np.datetime64) -> Windows:
    """Windows for entry days from `first` to `last`. Exit dates may run to the end of the bars."""
    day = np.arange(first, last + 1)
    entry_at, entry_row = instant(day, ENTRY), find(b, instant(day, ENTRY))
    end = b.ts[-1].astype("datetime64[ns]").astype("datetime64[D]") + 2
    exit_day = np.arange(first, max(end, last + 2))
    exit_at = instant(exit_day, EXIT)
    exit_row = find(b, exit_at)
    has_exit = np.flatnonzero(exit_row >= 0)
    rows: list[tuple[int, int]] = []
    busy_until = -1
    for i in np.flatnonzero(entry_row >= 0):
        if entry_at[i] < busy_until:
            continue
        j = np.searchsorted(exit_day[has_exit], day[i], "right")  # first exit date after the entry date
        if j == len(has_exit):
            continue
        rows.append((i, has_exit[j]))
        busy_until = b.ts[exit_row[has_exit[j]]]
    a = np.array([r[0] for r in rows], dtype=np.int64)
    x = np.array([r[1] for r in rows], dtype=np.int64)
    e_ts, x_ts = b.ts[entry_row[a]], b.ts[exit_row[x]]
    p_in, p_out = b.open[entry_row[a]], b.open[exit_row[x]]
    move = np.r_[0.0, np.cumsum(np.abs(p_out - p_in))]
    d = np.full(len(a), np.nan)
    d[LOOKBACK:] = (move[LOOKBACK:-1] - move[:-LOOKBACK - 1]) / LOOKBACK
    return Windows(day[a], exit_day[x], entry_at[a], exit_at[x], e_ts, x_ts, p_in, p_out, nights(e_ts, x_ts), d)


def _r(p_in: np.ndarray, p_out: np.ndarray, n: np.ndarray, d: np.ndarray, mult: float) -> np.ndarray:
    return np.asarray((p_out - p_in - 2 * cost(mult) - FINANCING * p_in * n / 365) / d)


def run(w: Windows, mult: float = 1.0) -> list[Trade]:
    r = _r(w.p_in, w.p_out, w.nights, w.d, mult)
    return [Trade(w.day[i], w.exit_day[i], int(w.entry_ts[i]), int(w.exit_ts[i]), float(w.p_in[i]), float(w.p_out[i]),
                  float(w.d[i]), int(w.nights[i]), float(r[i]))
            for i in range(LOOKBACK, len(w.day))]


def shifted(b: Bars, w: Windows, mult: float = 1.0) -> np.ndarray:
    """R of every trade started k x 30 minutes later, k = 1..47. Shape (trades, 47); NaN where a bar is missing."""
    t = slice(LOOKBACK, None)
    out = np.full((len(w.day[t]), OFFSETS), np.nan)
    for k in range(1, OFFSETS + 1):
        a, x = find(b, w.entry_at[t] + k * STEP), find(b, w.exit_at[t] + k * STEP)
        ok = (a >= 0) & (x >= 0)
        out[ok, k - 1] = _r(b.open[a[ok]], b.open[x[ok]], nights(b.ts[a[ok]], b.ts[x[ok]]), w.d[t][ok], mult)
    return out


def null_means(r: np.ndarray, reps: int, seed: int) -> np.ndarray:
    """Mean R when every trade starts at one valid shifted time, drawn with equal chance, `reps` times."""
    valid = ~np.isnan(r)
    count = valid.sum(axis=1)
    order = np.argsort(~valid, axis=1, kind="stable")  # valid offsets first, in increasing k
    use = count > 0
    rng = np.random.default_rng(seed)
    out = np.empty(reps)
    rows = np.flatnonzero(use)
    for i in range(reps):
        u = rng.random(len(r))
        pick = order[rows, np.floor(u[use] * count[use]).astype(np.int64)]
        out[i] = r[rows, pick].mean()
    return out
