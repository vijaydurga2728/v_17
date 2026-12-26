"""Cycle 37 (Turtle Soup, daily) on hand-made bars. US500 costs: 0.6 a fill at spread x1."""

from __future__ import annotations

import numpy as np
import pytest

from v17.setups import c37_turtle_soup as s

MIN = 60 * 10**9
DAYS = np.busday_offset(np.datetime64("2022-01-03"), np.arange(30), roll="forward")
Bar = tuple[int, float, float, float, float]  # New York clock minute, open, high, low, close
QUIET: Bar = (600, 1000.0, 1010.0, 990.0, 1000.0)
COST = 0.6


def bars(special: dict[int, list[Bar]], n: int = 24) -> s.Bars:
    """One quiet 10:00 bar a day (990 to 1010), except day 5 with a low of 980 and the days in `special`."""
    plan = {d: [QUIET] for d in range(n)} | {5: [(600, 1000.0, 1010.0, 980.0, 1000.0)]} | special
    rows = [(np.datetime64(DAYS[d], "ns").astype(np.int64) + (m + 300) * MIN, o, h, lo, c)  # January: UTC-5
            for d in sorted(plan) for m, o, h, lo, c in plan[d]]
    x = np.array(rows, dtype=float)
    return s.make_bars(np.array([r[0] for r in rows]), x[:, 1], x[:, 2], x[:, 3], x[:, 4], DAYS[0], DAYS[-1])


def minute(b: s.Bars, ts: int) -> int:
    return int(b.minute[np.searchsorted(b.ts, ts)])


# Day 20 breaks the 980 low at 10:01 and climbs back through 980.49 at 10:02.
BREAK: list[Bar] = [(600, 1000.0, 1001.0, 985.0, 990.0), (601, 990.0, 991.0, 975.0, 978.0),
                    (602, 978.0, 981.0, 977.0, 980.4)]
P = 980 * 1.0005
X = 975 * 0.9999
E = P + COST
D = E - X


def test_buy_fill_stop_and_trailing_exit() -> None:
    b = bars({20: BREAK, 21: [(600, 985.0, 990.0, 984.0, 989.0)], 22: [(600, 988.0, 989.0, 983.0, 985.0)]})
    (t,) = s.run("US500", b)
    assert (t.side, t.kind, t.day, minute(b, t.entry_ts)) == (1, "first", DAYS[20], 602)
    assert (t.entry, t.stop) == (pytest.approx(E), pytest.approx(X))
    # Day 21 keeps the stop at the day-20 low. Day 22 lifts it under the day-21 low of 984, and price falls through it.
    assert (t.reason, b.days[np.searchsorted(b.end, np.searchsorted(b.ts, t.exit_ts), "right")]) == ("stop", DAYS[22])
    assert (t.exit_price, t.nights) == (pytest.approx(984 * 0.9999), 2)
    assert t.r == pytest.approx((984 * 0.9999 - COST - E - 0.04 * P * 2 / 365) / D)


def test_no_setup_when_the_old_low_is_under_four_sessions_old() -> None:
    assert s.run("US500", bars({17: [(600, 1000.0, 1010.0, 980.0, 1000.0)], 5: [QUIET], 20: BREAK})) == []
    assert len(s.run("US500", bars({16: [(600, 1000.0, 1010.0, 980.0, 1000.0)], 5: [QUIET], 20: BREAK}))) == 1


def test_needs_a_break_and_a_later_bar_for_the_fill() -> None:
    assert s.run("US500", bars({20: [(600, 1000.0, 1001.0, 981.0, 990.0), (601, 990.0, 1000.0, 985.0, 999.0)]})) == []
    assert s.run("US500", bars({20: [(600, 1000.0, 1001.0, 975.0, 990.0)], 21: [(600, 990.0, 995.0, 989.0, 990.0)]})) == []


def test_fill_at_the_open_when_the_bar_gaps_over_the_level() -> None:
    b = bars({20: BREAK[:2] + [(602, 984.0, 985.0, 983.0, 984.0)]})
    (t,) = s.run("US500", b)
    assert (t.entry, t.reason) == (pytest.approx(984 + COST), "end")
    assert t.exit_price == pytest.approx(1000.0)


