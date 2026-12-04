"""Cycle 28 FTMO 2-Step simulator on daily records (PREREG §0, §6, §7).

A record day = (ret, worst, best, opened, bal_ratio): close-to-close equity return, worst-case intraday equity
return vs start-of-day equity, best case, whether a position was opened that day, and start-of-day balance /
start-of-day equity (1.0 in the bootstrap). Paths are simulated in parallel (axis 0 = path, axis 1 = day).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

INITIAL = 10_000.0
DAILY_LOSS = 500.0
MAX_LOSS_FLOOR = 9_000.0
MIN_DAYS = 4
PHASE_CAP = 252
FUNDED_DAYS = 126
SPLIT = 0.80
MIN_REWARD = 20.0
REWARD_EVERY = 14


@dataclass
class Outcome:
    pass1: np.ndarray  # bool per path
    pass2: np.ndarray
    breach_before_pass: np.ndarray
    days_to_pass: np.ndarray  # days to pass both phases (nan if not)
    payout_total: np.ndarray  # funded 6 months
    payout_3m: np.ndarray  # >= 1 payout within 63 funded days
    any_payout: np.ndarray


def run_phase(ret: np.ndarray, worst: np.ndarray, opened: np.ndarray, bal_ratio: np.ndarray, target: float,
              *, worst_case: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """One challenge phase. Returns (passed, breached, day index where it ended; -1 if still running)."""
    n, t = ret.shape
    eq = np.full(n, INITIAL)
    days = np.zeros(n, dtype=int)
    alive = np.ones(n, dtype=bool)
    passed = np.zeros(n, dtype=bool)
    breached = np.zeros(n, dtype=bool)
    end = np.full(n, -1)
    for k in range(min(t, PHASE_CAP)):
        sod = eq.copy()
        floor = sod * bal_ratio[:, k] - DAILY_LOSS
        low = sod * (1 + (worst[:, k] if worst_case else ret[:, k]))
        eq = np.where(alive, sod * (1 + ret[:, k]), eq)
        days = days + (alive & (opened[:, k] > 0))
        br = alive & ((low < floor) | (low < MAX_LOSS_FLOOR))
        breached |= br
        end = np.where(br, k, end)
        alive &= ~br
        ok = alive & (eq >= INITIAL + target) & (days >= MIN_DAYS)
        passed |= ok
        end = np.where(ok, k, end)
        alive &= ~ok
    return passed, breached, end


def run_funded(ret: np.ndarray, worst: np.ndarray, opened: np.ndarray, bal_ratio: np.ndarray,
               *, worst_case: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """Funded stage, FUNDED_DAYS long. Returns (total payout, payout within the first 63 days)."""
    n, t = ret.shape
    eq = np.full(n, INITIAL)
    alive = np.ones(n, dtype=bool)
    first_trade = np.full(n, -1)
    last_reward = np.full(n, -1)
    total = np.zeros(n)
    early = np.zeros(n)
    for k in range(min(t, FUNDED_DAYS)):
        sod = eq.copy()
        floor = sod * bal_ratio[:, k] - DAILY_LOSS
        low = sod * (1 + (worst[:, k] if worst_case else ret[:, k]))
        eq = np.where(alive, sod * (1 + ret[:, k]), eq)
        alive &= ~((low < floor) | (low < MAX_LOSS_FLOOR))
        first_trade = np.where((first_trade < 0) & alive & (opened[:, k] > 0), k, first_trade)
        due = alive & (first_trade >= 0) & (k - first_trade >= REWARD_EVERY) & (
            (last_reward < 0) | (k - last_reward >= REWARD_EVERY))
        profit = eq - INITIAL
        pay = due & (profit >= MIN_REWARD)
        amount = np.where(pay, SPLIT * profit, 0.0)
        total += amount
        early += np.where(k < 63, amount, 0.0)
        eq = np.where(pay, INITIAL, eq)
        last_reward = np.where(pay, k, last_reward)
    return total, early


def simulate(ret: np.ndarray, worst: np.ndarray, opened: np.ndarray, bal_ratio: np.ndarray | None = None,
             *, worst_case: bool = True) -> Outcome:
    """Phase 1 -> Verification -> funded, consuming each path's days in sequence."""
    n, t = ret.shape
    br = np.ones_like(ret) if bal_ratio is None else bal_ratio
    p1, b1, e1 = run_phase(ret, worst, opened, br, 1_000.0, worst_case=worst_case)
    # Verification starts the day after Phase 1 ends
    idx2 = np.clip(e1 + 1, 0, t - 1)[:, None] + np.arange(PHASE_CAP)[None, :]
    idx2 = np.clip(idx2, 0, t - 1)
    take = lambda a, idx: np.take_along_axis(a, idx, axis=1)  # noqa: E731
    p2, b2, e2 = run_phase(take(ret, idx2), take(worst, idx2), take(opened, idx2), take(br, idx2), 500.0,
                           worst_case=worst_case)
    p2 &= p1
    b2 &= p1
    idx3 = np.clip(e1 + 1 + e2 + 1, 0, t - 1)[:, None] + np.arange(FUNDED_DAYS)[None, :]
    idx3 = np.clip(idx3, 0, t - 1)
    tot, early = run_funded(take(ret, idx3), take(worst, idx3), take(opened, idx3), take(br, idx3),
                            worst_case=worst_case)
    tot = np.where(p2, tot, 0.0)
    early = np.where(p2, early, 0.0)
    days = np.where(p2, e1 + 1 + e2 + 1, np.nan)
    return Outcome(p1, p2, (b1 | b2) & ~p2, days, tot, early > 0, tot > 0)


