"""Cycle 40 (rebalancing flow) on hand-made numbers. US500 cost: 0.6 a fill."""

from __future__ import annotations

import numpy as np
import pytest

from v17.setups import c40_rebalancing as s

MIN = 60 * 10**9
COST = 0.6
# Five business days at the end of January 2020, then ten in February.
DAYS = np.array(["2020-01-27", "2020-01-28", "2020-01-29", "2020-01-30", "2020-01-31", "2020-02-03", "2020-02-04",
                 "2020-02-05", "2020-02-06", "2020-02-07", "2020-02-10", "2020-02-11", "2020-02-12", "2020-02-13",
                 "2020-02-14"], dtype="datetime64[D]")
UP = 0.6 * 1.1 / (0.6 * 1.1 + 0.4) - 0.6  # stocks +10%, bonds flat: 62.26% - 60%


def closes(returns: list[float]) -> np.ndarray:
    return 100 * np.cumprod(np.r_[1.0, 1 + np.array(returns)])


def test_a_ten_percent_stock_day_moves_both_signals_by_2_26_points() -> None:
    sig = s.signal(DAYS, closes([0.10] + [0.0] * 13), closes([0.0] * 14))
    assert UP == pytest.approx(0.0226415, abs=1e-7)
    assert (sig.calendar[1], sig.threshold[1]) == (pytest.approx(UP), pytest.approx(UP))
    # Next day, no move: portfolios with a range up to 2.2% were set back, the three widest still hold the drift.
    assert sig.threshold[2] == pytest.approx(3 * UP / 26)
    assert sig.calendar[2] == pytest.approx(UP)


def test_calendar_resets_after_the_last_business_day_and_the_first_day_looks_four_days_back() -> None:
    sig = s.signal(DAYS, closes([0.10, 0, 0, 0, -0.02] + [0.0] * 9), closes([0.0] * 14))
    assert sig.calendar[4] == pytest.approx(UP)  # 31 January still holds the month's drift
    down = 0.6 * 0.98 / (0.6 * 0.98 + 0.4) - 0.6
    assert sig.calendar[5] == pytest.approx(down)  # 3 February starts again from 60%
    assert sig.month_end[:8].tolist() == [0, -1, -1, -1, -1, 1, 0, 0]  # day 5 takes the sign of day 1
    assert sig.month_end[10:].tolist() == [1, 1, 1, 1, 1]  # last five days of February, stocks underweight


def test_weight_is_the_average_of_the_two_parts_and_the_side_is_its_sign() -> None:
    sig = s.signal(DAYS, closes([0.10] + [0.0] * 13), closes([0.0] * 14))
    assert sig.weight[1] == pytest.approx(0.5 * (-UP / 0.015) + 0.5 * -1)
    assert sig.weight[2] == pytest.approx(0.5 * (-(3 * UP / 26) / 0.015) + 0.5 * -1)
    assert sig.side[:3].tolist() == [0, -1, -1]
    assert sig.side[6] == -1 and sig.month_end[6] == 0  # 4 February: only the threshold part, still overweight


def bars(plan: dict[str, tuple[float, float, float | None]]) -> s.Prices:
    """Per date: session high, session low, and the open of a 16:05 bar (None: no bar after the close)."""
    rows = []
    for day, (high, low, late) in plan.items():
        start = np.datetime64(day, "ns").astype(np.int64) + 5 * 60 * MIN  # January and February: UTC-5
        rows += [(start + (570 + m) * MIN, low + 1, high, low, low + 1) for m in range(3)]
        rows.append((start + 960 * MIN, 50.0, 50.5, 49.5, 50.0))  # a 16:00 bar must not be the trade bar
        if late is not None:
            rows.append((start + 965 * MIN, late, late + 1, late - 1, late))
    x = np.array(rows, dtype=float)
    return s.prices(np.array([r[0] for r in rows]), x[:, 1], x[:, 2], x[:, 3], x[:, 4])


