"""Cycle 38 (intraday discovery) on hand-made bars. One decision time, 09:30. US500 cost: 0.6 a fill."""

from __future__ import annotations

import numpy as np
import pytest

from v17.setups import c38_discovery as s
from v17.setups.c37_turtle_soup import Bars, make_bars

MIN = 60 * 10**9
DAYS = np.busday_offset(np.datetime64("2022-01-03"), np.arange(30), roll="forward")
T = 570
Bar = tuple[int, float, float, float, float]  # minutes after the trading day's 17:00 start, open, high, low, close
COST = 0.6


def day(p: float, hold: tuple[float, float] = (0.0, 0.0), out: float | None = None, skip: frozenset[int] = frozenset()) -> list[Bar]:
    """Day opens at 100, is at 100 by 07:59 and at p by 09:29. The 90-minute window ranges p-1 to p+1 plus `hold`."""
    up, down = hold
    rows: list[Bar] = [(0, 100.0, 100.5, 99.5, 100.0), (899, 100.0, 100.5, 99.5, 100.0), (989, p, p + 0.5, p - 0.5, p),
                       (990, p, p + 1, p - 1, p), (1079, p, p + 1 + up, p - 1 - down, p),
                       (1080, p if out is None else out, p + 0.5, p - 0.5, p)]
    return [r for r in rows if r[0] not in skip]


def bars(special: dict[int, list[Bar]], n: int = 23) -> Bars:
    plan = {d: day(101.0) for d in range(n)} | special
    rows = [(np.datetime64(DAYS[d], "ns").astype(np.int64) + (m - 120) * MIN, o, h, lo, c)  # 17:00 EST = 22:00 UTC the day before
            for d in sorted(plan) for m, o, h, lo, c in plan[d]]
    x = np.array(rows, dtype=float)
    return make_bars(np.array([r[0] for r in rows]), x[:, 1], x[:, 2], x[:, 3], x[:, 4], DAYS[0], DAYS[-1])


def run(special: dict[int, list[Bar]], first: int = 21) -> dict[tuple[str, str], s.Raw]:
    trades = s.run("US500", bars(special), DAYS[first], (T,))
    return {(t.condition, t.direction): t for t in trades if t.day == DAYS[21]}


def test_follow_and_fade_exit_on_time_and_are_priced_after_costs() -> None:
    got = run({21: day(102.0, out=104.0)})
    assert set(got) == {(c, d) for c in ("LEG", "DAY") for d in s.DIRECTIONS}  # 102 is not above yesterday's high of 102
    buy, sell = got["LEG", "FOLLOW"], got["LEG", "FADE"]
    assert (buy.side, buy.fill, buy.size, buy.reason, buy.exit_price) == (1, 102.0, 2.0, "time", 104.0)
    # The 11:00 bar opens at the sell's stop of 104, but it is outside the window, so that is a time exit.
    assert (sell.side, sell.reason, sell.exit_price) == (-1, "time", 104.0)
    assert s.r_multiple(buy) == pytest.approx((2 - 2 * COST) / (2 + COST))
    assert s.r_multiple(buy, 2.0) == pytest.approx((2 - 2 * 0.9) / (2 + 0.9))
    assert s.r_multiple(sell) == pytest.approx((-2 - 2 * COST) / (2 + COST))


def test_small_moves_are_skipped() -> None:
    assert run({21: day(100.5)}) == {}


def test_stop_inside_the_window() -> None:
    got = run({21: day(102.0, hold=(0.0, 1.5))})  # low of 99.5 at 10:59, stop at 100
    buy = got["DAY", "FOLLOW"]
    assert (buy.reason, buy.exit_price) == ("stop", 100.0)
    assert s.r_multiple(buy) == pytest.approx((-2 - 2 * COST) / (2 + COST))
    assert got["DAY", "FADE"].reason == "time"


def test_range_signal_above_yesterdays_high() -> None:
    got = run({21: day(103.0)})
    assert got["RANGE", "FOLLOW"].side == 1 and got["RANGE", "FADE"].side == -1


def test_needs_twenty_earlier_days_and_the_bar_before_the_entry() -> None:
    assert [t.day for t in s.run("US500", bars({}), DAYS[0], (T,))][0] == DAYS[20]
    assert run({21: day(102.0, skip=frozenset({989}))}) == {}
    assert run({21: day(102.0, skip=frozenset({990}))}) == {}
