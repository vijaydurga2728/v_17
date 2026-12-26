"""Cycle 41 unit tests on hand-made bars."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from v17.setups import c41_gold_day_night as s


def ns(text: str) -> int:
    """UTC ns of a New York wall-clock time."""
    return pd.Timestamp(text, tz="America/New_York").tz_convert("UTC").value


def make(rows: list[tuple[str, float]]) -> s.Bars:
    """Bars from (New York time, open). Each bar moves, so none is flat."""
    rows = sorted(rows, key=lambda r: ns(r[0]))
    ts = np.array([ns(t) for t, _ in rows])
    o = np.array([p for _, p in rows])
    return s.bars(ts, o, o + 1, o - 1, o)


def weekdays(start: str, n: int) -> list[pd.Timestamp]:
    return list(pd.bdate_range(start, periods=n))


def steady(n: int, move: float = 10.0) -> list[tuple[str, float]]:
    """n weekdays from Monday 2021-03-01: entry bar at 1000, next exit bar at 1000 + move."""
    rows = []
    for day in weekdays("2021-03-01", n):
        rows.append((f"{day.date()} 11:00", 1000.0))
        rows.append((f"{day.date()} 02:00", 1000.0 + move))
    return rows


def test_window_prices_risk_unit_and_r() -> None:
    w = s.windows(make(steady(23)), np.datetime64("2021-03-01"), np.datetime64("2021-03-31"))
    # the last weekday has an entry bar but no later exit bar, so 22 windows
    assert len(w.day) == 22
    assert np.isnan(w.d[:20]).all() and w.d[20] == pytest.approx(10.0)
    trades = s.run(w)
    assert len(trades) == 2
    t = trades[0]
    assert (str(t.day), str(t.exit_day), t.nights) == ("2021-03-29", "2021-03-30", 1)
    assert (t.entry_ts, t.exit_ts) == (ns("2021-03-29 11:00"), ns("2021-03-30 02:00"))
    # 10 gross, two fills of 0.15 + 0.05, one night of 4% a year on 1000
    assert t.r == pytest.approx((10 - 0.40 - 0.04 * 1000 / 365) / 10)
    assert s.run(w, 2.0)[0].r == pytest.approx((10 - 0.70 - 0.04 * 1000 / 365) / 10)


def test_friday_is_held_to_monday_with_three_nights() -> None:
    w = s.windows(make(steady(10)), np.datetime64("2021-03-01"), np.datetime64("2021-03-31"))
    friday = list(w.day).index(np.datetime64("2021-03-05"))
    assert str(w.exit_day[friday]) == "2021-03-08"
    assert w.nights[friday] == 3
    assert w.nights[friday - 1] == 1


def test_daylight_saving_uses_new_york_clock() -> None:
    w = s.windows(make(steady(15)), np.datetime64("2021-03-01"), np.datetime64("2021-03-31"))
    winter, summer = list(w.day).index(np.datetime64("2021-03-10")), list(w.day).index(np.datetime64("2021-03-16"))
    assert pd.Timestamp(w.entry_ts[winter], tz="UTC").hour == 16
    assert pd.Timestamp(w.entry_ts[summer], tz="UTC").hour == 15
    # Friday 2021-03-12 is held over the clock change to Monday 02:00 summer time
    change = list(w.day).index(np.datetime64("2021-03-12"))
    assert w.exit_ts[change] == ns("2021-03-15 02:00") and w.nights[change] == 3


def test_entry_bar_may_start_up_to_nine_minutes_late() -> None:
    rows = [("2021-03-01 11:09", 1.0), ("2021-03-02 02:00", 2.0), ("2021-03-02 11:10", 3.0), ("2021-03-03 02:09", 4.0),
            ("2021-03-03 11:00", 5.0), ("2021-03-04 02:10", 6.0), ("2021-03-05 02:00", 7.0)]
    w = s.windows(make(rows), np.datetime64("2021-03-01"), np.datetime64("2021-03-31"))
    assert [str(d) for d in w.day] == ["2021-03-01", "2021-03-03"]
    assert w.entry_ts[0] == ns("2021-03-01 11:09")
    # 2021-03-04 has no bar from 02:00 to 02:09, so the exit is the next date that has one
    assert str(w.exit_day[1]) == "2021-03-05" and w.nights[1] == 2


def test_no_new_window_while_the_last_one_is_open() -> None:
    rows = [("2021-03-01 11:00", 1.0), ("2021-03-02 11:00", 2.0), ("2021-03-03 02:00", 3.0), ("2021-03-03 11:00", 4.0),
            ("2021-03-04 02:00", 5.0)]
    w = s.windows(make(rows), np.datetime64("2021-03-01"), np.datetime64("2021-03-31"))
    assert [str(d) for d in w.day] == ["2021-03-01", "2021-03-03"]
    assert str(w.exit_day[0]) == "2021-03-03"


def test_flat_bars_are_dropped_and_times_must_increase() -> None:
    ts = np.array([ns("2021-03-01 11:00"), ns("2021-03-01 11:01")])
    b = s.bars(ts, np.array([5.0, 6.0]), np.array([5.0, 7.0]), np.array([5.0, 5.0]), np.array([5.0, 6.0]))
    assert list(b.ts) == [ts[1]] and list(b.open) == [6.0]
    with pytest.raises(ValueError):
        s.bars(ts[::-1], np.array([5.0, 6.0]), np.array([6.0, 7.0]), np.array([4.0, 5.0]), np.array([5.0, 6.0]))


def test_nights_counts_each_1700_after_entry_up_to_exit() -> None:
    entry = np.array([ns("2021-03-01 17:00"), ns("2021-03-01 16:59"), ns("2021-03-01 18:00"), ns("2021-03-01 01:00")])
    out = np.array([ns("2021-03-02 17:00"), ns("2021-03-01 17:00"), ns("2021-03-02 09:00"), ns("2021-03-01 16:00")])
    assert list(s.nights(entry, out)) == [1, 1, 0, 0]


def test_shifted_start_times() -> None:
    rows = steady(22)
    last = weekdays("2021-03-01", 22)[20]  # entry day of the only trade: 2021-03-29
    nxt = last + pd.Timedelta(days=1)
    rows += [(f"{last.date()} 11:30", 1000.0), (f"{nxt.date()} 02:30", 1004.0),  # k = 1
             (f"{last.date()} 18:00", 1000.0), (f"{nxt.date()} 09:00", 1020.0),  # k = 14, no 17:00 crossed
             (f"{last.date()} 12:00", 1000.0)]  # k = 2 has no exit bar
    b = make(rows)
    w = s.windows(b, np.datetime64("2021-03-01"), np.datetime64("2021-03-29"))
    assert len(s.run(w)) == 1
    r = s.shifted(b, w)
    assert r.shape == (1, 47)
    assert r[0, 0] == pytest.approx((4 - 0.40 - 0.04 * 1000 / 365) / 10)
    assert r[0, 13] == pytest.approx((20 - 0.40) / 10)
    assert np.isnan(np.delete(r[0], [0, 13])).all()


def test_null_means_draw_one_valid_offset_per_trade() -> None:
    r = np.full((3, 47), np.nan)
    r[0, [2, 5]] = [1.0, 3.0]
    r[1, 7] = 10.0  # trade 2 has no valid offset and is left out
    got = s.null_means(r, 4, seed=7)
    rng = np.random.default_rng(7)
    want = []
    for _ in range(4):
        u = rng.random(3)
        want.append(((1.0 if u[0] < 0.5 else 3.0) + 10.0) / 2)
    assert got == pytest.approx(want)
