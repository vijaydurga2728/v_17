"""Cycle 28 Phase 2: DEV evaluation (PREREG §7-§9). Baselines are computed and written before strategy numbers.

Usage: PYTHONPATH=src python scripts/c28/phase2.py
Outputs: out/c28/phase2/*.csv, out/c28/phase2/results.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from v17.c28 import ftmo
from v17.c28.engine import Config, Costs
from v17.c28.run import FULL, HEADLINE, load_frames, run

THROTTLE = "--rescue" in sys.argv  # D2 drawdown throttle, run once only if a gate fails
OUT = Path("out/c28/phase2_rescue" if THROTTLE else "out/c28/phase2")
SEED = 20261203
N_PATHS = 5_000
PATH_LEN = 2 * ftmo.PHASE_CAP + ftmo.FUNDED_DAYS
FEE = 170.0
GRID = (0.25, 0.50, 0.75, 1.00)
WIN = {"DEV-A": ("2016-01-01", "2019-12-31"), "DEV-B": ("2020-01-01", "2021-12-31"),
       "DEV-AB": ("2016-01-01", "2021-12-31")}


def window(recs: pd.DataFrame, name: str) -> pd.DataFrame:
    """Daily records relative to the previous close's equity."""
    prev = recs.equity.shift(1)
    d = pd.DataFrame({"ret": recs.equity / prev - 1, "worst": recs.worst / prev - 1,
                      "best": recs.best / prev - 1, "opened": recs.opened.astype(float)}, index=recs.index)
    a, b = WIN[name]
    return d.loc[a:b]


def block_len(x: np.ndarray) -> tuple[float, float]:
    raw = ftmo.politis_white_block(x)
    return raw, float(np.clip(raw, 5, 63))


def mc(rec: pd.DataFrame, block: float, kind: str = "strategy") -> dict[str, float]:
    """FTMO Monte Carlo over stationary-bootstrapped records. kind: strategy | zero_mean | sign_flip."""
    rng = np.random.default_rng(SEED)
    ret, worst, best = rec.ret.to_numpy(), rec.worst.to_numpy(), rec.best.to_numpy()
    if kind == "zero_mean":
        m = ret.mean()
        ret, worst, best = ret - m, worst - m, best - m
    idx = ftmo.stationary_bootstrap_idx(len(ret), N_PATHS, PATH_LEN, block, rng)
    r, w, op = ret[idx], worst[idx], rec.opened.to_numpy()[idx]
    if kind == "sign_flip":
        flip = rng.random(idx.shape) < 0.5
        r = np.where(flip, -r, r)
        w = np.where(flip, -best[idx], w)
    out: dict[str, float] = {}
    for mode, wc in (("wc", True), ("close", False)):
        o = ftmo.simulate(r, w, op, worst_case=wc)
        out[f"p_breach_{mode}"] = float(o.breach_before_pass.mean())
        if wc:
            ev_paths = o.payout_total - FEE + FEE * o.any_payout
            boot = np.random.default_rng(SEED + 1).integers(0, N_PATHS, (2_000, N_PATHS))
            evs = ev_paths[boot].mean(axis=1)
            out |= {"p_pass1": float(o.pass1.mean()), "p_pass_both": float(o.pass2.mean()),
                    "median_days_to_pass": float(np.nanmedian(o.days_to_pass)) if o.pass2.any() else float("nan"),
                    "p_payout_3m": float(o.payout_3m.mean()), "e_payout": float(o.payout_total.mean()),
                    "ev": ftmo.ev_per_attempt(o, FEE), "ev_lo90": float(np.percentile(evs, 5)),
                    "ev_hi90": float(np.percentile(evs, 95)), "breakeven_fee": ftmo.breakeven_fee(o)}
        else:
            out["p_pass_both_close"] = float(o.pass2.mean())
    return out


def boot_p_mean(x: np.ndarray, block: float, n: int = 10_000) -> float:
    """One-sided p of mean > 0, stationary bootstrap of the recentred series."""
    rng = np.random.default_rng(SEED)
    m = x.mean()
    means = np.empty(n)
    for k in range(0, n, 1_000):
        idx = ftmo.stationary_bootstrap_idx(len(x), 1_000, len(x), block, rng)
        means[k: k + 1_000] = (x[idx] - m).mean(axis=1)
    return float((np.sum(means >= m) + 1) / (n + 1))


