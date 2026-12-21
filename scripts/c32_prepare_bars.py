"""Cycle 32: build 1-minute US500 mid bars for the ICT-NT engine (pre-registration sections 1-2).

Output: out/c32/bars_mid.parquet with columns ts_close (int ns, minute open + 1 min), open, high, low,
close, volume, spread (ask close - bid close, for costs), and out/c32/prep.json with counts.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "data" / "bars_m1_paired" / "USA500IDXUSD"
OUT = REPO / "out" / "c32"
WARMUP_START = pd.Timestamp("2018-03-12", tz="UTC")
MIN_NS = 60_000_000_000


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    years = sorted(p for p in SRC.glob("year=*") if int(p.name[5:]) >= 2018)
    df = pd.concat([pd.read_parquet(p) for p in years], ignore_index=True)
    df = df[df["ts_utc"] >= WARMUP_START.value].sort_values("ts_utc")
    df = df.drop_duplicates("ts_utc", keep="last")
    flat = (
        (df["bid_o"] == df["bid_h"])
        & (df["bid_h"] == df["bid_l"])
        & (df["bid_l"] == df["bid_c"])
        & (df["bid_volume"] == 0)
        & (df["ask_volume"] == 0)
    )
    kept = df[~flat]
    out = pd.DataFrame(
        {
            "ts_close": kept["ts_utc"].to_numpy() + MIN_NS,
            "open": ((kept["bid_o"] + kept["ask_o"]) / 2).to_numpy(),
            "high": ((kept["bid_h"] + kept["ask_h"]) / 2).to_numpy(),
            "low": ((kept["bid_l"] + kept["ask_l"]) / 2).to_numpy(),
            "close": ((kept["bid_c"] + kept["ask_c"]) / 2).to_numpy(),
            "volume": np.maximum(kept["bid_volume"] + kept["ask_volume"], 1).to_numpy(),
            "spread": (kept["ask_c"] - kept["bid_c"]).to_numpy(),
        }
    )
    bad = (out["high"] < out[["open", "close"]].max(axis=1)) | (out["low"] > out[["open", "close"]].min(axis=1))
    out.to_parquet(OUT / "bars_mid.parquet", index=False)
    info = {
        "rows_in": len(df),
        "flat_filler_dropped": int(flat.sum()),
        "rows_out": len(out),
        "first_close": str(pd.Timestamp(out["ts_close"].iloc[0], tz="UTC")),
        "last_close": str(pd.Timestamp(out["ts_close"].iloc[-1], tz="UTC")),
        "ohlc_inconsistent_rows": int(bad.sum()),
        "negative_spread_rows": int((out["spread"] < 0).sum()),
    }
    (OUT / "prep.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