def test_sell_mirrors_the_buy() -> None:
    up: list[Bar] = [(600, 1000.0, 1015.0, 999.0, 1010.0), (601, 1010.0, 1025.0, 1009.0, 1022.0),
                     (602, 1022.0, 1023.0, 1019.0, 1019.6)]
    b = bars({5: [(600, 1000.0, 1020.0, 990.0, 1000.0)], 20: up, 21: [(600, 1015.0, 1016.0, 1010.0, 1011.0)],
              22: [(600, 1012.0, 1017.0, 1011.0, 1015.0)]})
    (t,) = s.run("US500", b)
    level, stop = 1020 * 0.9995, 1025 * 1.0001
    assert (t.side, t.entry, t.stop) == (-1, pytest.approx(level - COST), pytest.approx(stop))
    assert (t.reason, t.exit_price) == ("stop", pytest.approx(1016 * 1.0001))
    assert t.r == pytest.approx((level - COST - 1016 * 1.0001 - COST - 0.04 * level * 2 / 365) / (stop - level + COST))


def test_stop_in_the_fill_bar_then_one_reentry() -> None:
    wide: Bar = (602, 978.0, 981.0, 970.0, 972.0)  # fills at 980.49 and falls through 974.9025
    again: list[Bar] = [(603, 972.0, 982.0, 971.0, 981.0), (604, 981.0, 982.0, 960.0, 961.0),
                        (605, 961.0, 985.0, 960.0, 984.0)]
    b = bars({20: BREAK[:2] + [wide] + again})
    first, second = s.run("US500", b)
    assert (first.reason, first.exit_price, minute(b, first.exit_ts)) == ("stop", pytest.approx(X), 602)
    assert first.r == pytest.approx((X - COST - E) / D)
    # The re-entry stop sits under 970, the low since the day began. It is hit at 10:04 and nothing follows.
    assert (second.kind, minute(b, second.entry_ts), second.stop) == ("reentry", 603, pytest.approx(970 * 0.9999))
    assert (second.reason, minute(b, second.exit_ts)) == ("stop", 604)


def test_reentry_only_until_the_end_of_day_two() -> None:
    wide: Bar = (602, 978.0, 981.0, 970.0, 972.0)
    late: Bar = (600, 972.0, 990.0, 971.0, 989.0)
    assert len(s.run("US500", bars({20: BREAK[:2] + [wide], 21: [late]}))) == 2
    quiet_below: Bar = (600, 972.0, 975.0, 971.0, 973.0)
    assert len(s.run("US500", bars({20: BREAK[:2] + [wide], 21: [quiet_below], 22: [late]}))) == 1


def test_no_fill_while_another_trade_is_open() -> None:
    # The buy from day 20 is still open on day 21, when a new 20-day high (above 1010) breaks and fails.
    spike: list[Bar] = [(600, 985.0, 1012.0, 984.0, 1011.0), (601, 1011.0, 1011.5, 1005.0, 1006.0)]
    trades = s.run("US500", bars({20: BREAK, 21: spike}))
    assert [(t.side, t.kind) for t in trades] == [(1, "first")]


def test_spread_multiplier_changes_only_the_cost() -> None:
    b = bars({20: BREAK})
    (one,), (two,) = s.run("US500", b), s.run("US500", b, 2.0)
    assert (two.entry - one.entry, two.stop, two.entry_ts) == (pytest.approx(0.3), one.stop, one.entry_ts)


def test_random_entries_use_the_same_minute_side_and_stop_size() -> None:
    b = bars({20: BREAK, 10: [QUIET, (602, 1000.0, 1001.0, 999.0, 1000.0)]})
    trades = s.run("US500", b)
    (pool,) = s.random_entries(b, trades)
    # Only day 10 has a 10:02 bar. Entry 1000, stop 1000 * X / P (about 994.3), hit by the next day's low of 990.
    stop = 1000 * X / P
    nights = int((DAYS[11] - DAYS[10]) / np.timedelta64(1, "D"))
    assert pool == pytest.approx([(stop - COST - 1000 - COST - 0.04 * 1000 * nights / 365) / (1000 + COST - stop)])


def test_make_bars_day_starts_at_1700_and_drops_flat_and_weekend_bars() -> None:
    base = np.datetime64("2022-01-06", "ns").astype(np.int64)  # Thursday 00:00 UTC
    at = lambda h, m: base + ((h + 5) * 60 + m) * MIN  # noqa: E731
    ts = np.array([at(16, 59), at(17, 0), at(17, 1), at(41, 0)])  # Thu 16:59, 17:00, 17:01 and Fri 17:00
    o = np.array([1.0, 2.0, 3.0, 4.0])
    b = s.make_bars(ts, o, o + np.array([1, 1, 0, 1]), o, o, np.datetime64("2022-01-01"), np.datetime64("2022-01-31"))
    assert b.days.tolist() == [np.datetime64("2022-01-06").item(), np.datetime64("2022-01-07").item()]
    assert (b.start.tolist(), b.end.tolist(), b.minute.tolist()) == ([0, 1], [1, 2], [16 * 60 + 59, 17 * 60])
