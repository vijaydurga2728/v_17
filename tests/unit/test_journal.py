"""Manual trading log: validation, R and decision rules."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from v17.journal import COLUMNS, closed_r, decision, stats, validate


def log(rows: list[dict[str, str]]) -> pd.DataFrame:
    return pd.DataFrame([{c: r.get(c, "") for c in COLUMNS} for r in rows], dtype=str)


GOOD = {
    "id": "1",
    "plan_time": "2026-12-09 09:31",
    "instrument": "US500",
    "setup": "pullback",
    "direction": "long",
    "planned_entry": "6000",
    "stop": "5990",
    "target": "6020",
    "risk_usd": "50",
    "reason": "trend up, pullback to prior high",
    "entry_time": "2026-12-09 09:35",
    "entry_price": "6000.5",
    "exit_time": "2026-12-09 11:00",
    "exit_price": "6020",
    "pnl_usd": "97.5",
    "followed_plan": "Y",
}


def test_valid_row_has_no_errors_and_r_is_pnl_over_risk():
    df = log([GOOD])
    assert validate(df) == []
    assert closed_r(df)["r"].tolist() == [pytest.approx(1.95)]


def test_plan_after_entry_is_rejected():
    errors = validate(log([GOOD | {"plan_time": "2026-12-09 09:40"}]))
    assert any("plan must come first" in e for e in errors)


def test_wrong_side_stop_and_missing_reason():
    errors = validate(log([GOOD | {"stop": "6010", "reason": ""}]))
    assert any("stop is on the wrong side" in e for e in errors)
    assert any("reason is empty" in e for e in errors)


def test_partly_closed_row_is_flagged():
    errors = validate(log([GOOD | {"pnl_usd": ""}]))
    assert any("partly closed" in e for e in errors)


def test_open_trade_is_not_counted():
    open_row = GOOD | dict.fromkeys(("entry_time", "entry_price", "exit_time", "exit_price"), "")
    open_row |= {"pnl_usd": "", "followed_plan": "", "id": "2"}
    df = log([GOOD, open_row])
    assert validate(df) == []
    assert len(closed_r(df)) == 1


def test_stats_and_decisions():
    s = stats(np.array([2.0, -1.0, -1.0, 1.0]))
    assert (s.n, s.total_r, s.pf, s.max_dd_r) == (4, 1.0, 1.5, 2.0)
    assert decision(stats(np.ones(50)), 1.0).startswith("KEEP LOGGING")
    assert decision(stats(np.array([-1.0, 0.5] * 50)), 1.0).startswith("STOP")
    strong = np.array([2.0, -1.0] * 100)  # mean 0.5, t large
    assert decision(stats(strong), 0.95).startswith("GO")
    assert decision(stats(strong), 0.80).startswith("NOT YET")