@pytest.fixture
def small(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(s, "MIN_BARS", 3)
    monkeypatch.setattr(s, "LOOKBACK", 2)
    monkeypatch.setattr(s, "SHIFT_MARGIN", 1)


def sides(values: list[int]) -> s.Signal:
    day = DAYS[: len(values)]
    zero = np.zeros(len(values))
    return s.Signal(day, zero + 0.01, zero + 0.02, np.zeros(len(values), dtype=np.int64), zero + 0.5,
                    np.array(values, dtype=np.int64))


PLAN = {"2020-01-27": (110.0, 100.0, 100.0), "2020-01-28": (120.0, 100.0, 104.0), "2020-01-29": (130.0, 100.0, None),
        "2020-01-30": (140.0, 100.0, 108.0), "2020-01-31": (150.0, 100.0, 103.0), "2020-02-03": (160.0, 100.0, 105.0),
        "2020-02-04": (170.0, 100.0, 105.0)}


def test_trade_bar_is_the_first_bar_from_16_01_and_d_is_the_median_of_the_last_ranges(small: None) -> None:
    px = bars(PLAN)
    assert px.trade_day.astype(str).tolist() == [d for d, v in PLAN.items() if v[2] is not None]
    assert px.trade_open.tolist() == [100.0, 104.0, 108.0, 103.0, 105.0, 105.0]
    assert px.session_range.tolist() == [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0]
    iv = s.intervals(sides([1, 1, 1, 1, -1, 0, 1]), px, DAYS[0], DAYS[6])
    # 27 January has one range only, so it has no D. 29 January has no trade bar, so it is skipped.
    assert iv.day.astype(str).tolist() == ["2020-01-28", "2020-01-30", "2020-01-31", "2020-02-03"]
    assert iv.d.tolist() == [15.0, 35.0, 45.0, 55.0]  # median of the two latest ranges, the day's own included
    assert iv.nights.tolist() == [2, 1, 3, 1]
    assert iv.side.tolist() == [1, 1, -1, 0]


def test_costs_are_paid_only_when_the_direction_changes_and_financing_every_night(small: None) -> None:
    sig = sides([1, 1, 1, 1, -1, 0, 1])
    a, b, c = s.run(sig, s.intervals(sig, bars(PLAN), DAYS[0], DAYS[6]))
    assert (a.opened, a.closed, b.opened, b.closed, c.opened, c.closed) == (1, 0, 0, 1, 1, 1)
    assert a.r == pytest.approx((108 - 104 - COST - 0.04 * 104 * 2 / 365) / 15)
    assert b.r == pytest.approx((103 - 108 - COST - 0.04 * 108 * 1 / 365) / 35)
    assert c.r == pytest.approx((103 - 105 - 2 * COST - 0.04 * 103 * 3 / 365) / 45)  # the sell loses when price rises
    assert (c.side, str(c.day), str(c.next_day), c.nights) == (-1, "2020-01-31", "2020-02-03", 3)
    assert (a.threshold, a.calendar, a.weight) == (0.01, 0.02, 0.5)
    wide = s.run(sig, s.intervals(sig, bars(PLAN), DAYS[0], DAYS[6]), 2.0)[2]
    assert wide.r == pytest.approx((103 - 105 - 2 * 0.9 - 0.04 * 103 * 3 / 365) / 45)


def test_shifted_sides_keep_prices_and_recompute_costs(small: None) -> None:
    sig = sides([1, 1, 1, 1, -1, 0, 1])
    iv = s.intervals(sig, bars(PLAN), DAYS[0], DAYS[6])
    means = s.shifted_means(iv)
    assert len(means) == 3  # five tradable days, shifts 1, 2 and 3
    # Shift 1: sides [0, 1, 1, -1]. The two buys are one position; the sell is its own.
    r = [(103 - 108 - COST - 0.04 * 108 / 365) / 35, (105 - 103 - COST - 0.04 * 103 * 3 / 365) / 45,
         (105 - 105 - 2 * COST - 0.04 * 105 / 365) / 55]
    assert means[0] == pytest.approx(np.mean(r))
