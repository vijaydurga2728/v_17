"""Cycle 36 runner. Stages, in order:

  trades   main trade lists for spread x1, x1.5 and x2 -> out/c36/main_<mult>.csv (prints counts only)
  check    the same lists from the second program       -> out/c36/check_<mult>.csv
  compare  trade-for-trade match                       -> out/c36/compare.json (prints no R)
  gates    hand-check table and G1-G7 on development   -> out/c36/handcheck.md, out/c36/gates.json

Development only. The holdout is not reachable from here. `gates` refuses without a match, with fewer than
200 trades, or on a second run.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from v17.setups import c36_macro_gap as s
from v17.setups.c35_ssmt import NQ, Bars, make_bars
from v17.setups.c33_pivot import max_drawdown, profit_factor
from v17.validation.luck_bar import daily_t_stat, required_t_stat, trials_for_cycle

OUT = Path("out/c36")
FIRST, LAST = np.datetime64("2018-04-16"), np.datetime64("2023-12-29")
MULTS = (1.0, 1.5, 2.0)
SEED, N_REP = 20261223, 10_000
CLOSE_TO = ("entry", "stop", "target", "r")


def bars() -> Bars:
    d = pd.concat([pd.read_parquet(f"data/parquet/{NQ}/1m/year={y}/part-00.parquet") for y in range(2018, 2024)])
    ts = d["ts"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy().astype("datetime64[ns]")
    keep = ts < np.datetime64("2023-12-30")
    return make_bars(ts.astype(np.int64)[keep], *(d[f].to_numpy()[keep] for f in ("open", "high", "low", "close")))


def stage_trades() -> None:
    nq = bars()
    for m in MULTS:
        f = pd.DataFrame([asdict(t) for t in s.run(nq, FIRST, LAST, m)])
        f["day"] = f["day"].astype(str).str[:10]
        f.to_csv(OUT / f"main_{m}.csv", index=False)
        print(m, len(f), f.day.str[:4].value_counts().sort_index().to_dict(), f.side.value_counts().to_dict())


def stage_check() -> None:
    jobs = [subprocess.Popen([sys.executable, "scripts/check_c36_macro_gap.py", str(OUT / f"check_{m}.csv"),
                              "--spread-mult", str(m)]) for m in MULTS]
    if any([j.wait() for j in jobs]):
        raise SystemExit("second program failed")


def stage_compare() -> None:
    rep: dict[str, object] = {}
    for m in MULTS:
        a, b = (pd.read_csv(OUT / f"{w}_{m}.csv") for w in ("main", "check"))
        both = a.merge(b, on=["day", "entry_ts"], how="outer", suffixes=("", "_2"), indicator=True)
        only = both[both._merge != "both"]
        both = both[both._merge == "both"]
        bad = np.zeros(len(both), dtype=bool)
        for c in ("side", "gap_ts", "exit_ts", "reason"):
            bad |= (both[c] != both[f"{c}_2"]).to_numpy()
        for c in CLOSE_TO:
            bad |= ((both[c] - both[f"{c}_2"]).abs() > 1e-9).to_numpy()
        rep[str(m)] = {"main": len(a), "check": len(b), "one_side_only": only.day.tolist()[:20],
                       "different": both.day[bad].tolist()[:20], "n_different": int(bad.sum())}
    rep["MATCH"] = all(r["main"] == r["check"] and not r["one_side_only"] and not r["n_different"]
                       for r in rep.values())
    (OUT / "compare.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))


def handcheck(tr: pd.DataFrame, nq: Bars) -> None:
    picks = tr.groupby(["side", "reason"]).sample(1, random_state=SEED).index.tolist()
    rest = tr.drop(index=picks)
    picks += rest.sample(min(max(0, 8 - len(picks)), len(rest)), random_state=SEED).index.tolist()
    lines = ["# Cycle 36 hand-check table", "", "Times are New York. Prices are Nasdaq mid. Costs are in the fills.", "",
             "| Day | Side | Entry time | Bar open | Entry | Stop | Target | Exit time | Exit bar O / H / L | Reason | R |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in tr.loc[sorted(picks)].itertuples():
        i, x = np.searchsorted(nq.ts, [t.entry_ts, t.exit_ts])
        at = [pd.Timestamp(v, tz="UTC").tz_convert("America/New_York").strftime("%H:%M") for v in (t.entry_ts, t.exit_ts)]
        lines.append(f"| {t.day} | {'buy' if t.side > 0 else 'sell'} | {at[0]} | {nq.o[i]:.1f} | {t.entry:.1f} | {t.stop:.1f} | "
                     f"{t.target:.1f} | {at[1]} | {nq.o[x]:.1f} / {nq.h[x]:.1f} / {nq.lo[x]:.1f} | {t.reason} | {t.r:.2f} |")
    (OUT / "handcheck.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def stage_gates() -> None:
    if not json.loads((OUT / "compare.json").read_text())["MATCH"]:
        raise SystemExit("no match, no results")
    if (OUT / "gates.json").exists():
        raise SystemExit("already judged once")
    tr = pd.read_csv(OUT / "main_1.0.csv")
    if len(tr) < 200:
        raise SystemExit(f"STOP: {len(tr)} trades, 200 needed")
    nq = bars()
    trades = s.run(nq, FIRST, LAST)
    r = np.array([t.r for t in trades])
    if len(r) != len(tr) or np.abs(r - tr.r).max() > 1e-9:
        raise SystemExit("trades differ from the matched list")
    handcheck(tr, nq)

    pools = s.random_entries(nq, trades)
    rng = np.random.default_rng(SEED)
    null = np.mean([p[rng.integers(0, len(p), N_REP)] for p in pools], axis=0)
    p = (1 + int((null >= r.mean()).sum())) / (1 + N_REP)

    rng = np.random.default_rng(SEED)
    pf_p5 = float(np.percentile([profit_factor(r[rng.integers(0, len(r), len(r))]) for _ in range(N_REP)], 5))

    days = nq.days[(nq.days >= FIRST) & (nq.days <= LAST)]
    daily = np.zeros(len(days))
    np.add.at(daily, np.searchsorted(days, np.array([t.day for t in trades])), r)
    rng = np.random.default_rng(SEED)
    n = len(daily)
    dd = [max_drawdown(daily[(rng.integers(0, n, -(-n // 5))[:, None] + np.arange(5)).ravel()[:n] % n])
          for _ in range(N_REP)]

    stress = {}
    for m in MULTS[1:]:
        x = pd.read_csv(OUT / f"main_{m}.csv").r.to_numpy()
        stress[str(m)] = {"trades": len(x), "pf": profit_factor(x), "mean_r": float(x.mean())}
    per_year = tr.groupby(tr.day.str[:4]).r.agg(["size", "mean"])
    t_stat = daily_t_stat(r.tolist(), tr.day.tolist())
    need = required_t_stat(trials_for_cycle(Path("docs/research/trial_log.csv"), "c36"))
    g = {
        "trades": len(r), "pf": profit_factor(r), "mean_r": float(r.mean()), "total_r": float(r.sum()),
        "win_rate": float((r > 0).mean()), "null_mean_r": float(null.mean()), "p_value": p,
        "smallest_pool": min(len(x) for x in pools), "pf_p5": pf_p5, "max_dd_r": max_drawdown(daily),
        "dd_p95": float(np.percentile(dd, 95)), "t_stat": t_stat, "t_needed": need, "stress": stress,
        "per_year": per_year.to_dict("index"),
        "per_side": tr.groupby("side").r.agg(["size", "mean"]).to_dict("index"),
        "exits": tr.groupby("reason").r.agg(["size", "mean"]).to_dict("index"),
        "median_stop_points": float((tr.entry - tr.stop).abs().median()),
        "median_target_points": float((tr.entry - tr.target).abs().median()),
        "G1": len(r) >= 200 and int(per_year["size"].min()) >= 30, "G2": profit_factor(r) >= 1.30,
        "G3": p <= 0.05, "G4": pf_p5 > 1.0, "G5": float(np.percentile(dd, 95)) <= 16.0,
        "G6": all(v["pf"] >= 1.30 and v["mean_r"] > 0 for v in stress.values()), "G7": t_stat > need,
    }
    g = {k: bool(v) if k[0] == "G" else v for k, v in g.items()}
    g["ALL_PASS"] = all(g[f"G{i}"] for i in range(1, 8))
    (OUT / "gates.json").write_text(json.dumps(g, indent=2, default=float))
    print(json.dumps(g, indent=2, default=float))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    {"trades": stage_trades, "check": stage_check, "compare": stage_compare, "gates": stage_gates}[sys.argv[1]]()
