"""Cycle 35 (New York SSMT) on hand-made bars. Times are New York minutes of the trading day."""

from __future__ import annotations

import numpy as np
import pytest

from v17.setups import c35_ssmt as s

DAY = np.datetime64("2022-06-15")  # a Wednesday, summer time
PREV = np.datetime64("2022-06-14")
OPEN = 570  # 09:30


def bars(day: np.datetime64, path: dict[int, tuple[float, float, float, float]], base: float,
         start: int = 0, end: int = 1020) -> dict[str, np.ndarray]:
    """One bar per minute from `start` to `end` (New York clock), flat-ish at `base` except `path`."""
    minutes = np.arange(start, end)
    midnight = np.datetime64(day, "ns").astype(np.int64) + 4 * 3600 * 10**9  # EDT = UTC-4
    ohlc = np.array([path.get(int(m), (base, base + 1, base - 1, base)) for m in minutes], dtype=float)
    return {"ts": midnight + minutes * 60 * 10**9, "o": ohlc[:, 0], "h": ohlc[:, 1], "l": ohlc[:, 2],
            "c": ohlc[:, 3]}


def candle(m: int, o: float, c: float, lo: float | None = None, hi: float | None = None) -> dict:
    """A 5-minute candle: moves from o to c in its first minute, then stays there."""
    lo = min(o, c) if lo is None else lo
    hi = max(o, c) if hi is None else hi
    out = {m: (o, hi, lo, c)}
    out.update({m + i: (c, c + 0.1, c - 0.1, c) for i in range(1, 5)})
    return out


def join(*parts: dict[str, np.ndarray]) -> s.Bars:
    d = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    return s.make_bars(d["ts"], d["o"], d["h"], d["l"], d["c"])


def buy_path() -> dict:
    """Previous-quarter low is 99 (base 100). Two falling candles sweep to 90, then 10:00 closes at 97."""
    p: dict = {}
    p.update({m: (103.0, 104.0, 102.0, 103.0) for m in range(OPEN, 590)})  # 09:30-09:50, open 103
    p.update(candle(590, 96, 93))
    p.update(candle(595, 93, 91, lo=90))
    p.update(candle(600, 91, 97))
    p.update({m: (95.0, 95.5, 94.5, 95.0) for m in range(605, 1020)})
    return p


def nasdaq(path: dict) -> s.Bars:
    # The previous day spans 60 to 120, so the middle of the bigger move is 90 unless a test changes it.
    return join(bars(PREV, {600: (100, 130, 95, 100)}, 100.0), bars(DAY, path, 100.0))


def dow(path: dict | None = None) -> s.Bars:
    return join(bars(PREV, {}, 200.0), bars(DAY, path or {}, 200.0))


def run(nq: s.Bars, dj: s.Bars, mult: float = 1.0) -> list[s.Trade]:
    return s.run(nq, dj, DAY, DAY, mult)


