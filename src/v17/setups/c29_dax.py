"""Cycle 29: DE40 range breakout (docs/superpowers/specs/2026-12-04-c29-dax-breakout-prereg.md).

Minutes are Europe/Berlin minutes after midnight. Bars carry bid OHLC; ask = bid + max(spread, floor).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

RANGE_START, RANGE_END, EXIT_MIN = 180, 540, 780  # 03:00, 09:00, 13:00
MIN_RANGE_BARS = 324
TARGET_R = 2.0


@dataclass(frozen=True)
class Trade:
    side: str  # long | short | both
    entry_min: int
    entry: float
    exit_min: int
    exit: float
    reason: str  # stop | target | time | both
    r: float


@dataclass(frozen=True)
class Day:
    minute: np.ndarray
    bo: np.ndarray
    bh: np.ndarray
    bl: np.ndarray
    bc: np.ndarray
    spread: np.ndarray  # already floored
    high: float
    low: float


def fix_broker_time(stored: pd.Series) -> pd.Series:
    """Undo the Europe/Helsinki ingest assumption: the broker server runs on New York + 7 hours."""
    server = stored.dt.tz_convert("Europe/Helsinki").dt.tz_localize(None)
    return (server - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York").dt.tz_convert("UTC")


def make_day(df: pd.DataFrame, floor: float) -> Day:
    minute = df["minute"].to_numpy()
    in_range = (minute >= RANGE_START) & (minute < RANGE_END)
    if int(in_range.sum()) < MIN_RANGE_BARS:
        raise ValueError("not enough range bars")
    return Day(
        minute=minute,
        bo=df["bid_o"].to_numpy(float),
        bh=df["bid_h"].to_numpy(float),
        bl=df["bid_l"].to_numpy(float),
        bc=df["bid_c"].to_numpy(float),
        spread=np.maximum(df["spread_mid"].to_numpy(float), floor),
        high=float(df["bid_h"].to_numpy(float)[in_range].max()),
        low=float(df["bid_l"].to_numpy(float)[in_range].min()),
    )


def manage(d: Day, i0: int, sign: int, entry: float, stop: float, target: float, slip: float) -> tuple[int, float, str]:
    """Manage a position opened on bar ``i0``. Returns (exit minute, exit price, reason).

    Longs (sign=+1) exit on bid, shorts on ask. Stop before target; no target on the entry bar.
    """
    for i in range(i0, len(d.minute)):
        add = 0.0 if sign > 0 else d.spread[i]
        o, h, low = d.bo[i] + add, d.bh[i] + add, d.bl[i] + add
        if i > i0 and d.minute[i] >= EXIT_MIN:
            return int(d.minute[i]), o - sign * slip, "time"
        adverse = low if sign > 0 else h
        favourable = h if sign > 0 else low
        if sign * (adverse - stop) <= 0:
            fill = stop if i == i0 else (min(stop, o) if sign > 0 else max(stop, o))
            return int(d.minute[i]), fill - sign * slip, "stop"
        if i > i0 and sign * (favourable - target) >= 0:
            return int(d.minute[i]), max(target, o) if sign > 0 else min(target, o), "target"
    last = len(d.minute) - 1
    close = d.bc[last] + (0.0 if sign > 0 else d.spread[last])
    return int(d.minute[last]), close - sign * slip, "time"


def simulate(d: Day, slip: float) -> Trade | None:
    size = d.high - d.low
    if size <= 0:
        return None
    for i in range(len(d.minute)):
        m = int(d.minute[i])
        if m < RANGE_END or m >= EXIT_MIN:
            continue
        up = d.bh[i] + d.spread[i] >= d.high
        down = d.bl[i] <= d.low
        if up and down:
            r = -1.0 - (d.spread[i] + 2 * slip) / size
            return Trade("both", m, float("nan"), m, float("nan"), "both", float(r))
        if not (up or down):
            continue
        sign = 1 if up else -1
        if sign > 0:
            level, stop = d.high, d.low
            entry = max(level, d.bo[i] + d.spread[i]) + slip
        else:
            level, stop = d.low, d.high
            entry = min(level, d.bo[i]) - slip
        target = level + sign * TARGET_R * size
        exit_min, exit_px, reason = manage(d, i, sign, entry, stop, target, slip)
        r = sign * (exit_px - entry) / size
        return Trade("long" if sign > 0 else "short", m, float(entry), exit_min, float(exit_px), reason, float(r))
    return None


def simulate_day(df: pd.DataFrame, floor: float, slip: float) -> Trade | None:
    return simulate(make_day(df, floor), slip)


def random_entry_table(d: Day, slip: float) -> np.ndarray:
    """R of a random entry for every entry-window bar and both directions, shape (bars, 2)."""
    size = d.high - d.low
    idx = np.flatnonzero((d.minute >= RANGE_END) & (d.minute < EXIT_MIN))
    out = np.empty((len(idx), 2))
    for row, i in enumerate(idx):
        for col, sign in enumerate((1, -1)):
            entry = d.bo[i] + (d.spread[i] + slip if sign > 0 else -slip)
            _, exit_px, _ = manage(d, int(i), sign, entry, entry - sign * size, entry + sign * TARGET_R * size, slip)
            out[row, col] = sign * (exit_px - entry) / size
    return out


def profit_factor(r: np.ndarray) -> float:
    loss = -r[r < 0].sum()
    return float(r[r > 0].sum() / loss) if loss > 0 else float("inf")


def max_drawdown(r: np.ndarray) -> float:
    total = np.concatenate([[0.0], np.cumsum(r)])
    return float((np.maximum.accumulate(total) - total).max())


def ftmo_simulation(
    daily_r: np.ndarray, runs: int, seed: int, risk: float = 0.0025, block: int = 5, cap: int = 1500
) -> tuple[float, float]:
    """Block bootstrap of daily R. Returns (share passing both phases, share hitting the 10% limit)."""
    rng = np.random.default_rng(seed)
    blocks = cap // block
    starts = rng.integers(0, len(daily_r) - block + 1, size=(runs, blocks))
    paths = daily_r[starts[:, :, None] + np.arange(block)].reshape(runs, -1) * risk
    passed = failed = 0
    for path in paths:
        equity, phase_target = 0.0, 0.10
        for step in path:
            equity += step
            if equity <= -0.10 + 1e-12:
                failed += 1
                break
            if equity >= phase_target - 1e-12:
                if phase_target == 0.05:
                    passed += 1
                    break
                equity, phase_target = 0.0, 0.05
    return passed / runs, failed / runs
