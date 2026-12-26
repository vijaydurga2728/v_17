"""Cycle 40 input download: daily close and adjusted close of SPY and IEF from the Yahoo chart API.

Writes data/external/rebalancing/<SYMBOL>.csv with columns day, close, adjclose. The window ends on 2023-12-29, so
no holdout date is ever written. Run once; the pre-registration records the SHA-256 of each file.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pandas as pd
import requests

OUT = Path("data/external/rebalancing")
FIRST, LAST = "2010-01-04", "2023-12-29"
URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1={a}&period2={b}&interval=1d&events=div"


def fetch(symbol: str) -> pd.DataFrame:
    a = int(pd.Timestamp(FIRST, tz="UTC").timestamp())
    b = int((pd.Timestamp(LAST, tz="UTC") + pd.Timedelta(days=1)).timestamp())
    reply = requests.get(URL.format(symbol=symbol, a=a, b=b), headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    reply.raise_for_status()
    result = reply.json()["chart"]["result"][0]
    day = pd.to_datetime(result["timestamp"], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d")
    frame = pd.DataFrame({"day": day, "close": result["indicators"]["quote"][0]["close"],
                          "adjclose": result["indicators"]["adjclose"][0]["adjclose"]})
    frame = frame[(frame.day >= FIRST) & (frame.day <= LAST)].reset_index(drop=True)
    if frame.isna().any().any() or frame.day.duplicated().any() or not frame.day.is_monotonic_increasing:
        raise SystemExit(f"{symbol}: missing values, repeated days or unsorted days")
    return frame


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for symbol in ("SPY", "IEF"):
        path = OUT / f"{symbol}.csv"
        if path.exists():
            raise SystemExit(f"{path} exists; the inputs are frozen")
        frame = fetch(symbol)
        frame.to_csv(path, index=False, lineterminator="\n", float_format="%.10f")
        print(symbol, len(frame), frame.day.iloc[0], frame.day.iloc[-1], hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    sys.exit(main())
