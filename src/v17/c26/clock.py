"""Pre-reg C1: NY and Prague wall clocks, each from its own zoneinfo. No fixed offsets anywhere."""

from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from v17.smc_sb.session import NS_PER_MIN, ny_ns, ny_wall, trading_date_of

NY = ZoneInfo("America/New_York")
PRAGUE = ZoneInfo("Europe/Prague")

__all__ = [
    "NS_PER_MIN",
    "NY",
    "PRAGUE",
    "ny_local_ns",
    "ny_ns",
    "ny_wall",
    "prague_day",
    "prague_wall",
    "trading_date_of",
]


def ny_local_ns(ts_ns: np.ndarray) -> np.ndarray:
    """NY wall-clock time expressed as naive epoch-ns (for NY-aligned candle bucketing)."""
    return ny_wall(ts_ns).asi8


def prague_wall(ts_ns: np.ndarray) -> pd.DatetimeIndex:
    """Naive Prague wall-clock times for UTC epoch-ns timestamps."""
    return (
        pd.DatetimeIndex(pd.to_datetime(ts_ns, unit="ns", utc=True))
        .tz_convert(PRAGUE)
        .tz_localize(None)
    )


def prague_day(ts_ns: np.ndarray) -> np.ndarray:
    """FTMO day (datetime64[D]) of each timestamp: the CE(S)T calendar date (reset at Prague midnight)."""
    return prague_wall(ts_ns).normalize().to_numpy().astype("datetime64[D]")


def prague_midnight_ns(day: dt.date) -> int:
    """UTC epoch-ns of 00:00 Prague on `day`."""
    return pd.Timestamp(dt.datetime(day.year, day.month, day.day), tz=PRAGUE).value