def ny_minute(ts: int) -> int:
    return int((ts - 4 * 3600 * 10**9) // (60 * 10**9) % 1440)


def test_buy_signal_entry_stop_and_target() -> None:
    (t,) = run(nasdaq(buy_path()), dow())
    assert t.side == 1
    assert ny_minute(t.signal_ts) == 605
    assert ny_minute(t.entry_ts) == 605
    assert t.entry == pytest.approx(95 + 1.2)
    assert t.stop == pytest.approx(89.0)
    assert t.target == pytest.approx(104.0)


def test_time_exit_at_16_00_with_costs() -> None:
    (t,) = run(nasdaq(buy_path()), dow())
    assert (t.reason, ny_minute(t.exit_ts)) == ("time", 960)
    assert t.r == pytest.approx(-2.4 / (96.2 - 89.0))


def test_early_close_exits_at_last_close() -> None:
    nq = join(bars(PREV, {600: (100, 130, 95, 100)}, 100.0), bars(DAY, buy_path(), 100.0, end=780))
    (t,) = run(nq, dow())
    assert (t.reason, ny_minute(t.exit_ts)) == ("close", 779)


def test_target_exit() -> None:
    p = buy_path()
    p[700] = (100.0, 105.0, 99.0, 100.0)
    (t,) = run(nasdaq(p), dow())
    assert (t.reason, ny_minute(t.exit_ts)) == ("target", 700)
    assert t.r == pytest.approx((104 - 1.2 - 96.2) / 7.2)


def test_stop_wins_in_the_same_minute() -> None:
    p = buy_path()
    p[700] = (100.0, 105.0, 88.0, 100.0)
    (t,) = run(nasdaq(p), dow())
    assert t.reason == "stop"
    assert t.r == pytest.approx((89 - 1.2 - 96.2) / 7.2)


def test_gap_through_stop_fills_at_open() -> None:
    p = buy_path()
    p[700] = (85.0, 86.0, 84.0, 85.0)
    (t,) = run(nasdaq(p), dow())
    assert t.r == pytest.approx((85 - 1.2 - 96.2) / 7.2)


def test_no_signal_when_dow_also_breaks_its_low() -> None:
    assert run(nasdaq(buy_path()), dow({560: (200, 200.5, 198, 200)})) == []


def test_dow_break_after_the_signal_does_not_matter() -> None:
    assert len(run(nasdaq(buy_path()), dow({605: (200, 200.5, 198, 200)}))) == 1


def test_dow_touching_its_low_is_not_a_break() -> None:
    assert len(run(nasdaq(buy_path()), dow({560: (200, 200.5, 199, 200)}))) == 1


def test_no_signal_without_nasdaq_break() -> None:
    p = buy_path()
    p[500] = (100.0, 101.0, 89.0, 100.0)  # previous quarter low is now below the trap
    assert run(nasdaq(p), dow()) == []


def test_close_must_beat_the_first_falling_candle() -> None:
    p = buy_path()
    p.update(candle(600, 91, 95.9))  # above the second falling candle's open, not the first (96)
    p.update({m: (95.0, 95.5, 94.5, 95.0) for m in range(605, 1020)})
    assert run(nasdaq(p), dow()) == []


def test_no_buy_above_the_0930_open() -> None:
    p = buy_path()
    p[OPEN] = (96.5, 104.0, 96.5, 103.0)
    assert run(nasdaq(p), dow()) == []


def test_no_buy_in_the_upper_half() -> None:
    nq = join(bars(PREV, {600: (100, 101, 60, 100)}, 100.0), bars(DAY, buy_path(), 100.0))
    assert run(nq, dow()) == []


def test_a_low_triggers_only_once() -> None:
    # The first close above the level comes at 10:00 but fails the bias (above the 09:30 open of 96.5).
    # Price then dips under the open and closes above the level again: the same low may not trigger twice.
    p = buy_path()
    p[OPEN] = (96.5, 104.0, 96.5, 103.0)
    p.update(candle(605, 96.8, 96.2))
    p.update(candle(610, 96.2, 96.4))
    assert run(nasdaq(p), dow()) == []


def test_only_one_trade_a_day() -> None:
    p = buy_path()
    p.update(candle(640, 95, 86, lo=85))
    p.update(candle(645, 86, 95.5))
    assert len(run(nasdaq(p), dow())) == 1


def test_no_trade_when_entry_opens_beyond_the_target() -> None:
    p = buy_path()
    p[605] = (110.0, 111.0, 109.0, 110.0)
    assert run(nasdaq(p), dow()) == []


def test_missing_dow_minutes_block_the_signal() -> None:
    dj = bars(DAY, {}, 200.0)
    keep = np.ones(len(dj["ts"]), dtype=bool)
    keep[450:480] = False  # 30 of the 90 minutes in the quarter before
    dj = {k: v[keep] for k, v in dj.items()}
    assert run(nasdaq(buy_path()), join(bars(PREV, {}, 200.0), dj)) == []


def test_flat_bars_are_dropped() -> None:
    b = join(bars(DAY, {5: (100, 100, 100, 100)}, 100.0, end=10))
    assert len(b.ts) == 9


def test_sell_is_the_exact_mirror() -> None:
    def flip(b: s.Bars) -> s.Bars:
        return s.make_bars(b.ts, 1000 - b.o, 1000 - b.lo, 1000 - b.h, 1000 - b.c)

    (a,) = run(nasdaq(buy_path()), dow())
    (z,) = run(flip(nasdaq(buy_path())), flip(dow()))
    assert z.side == -1
    assert (z.entry_ts, z.exit_ts, z.reason) == (a.entry_ts, a.exit_ts, a.reason)
    assert z.r == pytest.approx(a.r)
    assert z.stop == pytest.approx(1000 - a.stop)


def test_trading_day_starts_at_1800_in_summer_and_winter() -> None:
    ts = np.array(["2022-06-14T21:59", "2022-06-14T22:00", "2022-12-13T22:59", "2022-12-13T23:00"],
                  dtype="datetime64[ns]").astype(np.int64)
    day, minute = s.ny_clock(ts)
    assert [str(d) for d in day] == ["2022-06-14", "2022-06-15", "2022-12-13", "2022-12-14"]
    assert minute.tolist() == [1079, 1080, 1079, 1080]


def test_spread_stress_leaves_slippage_alone() -> None:
    (t,) = run(nasdaq(buy_path()), dow(), 2.0)
    assert t.entry == pytest.approx(95 + 1.4 + 0.5)


def test_exit_from_reproduces_the_real_trade() -> None:
    nq = nasdaq(buy_path())
    (t,) = run(nq, dow())
    i = int(np.searchsorted(nq.ts, t.entry_ts))
    r, _, reason = s.exit_from(nq, i, 1, t.stop, t.target, 1.0)
    assert (r, reason) == (t.r, t.reason)


def test_random_entries_use_nearby_days_and_scaled_distances() -> None:
    nxt = np.datetime64("2022-06-16")
    drop = {700: (180.0, 181.0, 170.0, 175.0)}
    nq = join(bars(PREV, {600: (100, 130, 95, 100)}, 100.0), bars(DAY, buy_path(), 100.0),
              bars(nxt, drop, 190.0))
    (t,) = run(nq, dow())
    (pool,) = s.random_entries(nq, [t], DAY, nxt)
    assert len(pool) == 1  # its own day and the day before the period are left out
    stop, entry = 190 * 89 / 95, 190 + 1.2
    assert pool[0] == pytest.approx((stop - 1.2 - entry) / (entry - stop))
