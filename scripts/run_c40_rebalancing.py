"""Cycle 40 runner. Stages, in order:

  trades   main trade lists for spread x1, x1.5 and x2 -> out/c40/main_<mult>.csv (prints counts only)
  check    the same lists from the second program       -> out/c40/check_<mult>.csv
  compare  trade-for-trade match                       -> out/c40/compare.json (prints no R)
  gates    hand-check table and G1-G7 on development   -> out/c40/handcheck.md, out/c40/gates.json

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

from v17.setups import c40_rebalancing as s
from v17.setups.c33_pivot import max_drawdown, profit_factor
from v17.validation.luck_bar import daily_t_stat, required_t_stat, trials_for_cycle

OUT = Path("out/c40")
INPUT = Path("data/external/rebalancing")
FIRST, LAST = np.datetime64("2018-04-16"), np.datetime64("2023-12-29")
MULTS = (1.0, 1.5, 2.0)
SEED, N_REP = 20261226, 10_000
EXACT = ("next_day", "side", "entry_ts", "exit_ts", "month_end", "opened", "closed", "nights")
CLOSE_TO = ("p_in", "p_out", "d", "threshold", "calendar", "weight", "r")
YEARS = range(2018, 2024)


def load() -> tuple[s.Signal, s.Intervals]:
    spy, ief = (pd.read_csv(INPUT / f"{name}.csv") for name in ("SPY", "IEF"))
    if not spy.day.equals(ief.day) or spy.day.iloc[-1] > str(LAST):
        raise SystemExit("input files disagree on days or reach past the development period")
    sig = s.signal(spy.day.to_numpy().astype("datetime64[D]"), spy.adjclose.to_numpy(), ief.adjclose.to_numpy())
    d = pd.concat([pd.read_parquet(f"data/bars_m1_paired/{s.SYMBOL}/year={y}/part-00.parquet") for y in YEARS])
    ts = d["ts_utc"].to_numpy()
    order = np.argsort(ts, kind="stable")
    px = s.prices(ts[order], *((d[f"bid_{f}"].to_numpy() + d[f"ask_{f}"].to_numpy())[order] / 2 for f in "ohlc"))
    return sig, s.intervals(sig, px, FIRST, LAST)


def frame(trades: list[s.Trade]) -> pd.DataFrame:
    f = pd.DataFrame([asdict(t) for t in trades])
    for c in ("day", "next_day"):
        f[c] = f[c].astype(str).str[:10]
    return f


def stage_trades() -> None:
    sig, iv = load()
    for mult in MULTS:
        f = frame(s.run(sig, iv, mult))
        f.to_csv(OUT / f"main_{mult}.csv", index=False, float_format="%.17g")
        print(mult, "tradable days", len(iv.day) + 1, "trades", len(f), f.day.str[:4].value_counts().sort_index().to_dict(),
              f.side.value_counts().to_dict())


def stage_check() -> None:
    jobs = [subprocess.Popen([sys.executable, "scripts/check_c40_rebalancing.py", str(OUT / f"check_{m}.csv"),
                              "--spread-mult", str(m)]) for m in MULTS]
    if any([j.wait() for j in jobs]):
        raise SystemExit("second program failed")


def stage_compare() -> None:
    rep: dict[str, object] = {}
    for m in MULTS:
        a, b = (pd.read_csv(OUT / f"{w}_{m}.csv") for w in ("main", "check"))
        both = a.merge(b, on="day", how="outer", suffixes=("", "_2"), indicator=True)
        only = both[both._merge != "both"]
        both = both[both._merge == "both"]
        bad = np.zeros(len(both), dtype=bool)
        for c in EXACT:
            bad |= (both[c] != both[f"{c}_2"]).to_numpy()
        for c in CLOSE_TO:
            bad |= ~((both[c] - both[f"{c}_2"]).abs() <= 1e-9).to_numpy()
        rep[str(m)] = {"main": len(a), "check": len(b),
                       "one_side_only": (only.day + " " + only._merge.astype(str)).tolist()[:20],
                       "different": both.day[bad].tolist()[:20], "n_different": int(bad.sum())}
    rep["MATCH"] = all(r["main"] == r["check"] and not r["one_side_only"] and not r["n_different"]
                       for r in rep.values())
    (OUT / "compare.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))


def handcheck(tr: pd.DataFrame) -> None:
    picks = tr.groupby(["side", "month_end"]).sample(1, random_state=SEED).index.tolist()
    picks += tr.drop(index=picks)[lambda x: (x.opened == 1) & (x.closed == 1)].head(2).index.tolist()
    ny = lambda v: pd.Timestamp(v, tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M")  # noqa: E731
    lines = ["# Cycle 40 hand-check table", "",
             "Times are New York. Prices are US500 mid at the trade bar's open. Threshold and calendar are the stock "
             "overweight in points of the fund (positive: stocks overweight, sell). Month-end is the paper's month-end part "
             "(-1 sell, +1 buy, 0 not active). D is the 20-day median session range. Fill cost is 0.6 points; financing is "
             "4% a year.", "",
             "| Entry | Exit | Side | Threshold % | Calendar % | Month-end | Weight | Price in | Price out | D | Opened | "
             "Closed | Nights | R |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in tr.loc[sorted(set(picks))].itertuples():
        lines.append(f"| {ny(t.entry_ts)} | {ny(t.exit_ts)} | {'buy' if t.side > 0 else 'sell'} | {t.threshold * 100:.3f} | "
                     f"{t.calendar * 100:.3f} | {t.month_end} | {t.weight:.3f} | {t.p_in:.2f} | {t.p_out:.2f} | {t.d:.2f} | "
                     f"{t.opened} | {t.closed} | {t.nights} | {t.r:.3f} |")
    (OUT / "handcheck.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def stage_gates() -> None:
    if not json.loads((OUT / "compare.json").read_text())["MATCH"]:
        raise SystemExit("no match, no results")
    if (OUT / "gates.json").exists():
        raise SystemExit("already judged once")
    tr = pd.read_csv(OUT / "main_1.0.csv")
    if len(tr) < 200:
        raise SystemExit(f"STOP: {len(tr)} trades, 200 needed")
    sig, iv = load()
    again = frame(s.run(sig, iv))
    if len(again) != len(tr) or np.abs(again.r - tr.r).max() > 1e-9:
        raise SystemExit("trades differ from the matched list")
    handcheck(tr)
    r = tr.r.to_numpy()

    null = s.shifted_means(iv)
    p = (1 + int((null >= r.mean()).sum())) / (1 + len(null))

    rng = np.random.default_rng(SEED)
    pf_p5 = float(np.percentile([profit_factor(r[rng.integers(0, len(r), len(r))]) for _ in range(N_REP)], 5))

    days = np.arange(FIRST, LAST + 1)
    days = days[np.is_busday(days)]
    daily = np.zeros(len(days))
    np.add.at(daily, np.searchsorted(days, tr.next_day.to_numpy().astype("datetime64[D]")), r)
    rng = np.random.default_rng(SEED)
    n = len(daily)
    dd = [max_drawdown(daily[(rng.integers(0, n, -(-n // 5))[:, None] + np.arange(5)).ravel()[:n] % n])
          for _ in range(N_REP)]

    stress = {}
    for m in MULTS[1:]:
        x = pd.read_csv(OUT / f"main_{m}.csv").r.to_numpy()
        stress[str(m)] = {"trades": len(x), "pf": profit_factor(x), "mean_r": float(x.mean())}
    full = ((tr.side * (tr.p_out - tr.p_in) - 2 * s.cost() - s.FINANCING * tr.p_in * tr.nights / 365) / tr.d).to_numpy()
    gross = (tr.side * (tr.p_out - tr.p_in) / tr.d).to_numpy()
    per_year = tr.groupby(tr.day.str[:4]).r.agg(["size", "mean"])
    t_stat = daily_t_stat(r.tolist(), tr.next_day.tolist())
    need = required_t_stat(trials_for_cycle(Path("docs/research/trial_log.csv"), "c40"))
    g = {
        "trades": len(r), "tradable_days": len(iv.day) + 1, "share_of_days_in_market": len(r) / len(iv.day),
        "pf": profit_factor(r), "mean_r": float(r.mean()), "total_r": float(r.sum()),
        "win_rate": float((r > 0).mean()), "null_mean_r": float(null.mean()), "p_value": p, "shifts": len(null),
        "pf_p5": pf_p5, "max_dd_r": max_drawdown(daily), "dd_p95": float(np.percentile(dd, 95)),
        "t_stat": t_stat, "t_needed": need, "stress": stress,
        "sharpe_per_year": float(daily.mean() / daily.std(ddof=1) * np.sqrt(252)),
        "per_year": per_year.to_dict("index"),
        "per_side": tr.groupby("side").r.agg(["size", "mean"]).to_dict("index"),
        "month_end_days": tr.groupby(tr.month_end != 0).r.agg(["size", "mean"]).to_dict("index"),
        "direction_changes": int(tr.opened.sum()),
        "before_costs": {"pf": profit_factor(gross), "mean_r": float(gross.mean())},
        "full_round_trip_every_day": {"pf": profit_factor(full), "mean_r": float(full.mean())},
        "largest_r": float(r.max()), "smallest_r": float(r.min()),
        "G1": len(r) >= 200 and len(per_year) == len(YEARS) and int(per_year["size"].min()) >= 30,
        "G2": profit_factor(r) >= 1.30, "G3": p <= 0.05, "G4": pf_p5 > 1.0,
        "G5": float(np.percentile(dd, 95)) <= 16.0,
        "G6": all(v["pf"] >= 1.30 and v["mean_r"] > 0 for v in stress.values()), "G7": t_stat > need,
    }
    g = {k: bool(v) if k[0] == "G" else v for k, v in g.items()}
    g["ALL_PASS"] = all(g[f"G{i}"] for i in range(1, 8))
    (OUT / "gates.json").write_text(json.dumps(g, indent=2, default=float))
    print(json.dumps(g, indent=2, default=float))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    {"trades": stage_trades, "check": stage_check, "compare": stage_compare, "gates": stage_gates}[sys.argv[1]]()
