"""Experiment B: same-candle vs separate displacement/MSS. DEV only; 2018-2020 OOS sealed."""
from __future__ import annotations
from pathlib import Path
import sys
import pandas as pd
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src")); sys.path.insert(0, str(REPO / "scripts"))
from run_c22_silver_bullet import load_calendar_blackout_df, load_m1_symbol  # noqa: E402
from v17.setups.sb_am import engine as E  # noqa: E402
import run_experiment_a as A  # reuse metrics  # noqa: E402

OUT = REPO / "out" / "sb_research" / "experiments" / "B_mss"
INSTR = A.INSTR; DEV = A.DEV
ARMS = [("wick", "same"), ("wick", "separate")]

def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cal = load_calendar_blackout_df()
    bars = {s: E.load_clean(s, load_m1_symbol)[0] for s in INSTR}
    n_days = sum(len(pd.bdate_range(s, e)) for s, e in DEV)
    tr = []
    for sw, mss in ARMS:
        for sym in INSTR:
            for s, e in DEV:
                t = E.run_slot_am(bars[sym], sym, s, e, cal, sw, mss)
                if len(t): tr.append(t)
    trades = pd.concat(tr, ignore_index=True)
    trades.to_csv(OUT / "trades_dev.csv", index=False)
    summ = [{"arm": f"{sw}/{mss}", **A.metrics(trades[(trades.sweep_mode==sw)&(trades.mss_mode==mss)], n_days)} for sw, mss in ARMS]
    pd.DataFrame(summ).to_csv(OUT / "summary_dev.csv", index=False)
    print("=== Experiment B: displacement/MSS same vs separate — DEV, AM, 6 instruments ===")
    print(pd.DataFrame(summ).round(4).to_string(index=False))
    print("\nper instrument (separate arm):")
    rows = [{"symbol": sym, **A.metrics(trades[(trades.mss_mode=="separate")&(trades.symbol==sym)], n_days)} for sym in INSTR]
    print(pd.DataFrame(rows)[["symbol","n","win","PF","meanR","sumR","ddR"]].round(3).to_string(index=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
