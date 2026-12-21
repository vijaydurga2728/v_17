"""Cycle 30 daily pairs trading: trades, cross-check against the independent script, gates.

Usage: python scripts/run_c30_pairs.py trades|compare|gates
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from v17.setups.c30_pairs import (  # noqa: E402
    BASE,
    STRESS,
    Costs,
    ftmo_simulation,
    load_pair,
    max_drawdown,
    profit_factor,
    run_pair,
)

OUT = REPO / "out" / "c30"
FX, IDX = REPO / "data" / "bars_d1_fxny", REPO / "data" / "bars_d1_ny17"
PAIRS = {
    "P1": (FX / "AUDUSD" / "d1.parquet", FX / "NZDUSD" / "d1.parquet", True),
    "P2": (FX / "EURUSD" / "d1.parquet", FX / "GBPUSD" / "d1.parquet", True),
    "P3": (IDX / "USA500IDXUSD" / "d1.parquet", IDX / "USA30IDXUSD" / "d1.parquet", False),
}
REPS, SEED = 10_000, 20261208


def run_all(costs: Costs) -> tuple[pd.DataFrame, pd.Series, dict[str, list[str]]]:
    trades, daily, skipped = [], [], {}
    for name, (a, b, fx) in PAIRS.items():
        t, d, s = run_pair(load_pair(a, b), name, costs, fx)
        trades += t
        daily.append(d)
        skipped[name] = s
    total = pd.concat(daily, axis=1).fillna(0.0).sum(axis=1).sort_index()
    return pd.DataFrame(trades), total, skipped


def trades() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for label, costs in (("base", BASE), ("stress", STRESS)):
        df, daily, skipped = run_all(costs)
        df.to_csv(OUT / f"trades_{label}.csv", index=False, float_format="%.17g")
        daily.rename("r").to_csv(OUT / f"daily_{label}.csv", index_label="day")
        print(label, len(df), "trades; skipped", skipped)


def compare() -> None:
    keys = ["pair", "period_start", "entry_day", "exit_day", "s", "reason", "nights"]
    ok = True
    for label in ("base", "stress"):
        mine = (
            pd.read_csv(OUT / f"trades_{label}.csv")
            .sort_values(["pair", "entry_day"])
            .reset_index(drop=True)
        )
        other = (
            pd.read_csv(OUT / f"check_trades_{label}.csv")
            .sort_values(["pair", "entry_day"])
            .reset_index(drop=True)
        )
        same_rows = len(mine) == len(other) and mine[keys].astype(str).equals(
            other[keys].astype(str)
        )
        diffs = {
            c: float(np.abs(mine[c] - other[c]).max()) if same_rows else None
            for c in ("sigma", "r", "r_reverse")
        }
        match = same_rows and all(v is not None and v < 1e-9 for v in diffs.values())
        ok &= match
        print(
            label,
            "rows",
            len(mine),
            len(other),
            "keys match",
            same_rows,
            "max abs diff",
            diffs,
            "MATCH" if match else "MISMATCH",
        )
    print("OVERALL", "MATCH" if ok else "MISMATCH")


def gates() -> None:
    base = pd.read_csv(OUT / "trades_base.csv")
    stress = pd.read_csv(OUT / "trades_stress.csv")
    daily = pd.read_csv(OUT / "daily_base.csv", parse_dates=["day"])
    r, rev = base["r"].to_numpy(), base["r_reverse"].to_numpy()

    rng = np.random.default_rng(SEED)
    pick = rng.integers(0, 2, size=(REPS, len(r))).astype(bool)
    null = np.where(pick, r, rev).mean(axis=1)
    p = (1 + int((null >= r.mean()).sum())) / (1 + REPS)

    d = daily["r"].to_numpy()
    passed, failed = ftmo_simulation(d, runs=REPS, seed=SEED)
    years = base.groupby(base["exit_day"].str[:4])["r"].sum()
    up = int(sum(years.get(str(y), 0.0) > 0 for y in range(2016, 2026)))
    pf, pf_s, dd = profit_factor(r), profit_factor(stress["r"].to_numpy()), max_drawdown(d)

    checks = {
        "G1 base PF >= 1.30": (pf, pf >= 1.30),
        "G2 trades >= 100": (len(r), len(r) >= 100),
        "G3 random-direction p <= 0.0017": (p, p <= 0.0017),
        "G4 base daily MTM max DD <= 28R": (dd, dd <= 28),
        "G5 stress PF >= 1.15": (pf_s, pf_s >= 1.15),
        "G6 positive full years >= 7 of 10": (up, up >= 7),
        "G7 pass >= 50% and breach <= 10%": ([passed, failed], passed >= 0.5 and failed <= 0.10),
    }

    def part(x: pd.DataFrame) -> dict:
        v = x["r"].to_numpy()
        if len(v) == 0:
            return {"n": 0}
        return {
            "n": len(v),
            "pf": profit_factor(v),
            "total_r": float(v.sum()),
            "mean_r": float(v.mean()),
            "win_rate": float((v > 0).mean()),
            "worst_r": float(v.min()),
            "best_r": float(v.max()),
            "longest_nights": int(x["nights"].max()),
        }

    report = {
        "gates": {k: {"value": v, "pass": bool(ok)} for k, (v, ok) in checks.items()},
        "all_pass": bool(all(ok for _, ok in checks.values())),
        "base": part(base),
        "stress": part(stress),
        "null_mean_r": float(null.mean()),
        "pairs": {n: part(base[base["pair"] == n]) for n in PAIRS},
        "years_total_r": {k: float(v) for k, v in years.items()},
        "partial_2026": part(base[base["exit_day"] >= "2026-01-01"]),
        "reasons": base["reason"].value_counts().to_dict(),
        "daily_days": len(d),
    }
    (OUT / "gates.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    {"trades": trades, "compare": compare, "gates": gates}[sys.argv[1]]()
