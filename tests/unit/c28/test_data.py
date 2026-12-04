"""c28 D1 session builder: NY-17:00 rollover, 18:30 fill, no stubs, holdout guard."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from v17.c28 import data


def _m1(start_ny: str, minutes: int, price: float = 100.0) -> pd.DataFrame:
    ts = pd.date_range(start_ny, periods=minutes, freq="min", tz="America/New_York").tz_convert("UTC")
    p = price + np.arange(minutes) * 0.01
    return pd.DataFrame(
        {"ts_utc": ts.asi8, "bid_o": p, "bid_h": p + 0.005, "bid_l": p - 0.005, "bid_c": p,
         "ask_o": p + 0.02, "ask_h": p + 0.025, "ask_l": p + 0.015, "ask_c": p + 0.02}
    )


def test_rollover_assigns_evening_bars_to_next_date() -> None:
    m1 = _m1("2020-01-14 17:00", 24 * 60)  # Tue 17:00 -> Wed 17:00
    s = data.sessions_from_m1(m1)
    assert list(s.index) == [pd.Timestamp("2020-01-15")]
    assert s.n_m1.iloc[0] == 24 * 60


def test_fill_is_first_bar_at_or_after_1830() -> None:
    m1 = _m1("2020-01-14 17:00", 24 * 60)
    s = data.sessions_from_m1(m1)
    # 18:30 is the 91st minute (index 90) of the session
    assert s.fill_bid.iloc[0] == pytest.approx(100.0 + 90 * 0.01)
    assert s.fill_ask.iloc[0] == pytest.approx(100.0 + 90 * 0.01 + 0.02)


def test_sunday_evening_bars_belong_to_monday_and_no_weekend_sessions() -> None:
    sun = _m1("2020-01-12 17:00", 24 * 60)  # Sunday 17:00 -> Monday 17:00
    sat_stub = _m1("2020-01-10 17:00", 30)  # Friday 17:00-17:30 -> Saturday date, stub
    s = data.sessions_from_m1(pd.concat([sat_stub, sun]))
    assert list(s.index) == [pd.Timestamp("2020-01-13")]


def test_day_range_excludes_overnight() -> None:
    m1 = _m1("2020-01-14 17:00", 24 * 60)
    s = data.sessions_from_m1(m1)
    # 02:00 NY Wed is minute 9*60 of the session
    assert s.day_l.iloc[0] == pytest.approx(100.0 + 9 * 60 * 0.01 - 0.005)


def test_holdout_requires_committed_hash(tmp_path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(tmp_path)
    (tmp_path / "out/c28").mkdir(parents=True)
    (tmp_path / "out/c28/PREREG.md").write_text("no hash yet", encoding="utf8")
    with pytest.raises(data.HoldoutLockedError):
        data.load("EURUSD", holdout_hash="abcdef1")


def test_month_ends() -> None:
    d = pd.DatetimeIndex(["2020-01-30", "2020-01-31", "2020-02-03", "2020-02-28", "2020-03-02"])
    assert list(data.month_ends(d)) == [False, True, False, True, True]
