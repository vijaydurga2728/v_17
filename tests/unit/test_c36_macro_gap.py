"""Cycle 36 (hourly gap pullback) on hand-made bars. Times are New York clock minutes."""

from __future__ import annotations

import numpy as np
import pytest

from v17.setups import c36_macro_gap as g
from v17.setups.c35_ssmt import Bars, make_bars

DAY = np.datetime64("2022-06-15")
MIN = 60 * 10**9
Path = dict[int, tuple[float, float, float, float]]


def day_bars(path: Path, end: int = 1020, skip: frozenset[int] = frozenset()) -> Bars:
    """Flat-ish at 1000 until 09:30, then at 1100 (above the open of 1000) unless `path` says otherwise."""
    full: Path = {m: (1000.0, 1001.0, 999.0, 1000.0) for m in range(540, 571)}
    # Rise from the open without a gap: every bar overlaps the one two before it.
    full.update({m: (1100.0, 1101.0, 990.0, 1100.0) for m in range(571, 574)})
    full.update({m: (1100.0, 1101.0, 1099.0, 1100.0) for m in range(574, end)})
    full.update(path)
    minutes = np.array(sorted(m for m in full if m < end and m not in skip))
    x = np.array([full[int(m)] for m in minutes], dtype=float)
    ts = np.datetime64(DAY, "ns").astype(np.int64) + (minutes + 240) * MIN
    return make_bars(ts, x[:, 0], x[:, 1], x[:, 2], x[:, 3])


def gap_at(m: int, touch: int, after: float = 1112.0) -> Path:
    """Up gap 1101 to 1111 (middle 1106) whose third bar starts at m. Price stays above it until `touch`."""
    p: Path = {m - 1: (1101.0, 1112.0, 1100.5, 1112.0)}
    p.update({k: (1112.0, 1113.0, 1111.0, 1112.0) for k in range(m, touch)})
    p[touch] = (1112.0, 1112.5, 1105.0, after)
    p.update({k: (after, after + 1, after - 1, after) for k in range(touch + 1, 1020)})
    return p


LOW = {585: (1100.0, 1101.0, 1070.0, 1100.0)}  # 09:45, sets the stop at 1069


def run(path: Path, mult: float = 1.0, **kw: object) -> list[g.Trade]:
    return g.run(day_bars(path, **kw), DAY, DAY, mult)  # type: ignore[arg-type]


