"""Cycle 29 DE40 range breakout: rules from the 2026-12-04 pre-registration (sections 2, 3, 7)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from v17.setups.c29_dax import fix_broker_time, ftmo_simulation, max_drawdown, profit_factor, simulate_day

HI, LO = 15100.0, 15000.0  # range 03:00-08:59, R = 100
FLOOR, SLIP = 1.0, 1.0


def make_day(after: list[tuple[str, float, float, float, float]], spread: float = 0.5) -> pd.DataFrame:
    """Full range window (03:00-08:59) plus the given (hh:mm, o, h, l, c) bars."""
    rows = []
    for m in range(180, 540):
        rows.append((m, 15050.0, HI if m == 200 else 15060.0, LO if m == 300 else 15040.0, 15050.0))
    for hm, o, h, low, c in after:
        hh, mm = hm.split(":")
        rows.append((int(hh) * 60 + int(mm), o, h, low, c))
    df = pd.DataFrame(rows, columns=["minute", "bid_o", "bid_h", "bid_l", "bid_c"])
    df["spread_mid"] = spread
    return df


def run(after, **kw):
    return simulate_day(make_day(after, **kw), floor=FLOOR, slip=SLIP)


def test_long_hits_target():
    t = run([("09:00", 15050, 15100, 15045, 15090), ("09:01", 15090, 15320, 15085, 15300)])
    assert (t.side, t.reason) == ("long", "target")
    assert t.entry == pytest.approx(15101.0)  # ask touches 15100, plus slip
    assert t.exit == pytest.approx(15300.0)
    assert t.r == pytest.approx(1.99)


def test_long_triggers_on_ask_not_bid():
    t = run([("09:00", 15050, 15099.2, 15045, 15090), ("13:00", 15090, 15090, 15090, 15090)])
    assert t.side == "long"  # ask high 15100.2 >= 15100


def test_long_stop_with_slippage():
    t = run([("09:00", 15050, 15110, 15045, 15100), ("09:01", 15100, 15100, 14990, 14995)])
    assert t.reason == "stop"
    assert t.exit == pytest.approx(14999.0)
    assert t.r == pytest.approx(-1.02)


def test_stop_beats_target_in_same_bar():
    t = run([("09:00", 15050, 15110, 15045, 15100), ("09:01", 15100, 15400, 14990, 15200)])
    assert t.reason == "stop"


def test_no_target_on_entry_bar():
    t = run([("09:00", 15050, 15400, 15045, 15350), ("13:00", 15250, 15250, 15250, 15250)])
    assert t.reason == "time"
    assert t.exit == pytest.approx(15249.0)


def test_both_entries_in_one_bar_is_loss_plus_costs():
    t = run([("09:00", 15050, 15110, 14990, 15050)])
    assert (t.side, t.reason) == ("both", "both")
    assert t.r == pytest.approx(-1 - (1.0 + 2 * SLIP) / 100)


def test_short_hits_target():
    t = run([("09:00", 15050, 15055, 14999, 15000), ("09:01", 15000, 15001, 14790, 14800)])
    assert (t.side, t.reason) == ("short", "target")
    assert t.entry == pytest.approx(14999.0)
    assert t.exit == pytest.approx(14800.0)  # ask low 14791 <= 14800
    assert t.r == pytest.approx(1.99)


def test_short_stop_is_on_ask():
    t = run([("09:00", 15050, 15055, 14999, 15000), ("09:01", 15000, 15099.5, 14990, 15050)])
    assert t.reason == "stop"  # ask high 15100.5 >= 15100
    assert t.exit == pytest.approx(15101.0)


def test_gap_fills_at_open():
    t = run([("09:00", 15150, 15160, 15145, 15150), ("13:00", 15150, 15150, 15150, 15150)])
    assert t.entry == pytest.approx(15150 + 1.0 + SLIP)


def test_recorded_spread_above_floor_is_used():
    t = run([("09:00", 15050, 15100, 15045, 15090), ("13:00", 15090, 15090, 15090, 15090)], spread=4.0)
    assert t.entry == pytest.approx(15101.0)  # level fill, ask high 15104
    assert t.side == "long"


def test_no_entry_from_13_00():
    assert run([("09:00", 15050, 15060, 15040, 15050), ("13:00", 15050, 15300, 15045, 15200)]) is None


def test_time_exit_without_later_bar_uses_last_close():
    t = run([("09:00", 15050, 15110, 15045, 15100), ("09:01", 15100, 15130, 15095, 15120)])
    assert t.reason == "time"
    assert t.exit == pytest.approx(15119.0)


def test_day_with_too_few_range_bars_is_not_eligible():
    df = make_day([("09:00", 15050, 15110, 15045, 15100)])
    with pytest.raises(ValueError):
        simulate_day(df.iloc[40:], floor=FLOOR, slip=SLIP)


def test_broker_time_correction_in_us_eu_dst_mismatch():
    # Stored as 09:00 UTC on 2024-03-15; the true cash open is 08:00 UTC (09:00 Berlin).
    stored = pd.Series(pd.to_datetime(["2024-03-15 09:00", "2024-06-14 07:00"], utc=True))
    fixed = fix_broker_time(stored)
    assert list(fixed) == list(pd.to_datetime(["2024-03-15 08:00", "2024-06-14 07:00"], utc=True))
    assert np.all(fixed.dt.tz is not None)


def test_metrics():
    r = np.array([2.0, -1.0, -1.0, 1.0])
    assert profit_factor(r) == pytest.approx(1.5)
    assert max_drawdown(r) == pytest.approx(2.0)


def test_ftmo_simulation_extremes():
    assert ftmo_simulation(np.ones(20), runs=50, seed=1) == (1.0, 0.0)
    assert ftmo_simulation(-np.ones(20), runs=50, seed=1) == (0.0, 1.0)
