"""Independent cross-check implementation of the c30 pairs spec.

Spec: docs/superpowers/specs/2026-12-08-c30-pairs-prereg.md (sections 1-5, 10; section 10 wins).
Uses only pandas/numpy. Writes per-trade CSVs for trade-by-trade comparison; no performance summary.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out" / "c30"

PAIRS = {
    "P1": ("data/bars_d1_fxny/AUDUSD/d1.parquet", "data/bars_d1_fxny/NZDUSD/d1.parquet", True),
    "P2": ("data/bars_d1_fxny/EURUSD/d1.parquet", "data/bars_d1_fxny/GBPUSD/d1.parquet", True),
    "P3": ("data/bars_d1_ny17/USA500IDXUSD/d1.parquet", "data/bars_d1_ny17/USA30IDXUSD/d1.parquet", False),
}

COSTS = {
    "base": {"m": 1.0, "comm": 0.6e-4, "swap": 1.0e-4},
    "stress": {"m": 2.0, "comm": 1.2e-4, "swap": 3.0e-4},
}

TRADE_START = pd.Timestamp("2016-01-01")
MIN_FORMATION_ROWS = 200


def load_pair(path_a: str, path_b: str) -> pd.DataFrame:
    a = pd.read_parquet(ROOT / path_a, columns=["day", "bid_c", "ask_c"])
    b = pd.read_parquet(ROOT / path_b, columns=["day", "bid_c", "ask_c"])
    df = a.merge(b, on="day", how="inner", suffixes=("_a", "_b"))
    df = df.sort_values("day").reset_index(drop=True)
    df["mid_a"] = (df["bid_c_a"] + df["ask_c_a"]) / 2.0
    df["mid_b"] = (df["bid_c_b"] + df["ask_c_b"]) / 2.0
    return df


def period_starts(last_day: pd.Timestamp) -> list[pd.Timestamp]:
    starts = []
    t = TRADE_START
    while t <= last_day:
        starts.append(t)
        t = t + pd.DateOffset(months=6)
    return starts


def leg_prices(bid: float, ask: float, m: float) -> tuple[float, float]:
    mid = (bid + ask) / 2.0
    half = (ask - bid) / 2.0
    return mid - m * half, mid + m * half  # bid', ask'


def trade_r(rows: pd.DataFrame, e: int, x: int, s: int, sigma: float, cost: dict, fx: bool) -> float:
    """R for a trade filled at row e (entry) and row x (exit) with direction s."""
    m = cost["m"]
    comm = cost["comm"] if fx else 0.0
    swap = cost["swap"]
    re, rx = rows.iloc[e], rows.iloc[x]
    bid_a_e, ask_a_e = leg_prices(re["bid_c_a"], re["ask_c_a"], m)
    bid_b_e, ask_b_e = leg_prices(re["bid_c_b"], re["ask_c_b"], m)
    bid_a_x, ask_a_x = leg_prices(rx["bid_c_a"], rx["ask_c_a"], m)
    bid_b_x, ask_b_x = leg_prices(rx["bid_c_b"], rx["ask_c_b"], m)
    if s == 1:  # short A, long B
        long_ret = bid_b_x / ask_b_e - 1.0
        short_ret = 1.0 - ask_a_x / bid_a_e
    else:  # long A, short B
        long_ret = bid_a_x / ask_a_e - 1.0
        short_ret = 1.0 - ask_b_x / bid_b_e
    nights = (rx["day"] - re["day"]).days
    return (long_ret + short_ret - 2.0 * comm - 2.0 * swap * nights) / (2.0 * sigma)


def run_pair(name: str, df: pd.DataFrame, fx: bool) -> tuple[list[dict], list[dict]]:
    trades: list[dict] = []
    skipped: list[dict] = []
    last_day = df["day"].iloc[-1]
    for start in period_starts(last_day):
        end = start + pd.DateOffset(months=6)
        f_start = start - pd.DateOffset(months=12)
        form = df[(df["day"] >= f_start) & (df["day"] < start)]
        if len(form) < MIN_FORMATION_ROWS:
            skipped.append({"pair": name, "period_start": start.strftime("%Y-%m-%d"), "formation_rows": len(form)})
            continue
        d_form = form["mid_a"] / form["mid_a"].iloc[0] - form["mid_b"] / form["mid_b"].iloc[0]
        sigma = float(np.std(d_form.to_numpy(), ddof=1))

        tr = df[(df["day"] >= start) & (df["day"] < end)].reset_index(drop=True)
        n = len(tr)
        if n == 0:
            continue
        d = (tr["mid_a"] / tr["mid_a"].iloc[0] - tr["mid_b"] / tr["mid_b"].iloc[0]).to_numpy()

        i = 0
        while i <= n - 3:  # entry needs i + 1 <= n - 2
            if abs(d[i]) >= 2.0 * sigma:
                s = 1 if d[i] > 0 else -1
                e = i + 1
                x = n - 1
                reason = "period"
                for k in range(e, n):
                    if d[k] * s <= 0:
                        if k < n - 1:
                            x = k + 1
                            reason = "converge"
                        break
                rec = {
                    "pair": name,
                    "period_start": start.strftime("%Y-%m-%d"),
                    "entry_day": tr["day"].iloc[e].strftime("%Y-%m-%d"),
                    "exit_day": tr["day"].iloc[x].strftime("%Y-%m-%d"),
                    "s": s,
                    "sigma": sigma,
                    "reason": reason,
                    "nights": int((tr["day"].iloc[x] - tr["day"].iloc[e]).days),
                    "_tr": tr,
                    "_e": e,
                    "_x": x,
                    "_fx": fx,
                }
                trades.append(rec)
                if reason == "period":
                    break
                i = x  # next entry signal may be on the exit fill row
            else:
                i += 1
    return trades, skipped


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    all_trades: list[dict] = []
    all_skipped: list[dict] = []
    for name, (pa, pb, fx) in PAIRS.items():
        df = load_pair(pa, pb)
        t, sk = run_pair(name, df, fx)
        all_trades.extend(t)
        all_skipped.extend(sk)

    for label, cost in COSTS.items():
        rows = []
        for t in all_trades:
            r = trade_r(t["_tr"], t["_e"], t["_x"], t["s"], t["sigma"], cost, t["_fx"])
            r_rev = trade_r(t["_tr"], t["_e"], t["_x"], -t["s"], t["sigma"], cost, t["_fx"])
            rows.append({
                "pair": t["pair"],
                "period_start": t["period_start"],
                "entry_day": t["entry_day"],
                "exit_day": t["exit_day"],
                "s": t["s"],
                "sigma": repr(float(t["sigma"])),
                "reason": t["reason"],
                "nights": t["nights"],
                "r": repr(float(r)),
                "r_reverse": repr(float(r_rev)),
            })
        out = pd.DataFrame(rows).sort_values(["pair", "entry_day"], kind="stable")
        out.to_csv(OUT / f"check_trades_{label}.csv", index=False)
        print(label, out.groupby("pair").size().to_dict())

    pd.DataFrame(all_skipped, columns=["pair", "period_start", "formation_rows"]).to_csv(
        OUT / "check_skipped.csv", index=False
    )
    print("skipped", len(all_skipped))


if __name__ == "__main__":
    main()