def minute(ts: int) -> int:
    return int((ts - np.datetime64(DAY, "ns").astype(np.int64)) // MIN - 240)


def test_buy_at_gap_middle_with_stop_and_target() -> None:
    (t,) = run(LOW | gap_at(605, 610))
    assert (t.side, minute(t.gap_ts), minute(t.entry_ts)) == (1, 605, 610)
    assert (t.entry, t.stop) == (pytest.approx(1107.2), pytest.approx(1069.0))
    assert t.target == pytest.approx(1107.2 + 2 * 38.2)


def test_time_exit() -> None:
    (t,) = run(LOW | gap_at(605, 610))
    assert (t.reason, minute(t.exit_ts)) == ("time", 960)
    assert t.r == pytest.approx((1112 - 1.2 - 1107.2) / 38.2)


def test_early_close() -> None:
    (t,) = run(LOW | gap_at(605, 610), end=780)
    assert (t.reason, minute(t.exit_ts)) == ("close", 779)


def test_target_exit_later_bar() -> None:
    (t,) = run(LOW | gap_at(605, 610) | {700: (1112.0, 1190.0, 1111.0, 1112.0)})
    assert t.reason == "target"
    assert t.r == pytest.approx(2 - 1.2 / 38.2)


def test_target_does_not_fill_in_the_entry_bar() -> None:
    (t,) = run(LOW | gap_at(605, 610) | {610: (1112.0, 1190.0, 1105.0, 1112.0)})
    assert t.reason == "time"


def test_stop_fills_in_the_entry_bar() -> None:
    (t,) = run(LOW | gap_at(605, 610) | {610: (1112.0, 1112.5, 1060.0, 1112.0)})
    assert (t.reason, t.entry_ts) == ("stop", t.exit_ts)
    assert t.r == pytest.approx(-1 - 1.2 / 38.2)


def test_stop_wins_and_gap_through_fills_at_open() -> None:
    (t,) = run(LOW | gap_at(605, 610) | {700: (1050.0, 1190.0, 1049.0, 1112.0)})
    assert t.reason == "stop"
    assert t.r == pytest.approx((1050 - 1.2 - 1107.2) / 38.2)


def test_open_below_the_middle_fills_at_the_open() -> None:
    (t,) = run(LOW | gap_at(605, 610) | {610: (1104.0, 1112.0, 1103.0, 1112.0)})
    assert t.entry == pytest.approx(1105.2)


def test_near_stop_is_skipped_and_uses_up_the_gap() -> None:
    assert run(gap_at(605, 610) | {615: (1112.0, 1112.5, 1050.0, 1112.0), 617: (1112.0, 1112.5, 1105.0, 1112.0)}) == []


def test_no_buy_below_the_0930_open() -> None:
    assert run(LOW | gap_at(605, 610) | {570: (1200.0, 1200.5, 1000.0, 1100.0)}) == []


def test_gap_before_the_window_trades_after_it_starts() -> None:
    (t,) = run(LOW | gap_at(589, 592))
    assert minute(t.gap_ts) == 589


def test_gap_touched_before_the_window_is_dropped() -> None:
    low = {580: (1100.0, 1101.0, 1070.0, 1100.0)}
    assert run(low | gap_at(586, 588) | {610: (1112.0, 1112.5, 1105.0, 1112.0)}) == []


def test_touch_after_fifty_minutes_does_not_trade() -> None:
    # Gap in the 09:50 window, touched at 10:45, between two live periods. A low at 10:20 keeps the stop wide.
    assert run(LOW | gap_at(595, 645)) == []


def test_only_the_first_gap_inside_the_window_counts() -> None:
    p = LOW | gap_at(605, 1020)
    # A second gap at 10:09 (1113 to 1121, middle 1117) is touched at 10:11. The first one (1106) never is.
    p |= {608: (1113.0, 1122.0, 1112.0, 1122.0), 609: (1122.0, 1123.0, 1121.0, 1122.0),
          610: (1122.0, 1123.0, 1121.0, 1122.0), 611: (1122.0, 1122.5, 1116.0, 1112.0)}
    assert run(p) == []


def test_one_trade_per_window() -> None:
    p = LOW | gap_at(605, 610)
    p |= {612: (1112.0, 1112.5, 1068.0, 1112.0)}  # stopped out
    p |= {614: (1113.0, 1122.0, 1112.0, 1122.0), 615: (1122.0, 1123.0, 1121.0, 1122.0),
          616: (1122.0, 1122.5, 1116.0, 1112.0)}  # gap after the window, touched
    assert len(run(p)) == 1


def test_no_new_trade_while_one_is_open() -> None:
    p = LOW | gap_at(605, 610)
    p |= {651: (1113.0, 1122.0, 1112.0, 1122.0), 652: (1122.0, 1123.0, 1121.0, 1122.0),
          653: (1122.0, 1122.5, 1080.0, 1112.0)}
    assert len(run(p)) == 1


def test_gap_needs_consecutive_minutes() -> None:
    assert run(LOW | gap_at(605, 610), skip=frozenset({604})) == []


def test_sell_is_the_mirror() -> None:
    b = day_bars(LOW | gap_at(605, 610))
    f = make_bars(b.ts, 3000 - b.o, 3000 - b.lo, 3000 - b.h, 3000 - b.c)
    (a,), (z,) = g.run(b, DAY, DAY), g.run(f, DAY, DAY)
    assert z.side == -1
    assert (z.entry_ts, z.exit_ts, z.reason) == (a.entry_ts, a.exit_ts, a.reason)
    assert (z.r, z.target) == (pytest.approx(a.r), pytest.approx(3000 - a.target))


def test_random_pool_stays_on_the_trade_side_of_the_open() -> None:
    p = LOW | gap_at(605, 610) | {m: (900.0, 901.0, 899.0, 900.0) for m in range(800, 1020)}
    b = day_bars(p)
    (t,) = g.run(b, DAY, DAY)
    (pool,) = g.random_entries(b, [t])
    assert len(pool) == 800 - 590 + 1 - 1  # 09:50 to 13:20 inclusive, without the real entry
