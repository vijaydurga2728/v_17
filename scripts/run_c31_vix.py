"""Cycle 31 VIX filter: daily series, cross-check against the independent script, gates.

Usage: python scripts/run_c31_vix.py series|compare|gates
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from v17.setups.c30_pairs import ftmo_simulation  # noqa: E402
from v17.setups.c31_vix import (  # noqa: E402
    BASE,
    STRESS,
    circular_null,
    daily_returns,
    filtered_positions,
    flat_episodes,
    load_series,
    max_drawdown,
    sharpe,
    year_returns,
)

OUT = REPO / "out" / "c31"
VIX = REPO / "data" / "external" / "vix"
SYMBOLS = ("USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD")
PRIMARY = "USA500IDXUSD"
COSTS = {"base": BASE, "stress": STRESS}
L, REPS, SEED = 1.0, 10_000, 20261208


def bars(symbol: str) -> Path:
    return REPO / "data" / "bars_d1_ny17" / symbol / "d1.parquet"


def series() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for sym in SYMBOLS:
        s = load_series(bars(sym), VIX)
        p = filtered_positions(s)
        for label, costs in COSTS.items():
            df = pd.DataFrame(
                {
                    "day": pd.to_datetime(s.days[1:]).strftime("%Y-%m-%d"),
                    "ratio_t": s.ratio[:-1],
                    "p_t": p,
                    "r_filtered": daily_returns(s, p, costs),
                    "r_unfiltered": daily_returns(s, np.ones_like(p), costs),
                }
            )
            df.to_csv(OUT / f"daily_{sym}_{label}.csv", index=False, float_format="%.17g")
        switches = int(np.abs(np.diff(p)).sum())
        print(sym, len(p), "rows", s.days[0], s.days[-1], "switches", switches)


def compare() -> None:
    ok = True
    for sym in SYMBOLS:
        for label in COSTS:
            a = pd.read_csv(OUT / f"daily_{sym}_{label}.csv")
            b = pd.read_csv(OUT / f"check_daily_{sym}_{label}.csv")
            same = len(a) == len(b) and a["day"].equals(b["day"]) and a["p_t"].equals(b["p_t"])
            diff = {
                c: float(np.abs(a[c] - b[c]).max()) if same else None
                for c in ("ratio_t", "r_filtered", "r_unfiltered")
            }
            match = same and all(v is not None and v <= 1e-12 for v in diff.values())
            ok &= match
            print(
                sym, label, len(a), len(b), "days+p", same, diff, "MATCH" if match else "MISMATCH"
            )
    print("OVERALL", "MATCH" if ok else "MISMATCH")


def stats(r: np.ndarray, years: pd.Series) -> dict[str, object]:
    return {
        "sharpe": sharpe(r),
        "total_return": float(r.sum() * L),
        "max_dd": max_drawdown(r * L),
        "years_nonneg_2015_2025": int(sum(years.get(y, 0.0) >= 0 for y in range(2015, 2026))),
    }


def gates() -> None:
    s = load_series(bars(PRIMARY), VIX)
    p = filtered_positions(s)
    one = np.ones_like(p)
    rf, ru = daily_returns(s, p, BASE), daily_returns(s, one, BASE)
    rf_s, ru_s = daily_returns(s, p, STRESS), daily_returns(s, one, STRESS)
    null = circular_null(s, p, BASE)
    sh = sharpe(rf)
    p_val = (1 + int((null >= sh).sum())) / (len(p))
    yf, yu = year_returns(s, rf), year_returns(s, ru)
    episodes = flat_episodes(p)
    dd_f, dd_u = max_drawdown(rf * L), max_drawdown(ru * L)
    sh_fs, sh_us = sharpe(rf_s), sharpe(ru_s)
    years_ok = int(sum(yf.get(y, 0.0) >= 0 for y in range(2015, 2026)))
    passed, failed = ftmo_simulation(rf, runs=REPS, seed=SEED, risk=L)
    checks = {
        "G0 flat episodes >= 20": (episodes, episodes >= 20),
        "G1 circular-shift p <= 0.0016": (p_val, p_val <= 0.0016),
        "G2 filtered DD <= 0.6 x unfiltered DD": ([dd_f, dd_u], dd_f <= 0.6 * dd_u),
        "G3 stress Sharpe >= unfiltered and >= 0.30": (
            [sh_fs, sh_us],
            sh_fs >= sh_us and sh_fs >= 0.30,
        ),
        "G4 non-negative years >= 8 of 11": (years_ok, years_ok >= 8),
        "G5 FTMO pass >= 50% and breach <= 10%": (
            [passed, failed],
            passed >= 0.5 and failed <= 0.10,
        ),
    }
    report: dict[str, object] = {
        "gates": {k: {"value": v, "pass": bool(ok)} for k, (v, ok) in checks.items()},
        "all_pass": bool(all(ok for _, ok in checks.values())),
        "test_days": [str(s.days[0]), str(s.days[-1])],
        "intervals": len(p),
        "days_in_market": int(p.sum()),
        "switches": int(np.abs(np.diff(np.concatenate([[0], p]))).sum()),
        "null_sharpe_median": float(np.median(null)),
        "filtered_base": stats(rf, yf),
        "unfiltered_base": stats(ru, yu),
        "filtered_stress": stats(rf_s, year_returns(s, rf_s)),
        "unfiltered_stress": stats(ru_s, year_returns(s, ru_s)),
        "years_filtered": {int(k): float(v) for k, v in yf.items()},
        "years_unfiltered": {int(k): float(v) for k, v in yu.items()},
        "unfiltered_ftmo": ftmo_simulation(ru, runs=REPS, seed=SEED, risk=L),
        "filtered_ftmo_L": {
            str(x): ftmo_simulation(rf, runs=REPS, seed=SEED, risk=x) for x in (0.5, 2.0)
        },
    }
    others = {}
    for sym in SYMBOLS[1:]:
        o = load_series(bars(sym), VIX)
        po = filtered_positions(o)
        rfo, ruo = daily_returns(o, po, BASE), daily_returns(o, np.ones_like(po), BASE)
        others[sym] = {
            "filtered": stats(rfo, year_returns(o, rfo)),
            "unfiltered": stats(ruo, year_returns(o, ruo)),
        }
    report["report_only_other_indices"] = others
    (OUT / "gates.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    {"series": series, "compare": compare, "gates": gates}[sys.argv[1]]()
