"""Cycle 42 unit tests on hand-made bars: the shared pieces every engine is built from, and one Turtle Soup trade."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from v17.setups import c42_three_setups as s

MIN = s.MIN


def ns(text: str) -> int:
    return pd.Timestamp(text, tz="America/New_York").tz_convert("UTC").value


def bars5(start: str, rows: list[tuple[float, float, float, float]]) -> s.Bars:
    """5-minute bars from (open, high, low, close), one 1-minute bar each, starting at a New York time."""
    ts = ns(start) + np.arange(len(rows)) * 5 * MIN
    o, h, lo, c = (np.array([r[k] for r in rows], dtype=float) for k in range(4))
    return s.setup_bars(ts, o, h, lo, c, 5)


def flat(n: int, price: float = 100.0, wiggle: float = 1.0) -> list[tuple[float, float, float, float]]:
    return [(price, price + wiggle, price - wiggle, price)] * n


def test_setup_bars_group_minutes_and_name_the_trading_day() -> None:
    ts = np.array([ns("2021-03-01 16:57"), ns("2021-03-01 16:59"), ns("2021-03-01 18:00"), ns("2021-03-01 18:02")])
    b = s.setup_bars(ts, np.array([1.0, 2, 3, 4]), np.array([5.0, 6, 7, 8]), np.array([0.5, 0.4, 0.3, 0.2]),
                     np.array([2.0, 3, 4, 5]), 3)
    assert list(b.ts) == [ns("2021-03-01 16:57"), ns("2021-03-01 18:00")]
    assert (list(b.o), list(b.h), list(b.lo), list(b.c)) == ([1.0, 3.0], [6.0, 8.0], [0.4, 0.2], [3.0, 5.0])
    # 16:57 belongs to trading day 2021-03-01, 18:00 to 2021-03-02
    assert [str(np.datetime64(int(d), "D")) for d in b.tday] == ["2021-03-01", "2021-03-02"]
    assert list(b.day_first) == [0, 1] and list(b.day_last) == [0, 1]
    with pytest.raises(ValueError):
        s.setup_bars(ts[::-1], *(np.ones(4),) * 4, 3)


def test_wilder_atr() -> None:
    h = np.arange(20, dtype=float) + 2
    lo = np.arange(20, dtype=float)
    c = np.arange(20, dtype=float) + 1
    a = s.atr(h.copy(), lo.copy(), c.copy())
    assert np.isnan(a[:13]).all()
    assert a[13] == pytest.approx(2.0)  # every true range is 2
    h[14] = 30.0  # true range 30 - 14 = 16
    assert s.atr(h, lo, c)[14] == pytest.approx((13 * 2 + 16) / 14)


def test_manage_stop_first_no_target_on_fill_bar_and_time_exit() -> None:
    rows = [(100, 120, 99, 100),  # fill bar: target reached but not credited
            (100, 104, 100, 103),
            (103, 112, 94, 100),  # stop and target on one bar: the stop wins
            (100, 101, 100, 100)]
    v = s.view(bars5("2021-03-01 10:00", rows), 1)
    assert s.manage(v, 0, 95.0, 110.0, 3, True) == (2, 95.0, "stop")
    assert s.manage(v, 0, 99.0, 110.0, 3, True) == (0, 99.0, "stop")  # stop checked on the fill bar
    assert s.manage(v, 0, 90.0, 112.0, 3, False) == (2, 112.0, "target")  # touch
    assert s.manage(v, 0, 90.0, 112.0, 3, True) == (3, 100.0, "time")  # through needs 112.01
    assert s.manage(v, 3, 90.0, 200.0, 1, True) == (3, 100.0, "time")  # last bar never before the fill bar
    gap_down = s.view(bars5("2021-03-01 10:00", [(100, 101, 99, 100), (90, 91, 89, 90)]), 1)
    assert s.manage(gap_down, 0, 95.0, 200.0, 1, True) == (1, 90.0, "stop")  # stop fills at the open after a gap


def test_short_view_is_the_mirror() -> None:
    b = bars5("2021-03-01 10:00", [(100, 105, 95, 102)])
    v = s.view(b, -1)
    assert (v.o[0], v.h[0], v.lo[0], v.c[0]) == (-100, -95, -105, -102)


def test_gap_needs_consecutive_bars_and_a_tenth_of_atr() -> None:
    rows = flat(20) + [(100, 101, 99, 100), (101, 106, 100, 105), (105, 107, 102, 106)]
    b = bars5("2021-03-01 08:00", rows)
    v = s.view(b, 1)
    assert s.gap(b, v, 22)  # low 102 above high 101 of two bars back
    assert not s.gap(b, v, 21)
    assert s.displacement(v, 21)  # body 4 against a mean body of 0
    assert not s.displacement(v, 19)  # fewer than 20 bars before it
    ts = ns("2021-03-01 08:00") + np.arange(23) * 5 * MIN
    ts[22] += 5 * MIN  # a missing bar between bar2 and bar3
    o, h, lo, c = (np.array([r[k] for r in rows], dtype=float) for k in range(4))
    holed = s.setup_bars(ts, o, h, lo, c, 5)
    assert not s.gap(holed, s.view(holed, 1), 22)


def test_previous_day_low_level_and_its_sweep() -> None:
    day1 = flat(30, 100.0)  # 2021-03-01 09:00 on: low 99
    day2 = flat(5, 101.0, 0.5) + [(101, 101, 98.5, 100)] + flat(5, 101.0, 0.5)  # bar 35 dips under 99, closes above
    ts = np.r_[ns("2021-03-01 09:00") + np.arange(30) * 5 * MIN, ns("2021-03-02 09:00") + np.arange(11) * 5 * MIN]
    o, h, lo, c = (np.array([r[k] for r in day1 + day2], dtype=float) for k in range(4))
    b = s.setup_bars(ts, o, h, lo, c, 5)
    lv = s.levels(b, s.view(b, 1))
    pdl = np.flatnonzero(lv.start == 30)
    assert len(pdl) == 1 and lv.price[pdl[0]] == 99.0 and lv.taken[pdl[0]] == 35
    hit = list(lv.ev_r).index(35)
    assert lv.ev_ext[hit] == 98.5 and lv.ev_s[hit] == 35


def test_sweep_rules() -> None:
    rows = [(100, 101, 99.995, 100.5),  # touches inside one tick: the level is taken, never swept
            (100, 101, 98, 99.5), (99.5, 101, 99, 100.5),  # penetrates, closes back on the next bar
            (100, 101, 98, 99.5), (99.5, 100, 97, 99.9), (99.9, 101, 99, 100.5)]  # closes back one bar too late
    v = s.view(bars5("2021-03-01 10:00", rows), 1)
    assert s._sweep(v, 100.0, 0) is None
    assert s._sweep(v, 100.0, 1) == (2, 98.0, 1)
    assert s._sweep(v, 100.0, 3) is None


def test_equal_lows_make_a_level() -> None:
    base = flat(16, 100.0, 0.2)  # ATR settles near 0.4, tolerance 0.04
    dip = [(100, 100.2, 99.0, 100)]
    rows = base + dip + flat(3, 100.0, 0.2) + [(100, 100.2, 99.02, 100)] + flat(4, 100.0, 0.2)
    b = bars5("2021-03-01 09:00", rows)
    lv = s.levels(b, s.view(b, 1))
    # pivots at 16 and 20; the level starts at bar 23 with the lower price
    row = np.flatnonzero(lv.start == 23)
    assert len(row) == 1 and lv.price[row[0]] == 99.0 and lv.taken[row[0]] > len(rows)


def test_turtle_soup_takes_a_failed_break_of_the_previous_day_low() -> None:
    day1 = [(105, 110, 100, 105)] + [(105, 105.5, 104.5, 105)] * 39  # 2021-03-01: PDL 100, PDH 110, quiet after
    pre = [(104, 106, 103.5, 104)] * 6  # 2021-03-02 08:00-08:25: day high 106 before the session
    session = [(104, 104.2, 103.8, 104),  # 08:30
               (104, 104.1, 99.0, 99.5),  # 08:35 break b
               (99.5, 101.0, 99.2, 100.6),  # 08:40 close back r: buy stop at 101.01
               (100.6, 101.5, 100.4, 101.2),  # 08:45 fills at 101.01
               (101.2, 109.95, 101.0, 109.5)] + [(109.5, 109.6, 109.4, 109.5)] * 30
    ts = np.r_[ns("2021-03-01 08:00") + np.arange(40) * 5 * MIN, ns("2021-03-02 08:00") + np.arange(41) * 5 * MIN]
    o, h, lo, c = (np.array([r[k] for r in day1 + pre + session], dtype=float) for k in range(4))
    b = s.setup_bars(ts, o, h, lo, c, 5)
    day = np.array([np.datetime64("2021-03-02").astype(np.int64)])
    trades = s.turtle_soup("US500", b, day)
    assert len(trades) == 1
    t = trades[0]
    atr_r = b.atr[48]
    assert (t.side, t.window, t.date) == (1, "08:30", "2021-03-02")
    assert (t.signal_ts, t.entry_ts) == (ns("2021-03-02 08:40"), ns("2021-03-02 08:45"))
    assert t.order_price == pytest.approx(101.01) and t.fill_price == pytest.approx(101.01)
    assert t.stop == pytest.approx(99.0 - 0.1 * atr_r)
    assert t.target == pytest.approx(106.0 - 0.1 * atr_r)  # the day's high before the session, less the buffer
    assert t.reason == "target" and t.exit_ts == ns("2021-03-02 08:50")
    assert t.exit_price == pytest.approx(t.target)
    assert t.r == pytest.approx((t.target - 101.01 - 2 * s.cost("US500")) / (101.01 - t.stop))
    rs = s.random_rs("US500", b, t)
    assert len(rs) == 29  # 30 session bars less the fill bar
