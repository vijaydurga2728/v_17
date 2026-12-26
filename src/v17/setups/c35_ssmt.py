"""Cycle 35: New York SSMT, US100 against US30.

Rules: docs/superpowers/specs/2026-12-23-c35-ny-ssmt-prereg.md. Sells are found by negating every price and
running the buy rule, so there is one copy of the logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Final

import numpy as np
import pandas as pd

from v17.backtest.cost import COST_MODEL

NQ: Final = "USATECHIDXUSD"
SPREAD: Final = float(COST_MODEL[NQ]["spread_pips"])
SLIPPAGE: Final = float(COST_MODEL[NQ]["slippage_pips_per_side"])
MINUTE_NS: Final = 60 * 10**9

# Session minutes: 0 = 18:00 New York time, the start of the trading day.
QUARTERS_FROM: Final = 720  # 06:00
QUARTER: Final = 90
OPEN_0930: Final = 930
NOON: Final = 1080
CLOSE_1600: Final = 1320
MIN_COVERAGE: Final = 0.8
STOP_BUFFER: Final = 1.0
POOL_DAYS: Final = 60


@dataclass(frozen=True)
class Bars:
    ts: np.ndarray
    o: np.ndarray
    h: np.ndarray
    lo: np.ndarray
    c: np.ndarray
    day: np.ndarray  # trading day of each bar
    minute: np.ndarray  # session minute of each bar
    days: np.ndarray  # weekday trading days that have bars
    start: np.ndarray  # first bar of each of `days`
    end: np.ndarray  # one past the last bar of each of `days`


@dataclass(frozen=True)
class Trade:
    day: np.datetime64
    side: int
    signal_ts: int
    entry_ts: int
    exit_ts: int
    reason: str
    entry: float
    stop: float
    target: float
    r: float


def ny_clock(ts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Trading day (starts 18:00) and minute of the clock day, both in New York time."""
    wall = pd.DatetimeIndex(ts.astype("datetime64[ns]"), tz="UTC").tz_convert("America/New_York")
    local = wall.tz_localize(None).to_numpy().astype("datetime64[ns]").astype(np.int64)
    day = (local + 6 * 60 * MINUTE_NS).astype("datetime64[ns]").astype("datetime64[D]")
    return day, local // MINUTE_NS % 1440


def make_bars(ts: np.ndarray, o: np.ndarray, h: np.ndarray, lo: np.ndarray, c: np.ndarray) -> Bars:
    """Drop flat bars and index the rest by trading day."""
    keep = ~((o == h) & (h == lo) & (lo == c))
    ts, o, h, lo, c = ts[keep], o[keep], h[keep], lo[keep], c[keep]
    if np.any(np.diff(ts) <= 0):
        raise ValueError("bar times must strictly increase")
    day, minute = ny_clock(ts)
    days = np.unique(day)
    days = days[np.is_busday(days)]
    return Bars(ts, o, h, lo, c, day, (minute + 360) % 1440, days,
                np.searchsorted(day, days, "left"), np.searchsorted(day, days, "right"))


