"""How much edge does an FTMO 2-step $10k attempt need? Monte Carlo over a simple trade model.

Trade model: one trade per trading day; win +b R with probability p, else -1 R.
Expectancy E = p x (b + 1) - 1 (R per trade, after costs). PF = p x b / (1 - p).

Rules modelled (third-party sources, not verified on ftmo.com; see docs/research/2026-12-08-ftmo-edge-maths.md):
challenge +10% then verification +5%; 5% daily loss and 10% total loss from the starting balance;
no time limit (each phase capped at MAX_PHASE_DAYS, a capped phase counts as failed);
funded: 80% of profit paid every 10 trading days (14 calendar days), balance reset to start after a payout;
challenge fee refunded with the first payout; funded horizon FUNDED_DAYS trading days.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "out" / "ftmo_math"
ACCOUNT = 10_000.0
SPLIT = 0.80
PAYOUT_EVERY = 10
MAX_PHASE_DAYS = 504  # 2 years
FUNDED_DAYS = 252  # 1 year funded
PATHS = 20_000
SEED = 20261208


def phase(rng: np.random.Generator, p: float, b: float, risk: float, target: float) -> np.ndarray:
    """True where the path reaches +target before -10% (daily limit never binds at 1 trade <= 5%)."""
    eq = np.zeros(PATHS)
    done = np.zeros(PATHS, dtype=bool)
    win = np.zeros(PATHS, dtype=bool)
    for _ in range(MAX_PHASE_DAYS):
        step = np.where(rng.random(PATHS) < p, b * risk, -risk)
        eq = np.where(done, eq, eq + step)
        hit_up = ~done & (eq >= target - 1e-12)
        hit_dn = ~done & (eq <= -0.10 + 1e-12)
        win |= hit_up
        done |= hit_up | hit_dn
        if done.all():
            break
    return win


def funded(rng: np.random.Generator, p: float, b: float, risk: float) -> tuple[np.ndarray, np.ndarray]:
    """Dollars paid to the trader over FUNDED_DAYS, and whether any payout happened."""
    eq = np.zeros(PATHS)
    alive = np.ones(PATHS, dtype=bool)
    paid = np.zeros(PATHS)
    for day in range(1, FUNDED_DAYS + 1):
        step = np.where(rng.random(PATHS) < p, b * risk, -risk)
        eq = np.where(alive, eq + step, eq)
        alive &= eq > -0.10 + 1e-12
        if day % PAYOUT_EVERY == 0:
            pay = alive & (eq > 0)
            paid += np.where(pay, SPLIT * eq * ACCOUNT, 0.0)
            eq = np.where(pay, 0.0, eq)
    return paid, paid > 0


def evaluate(e: float, b: float, risk: float, fee: float) -> dict[str, float]:
    p = (1 + e) / (b + 1)
    rng = np.random.default_rng(SEED)
    passed = phase(rng, p, b, risk, 0.10)
    passed &= phase(rng, p, b, risk, 0.05)
    paid, any_pay = funded(rng, p, b, risk)
    paid = np.where(passed, paid, 0.0)
    any_pay &= passed
    value = paid + np.where(any_pay, fee, 0.0) - fee
    return {
        "E": e,
        "PF": p * b / (1 - p),
        "win_rate": p,
        "p_pass_both": float(passed.mean()),
        "p_any_payout_1y": float(any_pay.mean()),
        "ev_per_attempt": float(value.mean()),
        "median_value": float(np.median(value)),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    grid = [round(x, 3) for x in (-0.05, 0.0, 0.025, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5)]
    rows = []
    for b in (1.0, 2.0):
        for risk in (0.0025, 0.005, 0.01):
            for fee in (100.0, 155.0):
                for e in grid:
                    r = evaluate(e, b, risk, fee) | {"b": b, "risk": risk, "fee": fee}
                    rows.append(r)
    (OUT / "grid.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    for b in (1.0, 2.0):
        for risk in (0.0025, 0.005, 0.01):
            print(f"\nb={b} risk={risk:.2%} fee=155")
            print("   E     PF   win   pass  payout1y   EV$   median$")
            for r in rows:
                if r["b"] == b and r["risk"] == risk and r["fee"] == 155.0:
                    print(
                        f"{r['E']:6.3f} {r['PF']:5.2f} {r['win_rate']:.2f} {r['p_pass_both']:6.1%}"
                        f" {r['p_any_payout_1y']:8.1%} {r['ev_per_attempt']:7.0f} {r['median_value']:7.0f}"
                    )


if __name__ == "__main__":
    main()
