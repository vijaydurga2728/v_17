"""Cycle 42 runner. Usage: python scripts/run_c42_three_setups.py <stage> <setup> [rescue]

Setups: silver_bullet, model_2022, turtle_soup. Stages, in order, for each setup:

  trades   main trade lists (through fills at spread x1, x1.5, x2; touch fills at x1) -> out/c42/<setup>/main_*.csv
  check    the same lists from the second program                                    -> out/c42/<setup>/check_*.csv
  compare  trade-for-trade match                                                     -> out/c42/<setup>/compare.json
  gates    hand-check table and G1-G7 on development                                 -> handcheck.md, gates.json

Development only: years 2018 to 2023 are the only files opened. `trades` and `compare` print counts, never R.
`gates` refuses without a match, with fewer than 200 trades, or on a second run.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from v17.setups import c42_three_setups as s
from v17.setups.c33_pivot import max_drawdown, profit_factor
from v17.validation.luck_bar import daily_t_stat, required_t_stat, trials_for_cycle

ROOT = Path("out/c42")
YEARS = range(2018, 2024)
FIRST, LAST = np.datetime64("2018-04-16"), np.datetime64("2023-12-29")
RUNS = (("through", 1.0), ("through", 1.5), ("through", 2.0), ("touch", 1.0))
SEED, N_REP, N_NULL = 20261226, 10_000, 2_000
COLUMNS = ["market", "date", "window", "side", "signal_ts", "entry_ts", "exit_ts", "order_price", "fill_price", "stop",
           "target", "exit_price", "reason", "r"]
EXACT = ("date", "window", "side", "signal_ts", "exit_ts", "reason")
CLOSE_TO = ("order_price", "fill_price", "stop", "target", "exit_price", "r")
CHECK = {"silver_bullet": "check_c42_silver_bullet.py", "model_2022": "check_c42_model_2022.py",
         "turtle_soup": "check_c42_turtle_soup.py"}


def ny(text: str) -> int:
    return int(pd.Timestamp(text, tz=s.ZONE).tz_convert("UTC").value)


def minutes(market: str) -> tuple[np.ndarray, ...]:
    """Kept 1-minute mid bars of a market: ts, open, high, low, close."""
    symbol = s.SYMBOLS[market]
    if market == "US100":
        d = pd.concat([pd.read_parquet(f"data/parquet/{symbol}/1m/year={y}/part-00.parquet") for y in YEARS])
        ts = d["ts"].to_numpy().astype("datetime64[ns]").astype(np.int64)
        o, h, lo, c = (d[f].to_numpy(dtype=float) for f in ("open", "high", "low", "close"))
    else:
        d = pd.concat([pd.read_parquet(f"data/bars_m1_paired/{symbol}/year={y}/part-00.parquet") for y in YEARS])
        ts = d["ts_utc"].to_numpy()
        o, h, lo, c = ((d[f"bid_{f}"].to_numpy() + d[f"ask_{f}"].to_numpy()) / 2 for f in "ohlc")
    keep = (ts >= ny("2018-04-12 17:00")) & (ts < ny("2023-12-29 17:00")) & ~((o == h) & (h == lo) & (lo == c))
    if market == "US30":
        keep &= ~((ts >= ny("2020-03-10 17:00")) & (ts < ny("2020-03-31 17:00")))
    order = np.argsort(ts[keep], kind="stable")
    return tuple(x[keep][order] for x in (ts, o, h, lo, c))


def days(market: str) -> np.ndarray:
    d = np.arange(FIRST, LAST + 1)
    if market == "US30":
        d = d[d != np.datetime64("2020-04-01")]
    return d.astype(np.int64)


def prepare(setup: str) -> dict[str, tuple[s.Bars, tuple[s.Side, s.Side]]]:
    tf = s.ENGINES[setup][0]
    out = {}
    for market in s.SYMBOLS:
        b = s.setup_bars(*minutes(market), tf)
        out[market] = (b, s.sides(b))
    return out


def run(setup: str, data: dict[str, tuple[s.Bars, tuple[s.Side, s.Side]]], fill: str, mult: float) -> list[s.Trade]:
    engine = s.ENGINES[setup][1]
    trades: list[s.Trade] = []
    for market, (b, sds) in data.items():
        trades += sorted(engine(market, b, days(market), mult, fill == "through", sds), key=lambda t: t.entry_ts)
    return trades


def frame(trades: list[s.Trade]) -> pd.DataFrame:
    return pd.DataFrame([asdict(t) for t in trades])[COLUMNS]


def stage_trades(setup: str, out: Path) -> None:
    data = prepare(setup)
    for fill, mult in RUNS:
        f = frame(run(setup, data, fill, mult))
        f.to_csv(out / f"main_{fill}_{mult}.csv", index=False, float_format="%.17g")
        print(fill, mult, "trades", len(f), f.market.value_counts().to_dict(),
              f.date.str[:4].value_counts().sort_index().to_dict(), f.window.value_counts().to_dict(),
              f.reason.value_counts().to_dict(), f.side.value_counts().to_dict())


def stage_check(setup: str, out: Path) -> None:
    jobs = [subprocess.Popen([sys.executable, f"scripts/{CHECK[setup]}", str(out / f"check_{fill}_{mult}.csv"),
                              "--spread-mult", str(mult), "--fill", fill, "--stop-buffer", str(s.STOP_BUFFER)])
            for fill, mult in RUNS]
    if any([j.wait() for j in jobs]):
        raise SystemExit("second program failed")


def stage_compare(setup: str, out: Path) -> None:
    rep: dict[str, object] = {}
    for fill, mult in RUNS:
        a, b = (pd.read_csv(out / f"{w}_{fill}_{mult}.csv") for w in ("main", "check"))
        both = a.merge(b, on=["market", "entry_ts"], how="outer", suffixes=("", "_2"), indicator=True)
        only = both[both._merge != "both"]
        both = both[both._merge == "both"]
        bad = np.zeros(len(both), dtype=bool)
        for c in EXACT:
            bad |= (both[c] != both[f"{c}_2"]).to_numpy()
        for c in CLOSE_TO:
            bad |= ~((both[c] - both[f"{c}_2"]).abs() <= 1e-9).to_numpy()
        stamp = lambda x: (x.market + " " + pd.to_datetime(x.entry_ts, utc=True).dt.tz_convert(s.ZONE)  # noqa: E731
                           .dt.strftime("%Y-%m-%d %H:%M"))
        rep[f"{fill}_{mult}"] = {"main": len(a), "check": len(b),
                                 "one_side_only": (stamp(only) + " " + only._merge.astype(str)).tolist()[:15],
                                 "n_one_side_only": len(only),
                                 "different": stamp(both[bad]).tolist()[:15], "n_different": int(bad.sum())}
    rep["MATCH"] = all(r["main"] == r["check"] and not r["n_one_side_only"] and not r["n_different"]
                       for r in rep.values())
    (out / "compare.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))


def handcheck(setup: str, tr: pd.DataFrame, out: Path) -> None:
    picks = tr.groupby(["market", "reason"]).sample(1, random_state=SEED).index.tolist()
    at = lambda v: pd.Timestamp(v, tz="UTC").tz_convert(s.ZONE).strftime("%a %Y-%m-%d %H:%M")  # noqa: E731
    lines = [f"# Cycle 42 hand-check table: {setup}", "",
             "Times are New York, the open time of the bar. Prices are mid prices in index points. Signal = the bar at "
             "whose close the order was created. R = (exit - fill, in the trade's direction, less two fill costs) / "
             "|order - stop|. One row picked at random for each market and exit reason.", "",
             "| Market | Session | Side | Signal bar | Fill bar | Exit bar | Order | Fill | Stop | Target | Exit | Reason | R |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in tr.loc[sorted(picks)].itertuples():
        lines.append(f"| {t.market} | {t.window} | {'buy' if t.side > 0 else 'sell'} | {at(t.signal_ts)} | "
                     f"{at(t.entry_ts)[-5:]} | {at(t.exit_ts)[-5:]} | {t.order_price:.2f} | {t.fill_price:.2f} | "
                     f"{t.stop:.2f} | {t.target:.2f} | {t.exit_price:.2f} | {t.reason} | {t.r:+.3f} |")
    (out / "handcheck.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def group(tr: pd.DataFrame, key: object) -> dict[str, dict[str, float]]:
    g = tr.groupby(key).r.agg(["size", "mean"])
    return {str(k): {"trades": int(v["size"]), "mean_r": float(v["mean"])} for k, v in g.iterrows()}


def stage_gates(setup: str, out: Path) -> None:
    if not json.loads((out / "compare.json").read_text())["MATCH"]:
        raise SystemExit("no match, no results")
    if (out / "gates.json").exists():
        raise SystemExit("already judged once")
    tr = pd.read_csv(out / "main_through_1.0.csv")
    if len(tr) < 200:
        raise SystemExit(f"STOP: {len(tr)} trades, 200 needed")
    data = prepare(setup)
    trades = run(setup, data, "through", 1.0)
    again = frame(trades)
    if len(again) != len(tr) or np.abs(again.r - tr.r).max() > 1e-9:
        raise SystemExit("trades differ from the matched list")
    handcheck(setup, tr, out)
    r = tr.r.to_numpy()

    pools = [s.random_rs(t.market, data[t.market][0], t) for t in trades]
    has = np.array([len(x) > 0 for x in pools])
    rng = np.random.default_rng(SEED)
    null = np.empty(N_NULL)
    for i in range(N_NULL):
        u = rng.random(len(pools))
        null[i] = np.mean([x[int(u[k] * len(x))] for k, x in enumerate(pools) if len(x)])
    p = (1 + int((null >= r.mean()).sum())) / (1 + N_NULL)

    rng = np.random.default_rng(SEED)
    pf_p5 = float(np.percentile([profit_factor(r[rng.integers(0, len(r), len(r))]) for _ in range(N_REP)], 5))

    exit_day = (pd.to_datetime(tr.exit_ts, utc=True).dt.tz_convert(s.ZONE).dt.strftime("%Y-%m-%d"))
    weekdays = np.arange(FIRST, LAST + 1)
    weekdays = weekdays[np.is_busday(weekdays)]
    daily = np.zeros(len(weekdays))
    np.add.at(daily, np.searchsorted(weekdays, exit_day.to_numpy().astype("datetime64[D]")), r)
    rng = np.random.default_rng(SEED)
    n = len(daily)
    dd = [max_drawdown(daily[(rng.integers(0, n, -(-n // 5))[:, None] + np.arange(5)).ravel()[:n] % n])
          for _ in range(N_REP)]

    stress = {}
    for m in (1.5, 2.0):
        x = pd.read_csv(out / f"main_through_{m}.csv").r.to_numpy()
        stress[str(m)] = {"trades": len(x), "pf": profit_factor(x), "mean_r": float(x.mean())}
    touch = pd.read_csv(out / "main_touch_1.0.csv").r.to_numpy() if ("touch", 1.0) in RUNS else r
    risk = (tr.order_price - tr.stop).abs()
    round_trip = 2 * tr.market.map({m: s.cost(m) for m in s.SYMBOLS})
    gross = (r + round_trip / risk).to_numpy()
    year = tr.date.str[:4]
    t_stat = daily_t_stat(r.tolist(), exit_day.tolist())
    need = required_t_stat(trials_for_cycle(Path("docs/research/trial_log.csv"), "c42"))
    g = {
        "setup": setup, "stop_buffer_atr": s.STOP_BUFFER, "trades": len(r), "pf": profit_factor(r), "mean_r": float(r.mean()), "total_r": float(r.sum()),
        "win_rate": float((r > 0).mean()),
        "null_mean_r": float(null.mean()), "p_value": p, "null_values": N_NULL,
        "trades_with_a_random_entry": int(has.sum()),
        "pf_p5": pf_p5, "max_dd_r": max_drawdown(daily), "dd_p95": float(np.percentile(dd, 95)),
        "t_stat": t_stat, "t_needed": need, "stress": stress,
        "touch_fills": {"trades": len(touch), "pf": profit_factor(touch), "mean_r": float(touch.mean())},
        "before_costs": {"pf": profit_factor(gross), "mean_r": float(gross.mean())},
        "gross_gain_over_round_trip_cost": float(((gross * risk) / round_trip).mean()),
        "per_market": group(tr, "market"), "per_window": group(tr, "window"), "per_side": group(tr, "side"),
        "per_year": group(tr, year), "per_reason": group(tr, "reason"),
        "largest_r": float(r.max()), "smallest_r": float(r.min()),
        "G1": len(r) >= 200 and year.nunique() == len(YEARS) and int(year.value_counts().min()) >= 30,
        "G2": profit_factor(r) >= 1.30, "G3": p <= 0.05, "G4": pf_p5 > 1.0,
        "G5": float(np.percentile(dd, 95)) <= 16.0,
        "G6": all(v["pf"] >= 1.30 and v["mean_r"] > 0 for v in stress.values()), "G7": t_stat > need,
    }
    g = {k: bool(v) if k[0] == "G" and len(k) == 2 else v for k, v in g.items()}
    g["ALL_PASS"] = all(g[f"G{i}"] for i in range(1, 8))
    (out / "gates.json").write_text(json.dumps(g, indent=2, default=float))
    print(json.dumps(g, indent=2, default=float))


if __name__ == "__main__":
    stage, name = sys.argv[1], sys.argv[2]
    folder = ROOT / name
    if len(sys.argv) > 3:  # Amendment 1: the one rescue test, stop buffer 1.0 x ATR, through fills only
        if sys.argv[3] != "rescue":
            raise SystemExit("third argument can only be 'rescue'")
        s.STOP_BUFFER = 1.0
        RUNS = RUNS[:3]
        folder = ROOT / "rescue" / name
    folder.mkdir(parents=True, exist_ok=True)
    {"trades": stage_trades, "check": stage_check, "compare": stage_compare, "gates": stage_gates}[stage](name, folder)
