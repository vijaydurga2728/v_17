"""Cycle 30: daily pairs trading, distance method.

Spec: docs/superpowers/specs/2026-12-08-c30-pairs-prereg.md.
A pair frame has columns day, a_bid, a_ask, b_bid, b_ask (daily closes), one row per day
common to both legs.
s = +1 means short A / long B; s = -1 means long A / short B.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ENTRY_SIGMAS = 2.0
MIN_FORMATION_ROWS = 200
FIRST_TRADE_DAY = pd.Timestamp("2016-01-01")


@dataclass(frozen=True)
class Costs:
    mult: float  # spread multiple
    comm: float  # FX commission per leg per round trip, as a fraction
    swap: float  # per leg per calendar night, as a fraction


BASE = Costs(mult=1.0, comm=0.00006, swap=0.0001)
STRESS = Costs(mult=2.0, comm=0.00012, swap=0.0003)


def load_pair(path_a: Path, path_b: Path) -> pd.DataFrame:
    a = pd.read_parquet(path_a, columns=["day", "bid_c", "ask_c"]).rename(
        columns={"bid_c": "a_bid", "ask_c": "a_ask"}
    )
    b = pd.read_parquet(path_b, columns=["day", "bid_c", "ask_c"]).rename(
        columns={"bid_c": "b_bid", "ask_c": "b_ask"}
    )
    df = a.merge(b, on="day", how="inner").sort_values("day").reset_index(drop=True)
    df["day"] = pd.to_datetime(df["day"])
    return df


def period_starts(first_day: pd.Timestamp, last_day: pd.Timestamp) -> list[pd.Timestamp]:
    """Half-year trading starts from 2016-01-01 that begin on or before the last day."""
    starts, t = [], FIRST_TRADE_DAY
    while t <= last_day:
        if t > first_day:
            starts.append(t)
        t = t + pd.DateOffset(months=6)
    return starts


def _mid(df: pd.DataFrame, leg: str) -> np.ndarray:
    mid: np.ndarray = (df[f"{leg}_bid"].to_numpy(float) + df[f"{leg}_ask"].to_numpy(float)) / 2
    return mid


def spread_d(df: pd.DataFrame) -> np.ndarray:
    a, b = _mid(df, "a"), _mid(df, "b")
    d: np.ndarray = a / a[0] - b / b[0]
    return d


def formation_sigma(form: pd.DataFrame) -> float:
    return float(np.std(spread_d(form), ddof=1))


def signals(trade: pd.DataFrame, sigma: float) -> list[tuple[int, int, int, str]]:
    """Return (entry_row, exit_row, s, reason) for one trading period."""
    d = spread_d(trade)
    n = len(d)
    out: list[tuple[int, int, int, str]] = []
    i = 0
    while i + 1 <= n - 2:
        if abs(d[i]) < ENTRY_SIGMAS * sigma:
            i += 1
            continue
        s = 1 if d[i] > 0 else -1
        entry = i + 1
        exit_row, reason = n - 1, "period"
        for k in range(entry, n):
            if d[k] * s <= 0:
                if k + 1 <= n - 1:
                    exit_row, reason = k + 1, "converge"
                break
        out.append((entry, exit_row, s, reason))
        i = exit_row
    return out


def leg_prices(df: pd.DataFrame, leg: str, mult: float) -> tuple[np.ndarray, np.ndarray]:
    bid, ask = df[f"{leg}_bid"].to_numpy(float), df[f"{leg}_ask"].to_numpy(float)
    mid, half = (bid + ask) / 2, (ask - bid) / 2
    return mid - mult * half, mid + mult * half


def trade_values(
    df: pd.DataFrame, entry: int, exit_row: int, s: int, sigma: float, costs: Costs, comm: float
) -> np.ndarray:
    """Mark-to-market trade value in R on rows entry..exit_row; the last value is the result."""
    a_bid, a_ask = leg_prices(df, "a", costs.mult)
    b_bid, b_ask = leg_prices(df, "b", costs.mult)
    (l_bid, l_ask), (s_bid, s_ask) = (
        ((b_bid, b_ask), (a_bid, a_ask)) if s == 1 else ((a_bid, a_ask), (b_bid, b_ask))
    )
    rows = np.arange(entry, exit_row + 1)
    days = df["day"].to_numpy("datetime64[D]")
    nights = (days[rows] - days[entry]).astype(int)
    long_leg = l_bid[rows] / l_ask[entry] - 1
    short_leg = 1 - s_ask[rows] / s_bid[entry]
    values: np.ndarray = (long_leg + short_leg - 2 * comm - 2 * costs.swap * nights) / (2 * sigma)
    return values


def trade_r(
    df: pd.DataFrame, entry: int, exit_row: int, s: int, sigma: float, costs: Costs, comm: float
) -> float:
    return float(trade_values(df, entry, exit_row, s, sigma, costs, comm)[-1])


def run_pair(
    df: pd.DataFrame, name: str, costs: Costs, fx: bool
) -> tuple[list[dict[str, object]], pd.Series, list[str]]:
    """All trades of one pair, its daily R by date, and skipped period starts."""
    comm = costs.comm if fx else 0.0
    trades: list[dict[str, object]] = []
    daily: dict[pd.Timestamp, float] = {}
    skipped: list[str] = []
    last_day = df["day"].iloc[-1]
    for start in period_starts(df["day"].iloc[0], last_day):
        form = df[(df["day"] >= start - pd.DateOffset(months=12)) & (df["day"] < start)]
        trade = df[
            (df["day"] >= start) & (df["day"] < start + pd.DateOffset(months=6))
        ].reset_index(drop=True)
        if len(form) < MIN_FORMATION_ROWS:
            skipped.append(start.strftime("%Y-%m-%d"))
            continue
        for day in trade["day"]:
            daily.setdefault(day, 0.0)
        if len(trade) < 3:
            continue
        sigma = formation_sigma(form)
        for entry, exit_row, s, reason in signals(trade, sigma):
            values = trade_values(trade, entry, exit_row, s, sigma, costs, comm)
            steps = np.diff(values, prepend=0.0)
            for day, step in zip(trade["day"].iloc[entry : exit_row + 1], steps, strict=True):
                daily[day] += float(step)
            e_day, x_day = trade["day"].iloc[entry], trade["day"].iloc[exit_row]
            trades.append(
                {
                    "pair": name,
                    "period_start": start.strftime("%Y-%m-%d"),
                    "entry_day": e_day.strftime("%Y-%m-%d"),
                    "exit_day": x_day.strftime("%Y-%m-%d"),
                    "s": s,
                    "sigma": sigma,
                    "reason": reason,
                    "nights": int((x_day - e_day).days),
                    "r": float(values[-1]),
                    "r_reverse": trade_r(trade, entry, exit_row, -s, sigma, costs, comm),
                }
            )
    return trades, pd.Series(daily).sort_index(), skipped


def profit_factor(r: np.ndarray) -> float:
    loss = -r[r < 0].sum()
    return float(r[r > 0].sum() / loss) if loss > 0 else float("inf")


def max_drawdown(r: np.ndarray) -> float:
    total = np.concatenate([[0.0], np.cumsum(r)])
    return float((np.maximum.accumulate(total) - total).max())


def ftmo_simulation(
    daily_r: np.ndarray, runs: int, seed: int, risk: float = 0.0025, block: int = 5, cap: int = 1500
) -> tuple[float, float]:
    """Block bootstrap of daily R.

    Returns (share passing both phases, share hitting the 5% daily or 10% total limit).
    """
    rng = np.random.default_rng(seed)
    blocks = cap // block
    starts = rng.integers(0, len(daily_r) - block + 1, size=(runs, blocks))
    paths = daily_r[starts[:, :, None] + np.arange(block)].reshape(runs, -1) * risk
    passed = failed = 0
    for path in paths:
        equity, target = 0.0, 0.10
        for step in path:
            equity += step
            if step <= -0.05 + 1e-12 or equity <= -0.10 + 1e-12:
                failed += 1
                break
            if equity >= target - 1e-12:
                if target == 0.05:
                    passed += 1
                    break
                equity, target = 0.0, 0.05
    return passed / runs, failed / runs
