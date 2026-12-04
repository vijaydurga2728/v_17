"""Cycle 22 backtest of every slot the live FTMO runner trades (11 slots).

Covers the 6 curated slots plus the 5 slots the live runner added without a
backtest (LDN GBPUSD, LDN EURUSD, OPEN_DRIVE US30/USTEC/US500).

Periods: DEV 2021-01-01..2024-12-31, HO 2025-01-01..data end.
Reports n, PF, mean R, win rate, max DD (R) and a one-sided bootstrap
p-value for mean R > 0 (10k resamples, seed 0).
"""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from run_c22_silver_bullet import compute_metrics, load_calendar_blackout_df, load_m1_symbol  # noqa: E402
from v17.setups import c22_silver_bullet as sb  # noqa: E402

PERIODS = {"DEV": ("2021-01-01", "2024-12-31"), "HO": ("2025-01-01", "2026-11-27")}
SLOTS: list[tuple[str, str, bool]] = [  # (window, c22 symbol, curated?)
    ("AM", "XAUUSD", True),
    ("AM", "EURUSD", True),
    ("PM", "USA30IDXUSD", True),
    ("PM", "USA500IDXUSD", True),
    ("PM", "USATECHIDXUSD", True),
    ("PM", "EURUSD", True),
    ("LDN", "EURUSD", False),
    ("LDN", "GBPUSD", False),
    ("OPEN_DRIVE", "USA30IDXUSD", False),
    ("OPEN_DRIVE", "USATECHIDXUSD", False),
    ("OPEN_DRIVE", "USA500IDXUSD", False),
]


def boot_p(r: np.ndarray, n_boot: int = 10_000) -> float:
    if len(r) < 2:
        return float("nan")
    rng = np.random.default_rng(0)
    means = rng.choice(r - r.mean(), size=(n_boot, len(r)), replace=True).mean(axis=1)
    return float((means >= r.mean()).mean())


def main() -> int:
    cal_df = load_calendar_blackout_df()
    bars: dict[str, sb.Bars] = {}
    rows = []
    all_trades = []
    for win, sym, curated in SLOTS:
        if sym not in bars:
            bars[sym] = sb.prepare(load_m1_symbol(sym))
        b = bars[sym]
        data_end = pd.to_datetime(b.ts[-1], unit="ns", utc=True).date()
        for per, (s, e) in PERIODS.items():
            t = sb.run_slot_c22(b, sym, win, s, e, cal_df)
            m = compute_metrics(t)
            r = t["r"].to_numpy(np.float64) if not t.empty else np.array([])
            if not t.empty:
                t["period"] = per
                all_trades.append(t)
            rows.append({
                "slot": f"{win} {sym}", "curated": curated, "period": per, "data_end": data_end,
                "n": m["n"], "pf": round(m["pf"], 2), "mean_r": round(m["mean_r"], 3),
                "win": round(m["win_rate"], 2), "dd_r": round(m["max_dd_r"], 1),
                "p_boot": round(boot_p(r), 3),
            })
            print(rows[-1], flush=True)
    out = pd.DataFrame(rows)
    out_dir = REPO / "out" / "c22"
    out.to_csv(out_dir / "live_slots_summary.csv", index=False)
    if all_trades:
        pd.concat(all_trades, ignore_index=True).to_csv(out_dir / "live_slots_trades.csv", index=False)
    print("\n" + out.to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