def holm(p: dict[str, float]) -> dict[str, float]:
    keys = sorted(p, key=p.__getitem__)
    out, run_max = {}, 0.0
    for i, k in enumerate(keys):
        run_max = max(run_max, min(1.0, (len(keys) - i) * p[k]))
        out[k] = run_max
    return out


def pf(trades: pd.DataFrame) -> float:
    w, lo = trades.pnl[trades.pnl > 0].sum(), -trades.pnl[trades.pnl < 0].sum()
    return float(w / lo) if lo > 0 else float("inf")


def closed_in(trades: pd.DataFrame, name: str) -> pd.DataFrame:
    a, b = WIN[name]
    t = trades[~trades.open_at_end]
    return t[(t.exit_date >= a) & (t.exit_date <= b)]


def sleeve_daily(recs: pd.DataFrame, sleeves: tuple[str, ...]) -> pd.DataFrame:
    prev = recs.equity.shift(1)
    return pd.DataFrame({k: recs[f"v_{k}"].diff() / prev for k in sleeves})


def main() -> int:  # noqa: PLR0915
    OUT.mkdir(parents=True, exist_ok=True)
    frames = load_frames()
    res: dict = {"seed": SEED, "n_paths": N_PATHS, "fee_assumed": FEE}
    runs = {}
    for port, sl in (("headline", HEADLINE), ("full", FULL)):
        for r in GRID:
            recs, trades, _ = run(frames, Config(sleeves=sl, r_pct=r, throttle=THROTTLE))
            runs[(port, r)] = (recs, trades)
            print(f"ran {port} r={r}", flush=True)

    # block lengths on r = 0.5 records (scale-free), per window
    blocks = {}
    for port in ("headline", "full"):
        for w in WIN:
            x = window(runs[(port, 0.5)][0], w).ret.to_numpy()
            raw, b = block_len(x)
            blocks[f"{port}/{w}"] = {"raw": raw, "used": b}
    res["blocks"] = blocks
    acf = window(runs[("headline", 0.5)][0], "DEV-AB").ret
    pd.Series([acf.autocorr(k) for k in range(1, 41)], index=range(1, 41), name="acf").to_csv(OUT / "acf.csv")

    # 1) BASELINES FIRST (zero-edge), every r, DEV-A and DEV-B
    base = {}
    for port in ("headline", "full"):
        for r in GRID:
            for w in ("DEV-A", "DEV-B"):
                rec = window(runs[(port, r)][0], w)
                b = blocks[f"{port}/{w}"]["used"]
                base[f"{port}/{r}/{w}"] = {"zero_mean": mc(rec, b, "zero_mean"), "sign_flip": mc(rec, b, "sign_flip")}
    res["baseline"] = base
    (OUT / "baseline.json").write_text(json.dumps(base, indent=1))
    print("baselines written", flush=True)

    # 2) strategy grid on DEV-A, choose r; confirm on DEV-B
    strat, chosen = {}, {}
    for port in ("headline", "full"):
        for r in GRID:
            for w in ("DEV-A", "DEV-B"):
                rec = window(runs[(port, r)][0], w)
                strat[f"{port}/{r}/{w}"] = mc(rec, blocks[f"{port}/{w}"]["used"])
        ok = [r for r in GRID if strat[f"{port}/{r}/DEV-A"]["p_breach_wc"] <= 0.40]
        chosen[port] = max(ok, key=lambda r, p=port: strat[f"{p}/{r}/DEV-A"]["ev"]) if ok else None
    res["strategy"], res["chosen_r"] = strat, chosen

    # 3) gates (headline at the chosen r)
    r = chosen["headline"]
    gates = {}
    if r is not None:
        recs, trades = runs[("headline", r)]
        sb, bb = strat[f"headline/{r}/DEV-B"], base[f"headline/{r}/DEV-B"]["zero_mean"]
        xab = window(recs, "DEV-AB").ret.to_numpy()
        gates = {
            "G1": {"value": sb["p_pass_both"], "threshold": bb["p_pass_both"] + 0.15, "baseline": bb["p_pass_both"]},
            "G2": {"value": sb["ev"], "lo90": sb["ev_lo90"], "threshold": 0.0, "baseline": bb["ev"]},
            "G3": {"value": pf(closed_in(trades, "DEV-B")), "threshold": 1.15, "baseline": 1.0},
            "G4": {"value": float(xab.mean()), "p": boot_p_mean(xab, blocks["headline/DEV-AB"]["used"]),
                   "threshold": 0.05, "baseline": 0.0},
        }
        gates["G1"]["pass"] = gates["G1"]["value"] >= gates["G1"]["threshold"]
        gates["G2"]["pass"] = gates["G2"]["value"] > 0 and gates["G2"]["lo90"] > 0
        gates["G3"]["pass"] = gates["G3"]["value"] > 1.15
        gates["G4"]["pass"] = gates["G4"]["value"] > 0 and gates["G4"]["p"] < 0.05
    res["gates"] = gates
    res["verdict_dev"] = "PASS" if gates and all(g["pass"] for g in gates.values()) else "FAIL"

    # 4) descriptive: per-sleeve stats, Holm p, correlation, margin, cost sensitivity
    desc = {}
    for port, sl in (("headline", HEADLINE), ("full", FULL)):
        rr = chosen[port] or 0.5
        recs, trades = runs[(port, rr)]
        sd = sleeve_daily(recs, sl)
        rows = []
        for k in sl:
            for w in ("DEV-A", "DEV-B", "DEV-AB"):
                t = closed_in(trades[trades.sleeve == k], w)
                x = sd[k].loc[WIN[w][0]: WIN[w][1]]
                rows.append({"portfolio": port, "r": rr, "sleeve": k, "window": w, "closed": len(t),
                             "win_pct": float((t.pnl > 0).mean() * 100) if len(t) else np.nan, "pf": pf(t),
                             "net_usd": float(t.pnl.sum()), "swap_usd": float(t.swap.sum()),
                             "comm_usd": float(t.commission.sum()), "ann_ret_pct": float(x.mean() * 252 * 100),
                             "ann_vol_pct": float(x.std() * np.sqrt(252) * 100),
                             "sharpe": float(x.mean() / x.std() * np.sqrt(252)) if x.std() > 0 else np.nan})
        pd.DataFrame(rows).to_csv(OUT / f"sleeves_{port}.csv", index=False)
        xab = sd.loc[WIN["DEV-AB"][0]: WIN["DEV-AB"][1]]
        b = blocks[f"{port}/DEV-AB"]["used"]
        p_raw = {k: boot_p_mean(xab[k].fillna(0).to_numpy(), b) for k in sl}
        corr = xab.corr()
        corr.to_csv(OUT / f"corr_{port}.csv")
        roll = xab.rolling(60).corr()
        pair_mean = roll.groupby(level=0).apply(
            lambda m: m.to_numpy()[np.triu_indices(len(sl), 1)].mean() if m.notna().all().all() else np.nan)
        pair_mean.to_csv(OUT / f"rolling60_meancorr_{port}.csv")
        eq = recs.equity.loc[WIN["DEV-AB"][0]: WIN["DEV-AB"][1]]
        dd = float((eq / eq.cummax() - 1).min())
        desc[port] = {"r": rr, "p_raw": p_raw, "p_holm": holm(p_raw),
                      "mean_offdiag_corr": float(corr.to_numpy()[np.triu_indices(len(sl), 1)].mean()),
                      "rolling60_meancorr_p95": float(pair_mean.quantile(0.95)),
                      "ann_ret_pct_AB": float(window(recs, "DEV-AB").ret.mean() * 252 * 100),
                      "max_dd_pct_AB": dd * 100,
                      "max_gross_lev_r1": float(runs[(port, 1.0)][0].gross_lev.max()),
                      "days_lev_over_30_r1": int((runs[(port, 1.0)][0].gross_lev > 30).sum())}
        recs.to_csv(OUT / f"records_{port}_r{rr}.csv")
        trades.to_csv(OUT / f"trades_{port}_r{rr}.csv", index=False)
    if r is not None:
        recs2, trades2 = run(frames, Config(sleeves=HEADLINE, r_pct=r, throttle=THROTTLE,
                                            costs=Costs(stress_ticks=2, fx_markup=2.2, idx_markup=10.0,
                                                        wti_markup=10.0)))[:2]
        s2 = mc(window(recs2, "DEV-B"), blocks["headline/DEV-B"]["used"])
        desc["cost2x_headline_DEV-B"] = {"ev": s2["ev"], "p_pass_both": s2["p_pass_both"],
                                         "pf": pf(closed_in(trades2, "DEV-B"))}
    res["descriptive"] = desc
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({"chosen_r": chosen, "verdict_dev": res["verdict_dev"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
