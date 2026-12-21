"""Independent cross-check of the c31 VIX term-structure filter daily return series.

Written from docs/superpowers/specs/2026-12-08-c31-vix-filter-prereg.md sections 1-3 and 8 only.
Uses pandas/numpy only; does not import v17. Writes per-day series, no performance summary.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
VIX_DIR = ROOT / "data" / "external" / "vix"
BARS_DIR = ROOT / "data" / "bars_d1_ny17"
OUT_DIR = ROOT / "out" / "c31"

SYMBOLS = ["USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD"]
COSTS = {"base": (1.0, 0.04), "stress": (2.0, 0.07)}
THRESHOLD = 1.00
START = pd.Timestamp("2015-01-01")
END = pd.Timestamp("2026-10-14")


def load_close(path: Path) -> pd.Series:
    df = pd.read_csv(path)
    df["DATE"] = pd.to_datetime(df["DATE"], format="%m/%d/%Y")
    df = df[df["CLOSE"] > 0]
    s = df.set_index("DATE")["CLOSE"].astype(float)
    if s.index.has_duplicates:
        raise ValueError(f"duplicate dates in {path}")
    return s.sort_index()


def load_ratio() -> pd.Series:
    vix = load_close(VIX_DIR / "VIX_History.csv")
    vix3m = load_close(VIX_DIR / "VIX3M_History.csv")
    both = pd.concat([vix.rename("vix"), vix3m.rename("vix3m")], axis=1, join="inner")
    return (both["vix"] / both["vix3m"]).sort_index()


def ratio_for_days(days: pd.DatetimeIndex, ratio: pd.Series) -> np.ndarray:
    """Latest ratio dated strictly before each bar day (NaN if none)."""
    rd = ratio.index.values
    idx = np.searchsorted(rd, days.values, side="left") - 1
    out = np.full(len(days), np.nan)
    ok = idx >= 0
    out[ok] = ratio.values[idx[ok]]
    return out


def daily_returns(p: np.ndarray, mid: np.ndarray, half_spread_frac: np.ndarray,
                  nights: np.ndarray, m: float, fin: float) -> np.ndarray:
    """r_t for t = 0..n-2 per spec section 8. p has length n-1."""
    n1 = len(p)
    r = np.empty(n1)
    prev = 0
    for t in range(n1):
        pt = int(p[t])
        val = 0.0
        if pt == 1:
            val = mid[t + 1] / mid[t] - 1.0 - fin * nights[t] / 365.0
        if pt == 1 and prev == 0:
            val -= m * half_spread_frac[t]
        elif pt == 0 and prev == 1:
            val -= m * half_spread_frac[t]
        r[t] = val
        prev = pt
    return r


def run_symbol(symbol: str, ratio: pd.Series) -> None:
    bars = pd.read_parquet(BARS_DIR / symbol / "d1.parquet", columns=["day", "bid_c", "ask_c"])
    bars["day"] = pd.to_datetime(bars["day"]).dt.normalize()
    bars = bars.sort_values("day").reset_index(drop=True)
    if bars["day"].duplicated().any():
        raise ValueError(f"duplicate bar days in {symbol}")
    bars = bars[(bars["day"] >= START) & (bars["day"] <= END)].reset_index(drop=True)

    days = pd.DatetimeIndex(bars["day"])
    rat = ratio_for_days(days, ratio)
    first = int(np.flatnonzero(~np.isnan(rat))[0])
    bars = bars.iloc[first:].reset_index(drop=True)
    rat = rat[first:]
    days = pd.DatetimeIndex(bars["day"])
    if np.isnan(rat).any():
        raise ValueError(f"missing ratio inside test window for {symbol}")

    bid = bars["bid_c"].to_numpy(float)
    ask = bars["ask_c"].to_numpy(float)
    mid = (bid + ask) / 2.0
    hs = (ask - bid) / 2.0 / mid
    nights = np.diff(days.values).astype("timedelta64[D]").astype(float)
    n = len(bars)

    p_filt = (rat[: n - 1] < THRESHOLD).astype(int)
    p_unf = np.ones(n - 1, dtype=int)
    switches = int(np.sum(np.diff(np.concatenate([[0], p_filt])) != 0))

    for label, (m, fin) in COSTS.items():
        rf = daily_returns(p_filt, mid, hs, nights, m, fin)
        ru = daily_returns(p_unf, mid, hs, nights, m, fin)
        out = pd.DataFrame({
            "day": days[1:].strftime("%Y-%m-%d"),
            "ratio_t": [repr(float(x)) for x in rat[: n - 1]],
            "p_t": p_filt,
            "r_filtered": [repr(float(x)) for x in rf],
            "r_unfiltered": [repr(float(x)) for x in ru],
        })
        path = OUT_DIR / f"check_daily_{symbol}_{label}.csv"
        out.to_csv(path, index=False)
        print(f"{path.relative_to(ROOT)} rows={len(out)} first_t={days[0].date()} "
              f"first_row_day={days[1].date()} last_row_day={days[-1].date()} "
              f"switches(incl. initial entry from p_-1=0)={switches}")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ratio = load_ratio()
    for sym in SYMBOLS:
        run_symbol(sym, ratio)


if __name__ == "__main__":
    main()
