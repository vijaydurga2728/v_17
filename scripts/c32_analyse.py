"""Cycle 32: trades, costs, R, simulator check, gates (pre-registration sections 3-5).

Usage (project venv): python scripts/c32_analyse.py <run dir> [compare run dir]
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "out" / "c32"
FIRST_TRADE = pd.Timestamp("2018-04-12", tz="UTC")
COSTS = {"base": (1.0, 0.25), "stress": (2.0, 0.5)}  # (spread multiple, slippage points per side)
REPS, SEED = 10_000, 20261208
MIN_NS = 60_000_000_000


def tags(x: object) -> list[str]:
    if not isinstance(x, str) or not x.strip():
        return []
    try:
        v = ast.literal_eval(x)
        return list(v) if isinstance(v, list | tuple) else [str(v)]
    except (ValueError, SyntaxError):
        return [x]


def ts_utc(x: object) -> pd.Timestamp:
    s = str(x)
    v = pd.Timestamp(int(s)) if s.isdigit() else pd.Timestamp(s)
    return v.tz_localize("UTC") if v.tzinfo is None else v.tz_convert("UTC")


def load_trades(run: Path, bars: pd.DataFrame) -> pd.DataFrame:
    pos = pd.read_csv(run / "positions.csv")
    orders = pd.read_csv(run / "orders.csv")
    orders["tag_list"] = orders["tags"].map(tags)
    ts = bars["ts_close"].to_numpy()
    rows = []
    orders["ts_init_ns"] = orders["ts_init"].map(lambda x: ts_utc(x).value)
    by_id = orders.set_index("client_order_id")
    is_entry = orders["tag_list"].map(lambda t: "ENTRY" in t)
    is_stop = orders["tag_list"].map(lambda t: "STOP_LOSS" in t)
    for _, p in pos.iterrows():
        if pd.isna(p["ts_closed"]) or p["opening_order_id"] not in by_id.index:
            continue
        o_ns = int(by_id.loc[p["opening_order_id"], "ts_init_ns"])
        c_ns = ts_utc(p["ts_closed"]).value
        entries = orders[is_entry & (orders["ts_init_ns"] >= o_ns) & (orders["ts_init_ns"] < c_ns)]
        stops = orders[is_stop & (orders["ts_init_ns"] == o_ns)].sort_values("client_order_id")
        if entries.empty or stops.empty:
            rows.append({"position_id": p["position_id"], "skip": "no entry or stop order"})
            continue
        side = 1 if str(p["entry"]).upper() == "BUY" else -1
        opened = ts_utc(p["ts_opened"])
        closed = ts_utc(p["ts_closed"])
        stop = float(stops["trigger_price"].iloc[0])
        submit = o_ns
        sig_i = int(np.searchsorted(ts, submit, side="right")) - 1
        sig_close = float(bars["close"].iloc[sig_i])
        target = sig_close + side * 2.0 * abs(sig_close - stop)
        cid = p["closing_order_id"]
        ctype = str(by_id.loc[cid, "type"]) if cid in by_id.index else "?"
        rows.append(
            {
                "position_id": p["position_id"],
                "skip": "",
                "side": side,
                "opened": opened,
                "closed": closed,
                "entry": float(p["avg_px_open"]),
                "exit": float(p["avg_px_close"]),
                "stop": stop,
                "target": target,
                "entries": len(entries),
                "exit_type": "stop" if ctype == "STOP_MARKET" else ("market" if ctype == "MARKET" else ctype),
            }
        )
    t = pd.DataFrame(rows)
    skipped = t[t["skip"] != ""]
    t = t[t["skip"] == ""].drop(columns="skip")
    t = t[t["opened"] >= FIRST_TRADE].sort_values("closed").reset_index(drop=True)
    t["dist"] = (t["entry"] - t["stop"]).abs()
    t.attrs["skipped_no_orders"] = len(skipped)
    t.attrs["zero_dist"] = int((t["dist"] <= 0).sum())
    return t[t["dist"] > 0].reset_index(drop=True)


def spread_at(bars: pd.DataFrame, when: pd.Series) -> np.ndarray:
    ts = bars["ts_close"].to_numpy()
    idx = np.searchsorted(ts, when.map(lambda x: x.value).to_numpy(), side="right") - 1
    return bars["spread"].to_numpy()[np.clip(idx, 0, len(ts) - 1)]


def r_values(t: pd.DataFrame, bars: pd.DataFrame, mult: float, slip: float) -> np.ndarray:
    cost = mult * (spread_at(bars, t["opened"]) + spread_at(bars, t["closed"])) / 2 + 2 * slip
    return ((t["side"] * (t["exit"] - t["entry"])).to_numpy() - cost) / t["dist"].to_numpy()


def simulate(t: pd.DataFrame, bars: pd.DataFrame, sides: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Gross exit price and exit ts (ns) per trade: first later bar touching stop or target, stop first."""
    ts, hi, lo = bars["ts_close"].to_numpy(), bars["high"].to_numpy(), bars["low"].to_numpy()
    px, when = np.empty(len(t)), np.empty(len(t), dtype=np.int64)
    entry, dist = t["entry"].to_numpy(), t["dist"].to_numpy()
    tdist = (t["target"] - t["entry"]).abs().to_numpy()
    start = np.searchsorted(ts, t["opened"].map(lambda x: x.value).to_numpy(), side="right")
    for k in range(len(t)):
        s = sides[k]
        stop, tgt = entry[k] - s * dist[k], entry[k] + s * tdist[k]
        i, done = start[k], False
        while i < len(ts) and not done:
            j = min(i + 20_000, len(ts))
            h, low = hi[i:j], lo[i:j]
            hit_stop = (low <= stop) if s == 1 else (h >= stop)
            hit_tgt = (h >= tgt) if s == 1 else (low <= tgt)
            any_hit = np.flatnonzero(hit_stop | hit_tgt)
            if len(any_hit):
                m = any_hit[0]
                px[k] = stop if hit_stop[m] else tgt
                when[k] = ts[i + m]
                done = True
            i = j
        if not done:
            px[k], when[k] = float(bars["close"].iloc[-1]), int(ts[-1])
    return px, when


