"""Pre-reg C1: US/EU DST mismatch weeks must shift the NY-Prague gap from 6 h to 5 h."""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import pytest

from v17.c26.clock import ny_ns, prague_day, prague_midnight_ns, prague_wall


@pytest.mark.parametrize(
    ("day", "gap_hours"),
    [
        (dt.date(2024, 1, 15), 6),  # both standard time
        (dt.date(2024, 3, 15), 5),  # US DST started 10 Mar, EU not until 31 Mar
        (dt.date(2024, 4, 15), 6),  # both summer time
        (dt.date(2024, 10, 30), 5),  # EU back to standard 27 Oct, US not until 3 Nov
        (dt.date(2024, 11, 15), 6),  # both standard time
        (dt.date(2019, 3, 20), 5),  # 2019: US 10 Mar, EU 31 Mar
    ],
)
def test_ny_prague_gap_follows_each_zone(day: dt.date, gap_hours: int) -> None:
    t = ny_ns(day, "12:00")
    wall = prague_wall(np.array([t], dtype=np.int64))[0]
    assert wall == pd.Timestamp(day) + pd.Timedelta(hours=12 + gap_hours)


def test_prague_midnight_is_1800_ny_only_when_gap_is_6h() -> None:
    assert prague_midnight_ns(dt.date(2024, 1, 16)) == ny_ns(dt.date(2024, 1, 15), "18:00")
    assert prague_midnight_ns(dt.date(2024, 3, 16)) == ny_ns(dt.date(2024, 3, 15), "19:00")


def test_prague_day_boundary() -> None:
    before = ny_ns(dt.date(2024, 1, 15), "17:59")
    after = ny_ns(dt.date(2024, 1, 15), "18:00")
    d = prague_day(np.array([before, after], dtype=np.int64))
    assert d[0] == np.datetime64("2024-01-15") and d[1] == np.datetime64("2024-01-16")
