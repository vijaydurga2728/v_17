"""Engine rules on synthetic data: throttle hysteresis (D2), financing formulas (PREREG §2)."""

from __future__ import annotations

import pandas as pd
import pytest

from v17.c28.engine import Config, Engine, Position


class _Stub(Engine):
    def __init__(self, cfg: Config, rates: dict[str, float]) -> None:  # noqa: D107
        self.cfg = cfg
        self.rates = pd.DataFrame([rates], index=[pd.Timestamp("2020-01-02")])


@pytest.mark.parametrize(("sym", "sign", "expect"), [
    ("AUDUSD", 1, -(0.02 - 0.01) + 0.011),  # long the high yielder earns carry minus markup
    ("AUDUSD", -1, (0.02 - 0.01) + 0.011),
    ("USDJPY", 1, -(0.01 - 0.0) + 0.011),
    ("NAS100", 1, 0.01 + 0.05),
    ("NAS100", -1, 0.04),
    ("WTI", -1, 0.01 + 0.05),
])
def test_swap_rates(sym: str, sign: int, expect: float) -> None:
    e = _Stub(Config(sleeves=("C1",), r_pct=0.5), {"USD": 0.01, "AUD": 0.02, "JPY": 0.0})
    p = Position("C1", sym, sign, 1.0, 1.0, pd.Timestamp("2020-01-02"), 0.01)
    assert e._swap_rate(p, pd.Timestamp("2020-01-02")) == pytest.approx(expect)


def test_short_index_financing_floor() -> None:
    e = _Stub(Config(sleeves=("C3",), r_pct=0.5), {"USD": 0.049})
    p = Position("C3", "SPX500", -1, 1.0, 1.0, pd.Timestamp("2020-01-02"), 0.01)
    assert e._swap_rate(p, pd.Timestamp("2020-01-02")) == pytest.approx(0.005)
