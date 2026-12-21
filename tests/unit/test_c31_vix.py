"""Cycle 31 VIX filter: rules from the 2026-12-08 pre-registration (sections 2, 3 and 8)."""

from __future__ import annotations

import numpy as np
import pytest

from v17.setups.c31_vix import (
    BASE,
    Costs,
    Series,
    daily_returns,
    filtered_positions,
    flat_episodes,
    max_drawdown,
    sharpe,
)


def series(mid: list[float], ratio: list[float], half: float = 0.0) -> Series:
    days = np.arange(np.datetime64("2020-01-06"), np.datetime64("2020-01-06") + len(mid))
    return Series(
        days=days,
        mid=np.array(mid),
        half=np.full(len(mid), half),
        ratio=np.array(ratio),
    )


def test_positions_follow_ratio_of_day_t():
    s = series([1.0] * 5, [0.9, 1.0, 1.2, 0.95, 0.9])
    assert filtered_positions(s).tolist() == [1, 0, 0, 1]


def test_missing_ratio_keeps_last_value():
    s = series([1.0] * 4, [0.9, np.nan, 1.1, 0.9])
    assert filtered_positions(s).tolist() == [1, 1, 0]


def test_returns_hold_financing_and_switch_costs():
    s = series([100.0, 101.0, 102.0, 103.0], [0.9, 1.1, 0.9, 0.9], half=0.5)
    costs = Costs(mult=1.0, financing=0.0365)  # 0.0001 per night
    r = daily_returns(s, np.array([1, 0, 1]), costs)
    assert r[0] == pytest.approx(101 / 100 - 1 - 0.0001 - 0.5 / 100)  # entry at row 0
    assert r[1] == pytest.approx(-0.5 / 101)  # exit at row 1, flat
    assert r[2] == pytest.approx(103 / 102 - 1 - 0.0001 - 0.5 / 102)  # re-entry


def test_unfiltered_pays_one_entry_only_and_weekend_financing():
    s = series([100.0, 100.0], [0.9, 0.9], half=0.5)
    s = Series(
        days=np.array(["2020-01-10", "2020-01-13"], dtype="datetime64[D]"),
        mid=s.mid,
        half=s.half,
        ratio=s.ratio,
    )
    r = daily_returns(s, np.array([1]), Costs(mult=2.0, financing=0.0365))
    assert r[0] == pytest.approx(-0.0003 - 1.0 / 100)


def test_flat_episodes_and_stats():
    assert flat_episodes(np.array([0, 0, 1, 0, 1, 1, 0])) == 3
    assert max_drawdown(np.array([0.02, -0.03, 0.01])) == pytest.approx(0.03)
    r = np.array([0.01, -0.01, 0.02])
    assert sharpe(r) == pytest.approx(r.mean() / r.std(ddof=1) * np.sqrt(252))


def test_base_costs_values():
    assert Costs(mult=1.0, financing=0.04) == BASE
