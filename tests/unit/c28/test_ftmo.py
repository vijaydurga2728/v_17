"""Hand-built paths that hit each FTMO rule exactly (PREREG §6)."""

from __future__ import annotations

import numpy as np

from v17.c28 import ftmo


def _arr(*rows: list[float]) -> np.ndarray:
    return np.array(rows, dtype=float)


def test_target_needs_four_trading_days() -> None:
    ret = _arr([0.11, 0.0, 0.0, 0.0, 0.0])
    opened = _arr([1, 1, 1, 0, 1])
    passed, breached, end = ftmo.run_phase(ret, ret.copy(), opened, np.ones_like(ret), 1_000.0)
    assert passed[0] and not breached[0]
    assert end[0] == 4  # 4th trading day is day index 4 (day 3 had no new position)


def test_daily_floor_breach_on_positive_close_day() -> None:
    ret = _arr([0.01, 0.0])
    worst = _arr([-0.0501, 0.0])  # intraday worst below sod - $500 although the day closes +1%
    opened = _arr([1, 0])
    p, b, e = ftmo.run_phase(ret, worst, opened, np.ones_like(ret), 1_000.0)
    assert b[0] and not p[0] and e[0] == 0
    p, b, e = ftmo.run_phase(ret, worst, opened, np.ones_like(ret), 1_000.0, worst_case=False)
    assert not b[0]  # closing-price check misses it


def test_daily_floor_exact_boundary_is_not_a_breach() -> None:
    worst = _arr([-0.05])  # equity exactly sod - $500
    p, b, _ = ftmo.run_phase(_arr([0.0]), worst, _arr([1]), np.ones((1, 1)), 1_000.0)
    assert not b[0]


def test_daily_floor_uses_start_of_day_balance() -> None:
    # sod equity 10,000 but balance 10,400 (open loss 400): floor = 10,400 - 500 = 9,900
    worst = _arr([-0.011])
    p, b, _ = ftmo.run_phase(_arr([0.0]), worst, _arr([1]), _arr([1.04]), 1_000.0)
    assert b[0]


def test_max_loss_static_floor() -> None:
    ret = _arr([-0.04, -0.04, -0.03])  # 9600 -> 9216 -> 8939.5 (each day within the daily limit)
    p, b, e = ftmo.run_phase(ret, ret.copy(), _arr([1, 1, 1]), np.ones((1, 3)), 1_000.0)
    assert b[0] and e[0] == 2


def test_rewards_every_14_days_and_reset() -> None:
    ret = np.zeros((1, 126))
    ret[0, 0] = 0.02  # +$200 on day 0
    opened = np.zeros((1, 126))
    opened[0, 0] = 1
    total, early = ftmo.run_funded(ret, ret.copy(), opened, np.ones_like(ret))
    assert total[0] == 0.8 * 200.0 and early[0] == 0.8 * 200.0


def test_reward_below_minimum_not_paid() -> None:
    ret = np.zeros((1, 126))
    ret[0, 0] = 0.0015  # +$15
    opened = np.zeros((1, 126))
    opened[0, 0] = 1
    total, _ = ftmo.run_funded(ret, ret.copy(), opened, np.ones_like(ret))
    assert total[0] == 0.0


def test_breach_ends_funded_account() -> None:
    ret = np.zeros((1, 126))
    worst = np.zeros((1, 126))
    worst[0, 1] = -0.06
    ret[0, 20] = 0.05
    opened = np.ones((1, 126))
    total, _ = ftmo.run_funded(ret, worst, opened, np.ones_like(ret))
    assert total[0] == 0.0


def test_full_chain_and_ev_refund() -> None:
    t = 600
    ret = np.zeros((1, t))
    ret[0, 0] = 0.10  # pass phase 1 after 4 trading days
    ret[0, 10] = 0.05  # pass verification
    ret[0, 20] = 0.03  # funded profit
    opened = np.ones((1, t))
    o = ftmo.simulate(ret, ret.copy(), opened)
    assert o.pass1[0] and o.pass2[0] and o.any_payout[0]
    assert np.isclose(o.payout_total[0], 0.8 * 300.0)
    assert np.isclose(ftmo.ev_per_attempt(o, 170.0), 240.0)  # 240 - 170 + 170 refund


def test_stationary_bootstrap_block_lengths() -> None:
    rng = np.random.default_rng(0)
    idx = ftmo.stationary_bootstrap_idx(1000, 200, 500, 20.0, rng)
    breaks = (np.diff(idx, axis=1) != 1) & (np.diff(idx, axis=1) != -999)
    assert 15 < 1 / breaks.mean() < 25


def test_politis_white_iid_is_short() -> None:
    rng = np.random.default_rng(1)
    assert ftmo.politis_white_block(rng.standard_normal(2000)) < 5
