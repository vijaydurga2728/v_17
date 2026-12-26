"""Cycle 41 runner. Stages, in order:

  trades   main trade lists for spread x1, x1.5 and x2 -> out/c41/main_<mult>.csv (prints counts only)
  check    the same lists from the second program       -> out/c41/check_<mult>.csv
  compare  trade-for-trade match                       -> out/c41/compare.json (prints no R)
  gates    hand-check table and G1-G7 on development   -> out/c41/handcheck.md, out/c41/gates.json

Development only: the three years below are the only files opened. `gates` refuses without a match, with fewer
than 200 trades, or on a second run.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from v17.setups import c41_gold_day_night as s
from v17.setups.c33_pivot import max_drawdown, profit_factor
from v17.validation.luck_bar import daily_t_stat, required_t_stat, trials_for_cycle

OUT = Path("out/c41")
FIRST, LAST = np.datetime64("2021-01-04"), np.datetime64("2023-12-29")
YEARS = range(2021, 2024)
MULTS = (1.0, 1.5, 2.0)
SEED, N_REP = 20261226, 10_000
EXACT = ("exit_day", "entry_ts", "exit_ts", "nights")
CLOSE_TO = ("p_in", "p_out", "d", "r")


def load() -> tuple[s.Bars, s.Windows]:
    d = pd.concat([pd.read_parquet(f"data/bars_m1_paired/{s.SYMBOL}/year={y}/data.parquet") for y in YEARS])
    b = s.bars(d["ts_utc"].to_numpy(), *((d[f"bid_{f}"].to_numpy() + d[f"ask_{f}"].to_numpy()) / 2 for f in "ohlc"))
    return b, s.windows(b, FIRST, LAST)


def frame(trades: list[s.Trade]) -> pd.DataFrame:
    f = pd.DataFrame([asdict(t) for t in trades])
    for c in ("day", "exit_day"):
        f[c] = f[c].astype(str).str[:10]
    return f


def stage_trades() -> None:
    _, w = load()
    for mult in MULTS:
        f = frame(s.run(w, mult))
        f.to_csv(OUT / f"main_{mult}.csv", index=False, float_format="%.17g")
        print(mult, "windows", len(w.day), "trades", len(f), f.day.str[:4].value_counts().sort_index().to_dict(),
              "nights", f.nights.value_counts().sort_index().to_dict())


def stage_check() -> None:
    jobs = [subprocess.Popen([sys.executable, "scripts/check_c41_gold_day_night.py", str(OUT / f"check_{m}.csv"),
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
    picks = tr.groupby("nights").sample(2, random_state=SEED).index.tolist() + [tr.r.idxmax(), tr.r.idxmin(), 0]
    ny = lambda v: pd.Timestamp(v, tz="UTC").tz_convert("America/New_York").strftime("%a %Y-%m-%d %H:%M")  # noqa: E731
    lines = ["# Cycle 41 hand-check table", "",
             "Times are New York. Prices are XAUUSD mid at the bar's open, in USD. Every trade is a buy. D is the mean "
             "absolute move of the 20 windows before it (1R). Each trade pays two fills of 0.20 USD (0.40 USD) and "
             "4% a year financing on the entry price for each 17:00 it is held past. "
             "R = (price out - price in - 0.40 - financing) / D. Rows: two picked at random for each night count, the "
             "largest and smallest R, and the first trade.", "",
             "| Entry | Exit | Price in | Price out | Move | D | Nights | Financing | R |", "|---|---|---|---|---|---|---|---|---|"]
    for t in tr.loc[sorted(set(picks))].itertuples():
        lines.append(f"| {ny(t.entry_ts)} | {ny(t.exit_ts)} | {t.p_in:.2f} | {t.p_out:.2f} | {t.p_out - t.p_in:+.2f} | "
                     f"{t.d:.2f} | {t.nights} | {s.FINANCING * t.p_in * t.nights / 365:.2f} | {t.r:+.3f} |")
    (OUT / "handcheck.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def stage_gates() -> None:
    if not json.loads((OUT / "compare.json").read_text())["MATCH"]:
        raise SystemExit("no match, no results")
    if (OUT / "gates.json").exists():
        raise SystemExit("already judged once")
    tr = pd.read_csv(OUT / "main_1.0.csv")
    if len(tr) < 200:
        raise SystemExit(f"STOP: {len(tr)} trades, 200 needed")
    b, w = load()
    again = frame(s.run(w))
    if len(again) != len(tr) or np.abs(again.r - tr.r).max() > 1e-9:
        raise SystemExit("trades differ from the matched list")
    handcheck(tr)
    r = tr.r.to_numpy()

    shifted = s.shifted(b, w)
    null = s.null_means(shifted, N_REP, SEED)
    p = (1 + int((null >= r.mean()).sum())) / (1 + len(null))
    valid = ~np.isnan(shifted)
    start = pd.Timestamp("2000-01-01 11:00")
    by_start = {(start + pd.Timedelta(minutes=30 * (k + 1))).strftime("%H:%M"):
                {"trades": int(valid[:, k].sum()), "mean_r": float(np.nanmean(shifted[:, k])) if valid[:, k].any() else None}
                for k in range(s.OFFSETS)}

    rng = np.random.default_rng(SEED)
    pf_p5 = float(np.percentile([profit_factor(r[rng.integers(0, len(r), len(r))]) for _ in range(N_REP)], 5))

    days = np.arange(FIRST, LAST + 1)
    days = days[np.is_busday(days)]
    daily = np.zeros(len(days))
    np.add.at(daily, np.searchsorted(days, tr.exit_day.to_numpy().astype("datetime64[D]")), r)
    rng = np.random.default_rng(SEED)
    n = len(daily)
    dd = [max_drawdown(daily[(rng.integers(0, n, -(-n // 5))[:, None] + np.arange(5)).ravel()[:n] % n])
          for _ in range(N_REP)]

    stress = {}
    for m in MULTS[1:]:
        x = pd.read_csv(OUT / f"main_{m}.csv").r.to_numpy()
        stress[str(m)] = {"trades": len(x), "pf": profit_factor(x), "mean_r": float(x.mean())}
    gross = ((tr.p_out - tr.p_in) / tr.d).to_numpy()
    no_fin = ((tr.p_out - tr.p_in - 2 * s.cost()) / tr.d).to_numpy()
    per_year = tr.groupby(tr.day.str[:4]).r.agg(["size", "mean"])
    weekday = pd.to_datetime(tr.day).dt.day_name()
    t_stat = daily_t_stat(r.tolist(), tr.exit_day.tolist())
    need = required_t_stat(trials_for_cycle(Path("docs/research/trial_log.csv"), "c41"))
    g = {
        "trades": len(r), "windows": len(w.day),
        "pf": profit_factor(r), "mean_r": float(r.mean()), "total_r": float(r.sum()),
        "win_rate": float((r > 0).mean()), "mean_d_usd": float(tr.d.mean()),
        "null_mean_r": float(null.mean()), "p_value": p, "null_values": len(null),
        "trades_with_a_valid_start": int(valid.any(axis=1).sum()),
        "pf_p5": pf_p5, "max_dd_r": max_drawdown(daily), "dd_p95": float(np.percentile(dd, 95)),
        "t_stat": t_stat, "t_needed": need, "stress": stress,
        "sharpe_per_year": float(daily.mean() / daily.std(ddof=1) * np.sqrt(252)),
        "per_year": per_year.to_dict("index"),
        "per_entry_weekday": tr.groupby(weekday).r.agg(["size", "mean"]).to_dict("index"),
        "before_costs": {"pf": profit_factor(gross), "mean_r": float(gross.mean()),
                         "mean_usd": float((tr.p_out - tr.p_in).mean())},
        "without_financing": {"pf": profit_factor(no_fin), "mean_r": float(no_fin.mean())},
        "other_start_times": by_start,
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
