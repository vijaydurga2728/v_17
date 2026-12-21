"""Unit tests for cycle 33 pivot rules on hand-made bars (prereg sections 1-3, 11)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from v17.setups.c33_pivot import (
    Costs,
    build_market,
    entry_ok,
    ny_day,
    pivots,
    run_symbol,
    simulate_life,
)

ZERO = Costs(hs=0.0, sl=0.0, fx_commission=False, jpy_quote=False, swap_r=0.0)


def _bars(days: list[tuple[str, list[tuple[float, float, float, float]]]]) -> tuple[np.ndarray, ...]:
    """Each NY day (winter, EST) starts at 22:00 UTC of the previous calendar date; one bar per minute."""
    ts, o, h, lo, c = [], [], [], [], []
    for ny_date, rows in days:
        t0 = pd.Timestamp(ny_date) - pd.Timedelta(hours=2)  # 22:00 UTC previous day
        for i, (a, b, d, e) in enumerate(rows):
            ts.append((t0 + pd.Timedelta(minutes=i)).value)
            o.append(a), h.append(b), lo.append(d), c.append(e)
    return tuple(np.array(x, dtype=float if k else np.int64) for k, x in enumerate((ts, o, h, lo, c)))


def _market(days):
    ts, o, h, lo, c = _bars(days)
    return build_market(ts.astype(np.int64), o, h, lo, c)


# Day 1 sets the pivot of day 2: H 110, L 90, C 100 -> C 100, R 110, S 90.
DAY1 = ("2024-01-09", [(100, 110, 90, 100)])


def test_pivot_formula():
    c, r, s = pivots(np.array([110.0, 1.0]), np.array([90.0, 1.0]), np.array([100.0, 1.0]))
    assert np.isnan(c[0])
    assert (c[1], r[1], s[1]) == (100.0, 110.0, 90.0)


def test_ny_day_boundary_and_dst():
    utc = pd.to_datetime(["2024-01-08 21:59", "2024-01-08 22:00", "2024-07-08 20:59", "2024-07-08 21:00"])
    got = ny_day(utc.asi8)
    assert [str(x) for x in got] == ["2024-01-08", "2024-01-09", "2024-07-08", "2024-07-09"]


def test_sunday_evening_belongs_to_monday():
    got = ny_day(pd.to_datetime(["2024-01-14 22:00"]).asi8)  # Sunday 17:00 EST
    assert str(got[0]) == "2024-01-15"


def test_entry_condition():
    m = _market([DAY1, ("2024-01-10", [(101, 101, 101, 101)])])
    assert entry_ok(m, 1) == 1
    m = _market([DAY1, ("2024-01-10", [(99, 99, 99, 99)])])
    assert entry_ok(m, 1) == -1
    for op in (100, 110, 111, 90, 85):  # at C, at or beyond R / S: no trade
        m = _market([DAY1, ("2024-01-10", [(op, op, op, op)])])
        assert entry_ok(m, 1) == 0
    assert entry_ok(m, 0) == 0  # first day has no pivot


def test_long_paper_exit_at_r():
    m = _market([DAY1, ("2024-01-10", [(101, 105, 100, 104), (104, 110, 103, 109)])])
    t = simulate_life(m, 1, 1, ZERO)
    assert (t.entry, t.stop, t.d) == (101, 90, 11)
    assert t.exit_reason == "paper"
    assert t.r == pytest.approx(9 / 11)


def test_short_paper_exit_at_s():
    m = _market([DAY1, ("2024-01-10", [(99, 100, 95, 96), (96, 97, 90, 91)])])
    t = simulate_life(m, 1, -1, ZERO)
    assert (t.stop, t.d) == (110, 11)
    assert t.exit_reason == "paper"
    assert t.r == pytest.approx(9 / 11)


def test_stop_wins_same_bar():
    m = _market([DAY1, ("2024-01-10", [(101, 110, 90, 100)])])
    t = simulate_life(m, 1, 1, ZERO)
    assert t.exit_reason == "stop"
    assert t.r == pytest.approx(-1.0)


def test_costs_on_entry_and_exit():
    k = Costs(hs=0.5, sl=0.25, fx_commission=False, jpy_quote=False, swap_r=0.0)
    m = _market([DAY1, ("2024-01-10", [(101, 110, 100, 109)])])
    t = simulate_life(m, 1, 1, k)
    assert t.entry == pytest.approx(101.75)
    assert t.d == pytest.approx(11.75)
    assert t.r == pytest.approx((109.25 - 101.75) / 11.75)


def test_gap_through_stop_at_day_open():
    m = _market([DAY1, ("2024-01-10", [(101, 102, 100, 101)]), ("2024-01-11", [(85, 86, 84, 85)])])
    t = simulate_life(m, 1, 1, ZERO)
    assert t.exit_reason == "stop"
    assert t.r == pytest.approx((85 - 101) / 11)


def test_reverse_at_next_open_and_new_trade_same_bar():
    # Day 2 pivot from day 2 bars: H 102, L 100, C 101 -> C 101, R 102, S 100. Day 3 open 100.5 < C.
    m = _market([DAY1, ("2024-01-10", [(101, 102, 100, 101)]), ("2024-01-11", [(100.5, 100.6, 100.4, 100.5)])])
    trades = run_symbol(m, ZERO, "X")
    assert trades[0].exit_reason == "reverse"
    assert trades[0].r == pytest.approx((100.5 - 101) / 11)
    assert trades[1].side == -1 and trades[1].entry_bar == trades[0].exit_bar


def test_ladder_partial_then_breakeven():
    days = [
        DAY1,                                                # pivot for day 2: C 100, R 110, S 90
        ("2024-01-10", [(101, 109.9, 90.1, 109.9)]),         # C 103.3, R 116.5, S 96.7 for day 3
        ("2024-01-11", [(110, 116, 104, 116)]),              # C 112, R 120, S 108 for day 4
        ("2024-01-12", [(116.5, 118, 116, 117), (110, 111, 100, 105)]),
    ]
    m = _market(days)
    t = simulate_life(m, 1, 1, ZERO)
    reasons = [f[3] for f in t.fills]
    assert reasons == ["t1.5", "breakeven"]
    assert t.r == pytest.approx(0.5 * 1.5 + 0.5 * 0.0)


def test_breakeven_not_active_in_same_bar_as_partial():
    days = [
        DAY1,
        ("2024-01-10", [(101, 109.9, 90.1, 109.9)]),
        ("2024-01-11", [(110, 116, 104, 116)]),
        ("2024-01-12", [(116.5, 118, 100.5, 117)]),          # 1.5R and a dip below E in the same bar
    ]
    m = _market(days)
    t = simulate_life(m, 1, 1, ZERO)
    assert t.fills[0][3] == "t1.5"
    assert t.exit_reason == "period_end"


def test_swap_nights_friday_to_monday_and_commission_jpy():
    k = Costs(hs=0.0, sl=0.0, fx_commission=True, jpy_quote=True, swap_r=0.02)
    days = [("2024-01-11", [(100, 110, 90, 100)]), ("2024-01-12", [(101, 102, 100, 101)]),
            ("2024-01-15", [(101.5, 110, 101, 109)])]
    m = _market(days)
    t = simulate_life(m, 1, 1, k)
    # Day 3 pivot: H 102, L 100, C 101 -> R 102; day 3 open 101.5 > C 101 keeps the long, paper exit at 102.
    assert t.exit_reason == "paper"
    expected = (102 - 101) / 11 - 0.00006 * 101 / 11 - 0.02 * 3
    assert t.r == pytest.approx(expected)


def test_period_end_closes_at_last_close():
    m = _market([DAY1, ("2024-01-10", [(101, 102, 100, 101.5)])])
    t = simulate_life(m, 1, 1, ZERO)
    assert t.exit_reason == "period_end"
    assert t.r == pytest.approx(0.5 / 11)


def test_gap_beyond_target_fills_at_open():
    days = [
        DAY1,
        ("2024-01-10", [(101, 109.9, 90.1, 109.9)]),
        ("2024-01-11", [(110, 116, 104, 116)]),
        ("2024-01-12", [(116.5, 116.6, 116.4, 116.5), (119, 119.5, 118.5, 119)]),  # gap over 117.5
    ]
    t = simulate_life(_market(days), 1, 1, ZERO)
    assert t.fills[0][3] == "t1.5"
    assert t.fills[0][2] == pytest.approx(119.0)