def ev_per_attempt(o: Outcome, fee: float) -> float:
    """E[payout] - fee + E[refund]; the fee is refunded with the first reward (2-Step)."""
    return float(o.payout_total.mean() - fee + fee * o.any_payout.mean())


def breakeven_fee(o: Outcome) -> float:
    p = float(o.any_payout.mean())
    return float(o.payout_total.mean() / (1 - p)) if p < 1 else float("inf")


def stationary_bootstrap_idx(n_obs: int, n_paths: int, length: int, mean_block: float,
                             rng: np.random.Generator) -> np.ndarray:
    """Politis-Romano stationary bootstrap indices (wrap-around), shape (n_paths, length)."""
    idx = np.empty((n_paths, length), dtype=int)
    idx[:, 0] = rng.integers(0, n_obs, n_paths)
    new_block = rng.random((n_paths, length)) < 1.0 / mean_block
    starts = rng.integers(0, n_obs, (n_paths, length))
    for k in range(1, length):
        idx[:, k] = np.where(new_block[:, k], starts[:, k], (idx[:, k - 1] + 1) % n_obs)
    return idx


def politis_white_block(x: np.ndarray) -> float:
    """Politis & White (2004) automatic block length for the stationary bootstrap, with the
    Patton-Politis-White (2009) correction. Returns b_SB."""
    x = np.asarray(x, float) - np.mean(x)
    n = len(x)
    kn = max(5, int(np.ceil(np.log10(n))))
    mmax = int(np.ceil(np.sqrt(n))) + kn
    c = 2.0 * np.sqrt(np.log10(n) / n)
    acov = np.array([np.dot(x[: n - k], x[k:]) / n for k in range(mmax + 1)])
    rho = acov / acov[0]
    m_hat = mmax
    for m in range(1, mmax - kn + 1):
        if np.all(np.abs(rho[m: m + kn]) < c):
            m_hat = m - 1
            break
    m_hat = max(m_hat, 1)
    big_m = min(2 * m_hat, mmax)
    k = np.arange(-big_m, big_m + 1)
    lam = np.where(np.abs(k / big_m) <= 0.5, 1.0, 2.0 * (1 - np.abs(k / big_m)))
    lam = np.clip(lam, 0.0, 1.0)
    r = acov[np.abs(k)]
    g = np.sum(lam * np.abs(k) * r)
    d_sb = 2.0 * np.sum(lam * r) ** 2
    return float((2.0 * g**2 / d_sb) ** (1 / 3) * n ** (1 / 3)) if d_sb > 0 else 1.0
