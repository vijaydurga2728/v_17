"""Cycle 29 single run. Step 'trades' writes trade lists only; step 'gates' evaluates the frozen gates."""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from v17.setups.c29_dax import (  # noqa: E402
    MIN_RANGE_BARS, RANGE_END, RANGE_START, fix_broker_time, ftmo_simulation, make_day, max_drawdown,
    profit_factor, random_entry_table, simulate,
)

OUT = REPO / "out" / "c29"
COSTS = {"base": (1.0, 1.0), "stress": (2.0, 2.0)}  # (spread floor, slippage) points
REPS, SEED = 10_000, 29


def load_days() -> tuple[list[tuple[str, pd.DataFrame]], int]:
    files = sorted(glob.glob(str(REPO / "data" / "bars_m1_paired" / "DE40" / "*" / "*.parquet")))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    berlin = fix_broker_time(pd.to_datetime(df["ts_utc"], unit="ns", utc=True)).dt.tz_convert("Europe/Berlin")
    df["minute"] = berlin.dt.hour * 60 + berlin.dt.minute
    df["date"] = berlin.dt.strftime("%Y-%m-%d")
    df["weekday"] = berlin.dt.weekday
    df = df.iloc[np.argsort(berlin.to_numpy(), kind="stable")]
    days, skipped = [], 0
    for date, day in df[df["weekday"] < 5].groupby("date", sort=True):
        n = int(((day["minute"] >= RANGE_START) & (day["minute"] < RANGE_END)).sum())
        if n < MIN_RANGE_BARS:
            skipped += 1
            continue
        days.append((str(date), day))
    return days, skipped


def hhmm(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


def write_trades() -> None:
    days, skipped = load_days()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (floor, slip) in COSTS.items():
        rows = []
        for date, df in days:
            t = simulate(make_day(df, floor), slip)
            if t is not None:
                rows.append({"date": date, "side": t.side, "entry_time": hhmm(t.entry_min), "entry": t.entry,
                             "exit_time": hhmm(t.exit_min), "exit": t.exit, "reason": t.reason, "r": t.r})
        pd.DataFrame(rows).to_csv(OUT / f"trades_{name}.csv", index=False)
        print(f"{name}: eligible days {len(days)}, skipped weekdays {skipped}, trades {len(rows)}")


def gates() -> None:
    days, skipped = load_days()
    floor, slip = COSTS["base"]
    base = pd.read_csv(OUT / "trades_base.csv")
    stress = pd.read_csv(OUT / "trades_stress.csv")
    r = base["r"].to_numpy()

    traded = set(base["date"])
    tables = [random_entry_table(make_day(df, floor), slip) for date, df in days if date in traded]
    rng = np.random.default_rng(SEED)
    total = np.zeros(REPS)
    for table in tables:
        total += table[rng.integers(0, len(table), REPS), rng.integers(0, 2, REPS)]
    null = total / len(tables)
    p = (1 + int((null >= r.mean()).sum())) / (1 + REPS)

    by_date = dict(zip(base["date"], base["r"]))
    daily = np.array([by_date.get(date, 0.0) for date, _ in days])
    passed, failed = ftmo_simulation(daily, runs=REPS, seed=SEED)
    years = base.groupby(base["date"].str[:4])["r"].sum()
    full_years_up = int(sum(years.get(str(y), 0.0) > 0 for y in range(2021, 2026)))

    pf, pf_s, dd = profit_factor(r), profit_factor(stress["r"].to_numpy()), max_drawdown(r)
    checks = {
        "G1 base PF >= 1.30": (pf, pf >= 1.30),
        "G2 trades >= 200": (len(r), len(r) >= 200),
        "G3 random-entry p <= 0.002": (p, p <= 0.002),
        "G4 base max DD <= 28R": (dd, dd <= 28),
        "G5 stress PF >= 1.15": (pf_s, pf_s >= 1.15),
        "G6 positive full years >= 4 of 5": (full_years_up, full_years_up >= 4),
        "G7 pass >= 50% and breach <= 10%": ([passed, failed], passed >= 0.5 and failed <= 0.10),
    }

    def part(x: pd.DataFrame) -> dict:
        v = x["r"].to_numpy()
        return {"n": len(v), "pf": profit_factor(v), "total_r": float(v.sum()), "mean_r": float(v.mean()),
                "win_rate": float((v > 0).mean())}

    report = {
        "gates": {k: {"value": v, "pass": bool(ok)} for k, (v, ok) in checks.items()},
        "all_pass": bool(all(ok for _, ok in checks.values())),
        "base": part(base), "stress": part(stress), "null_mean_r": float(null.mean()),
        "eligible_days": len(days), "skipped_weekdays": skipped,
        "years_total_r": {k: float(v) for k, v in years.items()},
        "after_publication": part(base[base["date"] >= "2026-06-10"]),
        "long": part(base[base["side"] == "long"]), "short": part(base[base["side"] == "short"]),
        "reasons": base["reason"].value_counts().to_dict(),
    }
    (OUT / "gates.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    {"trades": write_trades, "gates": gates}[sys.argv[1]]()
