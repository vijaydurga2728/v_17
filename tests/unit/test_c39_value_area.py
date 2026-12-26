"""Cycle 39 (80% value-area rule) on hand-made bars. US500 cost: 0.6 a fill."""

from __future__ import annotations

import numpy as np
import pytest

from v17.setups import c39_value_area as s

MIN = 60 * 10**9
D1, D2 = np.datetime64("2022-01-03"), np.datetime64("2022-01-04")
Bar = tuple[int, float, float, float, float]  # New York clock minute, open, high, low, close
COST = 0.6

# Profile day: opens at 1000.5, so a bin is 0.10005 wide. 350 minutes at 1000.05-1000.93 (bins 9995 to 10004, 350 each)
# and 40 minutes at 1005.05-1005.93 (10 bins of 40). 70% of 3,900 is 2,730, reached with the 8 lowest bins.
W = 1000.5 * 0.0001
PROFILE: list[Bar] = ([(570 + i, 1000.5, 1000.93, 1000.05, 1000.5) for i in range(350)]
                      + [(920 + i, 1005.5, 1005.93, 1005.05, 1005.5) for i in range(40)])


def bars(today: list[Bar], profile: list[Bar] = PROFILE) -> s.Bars:
    rows = [(np.datetime64(d, "ns").astype(np.int64) + (m + 300) * MIN, o, h, lo, c)  # January: UTC-5
            for d, plan in ((D1, profile), (D2, today)) for m, o, h, lo, c in plan]
    x = np.array(rows, dtype=float)
    return s.make_bars(np.array([r[0] for r in rows]), x[:, 1], x[:, 2], x[:, 3], x[:, 4], D1, D2)


def minute(b: s.Bars, ts: int) -> int:
    return int(b.minute[np.searchsorted(b.ts, ts)])


# Opens below value at 999, low 998.5, then closes inside at 10:29 and 10:59. Entry at the 11:00 open of 1000.4.
OPEN_BELOW: list[Bar] = [(570, 999.0, 999.2, 998.5, 999.0), (629, 1000.2, 1000.35, 1000.1, 1000.3),
                         (659, 1000.3, 1000.45, 1000.3, 1000.4), (660, 1000.4, 1000.5, 1000.3, 1000.4)]
STOP = 998.5 * 0.9999


def test_value_area_from_time_at_price() -> None:
    x = np.array(PROFILE)
    assert s.value_area(1000.5, x[:, 2], x[:, 3]) == (pytest.approx(9995 * W), pytest.approx(10003 * W))


def test_buy_after_two_inside_periods_reaches_the_other_side() -> None:
    b = bars(OPEN_BELOW + [(661, 1000.4, 1000.9, 1000.4, 1000.85)])
    (t,) = s.run("US500", b)
    vah = 10003 * W
    assert (t.val, t.vah) == (pytest.approx(9995 * W), pytest.approx(vah))
    assert (t.side, minute(b, t.entry_ts), t.fill, t.target) == (1, 660, 1000.4, pytest.approx(vah))
    assert (t.stop, t.reason, t.exit_price) == (pytest.approx(STOP), "target", pytest.approx(vah))
    assert t.r == pytest.approx((vah - COST - 1000.4 - COST) / (1000.4 + COST - STOP))


def test_stop_is_checked_before_the_target_and_gaps_fill_at_the_open() -> None:
    both = s.run("US500", bars(OPEN_BELOW + [(661, 1000.4, 1001.5, 998.0, 1000.0)]))[0]
    assert (both.reason, both.exit_price) == ("stop", pytest.approx(STOP))
    gap = s.run("US500", bars(OPEN_BELOW + [(661, 997.0, 997.5, 996.0, 997.0)]))[0]
    assert (gap.reason, gap.exit_price) == ("stop", 997.0)


def test_time_exit_at_1600_and_close_exit_without_it() -> None:
    late = s.run("US500", bars(OPEN_BELOW + [(959, 1000.4, 1000.5, 1000.3, 1000.45), (960, 1000.5, 1000.6, 1000.4, 1000.5)]))[0]
    assert (late.reason, late.exit_price) == ("time", 1000.5)
    none = s.run("US500", bars(OPEN_BELOW + [(959, 1000.4, 1000.5, 1000.3, 1000.45)]))[0]
    assert (none.reason, none.exit_price) == ("close", 1000.45)


def test_no_trade_cases() -> None:
    inside_open = [(570, 1000.4, 1000.5, 1000.3, 1000.4)] + OPEN_BELOW[1:]
    assert s.run("US500", bars(inside_open)) == []
    one_period = [OPEN_BELOW[0], (629, 999.5, 999.6, 999.4, 999.5)] + OPEN_BELOW[2:]
    assert s.run("US500", bars(one_period)) == []
    crossed = [OPEN_BELOW[0], (600, 999.0, 1001.2, 999.0, 1000.2)] + OPEN_BELOW[1:]
    assert s.run("US500", bars(crossed)) == []
    late_open = [(576, 999.0, 999.2, 998.5, 999.0)] + OPEN_BELOW[1:]
    assert s.run("US500", bars(late_open)) == []
    assert s.run("US500", bars(OPEN_BELOW, PROFILE[:299])) == []


def test_sell_mirrors_the_buy() -> None:
    above: list[Bar] = [(570, 1002.0, 1002.5, 1001.8, 1002.0), (629, 1000.6, 1000.7, 1000.5, 1000.6),
                        (659, 1000.5, 1000.6, 1000.4, 1000.5), (660, 1000.5, 1000.6, 1000.4, 1000.5),
                        (661, 1000.5, 1000.5, 999.9, 1000.0)]
    (t,) = s.run("US500", bars(above))
    stop = 1002.5 * 1.0001
    assert (t.side, t.target, t.stop, t.reason, t.exit_price) == (-1, t.val, pytest.approx(stop), "target", t.val)
    assert t.r == pytest.approx((1000.5 - COST - t.val - COST) / (stop - 1000.5 + COST))


def test_dates_with_bad_prices_give_no_trade_no_value_area_and_no_pool_day(monkeypatch: pytest.MonkeyPatch) -> None:
    b = bars(OPEN_BELOW + [(661, 1000.4, 1000.9, 1000.4, 1000.85)])
    (t,) = s.run("US500", b)
    monkeypatch.setitem(s.BAD_DATES, "US500", (D2, D2))
    assert s.run("US500", b) == []
    monkeypatch.setitem(s.BAD_DATES, "US500", (D1, D1))
    assert s.run("US500", b) == []  # yesterday gives no value area
    assert s.random_entries("US500", bars(PROFILE, OPEN_BELOW), [t])[0].tolist() == [t.r]  # the only pool day is bad
    assert s.run("US100", b) != []  # other markets are untouched
