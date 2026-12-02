"""Pre-reg §2, D1: NAS100 paired bid/ask M1, OOS lock, bid candles aligned to the NY wall clock.

All structure logic uses bid prices (pre-reg §5). Ask is kept for spread and fills.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from v17.c26.clock import NS_PER_MIN, ny_local_ns, ny_ns, trading_date_of
from v17.smc_sb.data import PX_COLS, crossed_mask, frozen_side_mask, validate_m1
from v17.smc_sb.session import xnys_schedule

REPO = Path(__file__).resolve().parents[3]
SOURCE = Path("C:/personal/v_17/.worktrees/sb-6-engine-gate/data/bars/USATECHIDXUSD")
IS_START = dt.date(2015, 1, 1)
OOS_START = dt.date(2023, 4, 1)  # pre-reg §2: trading dates >= this are locked out-of-sample
TICK = 0.01  # FTMO US100.cash price step (to be reconfirmed on the specification)


class OOSLockedError(RuntimeError):
    """Raised on any attempt to read OOS data before pre-reg §7 step 3."""


def load_m1(*, allow_oos: bool = False) -> pd.DataFrame:
    """Paired bid/ask M1 for NAS100. In-sample only unless `allow_oos` (pre-reg §2)."""
    parts = ["dev", "holdout"] if allow_oos else ["dev"]
    files = sorted(f for p in parts for f in (SOURCE / p).rglob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"no M1 parquet under {SOURCE}")
    df: pd.DataFrame = pa.concat_tables(
        [pq.read_table(f, columns=["ts_utc", *PX_COLS]) for f in files]
    ).to_pandas()
    if not allow_oos:
        cut = ny_ns(OOS_START - dt.timedelta(days=1), "17:00")  # first OOS session starts here
        df = df[df.ts_utc < cut]
    return df.reset_index(drop=True)


@dataclass
class Candles:
    """Candle frame. `end` = nominal close time (UTC ns); a candle is usable only once end <= now."""

    start: np.ndarray
    end: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray  # noqa: E741
    c: np.ndarray

    def __len__(self) -> int:
        return len(self.start)

    def last_closed(self, t_ns: int) -> int:
        """Index of the last candle with end <= t_ns, or -1."""
        return int(np.searchsorted(self.end, t_ns, side="right")) - 1


def build_candles(
    ts: np.ndarray, local: np.ndarray, px: dict[str, np.ndarray], minutes: int
) -> Candles:
    """Candles keyed by NY wall-clock buckets of `minutes` (so H4 = 00/04/08/12/16/20 NY)."""
    width = minutes * NS_PER_MIN
    key = local // width
    _, first = np.unique(key, return_index=True)
    last = np.r_[first[1:], len(ts)] - 1
    start = ts[first] - (local[first] - key[first] * width)
    return Candles(
        start=start,
        end=start + width,
        o=px["o"][first],
        h=np.maximum.reduceat(px["h"], first),
        l=np.minimum.reduceat(px["l"], first),
        c=px["c"][last],
    )


def wilder_atr(c: Candles, n: int = 14) -> np.ndarray:
    """ATR after each candle closes (NaN until n candles exist)."""
    prev = np.r_[np.nan, c.c[:-1]]
    tr = np.nanmax(np.vstack([c.h - c.l, np.abs(c.h - prev), np.abs(c.l - prev)]), axis=0)
    out = np.full(len(tr), np.nan)
    if len(tr) < n:
        return out
    out[n - 1] = tr[:n].mean()
    for i in range(n, len(tr)):
        out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


@dataclass
class Feed:
    ts: np.ndarray
    bid: dict[str, np.ndarray]
    ask: dict[str, np.ndarray]
    td: np.ndarray  # trading date (17:00 NY) per bar
    m5: Candles
    m15: Candles
    h1: Candles
    h4: Candles
    atr_m5: np.ndarray
    atr_m15: np.ndarray
    atr_h1: np.ndarray
    daily: pd.DataFrame  # index trading date, cols o,h,l,c,start,end (bid)
    sessions: list[dt.date]  # valid days (pre-reg D1)
    excluded: dict[dt.date, str]

    def idx(self, t_ns: int) -> int:
        """First M1 index with start >= t_ns."""
        return int(np.searchsorted(self.ts, t_ns, side="left"))

    def hi(self, a_ns: int, b_ns: int) -> float:
        i, j = self.idx(a_ns), self.idx(b_ns)
        return float(self.bid["h"][i:j].max()) if j > i else float("nan")

    def lo(self, a_ns: int, b_ns: int) -> float:
        i, j = self.idx(a_ns), self.idx(b_ns)
        return float(self.bid["l"][i:j].min()) if j > i else float("nan")


def build_feed(m1: pd.DataFrame, *, check_from: str = "20:00", check_to: str = "11:00") -> Feed:
    """Validate, exclude bad sessions (c21 R27/R31), build candles, list valid days (pre-reg D1).

    A day is valid when it is an XNYS full session, has no crossed/stale quotes, and has every M1 bar from
    `check_from` NY of the previous calendar day to `check_to` NY (Asian range through the end of NY AM).
    """
    df = validate_m1(m1)
    ts = df.ts_utc.to_numpy(np.int64)
    td = trading_date_of(ts)
    bad_mask = crossed_mask(df) | frozen_side_mask(df, 30)
    bad_days = {pd.Timestamp(d).date() for d in np.unique(td[bad_mask])}
    bid = {f: df[f"bid_{f}"].to_numpy(float) for f in ("o", "h", "l", "c")}
    ask = {f: df[f"ask_{f}"].to_numpy(float) for f in ("o", "h", "l", "c")}
    local = ny_local_ns(ts)
    m5, m15 = build_candles(ts, local, bid, 5), build_candles(ts, local, bid, 15)
    h1, h4 = build_candles(ts, local, bid, 60), build_candles(ts, local, bid, 240)
    frame = pd.DataFrame({"td": td, "o": bid["o"], "h": bid["h"], "l": bid["l"], "c": bid["c"]})
    daily = frame.groupby("td", sort=True).agg(
        o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")
    )
    daily.index = pd.DatetimeIndex(daily.index)
    first_d, last_d = daily.index[0].date(), daily.index[-1].date()
    xnys, early = xnys_schedule(first_d.isoformat(), last_d.isoformat())
    feed = Feed(
        ts,
        bid,
        ask,
        td,
        m5,
        m15,
        h1,
        h4,
        wilder_atr(m5),
        wilder_atr(m15),
        wilder_atr(h1),
        daily,
        [],
        {},
    )
    have = set(daily.index.date)
    for d in xnys:
        if d not in have:
            continue
        if d in early:
            feed.excluded[d] = "early_close"
        elif d in bad_days:
            feed.excluded[d] = "bad_quotes"
        else:
            a, b = ny_ns(d - dt.timedelta(days=1), check_from), ny_ns(d, check_to)
            if feed.idx(b) - feed.idx(a) != (b - a) // NS_PER_MIN:
                feed.excluded[d] = "missing_m1"
            else:
                feed.sessions.append(d)
    return feed
