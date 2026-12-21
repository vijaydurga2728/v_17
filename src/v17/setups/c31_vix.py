"""Cycle 31: VIX term-structure filter on long US index exposure.

Spec: docs/superpowers/specs/2026-12-08-c31-vix-filter-prereg.md (sections 2, 3 and 8).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from v17.data.external import align, load_vix

CALM_BELOW = 1.00


@dataclass(frozen=True)
class Costs:
    mult: float  # half-spread multiple on entry and exit
    financing: float  # annual rate on long exposure


BASE = Costs(mult=1.0, financing=0.04)
STRESS = Costs(mult=2.0, financing=0.07)


@dataclass(frozen=True)
class Series:
    days: np.ndarray  # datetime64[D], rows 0..n-1
    mid: np.ndarray
    half: np.ndarray  # (ask - bid) / 2
    ratio: np.ndarray  # ratio known on day t


def load_series(bars_path: Path, vix_root: Path) -> Series:
    bars = pd.read_parquet(bars_path, columns=["day", "bid_c", "ask_c"]).sort_values("day")
    vix = load_vix(vix_root).dropna(subset=["vix_ratio"])
    ratio = align(vix, bars["day"], ["vix_ratio"])["vix_ratio"].to_numpy(float)
    first = int(np.argmax(~np.isnan(ratio)))
    if np.isnan(ratio[first]):
        raise ValueError("no VIX ratio for any bar day")
    bid = bars["bid_c"].to_numpy(float)[first:]
    ask = bars["ask_c"].to_numpy(float)[first:]
    return Series(
        days=pd.to_datetime(bars["day"]).to_numpy("datetime64[D]")[first:],
        mid=(bid + ask) / 2,
        half=(ask - bid) / 2,
        ratio=ratio[first:],
    )


def filtered_positions(s: Series) -> np.ndarray:
    """p_t for intervals t -> t+1, t = 0..n-2.

    A missing ratio after the first day keeps the last one.
    """
    ratio = pd.Series(s.ratio).ffill().to_numpy()
    p: np.ndarray = (ratio[:-1] < CALM_BELOW).astype(int)
    return p


def daily_returns(s: Series, p: np.ndarray, costs: Costs) -> np.ndarray:
    nights = np.diff(s.days).astype(int)
    hold = s.mid[1:] / s.mid[:-1] - 1 - costs.financing * nights / 365
    prev = np.concatenate([[0], p[:-1]])
    switch = (p != prev).astype(float)
    cost = switch * costs.mult * s.half[:-1] / s.mid[:-1]
    r: np.ndarray = p * hold - cost
    return r


def sharpe(r: np.ndarray) -> float:
    return float(r.mean() / r.std(ddof=1) * np.sqrt(252))


def max_drawdown(steps: np.ndarray) -> float:
    total = np.concatenate([[0.0], np.cumsum(steps)])
    return float((np.maximum.accumulate(total) - total).max())


def flat_episodes(p: np.ndarray) -> int:
    prev = np.concatenate([[1], p[:-1]])
    return int(((p == 0) & (prev == 1)).sum())


def circular_null(s: Series, p: np.ndarray, costs: Costs) -> np.ndarray:
    """Sharpe for every circular shift k = 1..len(p)-1 of the position mask."""
    return np.array([sharpe(daily_returns(s, np.roll(p, k), costs)) for k in range(1, len(p))])


def year_returns(s: Series, r: np.ndarray) -> pd.Series:
    years = pd.to_datetime(s.days[1:]).year
    return pd.Series(r).groupby(years).sum()