def sim_r(t: pd.DataFrame, bars: pd.DataFrame, sides: np.ndarray, px: np.ndarray, when: np.ndarray) -> np.ndarray:
    mult, slip = COSTS["base"]
    closed = pd.Series(pd.to_datetime(when, utc=True))
    cost = mult * (spread_at(bars, t["opened"]) + spread_at(bars, closed)) / 2 + 2 * slip
    return (sides * (px - t["entry"].to_numpy()) - cost) / t["dist"].to_numpy()


def pf(r: np.ndarray) -> float:
    loss = -r[r < 0].sum()
    return float(r[r > 0].sum() / loss) if loss > 0 else float("inf")


def max_dd(r: np.ndarray) -> float:
    total = np.concatenate([[0.0], np.cumsum(r)])
    return float((np.maximum.accumulate(total) - total).max())


def part(r: np.ndarray) -> dict[str, float]:
    if len(r) == 0:
        return {"n": 0}
    return {"n": len(r), "pf": pf(r), "total_r": float(r.sum()), "mean_r": float(r.mean()),
            "win_rate": float((r > 0).mean()), "max_dd": max_dd(r)}


def main() -> None:
    run = Path(sys.argv[1])
    bars = pd.read_parquet(OUT / "bars_mid.parquet")
    t = load_trades(run, bars)
    if len(sys.argv) > 2:
        other = load_trades(Path(sys.argv[2]), bars)
        cols = ["side", "opened", "closed", "entry", "exit", "stop"]
        same = len(t) == len(other) and t[cols].equals(other[cols])
        print("DETERMINISM", "IDENTICAL" if same else "DIFFERENT", len(t), len(other))
        return
    t["r"] = r_values(t, bars, *COSTS["base"])
    t["r_stress"] = r_values(t, bars, *COSTS["stress"])
    r, rs = t["r"].to_numpy(), t["r_stress"].to_numpy()
    side = t["side"].to_numpy()

    px_f, when_f = simulate(t, bars, side)
    px_r, when_r = simulate(t, bars, -side)
    agree = np.abs(when_f - t["closed"].map(lambda x: x.value).to_numpy()) <= MIN_NS
    agree_share = float(agree.mean())
    r_fwd, r_rev = sim_r(t, bars, side, px_f, when_f), sim_r(t, bars, -side, px_r, when_r)
    rng = np.random.default_rng(SEED)
    pick = rng.integers(0, 2, size=(REPS, len(t))).astype(bool)
    null = np.where(pick, r_fwd, r_rev).mean(axis=1)
    p = (1 + int((null >= r.mean()).sum())) / (1 + REPS)

    years = t.groupby(t["closed"].dt.year)["r"].sum()
    up = int(sum(years.get(y, 0.0) > 0 for y in range(2019, 2026)))
    checks = {
        "G1 base PF >= 1.30": (pf(r), pf(r) >= 1.30),
        "G2 trades >= 200": (len(r), len(r) >= 200),
        "G3 random-direction p <= 0.0016": (p, p <= 0.0016 and agree_share >= 0.90),
        "G4 stress PF >= 1.15": (pf(rs), pf(rs) >= 1.15),
        "G5 positive years >= 5 of 7": (up, up >= 5),
        "G6 base max DD <= 30R": (max_dd(r), max_dd(r) <= 30),
    }
    their = (t["opened"] >= pd.Timestamp("2025-01-01", tz="UTC")) & (t["opened"] < pd.Timestamp("2025-10-20", tz="UTC"))
    # Report only: stop exits that gapped through the stop, filled at the bar open instead of the stop.
    ts_all, op = bars["ts_close"].to_numpy(), bars["open"].to_numpy()
    ci = np.clip(np.searchsorted(ts_all, t["closed"].map(lambda x: x.value).to_numpy()), 0, len(ts_all) - 1)
    stop_exit = (t["exit_type"] == "stop").to_numpy()
    gap_px = np.where(side == 1, np.minimum(t["exit"], op[ci]), np.maximum(t["exit"], op[ci]))
    gapped = stop_exit & (np.abs(gap_px - t["exit"].to_numpy()) > 1e-9)
    t_gap = t.copy()
    t_gap["exit"] = np.where(gapped, gap_px, t["exit"])
    r_gap = r_values(t_gap, bars, *COSTS["base"])
    report = {
        "gap_corrected_report_only": {"gapped_stop_exits": int(gapped.sum()), **part(r_gap)},
        "gates": {k: {"value": v, "pass": bool(ok)} for k, (v, ok) in checks.items()},
        "all_pass": bool(all(ok for _, ok in checks.values())),
        "simulator_exit_agreement": agree_share,
        "simulator_mismatch": agree_share < 0.90,
        "null_mean_r": float(null.mean()),
        "base": part(r),
        "stress": part(rs),
        "long": part(r[side == 1]),
        "short": part(r[side == -1]),
        "their_period_2025_01_to_10_20": part(r[their.to_numpy()]),
        "years_total_r": {int(k): float(v) for k, v in years.items()},
        "trades_per_year": {int(k): int(v) for k, v in t.groupby(t["closed"].dt.year).size().items()},
        "exit_types": t["exit_type"].value_counts().to_dict(),
        "multi_entry_positions": int((t["entries"] > 1).sum()),
        "skipped_no_orders": t.attrs.get("skipped_no_orders", 0),
        "zero_distance_excluded": t.attrs.get("zero_dist", 0),
        "median_stop_points": float(t["dist"].median()),
    }
    t.to_csv(OUT / "trades.csv", index=False)
    (OUT / "gates.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
