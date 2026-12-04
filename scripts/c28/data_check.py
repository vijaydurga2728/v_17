"""Cycle 28 Phase 0b: data check for every series the D1 sleeves need. Read-only.

For each symbol: source, first/last M1 bar, NY-17:00 trading days present vs expected weekdays, longest gap,
share of repeated (filler) M1 bars overnight (20:00-02:00 NY) and in-session, median spread at 18:30 NY.
Also: FRED 3-month interbank rates (monthly) coverage, and swap markups implied by current broker quotes.

Usage (worktree root): python scripts/c28/data_check.py
Writes out/c28/data_check.csv and out/c28/swap_markup.csv; prints both.
"""

from __future__ import annotations

import glob
import io
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path("C:/personal/v_17")
SB6 = ROOT / ".worktrees/sb-6-engine-gate/data/bars"
PAIRED = ROOT / "data/bars_m1_paired"
OUT = Path("out/c28")
COLS = ["ts_utc", "bid_o", "bid_h", "bid_l", "bid_c", "ask_c"]
SYMBOLS = {
    "EURUSD": SB6 / "EURUSD", "GBPUSD": SB6 / "GBPUSD", "USDJPY": SB6 / "USDJPY",
    "AUDUSD": SB6 / "AUDUSD", "NZDUSD": SB6 / "NZDUSD", "USDCAD": SB6 / "USDCAD",
    "USDCHF": SB6 / "USDCHF", "EURGBP": SB6 / "EURGBP",
    "NAS100": SB6 / "USATECHIDXUSD", "SPX500": PAIRED / "USA500IDXUSD", "US30": PAIRED / "USA30IDXUSD",
    "WTI": PAIRED / "LIGHTCMDUSD", "XAUUSD": PAIRED / "XAUUSD", "DE40": PAIRED / "DE40",
}
FRED = {
    "USD": "IR3TIB01USM156N", "EUR": "IR3TIB01EZM156N", "GBP": "IR3TIB01GBM156N", "JPY": "IR3TIB01JPM156N",
    "AUD": "IR3TIB01AUM156N", "NZD": "IR3TIB01NZM156N", "CAD": "IR3TIB01CAM156N", "CHF": "IR3TIB01CHM156N",
}
# Current IC Markets demo quotes (read 2026-12-03 via MT5 symbol_info; FTMO quotes not reachable).
# FX swap_mode=1 (points per lot per night); price used to convert = approximate current level.
FX_SWAP = {  # pair: (swap_long_pts, swap_short_pts, point, approx_price, base, quote)
    "EURUSD": (-7.84, 1.188, 1e-5, 1.16, "EUR", "USD"), "GBPUSD": (-3.996, -4.015, 1e-5, 1.33, "GBP", "USD"),
    "USDJPY": (8.352, -17.145, 1e-3, 155.0, "USD", "JPY"), "AUDUSD": (0.87, -2.087, 1e-5, 0.65, "AUD", "USD"),
    "NZDUSD": (-3.894, 0.03, 1e-5, 0.57, "NZD", "USD"), "USDCAD": (2.547, -10.098, 1e-5, 1.40, "USD", "CAD"),
    "USDCHF": (6.459, -13.439, 1e-5, 0.80, "USD", "CHF"), "EURGBP": (-6.369, 0.621, 1e-5, 0.87, "EUR", "GBP"),
}


def m1(path: Path) -> pd.DataFrame:
    files = sorted(glob.glob(str(path / "**/*.parquet"), recursive=True))
    df = pd.concat([pq.read_table(f, columns=COLS).to_pandas() for f in files], ignore_index=True)
    return df.sort_values("ts_utc").reset_index(drop=True)


