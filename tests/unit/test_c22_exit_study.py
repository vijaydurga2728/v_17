"""MFE/MAE computation of scripts/c22_exit_study.py on synthetic bars."""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "src"))

import c22_exit_study as X  # noqa: E402
from v17.setups import c22_silver_bullet as sb  # noqa: E402

SPREAD = 0.2


def _bars(bid_o, bid_h, bid_l, bid_c) -> sb.Bars:
    a = [np.asarray(v, dtype=float) for v in (bid_o, bid_h, bid_l, bid_c)]
    ask = [v + SPREAD for v in a]
    mid = [(x + y) / 2 for x, y in zip(a, ask)]
    n = len(a[0])
    return sb.Bars(np.arange(n, dtype=np.int64) * 60 * 10**9, *a, *ask, *mid, np.ones(n))


def test_long_mfe_mae_use_bid_and_stop_first_ordering() -> None:
    # entry 100, d = 10. Bar1 reaches +0.5R, bar2 hits -1R (bid low 90), bar3 reaches +2R afterwards.
    b = _bars([100, 101, 99, 95], [101, 105, 99, 125], [99, 100, 90, 95], [100, 104, 92, 120])
    r = X.mfe_mae(b, side=1, entry=100.0, d=10.0, start=1, end=3)
    assert r["mfe_r"] == 2.5  # (125 - 100) / 10 on bid high
    assert r["mae_r"] == 1.0  # (100 - 90) / 10 on bid low
    assert r["reach_0.5"] and not r["reach_1.0"] and not r["reach_2.0"]  # +2R came after the stop


def test_short_uses_ask_side() -> None:
    # Short entry 100, d = 10: favourable = ask low, adverse = ask high (bid + 0.2 spread).
    b = _bars([100, 99, 98], [100, 99.8, 98], [99, 88, 80], [99.5, 89, 81])
    r = X.mfe_mae(b, side=-1, entry=100.0, d=10.0, start=1, end=2)
    assert np.isclose(r["mfe_r"], (100 - 80.2) / 10)
    assert np.isclose(r["mae_r"], 0.0)  # ask high 100.0 equals entry
    assert r["reach_1.0"] and r["reach_1.5"] and not r["reach_2.0"]


def test_same_bar_touch_counts_as_stop_first() -> None:
    b = _bars([100, 100], [100, 120], [100, 85], [100, 100])
    r = X.mfe_mae(b, side=1, entry=100.0, d=10.0, start=1, end=1)
    assert not r["reach_0.5"]
