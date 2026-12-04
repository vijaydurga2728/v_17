"""Experiment A: wick vs reclaim sweep. SB-AM baseline, DEV period only (2018-2020 OOS stays sealed).

DEV = 2015-2017 + 2021-2024 (researcher-seen). Instruments: EURUSD, GBPUSD, US30, US100, US500, XAUUSD,
AM 10-11 window. Cleaned bars (ask<bid dropped). Writes out/sb_research/experiments/A_sweep/.
"""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))
from run_c22_silver_bullet import load_calendar_blackout_df, load_m1_symbol  # noqa: E402
from v17.setups.sb_am import engine as E  # noqa: E402

OUT = REPO / "out" / "sb_research" / "experiments" / "A_sweep"
INSTR = ["EURUSD", "GBPUSD", "USA30IDXUSD", "USATECHIDXUSD", "USA500IDXUSD", "XAUUSD"]
DEV = [("2015-01-01", "2017-12-31"), ("2021-01-01", "2024-12-31")]
ARMS = ["wick", "reclaim"]


def metrics(df: pd.DataFrame, n_days: int) -> dict:
    if df.empty:
        return {"n": 0, "win": 0.0, "avgW": 0.0, "avgL": 0.0, "PF": 0.0, "meanR": 0.0,
                "sumR": 0.0, "ddR": 0.0, "streak": 0, "tpd": 0.0}
    r = df.r.to_numpy()
    w, l = r[r > 0], r[r < 0]
    eq = np.r_[0.0, np.cumsum(r)]
    dd = float((np.maximum.accumulate(eq) - eq).max())
    s = c = 0
    for x in r:
        c = c + 1 if x < 0 else 0
        s = max(s, c)
    return {"n": len(r), "win": float(np.mean(r > 0)), "avgW": float(w.mean()) if len(w) else 0.0,
            "avgL": float(l.mean()) if len(l) else 0.0,
            "PF": float(w.sum() / -l.sum()) if len(l) else float("inf"),
            "meanR": float(r.mean()), "sumR": float(r.sum()), "ddR": dd, "streak": s,
            "tpd": len(r) / n_days}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cal = load_calendar_blackout_df()
    bars, bad = {}, {}
    for sym in INSTR:
        bars[sym], bad[sym] = E.load_clean(sym, load_m1_symbol)
    n_days = sum(len(pd.bdate_range(s, e)) for s, e in DEV)

    all_tr = []
    for arm in ARMS:
        for sym in INSTR:
            for s, e in DEV:
                t = E.run_slot_am(bars[sym], sym, s, e, cal, arm)
                if len(t):
                    all_tr.append(t)
    trades = pd.concat(all_tr, ignore_index=True) if all_tr else pd.DataFrame()
    trades.to_csv(OUT / "trades_dev.csv", index=False)

    summary = []
    for arm in ARMS:
        a = trades[trades.sweep_mode == arm]
        summary.append({"arm": arm, **metrics(a, n_days)})
    sdf = pd.DataFrame(summary)
    sdf.to_csv(OUT / "summary_dev.csv", index=False)

    perinst = []
    for arm in ARMS:
        for sym in INSTR:
            g = trades[(trades.sweep_mode == arm) & (trades.symbol == sym)]
            perinst.append({"arm": arm, "symbol": sym, "bad_bars_dropped": bad[sym], **metrics(g, n_days)})
    pd.DataFrame(perinst).to_csv(OUT / "per_instrument_dev.csv", index=False)

    print("=== Experiment A: sweep wick vs reclaim — DEV 2015-17 + 2021-24, AM, 6 instruments ===")
    print(f"bad bars dropped: {bad}")
    print(sdf.round(4).to_string(index=False))
    print("\nper instrument:")
    print(pd.DataFrame(perinst)[["arm", "symbol", "n", "win", "PF", "meanR", "sumR", "ddR"]].round(3).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
