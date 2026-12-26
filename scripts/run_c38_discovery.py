"""Cycle 38 runner. Stages:

  discover   all 252 patterns on 2018-04-16 to 2020-12-31 -> out/c38/discovery.csv, out/c38/selection.json

Validation is a separate stage added only after a pattern qualifies and a second program matches. This file cannot
load a bar after 2020-12-31. `discover` refuses to run twice.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from v17.setups import c38_discovery as s
from v17.setups.c37_turtle_soup import Bars, make_bars

OUT = Path("out/c38")
FIRST, LAST = np.datetime64("2018-04-16"), np.datetime64("2020-12-31")
YEARS = (2018, 2019, 2020)
PARQUET = ("US100", "EURUSD", "GBPUSD", "USDJPY")
KEY = ["market", "time", "condition", "direction"]


def bars(market: str) -> Bars:
    symbol = s.MARKETS[market][0]
    if market in PARQUET:
        d = pd.concat([pd.read_parquet(f"data/parquet/{symbol}/1m/year={y}/part-00.parquet") for y in YEARS])
        ts = d["ts"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy().astype("datetime64[ns]").astype(np.int64)
        fields = [d[f].to_numpy() for f in ("open", "high", "low", "close")]
    else:
        d = pd.concat([pd.read_parquet(f"data/bars_m1_paired/{symbol}/year={y}/part-00.parquet") for y in YEARS])
        ts = d["ts_utc"].to_numpy()
        fields = [(d[f"bid_{f}"].to_numpy() + d[f"ask_{f}"].to_numpy()) / 2 for f in "ohlc"]
    order = np.argsort(ts, kind="stable")
    return make_bars(ts[order], *(f[order] for f in fields), FIRST, LAST)


def stage_discover() -> None:
    if (OUT / "discovery.csv").exists():
        raise SystemExit("discovery already run once")
    rows = []
    for market in s.MARKETS:
        for t in s.run(market, bars(market), FIRST):
            rows.append((t.market, t.time, t.condition, t.direction, str(t.day)[:4], s.r_multiple(t), s.r_multiple(t, 2.0)))
    tr = pd.DataFrame(rows, columns=[*KEY, "year", "r", "r2"])
    g = tr.groupby(KEY)
    table = g.r.agg(trades="size", mean_r="mean", sd="std").reset_index()
    table["t"] = table.mean_r / table.sd * np.sqrt(table.trades)
    table["mean_r_x2"] = g.r2.mean().to_numpy()
    yearly = tr.pivot_table(index=KEY, columns="year", values="r", aggfunc="mean").reset_index()
    table = table.merge(yearly, on=KEY, how="left")
    group = {m: i for i, ms in enumerate(s.GROUPS) for m in ms}
    table["group"] = table.market.map(group)
    positive = table[table.mean_r > 0].groupby(["group", "time", "condition", "direction"]).market.nunique()
    table["sisters"] = [int(positive.get((r.group, r.time, r.condition, r.direction), 0)) - int(r.mean_r > 0)
                        for r in table.itertuples()]
    table["S1"] = table.trades >= 150
    table["S2"] = (table[[str(y) for y in YEARS]] > 0).all(axis=1)
    table["S3"] = table.t >= 3.0
    table["S4"] = table.mean_r_x2 > 0
    table["S5"] = table.sisters >= 1
    table["qualifies"] = table[["S1", "S2", "S3", "S4", "S5"]].all(axis=1)
    table = table.sort_values("t", ascending=False).drop(columns=["group", "sd"])
    table.to_csv(OUT / "discovery.csv", index=False)

    picks: list[dict[str, object]] = []
    for r in table[table.qualifies].itertuples():
        if not picks or all(p["market"] != r.market or p["time"] != r.time for p in picks):
            picks.append({"market": r.market, "time": int(r.time), "condition": r.condition, "direction": r.direction})
        if len(picks) == 2:
            break
    summary = {"patterns": len(table), "trades": len(tr), "qualifying": int(table.qualifies.sum()),
               "passed_each": {k: int(table[k].sum()) for k in ("S1", "S2", "S3", "S4", "S5")},
               "positive_mean": int((table.mean_r > 0).sum()), "max_t": float(table.t.max()), "min_t": float(table.t.min()),
               "frozen": picks}
    (OUT / "selection.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print(table.head(15).round(3).to_string(index=False))
    print(table.tail(8).round(3).to_string(index=False))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    {"discover": stage_discover}[sys.argv[1]]()