def load(root: Path, years: range, before: np.datetime64) -> tuple[Bars, Bars]:
    """Nasdaq and Dow mid bars with a time before `before` (UTC)."""
    limit = before.astype("datetime64[ns]").astype(np.int64)
    nq = pd.concat([pd.read_parquet(root / f"data/parquet/{NQ}/1m/year={y}/part-00.parquet") for y in years])
    dj = pd.concat([pd.read_parquet(root / f"data/bars_m1_paired/USA30IDXUSD/year={y}/part-00.parquet")
                    for y in years])
    nq_ts = nq["ts"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy().astype("datetime64[ns]").astype(np.int64)
    dj_ts = dj["ts_utc"].to_numpy(np.int64)
    a, b = nq_ts < limit, dj_ts < limit
    mid = {f: ((dj[f"bid_{f}"] + dj[f"ask_{f}"]) / 2).to_numpy()[b] for f in "ohlc"}
    return (make_bars(nq_ts[a], *(nq[f].to_numpy()[a] for f in ("open", "high", "low", "close"))),
            make_bars(dj_ts[b], mid["o"], mid["h"], mid["l"], mid["c"]))


def _signal(m: np.ndarray, o: np.ndarray, h: np.ndarray, lo: np.ndarray, c: np.ndarray, dm: np.ndarray,
            dlo: np.ndarray, prev_high: float, prev_low: float) -> tuple[int, float, float] | None:
    """First buy signal of one day: (end minute of the signal candle, trap low, day high so far)."""
    first = int(np.searchsorted(m, OPEN_0930))
    if first == len(m) or m[first] != OPEN_0930:
        return None
    day_open = o[first]
    cm, at = np.unique(m // 5, return_index=True)
    cm = cm * 5
    stop_at = np.append(at[1:], len(m))
    co, cc, cl = o[at], c[stop_at - 1], np.minimum.reduceat(lo, at)
    falling = cc < co

    for j in np.flatnonzero((cm >= OPEN_0930) & (cm < NOON - 5)):
        end = int(cm[j]) + 5
        q = QUARTERS_FROM + (int(cm[j]) - QUARTERS_FROM) // QUARTER * QUARTER
        n_p, n_q, n_e = np.searchsorted(m, (q - QUARTER, q, end))
        d_p, d_q, d_e = np.searchsorted(dm, (q - QUARTER, q, end))
        if (min(n_q - n_p, d_q - d_p) < MIN_COVERAGE * QUARTER
                or min(n_e - n_q, d_e - d_q) < MIN_COVERAGE * (end - q)):
            continue
        first_c = int(np.searchsorted(cm, q))
        lows = cl[first_c:j + 1]
        trap = lows.min()
        if not (trap < lo[n_p:n_q].min() and dlo[d_q:d_e].min() >= dlo[d_p:d_q].min()):
            continue
        k = first_c + int(np.flatnonzero(lows == trap)[-1])
        run = k if falling[k] else k - 1
        if run < 0 or not falling[run]:
            continue
        while run > 0 and falling[run - 1]:
            run -= 1
        allowed = k + 1 if falling[k] else k
        if j < allowed or cc[j] <= co[run] or np.any(cc[allowed:j] > co[run]):
            continue
        high, low = max(prev_high, h[:n_e].max()), min(prev_low, lo[:n_e].min())
        if cc[j] < day_open and cc[j] < (high + low) / 2:
            return end, float(trap), float(h[:n_e].max())
    return None


def exit_from(b: Bars, i: int, side: int, stop: float, target: float, mult: float) -> tuple[float, int, str]:
    """R, exit bar and reason for a trade opened at the open of bar `i`."""
    cost = SPREAD * mult / 2 + SLIPPAGE
    entry = b.o[i] + side * cost
    day_end = int(np.searchsorted(b.day, b.day[i], "right"))
    late = i + int(np.searchsorted(b.minute[i:day_end], CLOSE_1600))
    against, towards = (b.lo, b.h) if side > 0 else (b.h, b.lo)
    stopped = side * against[i:late] <= side * stop
    hit = stopped | (side * towards[i:late] >= side * target)
    if hit.any():
        x = i + int(hit.argmax())
        if stopped[x - i]:
            price, reason = side * min(side * stop, side * b.o[x]), "stop"
        else:
            price, reason = side * max(side * target, side * b.o[x]), "target"
    elif late < day_end:
        x, price, reason = late, b.o[late], "time"
    else:
        x, price, reason = day_end - 1, b.c[day_end - 1], "close"
    return float(side * (price - side * cost - entry) / (side * (entry - stop))), x, reason


def run(nq: Bars, dj: Bars, first: np.datetime64, last: np.datetime64, mult: float = 1.0) -> list[Trade]:
    trades: list[Trade] = []
    dj_at = {d: (int(a), int(e)) for d, a, e in zip(dj.days.tolist(), dj.start, dj.end, strict=True)}
    for n in range(1, len(nq.days)):
        day = nq.days[n]
        if not first <= day <= last or day.item() not in dj_at:
            continue
        a, e = int(nq.start[n]), int(nq.end[n])
        pa, pe = int(nq.start[n - 1]), int(nq.end[n - 1])
        da, de = dj_at[day.item()]
        found = []
        for side in (1, -1):
            low, high = (nq.lo, nq.h) if side > 0 else (nq.h, nq.lo)
            sig = _signal(nq.minute[a:e], side * nq.o[a:e], side * high[a:e], side * low[a:e], side * nq.c[a:e],
                          dj.minute[da:de], side * (dj.lo if side > 0 else dj.h)[da:de],
                          float((side * high[pa:pe]).max()), float((side * low[pa:pe]).min()))
            if sig is not None:
                found.append((sig[0], side, side * (sig[1] - STOP_BUFFER), side * sig[2]))
        if not found:
            continue
        end, side, stop, target = min(found)
        i = a + int(np.searchsorted(nq.minute[a:e], end))
        if i >= e or nq.minute[i] >= NOON or not side * stop < side * nq.o[i] < side * target:
            continue
        r, x, reason = exit_from(nq, i, side, stop, target, mult)
        signal_ts = int(nq.ts[i]) - (int(nq.minute[i]) - end) * MINUTE_NS
        entry = float(nq.o[i] + side * (SPREAD * mult / 2 + SLIPPAGE))
        trades.append(Trade(day, side, signal_ts, int(nq.ts[i]), int(nq.ts[x]), reason, entry, stop, target, r))
    return trades


def random_entries(b: Bars, trades: list[Trade], first: np.datetime64, last: np.datetime64,
                   mult: float = 1.0) -> list[np.ndarray]:
    """For each trade, R of the same trade opened at the same minute on each nearby trading day."""
    inside = np.flatnonzero((b.days >= first) & (b.days <= last))
    pools = []
    for t in trades:
        i = int(np.searchsorted(b.ts, t.entry_ts))
        n = int(np.searchsorted(b.days, t.day))
        rs = []
        for d in inside[(inside >= n - POOL_DAYS) & (inside <= n + POOL_DAYS) & (inside != n)]:
            a, e = int(b.start[d]), int(b.end[d])
            x = a + int(np.searchsorted(b.minute[a:e], b.minute[i]))
            if x < e and b.minute[x] == b.minute[i]:
                scale = b.o[x] / b.o[i]
                rs.append(exit_from(b, x, t.side, t.stop * scale, t.target * scale, mult)[0])
        pools.append(np.array(rs))
    return pools
