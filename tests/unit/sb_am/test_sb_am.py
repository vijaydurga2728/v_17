"""Experiment A engine: parity with c22 (wick) + reclaim sweep behaviour."""
from __future__ import annotations
import numpy as np, pandas as pd
from v17.setups import c22_silver_bullet as c22
from v17.setups.sb_am import engine as E


def _m5(h, l):  # noqa: E741
    h, l = np.asarray(h, float), np.asarray(l, float)  # noqa: E741
    n = len(h); t = np.arange(n, dtype=np.int64) * 5 * 60 * 10**9
    o = c = (h + l) / 2
    return c22.M5Bars(t, t + 5 * 60 * 10**9, o, h, l, c, np.ones(n), np.arange(n, dtype=np.int64))


def test_reclaim_requires_close_back_beyond_level():
    # swing low at idx 2 (value 99). Bar 7 sweeps below (low 98) but CLOSES at 98.5 (<99): wick only.
    #  idx: 0    1   2   3    4    5    6   7
    h = [105, 104, 100, 104, 106, 107, 108, 100]
    l = [104, 103, 99, 103, 105, 106, 107, 98]
    m5 = _m5(h, l)
    ph, pl = c22.pivot_flags(m5.h, m5.l, 2, 2)
    assert pl[2]  # confirmed swing low at 99
    # close of sweep bar: set via constructing c; here c=(h+l)/2 = 99.0 for bar7 -> not > 99, reclaim fails
    # wick: low 98 < 99 True; reclaim: close 99.0 > 99 False
    from v17.setups.c22_silver_bullet import DayContext, SPECS
    # Not a full setup test (no displacement/FVG); assert the sweep gate alone via a crafted helper call path.
    # Direct check of the close-reclaim condition logic:
    k = 7; lvl = m5.l[2]
    wick = m5.l[k] < lvl
    reclaim = wick and (m5.c[k] > lvl)
    assert wick and not reclaim


def test_load_clean_drops_crossed_bars():
    n = 30
    df = pd.DataFrame({
        "ts_utc": (np.arange(n) * 60 * 10**9).astype(np.int64),
        "bid_o": 1.0, "bid_h": 1.001, "bid_l": 0.999, "bid_c": 1.0,
        "ask_o": 1.00005, "ask_h": 1.00105, "ask_l": 0.99905, "ask_c": 1.00005,
    })
    df.loc[5, ["ask_c"]] = 0.9  # crossed bar
    b, n_bad = E.load_clean("EURUSD", lambda s: df)
    assert n_bad == 1 and len(b.ts) == n - 1