def check_symbol(name: str, path: Path) -> dict[str, object]:
    df = m1(path)
    ts = pd.to_datetime(df.ts_utc, unit="ns", utc=True).dt.tz_convert("America/New_York")
    td = (ts + pd.Timedelta(hours=7)).dt.normalize().dt.date  # 17:00 NY rollover -> next trading date
    days = pd.Index(sorted(set(td)))
    wk = pd.bdate_range(days[0], days[-1]).date
    missing = sorted(set(wk) - set(days))
    gaps = np.diff(pd.to_datetime(pd.Index(days)).values).astype("timedelta64[D]").astype(int)
    px = df[["bid_o", "bid_h", "bid_l", "bid_c"]].to_numpy()
    rep = np.r_[False, (px[1:] == px[:-1]).all(1)]
    h = ts.dt.hour.to_numpy()
    night = (h >= 20) | (h < 2)
    sess = (h >= 10) & (h < 15)
    at1830 = (h == 18) & (ts.dt.minute.to_numpy() == 30)
    spread = (df.ask_c - df.bid_c).to_numpy()
    return {
        "symbol": name,
        "source": str(path.relative_to(ROOT)),
        "first": str(ts.iloc[0].date()),
        "last": str(ts.iloc[-1].date()),
        "years": round((ts.iloc[-1] - ts.iloc[0]).days / 365.25, 1),
        "trading_days": len(days),
        "missing_weekdays": len(missing),
        "max_gap_days": int(gaps.max()) if len(gaps) else 0,
        "filler_night_pre2018": round(float(rep[night & (ts.dt.year.to_numpy() < 2018)].mean()), 2)
        if (night & (ts.dt.year.to_numpy() < 2018)).any() else np.nan,
        "filler_night_2019on": round(float(rep[night & (ts.dt.year.to_numpy() >= 2019)].mean()), 2),
        "filler_session": round(float(rep[sess].mean()), 3),
        "median_spread_1830": float(np.median(spread[at1830])) if at1830.any() else np.nan,
    }


def fred_rates() -> pd.DataFrame:
    rows = []
    for ccy, sid in FRED.items():
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
        with urllib.request.urlopen(url, timeout=60) as r:  # noqa: S310 - fixed public URL
            s = pd.read_csv(io.StringIO(r.read().decode()), index_col=0, parse_dates=True).iloc[:, 0]
        s = s[s.index >= "2014-01-01"]
        rows.append({"ccy": ccy, "series": sid, "first": str(s.index[0].date()), "last": str(s.index[-1].date()),
                     "missing_months": int(s.isna().sum()), "latest": float(s.dropna().iloc[-1])})
        s.rename(ccy).to_csv(OUT / f"rate_{ccy}.csv")
    return pd.DataFrame(rows)


def swap_markup(rates: pd.DataFrame) -> pd.DataFrame:
    """Implied broker markup (%/yr per side) = fair carry - quoted carry, averaged over long and short."""
    latest = rates.set_index("ccy").latest
    rows = []
    for pair, (sl, ss, pt, price, base, quote) in FX_SWAP.items():
        notional_quote = 100_000 * price  # in quote currency
        to_pct = lambda pts: pts * pt * 100_000 * 365 / notional_quote * 100  # noqa: E731
        fair = latest[base] - latest[quote]
        long_q, short_q = to_pct(sl), to_pct(ss)
        rows.append({"pair": pair, "fair_long_pct": round(fair, 2), "quoted_long_pct": round(long_q, 2),
                     "quoted_short_pct": round(short_q, 2),
                     "markup_per_side_pct": round(((fair - long_q) + (-fair - short_q)) / 2, 2)})
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    table = pd.DataFrame([check_symbol(n, p) for n, p in SYMBOLS.items()])
    table.to_csv(OUT / "data_check.csv", index=False)
    rates = fred_rates()
    rates.to_csv(OUT / "rates_check.csv", index=False)
    mk = swap_markup(rates)
    mk.to_csv(OUT / "swap_markup.csv", index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 20)
    print(table.to_string(index=False))
    print(rates.to_string(index=False))
    print(mk.to_string(index=False))


if __name__ == "__main__":
    main()
