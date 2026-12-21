"""Cycle 30 daily pairs trading: rules from the 2026-12-08 pre-registration (sections 3-6 and 10)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from v17.setups.c30_pairs import (
    BASE,
    Costs,
    ftmo_simulation,
    leg_prices,
    max_drawdown,
    period_starts,
    profit_factor,
    signals,
    trade_r,
    trade_values,
)

ZERO = Costs(mult=1.0, comm=0.0, swap=0.0)


def frame(
    a_mid: list[float], b_mid: list[float], half: float = 0.0, start: str = "2016-01-04"
) -> pd.DataFrame:
    days = pd.bdate_range(start, periods=len(a_mid))
    a, b = np.array(a_mid), np.array(b_mid)
    return pd.DataFrame(
        {"day": days, "a_bid": a - half, "a_ask": a + half, "b_bid": b - half, "b_ask": b + half}
    )


def test_period_starts_half_years():
    got = period_starts(pd.Timestamp("2015-01-02"), pd.Timestamp("2017-03-01"))
    assert got == [pd.Timestamp(x) for x in ["2016-01-01", "2016-07-01", "2017-01-01"]]


def test_entry_when_spread_reaches_two_sigma_and_exit_after_cross():
    # d = nA - nB: 0, 0.01, 0.025 (signal, s=+1), 0.02 (fill), 0.005, -0.001 (exit signal), 0 (exit fill), ...
    a = [1.0, 1.01, 1.025, 1.02, 1.005, 0.999, 1.0, 1.0]
    b = [1.0] * 8
    got = signals(frame(a, b), sigma=0.01)
    assert got == [(3, 6, 1, "converge")]


def test_negative_divergence_gives_long_a():
    a = [1.0, 0.97, 0.98, 1.001, 1.0, 1.0]
    got = signals(frame(a, [1.0] * 6), sigma=0.01)
    assert got == [(2, 4, -1, "converge")]


def test_no_entry_that_would_fill_on_last_row():
    a = [1.0, 1.0, 1.0, 1.03, 1.03]  # signal on row 3, fill would be row 4 = last row
    assert signals(frame(a, [1.0] * 5), sigma=0.01) == []


def test_open_trade_closed_at_period_end():
    a = [1.0, 1.03, 1.03, 1.04, 1.05]
    assert signals(frame(a, [1.0] * 5), sigma=0.01) == [(2, 4, 1, "period")]


def test_exit_signal_on_last_row_closes_at_last_row_as_period():
    a = [1.0, 1.03, 1.03, 1.02, 0.99]
    assert signals(frame(a, [1.0] * 5), sigma=0.01) == [(2, 4, 1, "period")]


def test_reentry_signal_allowed_on_exit_fill_row():
    # entry sig 1 -> fill 2; exit sig 3 (d<=0) -> fill 4; row 4 d = -0.03 -> new signal, fill 5
    a = [1.0, 1.03, 1.03, 1.0, 0.97, 0.97, 1.0, 1.0, 1.0]
    got = signals(frame(a, [1.0] * 9), sigma=0.01)
    assert got == [(2, 4, 1, "converge"), (5, 7, -1, "converge")]


def test_entry_uses_normalised_prices():
    # A at 2.0 base, B at 1.0 base: 2.06/2 = 1.03 -> d = 0.03 >= 0.02
    a = [2.0, 2.06, 2.06, 2.0, 2.0]
    assert signals(frame(a, [1.0] * 5), sigma=0.01)[0][2] == 1


def test_trade_r_no_costs_short_a_long_b():
    # s=+1: short A at 1.02 -> 1.00 (+0.0196...), long B flat. R = gain / (2 sigma)
    df = frame([1.02, 1.00], [1.0, 1.0])
    r = trade_r(df, 0, 1, 1, sigma=0.01, costs=ZERO, comm=0.0)
    assert r == pytest.approx((1 - 1.00 / 1.02) / 0.02)


def test_trade_r_spread_and_costs():
    df = frame([1.0, 1.0], [1.0, 1.0], half=0.0001, start="2016-01-04")  # Mon -> Tue: 1 night
    costs = Costs(mult=1.0, comm=0.00006, swap=0.0001)
    r = trade_r(df, 0, 1, -1, sigma=0.01, costs=costs, comm=costs.comm)
    long_leg = 0.9999 / 1.0001 - 1
    short_leg = 1 - 1.0001 / 0.9999
    assert r == pytest.approx((long_leg + short_leg - 2 * 0.00006 - 2 * 0.0001 * 1) / 0.02)


def test_stress_spread_multiple():
    df = frame([1.0], [1.0], half=0.0001)
    bid, ask = leg_prices(df, "a", 2.0)
    assert bid[0] == pytest.approx(0.9998) and ask[0] == pytest.approx(1.0002)


def test_trade_values_end_equals_trade_r():
    df = frame([1.02, 1.03, 1.01, 1.00], [1.0, 0.99, 1.0, 1.01], half=0.0002)
    v = trade_values(df, 0, 3, 1, sigma=0.01, costs=BASE, comm=BASE.comm)
    assert len(v) == 4
    assert v[-1] == pytest.approx(trade_r(df, 0, 3, 1, sigma=0.01, costs=BASE, comm=BASE.comm))


def test_profit_factor_and_drawdown():
    r = np.array([2.0, -1.0, -1.0, 1.0])
    assert profit_factor(r) == 1.5
    assert max_drawdown(r) == 2.0
    assert max_drawdown(np.array([-1.0, 1.0])) == 1.0


def test_ftmo_daily_limit_fails_run():
    daily = np.array([-20.0] * 10)  # -5% a day at 0.25%
    passed, failed = ftmo_simulation(daily, runs=50, seed=1)
    assert passed == 0.0 and failed == 1.0


def test_ftmo_steady_gain_passes():
    daily = np.array([1.0] * 10)
    passed, failed = ftmo_simulation(daily, runs=50, seed=1)
    assert passed == 1.0 and failed == 0.0
