"""Cycle 28 D1 data: broker-aligned NY-17:00 sessions built from paired M1 bid/ask, with a holdout guard.

Per session (trading date d = the date whose 17:00 NY close ends the session):
  bid o/h/l/c, ask h/l/c, fill_bid/fill_ask = first M1 at or after 18:30 NY at the start of the session
  (orders decided on the previous close fill there), day_h/day_l = bid high/low of 02:00-17:00 NY (used to
  rebuild index worst cases before 2018-04-12), n_m1 = M1 bars in the session.
Sessions on Saturday/Sunday dates or with fewer than MIN_BARS M1 bars are dropped (no stubs).
"""

from __future__ import annotations

import datetime as dt
import glob
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path("C:/personal/v_17")
SB6 = ROOT / ".worktrees/sb-6-engine-gate/data/bars"
PAIRED = ROOT / "data/bars_m1_paired"
CACHE = Path("out/c28/cache")
DEV_END = dt.date(2022, 1, 1)  # exclusive; holdout starts here (PREREG §4)
MIN_BARS = 120
COLS = ["ts_utc", "bid_o", "bid_h", "bid_l", "bid_c", "ask_h", "ask_l", "ask_c", "ask_o"]

SOURCES: dict[str, Path] = {
    "EURUSD": SB6 / "EURUSD", "GBPUSD": SB6 / "GBPUSD", "USDJPY": SB6 / "USDJPY",
    "AUDUSD": SB6 / "AUDUSD", "NZDUSD": SB6 / "NZDUSD", "USDCAD": SB6 / "USDCAD",
    "USDCHF": SB6 / "USDCHF", "EURGBP": SB6 / "EURGBP",
    "NAS100": SB6 / "USATECHIDXUSD", "SPX500": PAIRED / "USA500IDXUSD", "US30": PAIRED / "USA30IDXUSD",
    "WTI": PAIRED / "LIGHTCMDUSD",
}
FX = ("EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "NZDUSD", "USDCAD", "USDCHF", "EURGBP")
INDICES = ("NAS100", "SPX500", "US30")
ALL = (*FX, *INDICES, "WTI")


class HoldoutLockedError(RuntimeError):
    """Raised when holdout sessions are requested before the frozen spec is committed."""


def sessions_from_m1(m1: pd.DataFrame) -> pd.DataFrame:
    """Aggregate M1 bid/ask (ts_utc epoch-ns) into NY-17:00 sessions. Pure function (unit-tested)."""
    df = m1.sort_values("ts_utc").reset_index(drop=True)
    ny = pd.to_datetime(df.ts_utc, unit="ns", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    td = (ny + pd.Timedelta(hours=7)).dt.normalize()  # >= 17:00 belongs to the next date
    hour = ny.dt.hour + ny.dt.minute / 60
    since_open = (ny - (td - pd.Timedelta(hours=7))).dt.total_seconds() / 3600  # hours since 17:00 prev day
    df = df.assign(td=td, hour=hour, since_open=since_open)
    g = df.groupby("td", sort=True)
    out = pd.DataFrame(
        {
            "o": g.bid_o.first(), "h": g.bid_h.max(), "l": g.bid_l.min(), "c": g.bid_c.last(),
            "ask_h": g.ask_h.max(), "ask_l": g.ask_l.min(), "ask_c": g.ask_c.last(),
            "n_m1": g.size(),
        }
    )
    fill = df[df.since_open >= 1.5].groupby("td", sort=True).first()  # 18:30 NY onwards
    out["fill_bid"], out["fill_ask"] = fill.bid_o, fill.ask_o
    day = df[(df.hour >= 2) & (df.hour < 17) & (df.since_open >= 9)].groupby("td", sort=True)
    out["day_h"], out["day_l"] = day.bid_h.max(), day.bid_l.min()
    out = out[(out.index.dayofweek < 5) & (out.n_m1 >= MIN_BARS)]
    out.index.name = "date"
    return out


def build(symbol: str, *, include_holdout: bool = False) -> pd.DataFrame:
    files = sorted(glob.glob(str(SOURCES[symbol] / "**/*.parquet"), recursive=True))
    m1 = pd.concat([pq.read_table(f, columns=COLS).to_pandas() for f in files], ignore_index=True)
    if not include_holdout:
        cut = pd.Timestamp(DEV_END - dt.timedelta(days=1)).tz_localize("America/New_York") + pd.Timedelta(hours=17)
        m1 = m1[m1.ts_utc < cut.value]
    return sessions_from_m1(m1)


def load(symbol: str, *, holdout_hash: str | None = None) -> pd.DataFrame:
    """Cached D1 sessions. Dev only (< 2022-01-01) unless the frozen-spec commit hash is given."""
    CACHE.mkdir(parents=True, exist_ok=True)
    if holdout_hash is None:
        p = CACHE / f"d1_{symbol}_dev.parquet"
        if not p.exists():
            build(symbol).to_parquet(p)
        d = pd.read_parquet(p)
        if (d.index >= pd.Timestamp(DEV_END)).any():
            raise HoldoutLockedError(f"{symbol}: dev cache contains holdout dates")
        return d
    if not _hash_is_committed(holdout_hash):
        raise HoldoutLockedError("holdout needs the frozen-spec commit hash recorded in PREREG.md")
    p = CACHE / f"d1_{symbol}_full_{holdout_hash}.parquet"
    if not p.exists():
        build(symbol, include_holdout=True).to_parquet(p)
    return pd.read_parquet(p)


def _hash_is_committed(h: str) -> bool:
    prereg = Path("out/c28/PREREG.md")
    return len(h) >= 7 and prereg.exists() and f"Frozen spec commit: `{h}`" in prereg.read_text(encoding="utf8")


def panel(field: str, frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Wide table date x symbol of one field (NaN where a symbol has no session)."""
    return pd.DataFrame({s: f[field] for s, f in frames.items()}).sort_index()


def month_ends(dates: pd.DatetimeIndex) -> np.ndarray:
    """Boolean mask: last session of each calendar month within `dates`."""
    m = dates.to_period("M")
    return np.r_[m[1:] != m[:-1], True]
