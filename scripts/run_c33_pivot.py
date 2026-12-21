"""Cycle 33 runner. Stages (run in order; gates only after compare MATCH and the hand check):

  trades    main implementation trade lists -> out/c33/<run>/main_<SYM>.csv (prints counts only)
  check     independent script trade lists  -> out/c33/<run>/check_<SYM>.csv (prints counts only)
  compare   trade-for-trade match report    -> out/c33/<run>/compare.json
  handcheck 10-trade table with raw bars    -> out/c33/<run>/handcheck.md
  gates     G1-G6 on dev                    -> out/c33/<run>/gates.json

Usage: python scripts/run_c33_pivot.py STAGE [--run dev_base] [--period dev] [--spread-mult 1.0]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from v17.setups import c33_pivot as cp

DEV_LAST = np.datetime64("2023-12-29")
HOLD_FIRST = np.datetime64("2024-01-01")
SEED = 20261221
N_REP = 10_000


def market_for(sym: str, period: str) -> tuple[cp.Market, np.datetime64 | None, int]:
    if period == "dev":
        first_load = cp.INDEX_LOAD_FROM_DAY if sym in cp.INDICES else None
        df = cp.load_mid(sym, first_load, DEV_LAST)
        first_trade = cp.INDEX_FIRST_TRADE_DAY if sym in cp.INDICES else None
    else:
        df = cp.load_mid(sym, np.datetime64("2023-12-29"), np.datetime64("2100-01-01"))
        first_trade = HOLD_FIRST
    m = cp.build_market(df["ts"].to_numpy(np.int64), df["o"].to_numpy(), df["h"].to_numpy(),
                        df["l"].to_numpy(), df["c"].to_numpy())
    return m, first_trade, int(df.attrs["filler_dropped"])


def stage_trades(out: Path, period: str, mult: float, swap: float) -> None:
    meta = {}
    for sym in cp.SYMBOLS:
        m, ft, filler = market_for(sym, period)
        tr = cp.run_symbol(m, cp.costs_for(sym, mult, swap), sym, ft)
        cp.trades_frame(tr, m).to_csv(out / f"main_{sym}.csv", index=False)
        meta[sym] = {"trades": len(tr), "days": len(m.day), "first_day": str(m.day[0]),
                     "last_day": str(m.day[-1]), "filler_dropped_all_years": filler}
        print(sym, len(tr), flush=True)
    (out / "meta.json").write_text(json.dumps(meta, indent=2))


def stage_check(out: Path, period: str, mult: float, swap: float) -> None:
    for sym in cp.SYMBOLS:
        subprocess.run([sys.executable, "scripts/check_c33_pivot.py", sym, str(out / f"check_{sym}.csv"),
                        "--spread-mult", str(mult), "--swap", str(swap), "--period", period], check=True)


def stage_compare(out: Path) -> None:
    rep: dict[str, object] = {}
    all_ok = True
    for sym in cp.SYMBOLS:
        a = pd.read_csv(out / f"main_{sym}.csv")
        b = pd.read_csv(out / f"check_{sym}.csv")
        res = {"main": len(a), "check": len(b)}
        if len(a) == len(b):
            same = ((a.side.values == b.side.values) & (a.entry_ts.values == b.entry_ts.values)
                    & (a.exit_ts.values == b.exit_ts.values) & (a.exit_reason.values == b.exit_reason.values)
                    & (a.n_fills.values == b.n_fills.values) & (np.abs(a.r.values - b.r.values) <= 1e-9))
            res["mismatch"] = int((~same).sum())
            res["max_abs_r_diff"] = float(np.abs(a.r.values - b.r.values).max()) if len(a) else 0.0
            if (~same).any():
                res["first_mismatch_index"] = int(np.flatnonzero(~same)[0])
        else:
            res["mismatch"] = "count differs"
        ok = res.get("mismatch") == 0
        all_ok &= ok
        rep[sym] = res
    rep["MATCH"] = bool(all_ok)
    (out / "compare.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))


def stage_handcheck(out: Path, period: str) -> None:
    rng = np.random.default_rng(SEED)
    lines = ["# Cycle 33 hand-check table", "",
             "Prices are M1 mid. Fills include half spread + slippage. One block per trade.", ""]
    picked = []
    frames = {s: pd.read_csv(out / f"main_{s}.csv") for s in cp.SYMBOLS}
    for s in cp.SYMBOLS:  # one random trade per symbol
        f = frames[s]
        picked.append((s, int(rng.integers(len(f)))))
    allf = pd.concat([f.assign(_i=range(len(f))) for f in frames.values()], ignore_index=True)
    for why in ("stop", "reverse", "paper", "breakeven", "t2.0", "period_end"):
        sub = allf[(allf.exit_reason == why) & ~allf.set_index(["symbol", "_i"]).index.isin(picked)]
        if len(sub) and len(picked) < 12:
            row = sub.iloc[int(rng.integers(len(sub)))]
            picked.append((row.symbol, int(row._i)))
    for sym, i in picked:
        m, _, _ = market_for(sym, period)
        t = frames[sym].iloc[i]
        di = int(np.searchsorted(m.day, np.datetime64(t.entry_day)))
        pdi = di - 1
        s0, s1 = int(m.start[pdi]), int(m.end[pdi])
        lines += [f"## {sym} trade {i}: side {'long' if t.side > 0 else 'short'}, exit {t.exit_reason}, R {t.r:.4f}",
                  "",
                  f"- Previous day {m.day[pdi]}: high {m.h[s0:s1].max():.5f}, low {m.lo[s0:s1].min():.5f}, "
                  f"close {m.c[s1 - 1]:.5f}",
                  f"- Pivot for {m.day[di]}: C {m.piv_c[di]:.5f}, R {m.piv_r[di]:.5f}, S {m.piv_s[di]:.5f}",
                  f"- Entry bar {pd.Timestamp(int(t.entry_ts), tz='UTC')} open {m.o[m.start[di]]:.5f}; "
                  f"entry fill {t.entry:.5f}; stop {t.stop:.5f}; R distance {t.d:.5f}",
                  "", "| fill time (UTC) | fraction | fill price | reason | bar O | bar H | bar L | bar C |",
                  "|---|---|---|---|---|---|---|---|"]
        for part in str(t.fills).split(";"):
            ts, fr, px, why = part.split(":")
            b = int(np.searchsorted(m.ts, int(ts)))
            lines.append(f"| {pd.Timestamp(int(ts), tz='UTC')} | {fr} | {float(px):.5f} | {why} | {m.o[b]:.5f} | "
                         f"{m.h[b]:.5f} | {m.lo[b]:.5f} | {m.c[b]:.5f} |")
        lines.append("")
    (out / "handcheck.md").write_text("\n".join(lines), encoding="utf-8")
    print("handcheck trades:", len(picked))


def daily_series(trades: pd.DataFrame, days: np.ndarray) -> np.ndarray:
    idx = {int(d): k for k, d in enumerate(days.astype("datetime64[D]").astype(np.int64))}
    out = np.zeros(len(days))
    for t in trades.itertuples():
        parts = [p.split(":") for p in str(t.fills).split(";")]
        ts = np.array([int(p[0]) for p in parts], dtype=np.int64)
        fd = cp.ny_day(ts)
        share = [float(p[1]) * t.side * (float(p[2]) - t.entry) / t.d for p in parts]
        for d, s in zip(fd, share):
            out[idx[int(d.astype(np.int64))]] += s
        out[idx[int(fd[-1].astype(np.int64))]] += t.r - sum(share)  # commission and swap on final exit day
    return out


def stage_gates(out: Path, stress_dirs: list[Path]) -> None:
    rng = np.random.default_rng(SEED)
    frames, days_all, own_r, null_long, null_short, sides = [], set(), [], [], [], []
    for sym in cp.SYMBOLS:
        m, _, _ = market_for(sym, "dev")
        f = pd.read_csv(out / f"main_{sym}.csv")
        frames.append(f)
        days_all.update(m.day.tolist())
        k = cp.costs_for(sym)
        for t in f.itertuples():
            di = int(np.searchsorted(m.day, np.datetime64(t.entry_day)))
            rl = cp.simulate_life(m, di, 1, k, sym).r
            rs = cp.simulate_life(m, di, -1, k, sym).r
            own = rl if t.side > 0 else rs
            if abs(own - t.r) > 1e-9:
                raise SystemExit(f"null precompute mismatch {sym} {t.Index}: {own} vs {t.r}")
            null_long.append(rl), null_short.append(rs), sides.append(t.side)
    tr = pd.concat(frames, ignore_index=True)
    r = tr.r.to_numpy()
    sides_a, nl, ns = np.array(sides), np.array(null_long), np.array(null_short)
    real_mean = r.mean()
    null_means = np.empty(N_REP)
    for i in range(N_REP):
        perm = rng.permutation(sides_a)
        null_means[i] = np.where(perm > 0, nl, ns).mean()
    p = (1 + int((null_means >= real_mean).sum())) / (1 + N_REP)
    pf_boot = np.array([cp.profit_factor(r[rng.integers(0, len(r), len(r))]) for _ in range(N_REP)])
    days = np.array(sorted(days_all), dtype="datetime64[D]")
    daily = daily_series(tr, days)
    n, blk = len(daily), 5
    dds = np.empty(N_REP)
    for i in range(N_REP):
        starts = rng.integers(0, n, (n + blk - 1) // blk)
        ix = (starts[:, None] + np.arange(blk)[None, :]).ravel()[:n] % n
        dds[i] = cp.max_drawdown(daily[ix])
    years = pd.to_datetime(tr.entry_day).dt.year
    per_year = years.value_counts().sort_index()
    stress = {}
    for sd in stress_dirs:
        rr = pd.concat([pd.read_csv(sd / f"main_{s}.csv") for s in cp.SYMBOLS]).r.to_numpy()
        stress[sd.name] = {"trades": len(rr), "pf": cp.profit_factor(rr), "mean_r": float(rr.mean())}
    g = {
        "trades": len(r), "trades_per_year": {int(k): int(v) for k, v in per_year.items()},
        "G1": bool(len(r) >= 200 and per_year.min() >= 30),
        "pf": cp.profit_factor(r), "G2": bool(cp.profit_factor(r) >= 1.30),
        "mean_r": float(real_mean), "null_mean_avg": float(null_means.mean()), "p_value": p,
        "G3": bool(p <= 0.05),
        "pf_boot_p5": float(np.percentile(pf_boot, 5)), "G4": bool(np.percentile(pf_boot, 5) > 1.0),
        "max_dd_r": cp.max_drawdown(daily), "dd_boot_p95": float(np.percentile(dds, 95)),
        "G5": bool(np.percentile(dds, 95) <= 16.0),
        "stress": stress,
        "G6": bool(stress and all(v["pf"] >= 1.30 and v["mean_r"] > 0 for v in stress.values())),
        "per_symbol": {s: {"trades": int((tr.symbol == s).sum()), "mean_r": float(tr.r[tr.symbol == s].mean()),
                           "pf": cp.profit_factor(tr.r[tr.symbol == s].to_numpy())} for s in cp.SYMBOLS},
        "long_short": {str(sd): {"trades": int((tr.side == sd).sum()), "mean_r": float(tr.r[tr.side == sd].mean())}
                       for sd in (1, -1)},
        "exit_reasons": tr.exit_reason.value_counts().to_dict(),
        "seed": SEED, "n_rep": N_REP,
    }
    g["ALL_PASS"] = all(g[x] for x in ("G1", "G2", "G3", "G4", "G5", "G6"))
    (out / "gates.json").write_text(json.dumps(g, indent=2, default=float))
    print(json.dumps(g, indent=2, default=float))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage")
    ap.add_argument("--run", default="dev_base")
    ap.add_argument("--period", default="dev")
    ap.add_argument("--spread-mult", type=float, default=1.0)
    ap.add_argument("--swap", type=float, default=cp.SWAP_R_PER_NIGHT)
    ap.add_argument("--stress", nargs="*", default=[])
    a = ap.parse_args()
    out = Path("out/c33") / a.run
    out.mkdir(parents=True, exist_ok=True)
    if a.stage == "trades":
        stage_trades(out, a.period, a.spread_mult, a.swap)
    elif a.stage == "check":
        stage_check(out, a.period, a.spread_mult, a.swap)
    elif a.stage == "compare":
        stage_compare(out)
    elif a.stage == "handcheck":
        stage_handcheck(out, a.period)
    elif a.stage == "gates":
        stage_gates(out, [Path("out/c33") / s for s in a.stress])
    else:
        raise SystemExit(f"unknown stage {a.stage}")


if __name__ == "__main__":
    main()
