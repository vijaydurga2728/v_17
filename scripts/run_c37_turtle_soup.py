"""Cycle 37 runner. Stages, in order:

  trades   main trade lists for spread x1, x1.5 and x2 -> out/c37/main_<mult>.csv (prints counts only)
  check    the same lists from the second program       -> out/c37/check_<mult>.csv
  compare  trade-for-trade match                       -> out/c37/compare.json (prints no R)
  gates    hand-check table and G1-G7 on development   -> out/c37/handcheck.md, out/c37/gates.json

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

from v17.setups import c37_turtle_soup as s
from v17.setups.c33_pivot import max_drawdown, profit_factor
from v17.validation.luck_bar import daily_t_stat, required_t_stat, trials_for_cycle

OUT = Path("out/c37")
FIRST, LAST = np.datetime64("2018-04-16"), np.datetime64("2023-12-29")
MULTS = (1.0, 1.5, 2.0)
SEED, N_REP = 20261226, 10_000
EXACT = ("side", "kind", "exit_ts", "reason", "nights")
CLOSE_TO = ("entry", "stop", "exit_price", "r")
YEARS = range(2018, 2024)


def bars(market: str) -> s.Bars:
    symbol = s.SYMBOLS[market]
    if market == "US100":
        d = pd.concat([pd.read_parquet(f"data/parquet/{symbol}/1m/year={y}/part-00.parquet") for y in YEARS])
        ts = d["ts"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy().astype("datetime64[ns]").astype(np.int64)
        fields = [d[f].to_numpy() for f in ("open", "high", "low", "close")]
    else:
        d = pd.concat([pd.read_parquet(f"data/bars_m1_paired/{symbol}/year={y}/part-00.parquet") for y in YEARS])
        ts = d["ts_utc"].to_numpy()
        fields = [(d[f"bid_{f}"].to_numpy() + d[f"ask_{f}"].to_numpy()) / 2 for f in "ohlc"]
    order = np.argsort(ts, kind="stable")
    return s.make_bars(ts[order], *(f[order] for f in fields), FIRST, LAST)


def frame(trades: list[s.Trade]) -> pd.DataFrame:
    f = pd.DataFrame([asdict(t) for t in trades])
    f["day"] = f["day"].astype(str).str[:10]
    return f.sort_values(["market", "entry_ts"]).reset_index(drop=True)


def stage_trades() -> None:
    data = {m: bars(m) for m in s.SYMBOLS}
    for mult in MULTS:
        f = frame([t for m, b in data.items() for t in s.run(m, b, mult)])
        f.to_csv(OUT / f"main_{mult}.csv", index=False)
        print(mult, len(f), f.market.value_counts().to_dict(), f.day.str[:4].value_counts().sort_index().to_dict(),
              f.side.value_counts().to_dict(), f.kind.value_counts().to_dict())


def stage_check() -> None:
    jobs = [subprocess.Popen([sys.executable, "scripts/check_c37_turtle_soup.py", str(OUT / f"check_{m}.csv"),
                              "--spread-mult", str(m)]) for m in MULTS]
    if any([j.wait() for j in jobs]):
        raise SystemExit("second program failed")


def stage_compare() -> None:
    rep: dict[str, object] = {}
    for m in MULTS:
        a, b = (pd.read_csv(OUT / f"{w}_{m}.csv") for w in ("main", "check"))
        both = a.merge(b, on=["market", "day", "entry_ts"], how="outer", suffixes=("", "_2"), indicator=True)
        only = both[both._merge != "both"]
        both = both[both._merge == "both"]
        bad = np.zeros(len(both), dtype=bool)
        for c in EXACT:
            bad |= (both[c] != both[f"{c}_2"]).to_numpy()
        for c in CLOSE_TO:
            bad |= ((both[c] - both[f"{c}_2"]).abs() > 1e-9).to_numpy()
        rep[str(m)] = {"main": len(a), "check": len(b),
                       "one_side_only": (only.market + " " + only.day + " " + only._merge.astype(str)).tolist()[:20],
                       "different": (both.market + " " + both.day)[bad].tolist()[:20], "n_different": int(bad.sum())}
    rep["MATCH"] = all(r["main"] == r["check"] and not r["one_side_only"] and not r["n_different"]
                       for r in rep.values())
    (OUT / "compare.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))


def handcheck(tr: pd.DataFrame, data: dict[str, s.Bars]) -> None:
    picks = tr.groupby(["market", "side"]).sample(1, random_state=SEED).index.tolist()
    rest = tr.drop(index=picks)
    picks += rest[rest.kind == "reentry"].head(2).index.tolist()
    ny = lambda v: pd.Timestamp(v, tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M")  # noqa: E731
    lines = ["# Cycle 37 hand-check table", "",
             "Times are New York. Prices are mid. Entry includes the cost. The old level is the 20-day low (buy) or high "
             "(sell) before the setup day.", "",
             "| Market | Side | Kind | Old level | Fill bar | Bar O / H / L | Entry | First stop | Exit bar | Bar O / H / L | "
             "Exit price | Nights | R |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in tr.loc[sorted(picks)].itertuples():
        b = data[t.market]
        i, x = np.searchsorted(b.ts, [t.entry_ts, t.exit_ts])
        level = (t.fill if b.o[i] * t.side > t.fill * t.side else t.fill) / (1 + t.side * s.ENTRY_OFFSET)
        note = f"{level:.2f}" if abs(b.o[i] - t.fill) > 1e-9 else "gap fill"
        lines.append(f"| {t.market} | {'buy' if t.side > 0 else 'sell'} | {t.kind} | {note} | {ny(t.entry_ts)} | "
                     f"{b.o[i]:.2f} / {b.h[i]:.2f} / {b.lo[i]:.2f} | {t.entry:.2f} | {t.stop:.2f} | {ny(t.exit_ts)} | "
                     f"{b.o[x]:.2f} / {b.h[x]:.2f} / {b.lo[x]:.2f} | {t.exit_price:.2f} | {t.nights} | {t.r:.2f} |")
    (OUT / "handcheck.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def stage_gates() -> None:
    if not json.loads((OUT / "compare.json").read_text())["MATCH"]:
        raise SystemExit("no match, no results")
    if (OUT / "gates.json").exists():
        raise SystemExit("already judged once")
    tr = pd.read_csv(OUT / "main_1.0.csv")
    if len(tr) < 200:
        raise SystemExit(f"STOP: {len(tr)} trades, 200 needed")
    data = {m: bars(m) for m in s.SYMBOLS}
    by_market = {m: s.run(m, b) for m, b in data.items()}
    again = frame([t for ts in by_market.values() for t in ts])
    if len(again) != len(tr) or np.abs(again.r - tr.r).max() > 1e-9:
        raise SystemExit("trades differ from the matched list")
    handcheck(tr, data)
    r = tr.r.to_numpy()

    pools = [p for m, b in data.items() for p in s.random_entries(b, by_market[m])]
    real_mean = float(np.mean([t.r for ts in by_market.values() for t in ts]))
    rng = np.random.default_rng(SEED)
    null = np.mean([p[rng.integers(0, len(p), N_REP)] for p in pools], axis=0)
    p = (1 + int((null >= real_mean).sum())) / (1 + N_REP)

    rng = np.random.default_rng(SEED)
    pf_p5 = float(np.percentile([profit_factor(r[rng.integers(0, len(r), len(r))]) for _ in range(N_REP)], 5))

    exit_day = pd.to_datetime(tr.exit_ts, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    exit_day = (exit_day + pd.Timedelta(hours=7)).dt.strftime("%Y-%m-%d")
    days = np.arange(FIRST, LAST + 1)
    days = days[np.is_busday(days)]
    daily = np.zeros(len(days))
    np.add.at(daily, np.searchsorted(days, exit_day.to_numpy().astype("datetime64[D]")), r)
    rng = np.random.default_rng(SEED)
    n = len(daily)
    dd = [max_drawdown(daily[(rng.integers(0, n, -(-n // 5))[:, None] + np.arange(5)).ravel()[:n] % n])
          for _ in range(N_REP)]

    stress = {}
    for m in MULTS[1:]:
        x = pd.read_csv(OUT / f"main_{m}.csv").r.to_numpy()
        stress[str(m)] = {"trades": len(x), "pf": profit_factor(x), "mean_r": float(x.mean())}
    per_year = tr.groupby(tr.day.str[:4]).r.agg(["size", "mean"])
    t_stat = daily_t_stat(r.tolist(), exit_day.tolist())
    need = required_t_stat(trials_for_cycle(Path("docs/research/trial_log.csv"), "c37"))
    stop_pct = ((tr.fill - tr.stop).abs() / tr.fill * 100)
    g = {
        "trades": len(r), "pf": profit_factor(r), "mean_r": float(r.mean()), "total_r": float(r.sum()),
        "win_rate": float((r > 0).mean()), "null_mean_r": float(null.mean()), "p_value": p,
        "smallest_pool": min(len(x) for x in pools), "pf_p5": pf_p5, "max_dd_r": max_drawdown(daily),
        "dd_p95": float(np.percentile(dd, 95)), "t_stat": t_stat, "t_needed": need, "stress": stress,
        "per_year": per_year.to_dict("index"),
        "per_market": tr.groupby("market").r.agg(["size", "mean"]).to_dict("index"),
        "per_side": tr.groupby("side").r.agg(["size", "mean"]).to_dict("index"),
        "per_kind": tr.groupby("kind").r.agg(["size", "mean"]).to_dict("index"),
        "exits": tr.groupby("reason").r.agg(["size", "mean"]).to_dict("index"),
        "median_stop_pct_of_price": float(stop_pct.median()), "median_nights": float(tr.nights.median()),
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
