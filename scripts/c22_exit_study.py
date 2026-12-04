"""c22 exit study (pre-registered in out/c22/exit_study/PREREG.md).

Reuses c22 entry generation unchanged (verbatim copy of run_slot_c22 up to the fill) and evaluates
a 24-config exit grid on DEV 2021-2024 only. HO is never loaded into the analysis.

Outputs (out/c22/exit_study/): mfe_mae.csv, grid_dev.csv, best_per_slot.csv, hand_check.csv, ftmo_mc.csv
"""
from __future__ import annotations

from dataclasses import dataclass
import itertools
from pathlib import Path
import sys

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from run_c22_silver_bullet import load_calendar_blackout_df, load_m1_symbol  # noqa: E402
from v17.setups import c22_silver_bullet as sb  # noqa: E402

OUT = REPO / "out" / "c22" / "exit_study"
NY = "America/New_York"
NS = 10**9
DEV = ("2021-01-01", "2024-12-31")
TP_GRID = (0.5, 0.75, 1.0, 1.25, 1.5, 2.0)
SL_GRID = (1.0, 0.75)
PARTIAL_GRID = (False, True)
N_CONFIGS = len(TP_GRID) * len(SL_GRID) * len(PARTIAL_GRID)
GATES = {"win": 0.60, "pf": 1.3, "p": 0.05 / N_CONFIGS, "dd": 16.0, "tpd": 0.2}
BLOCK, N_BOOT, SEED = 10, 10_000, 0


@dataclass(frozen=True)
class Entry:
    symbol: str
    window: str
    day: object
    side: int
    entry: float
    d_orig: float
    fill_i: int
    sess_end_i: int


# ---------------------------------------------------------------- entries (verbatim run_slot_c22 logic)
def dev_entries(b: sb.Bars, symbol: str, window: str, cal: pd.DataFrame) -> list[Entry]:
    m5 = sb.build_m5(b)
    ph5, pl5 = sb.pivot_flags(m5.h, m5.l, sb.PIVOT_LEFT, sb.PIVOT_RIGHT)
    daily_df = sb.build_daily_df(b)
    sp = sb.SPECS[symbol]
    (sh, sm), (eh, em) = sb.WINDOWS[window]
    (end_h, end_m) = sb.SESSION_ENDS[window]
    out: list[Entry] = []
    for day in pd.date_range(DEV[0], DEV[1], freq="B"):
        d = day.date()
        ctx = sb.compute_day_context(b, d, window, daily_df)
        if ctx is None or ctx.dol_side == 0 or ctx.adr_exhausted:
            continue
        d0_ns = pd.Timestamp(d).tz_localize(NY).tz_convert("UTC").value
        ws_ns = d0_ns + (sh * 3600 + sm * 60) * NS
        we_ns = d0_ns + (eh * 3600 + em * 60) * NS
        sess_end_ns = d0_ns + (end_h * 3600 + end_m * 60) * NS
        if cal is not None and not cal.empty:
            from v17.data.calendar.blackout import SYMBOL_CURRENCY_MAP, is_in_blackout
            if is_in_blackout(ws_ns, cal, SYMBOL_CURRENCY_MAP.get(symbol, ["USD"])):
                continue
        m5_start = int(np.searchsorted(m5.ts_start, ws_ns))
        m5_end = int(np.searchsorted(m5.ts_close, we_ns))
        if m5_end <= m5_start + 2:
            continue
        m1_ws_idx = np.searchsorted(b.ts, ws_ns)
        cur_spread = float(b.ask_c[m1_ws_idx] - b.bid_c[m1_ws_idx]) if m1_ws_idx < len(b.ts) else 0.0001
        setup = sb.find_setup(m5, ph5, pl5, m5_start, m5_end, ctx, sp, cur_spread)
        if setup is None:
            continue
        m1_start_fill = setup.c3_close_m1 + 1
        m1_sess_end = int(np.searchsorted(b.ts, sess_end_ns)) - 1
        if m1_sess_end <= m1_start_fill:
            continue
        fill_i = -1
        for m in range(m1_start_fill, m1_sess_end):
            if setup.side == 1 and b.bid_l[m] <= setup.anchor_px:
                break
            if setup.side == -1 and b.ask_h[m] >= setup.anchor_px:
                break
            if setup.side == 1 and b.ask_l[m] <= setup.entry_px:
                fill_i = m
                break
            if setup.side == -1 and b.bid_h[m] >= setup.entry_px:
                fill_i = m
                break
        if fill_i < 0:
            continue
        out.append(Entry(symbol, window, d, setup.side, setup.entry_px, setup.risk_dist, fill_i, m1_sess_end))
    return out


# ---------------------------------------------------------------- MFE / MAE
def mfe_mae(b: sb.Bars, side: int, entry: float, d: float, start: int, end: int,
            levels: tuple[float, ...] = (0.5, 1.0, 1.5, 2.0)) -> dict:
    """Bid/ask-correct excursions in R (unit d) over bars [start, end], plus first-touch flags.

    Long: favourable = bid high, adverse = bid low (exit side). Short: favourable = ask low,
    adverse = ask high. `reach_<L>` is True if +L R was touched strictly before the -1R level
    (entry - side*d); a bar touching both counts as stop first (pessimistic, as execute_trade_m1).
    """
    if side == 1:
        fav = (b.bid_h[start:end + 1] - entry) / d
        adv = (entry - b.bid_l[start:end + 1]) / d
        adv_open = (entry - b.bid_o[start:end + 1]) / d
    else:
        fav = (entry - b.ask_l[start:end + 1]) / d
        adv = (b.ask_h[start:end + 1] - entry) / d
        adv_open = (b.ask_o[start:end + 1] - entry) / d
    res = {"mfe_r": float(fav.max()), "mae_r": float(adv.max())}
    stop_bar = next((k for k in range(len(adv)) if adv_open[k] >= 1.0 or adv[k] >= 1.0), None)
    for lv in levels:
        hit = next((k for k in range(len(fav)) if fav[k] >= lv), None)
        res[f"reach_{lv}"] = hit is not None and (stop_bar is None or hit < stop_bar)
    return res


# ---------------------------------------------------------------- exit simulation
def simulate(b: sb.Bars, e: Entry, tp_r: float, sl_mult: float, partial: bool, sp: sb.Spec) -> tuple[float, int, int]:
    """Returns (trade R in units of the stop used, exit bar, reason 1=SL 2=TP 3=time)."""
    s, entry = e.side, e.entry
    d = sl_mult * e.d_orig
    sl = entry - s * d
    tp = entry + s * tp_r * d
    part_lvl = entry + s * d
    part_pending = partial and tp_r > 1.0
    rem = 1.0
    pnl = 0.0  # price-unit PnL, size-weighted, before commission

    def leg(px: float, reason: int, w: float) -> float:
        slip = sp.slip if reason != 2 else 0.0
        adj = px - slip if s == 1 else px + slip
        return w * (adj - entry) * s

    for k in range(e.fill_i + 1, e.sess_end_i + 1):
        if s == 1:
            o, hi, lo = b.bid_o[k], b.bid_h[k], b.bid_l[k]
            beyond_open, sl_hit = o <= sl, lo <= sl
            reach = lambda lvl: hi >= lvl  # noqa: E731
        else:
            o, hi, lo = b.ask_o[k], b.ask_h[k], b.ask_l[k]
            beyond_open, sl_hit = o >= sl, hi >= sl
            reach = lambda lvl: lo <= lvl  # noqa: E731
        if beyond_open:
            return (pnl + leg(o, 1, rem) - sp.commission_rt) / d, k, 1
        if sl_hit:
            return (pnl + leg(sl, 1, rem) - sp.commission_rt) / d, k, 1
        if part_pending and reach(part_lvl):
            pnl += leg(part_lvl, 2, 0.5)
            rem, sl, part_pending = 0.5, entry, False
            continue  # breakeven stop and target apply from the next bar
        if reach(tp):
            return (pnl + leg(tp, 2, rem) - sp.commission_rt) / d, k, 2
    k = e.sess_end_i
    px = b.bid_c[k] if s == 1 else b.ask_c[k]
    return (pnl + leg(px, 3, rem) - sp.commission_rt) / d, k, 3


# ---------------------------------------------------------------- metrics
def max_dd(r: np.ndarray) -> float:
    eq = np.r_[0.0, np.cumsum(r)]
    return float((np.maximum.accumulate(eq) - eq).max())


def block_boot_p(r: np.ndarray) -> float:
    n = len(r)
    rng = np.random.default_rng(SEED)
    nb = -(-n // BLOCK)
    starts = rng.integers(0, n, size=(N_BOOT, nb))
    idx = (starts[:, :, None] + np.arange(BLOCK)[None, None, :]) % n
    centred = r - r.mean()
    means = centred[idx.reshape(N_BOOT, -1)[:, :n]].mean(axis=1)
    return float((means >= r.mean()).mean())


def metrics(r: np.ndarray, n_days: int) -> dict:
    w, l_ = r[r > 0], r[r < 0]
    return {
        "n": len(r), "win": float(np.mean(r > 0)), "avgW": float(w.mean()) if len(w) else 0.0,
        "avgL": float(l_.mean()) if len(l_) else 0.0,
        "PF": float(w.sum() / -l_.sum()) if len(l_) else float("inf"), "meanR": float(r.mean()),
        "sharpe": float(r.mean() / r.std(ddof=1)), "ddR": max_dd(r), "p_boot": block_boot_p(r),
        "tpd": len(r) / n_days,
    }


def metrics_independent(rs: list[float]) -> tuple[float, float, float]:
    """Plain-Python win rate, PF and max DD (no numpy) for the match check."""
    wins = 0
    gw = gl = 0.0
    eq = peak = dd = 0.0
    for x in rs:
        if x > 0:
            wins += 1
            gw += x
        elif x < 0:
            gl -= x
        eq += x
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
    return wins / len(rs), gw / gl, dd


def ftmo_mc(r: np.ndarray, exit_day: np.ndarray, runs: int = 10_000) -> dict:
    days = [r[exit_day == dd] for dd in pd.unique(exit_day)]
    rng = np.random.default_rng(SEED)
    out = {"pass": 0, "fail": 0, "unresolved": 0}
    for _ in range(runs):
        cum, res = 0.0, "unresolved"
        for j in rng.permutation(len(days)):
            day_pnl = 0.0
            for x in days[j]:
                cum += x
                day_pnl += x
                if day_pnl <= -10.0 or cum <= -20.0:
                    res = "fail"
                    break
                if cum >= 20.0:
                    res = "pass"
                    break
            if res != "unresolved":
                break
        out[res] += 1
    return {k: v / runs for k, v in out.items()}


# ---------------------------------------------------------------- main
def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cal = load_calendar_blackout_df()
    bars: dict[str, sb.Bars] = {}
    entries: list[Entry] = []
    for window, sym in sb.CURATED_SLOTS:
        if sym not in bars:
            bars[sym] = sb.prepare(load_m1_symbol(sym))
        entries += dev_entries(bars[sym], sym, window, cal)
    n_days = len(pd.bdate_range(*DEV))
    print(f"DEV entries: {len(entries)} | weekdays: {n_days}", flush=True)

    # Parity gate: original exits must reproduce the existing DEV ledger exactly.
    ledger = pd.read_csv(REPO / "out" / "c22" / "live_slots_trades.csv")
    ledger = ledger[(ledger.period == "DEV") & [(w, s) in set(sb.CURATED_SLOTS) for w, s in zip(ledger.window, ledger.symbol)]]
    ledger = ledger.set_index(["day", "symbol", "window"])
    mism = 0
    for e in entries:
        r, k, reason = simulate(bars[e.symbol], e, 2.0, 1.0, False, sb.SPECS[e.symbol])
        row = ledger.loc[(str(e.day), e.symbol, e.window)]
        if not (int(row.fill_i) == e.fill_i and int(row.exit_i) == k and int(row.reason) == reason and abs(row.r - r) < 1e-9):
            mism += 1
    if len(entries) != len(ledger) or mism:
        print(f"PARITY FAILED: entries {len(entries)} vs ledger {len(ledger)}, mismatches {mism}. Stopping.")
        return 1
    print(f"parity OK: {len(entries)}/{len(ledger)} trades identical to the ledger", flush=True)

    exit_ts = {}
    # MFE / MAE (original R)
    mm = []
    for e in entries:
        b = bars[e.symbol]
        x = mfe_mae(b, e.side, e.entry, e.d_orig, e.fill_i + 1, e.sess_end_i)
        mm.append({"day": e.day, "symbol": e.symbol, "window": e.window, "side": e.side, **x})
    mm_df = pd.DataFrame(mm)
    mm_df.to_csv(OUT / "mfe_mae.csv", index=False)

    # Grid
    rows, per_cfg = [], {}
    for tp_r, sl_mult, partial in itertools.product(TP_GRID, SL_GRID, PARTIAL_GRID):
        recs = []
        for e in entries:
            r, k, reason = simulate(bars[e.symbol], e, tp_r, sl_mult, partial, sb.SPECS[e.symbol])
            recs.append((bars[e.symbol].ts[k], e.symbol, e.window, str(e.day), r, reason, k))
        df = pd.DataFrame(recs, columns=["exit_ts", "symbol", "window", "day", "r", "reason", "exit_i"])
        df = df.sort_values(["exit_ts", "symbol"], kind="mergesort").reset_index(drop=True)
        m = metrics(df.r.to_numpy(), n_days)
        cfg = f"TP{tp_r}/SL{sl_mult}/{'P' if partial else '-'}"
        m.update({"config": cfg, "tp_r": tp_r, "sl_mult": sl_mult, "partial": partial,
                  "p_bonf": min(1.0, m["p_boot"] * N_CONFIGS)})
        m["pass"] = (m["win"] >= GATES["win"] and m["PF"] >= GATES["pf"] and m["p_boot"] <= GATES["p"]
                     and m["ddR"] <= GATES["dd"] and m["tpd"] >= GATES["tpd"])
        rows.append(m)
        per_cfg[cfg] = df
    grid = pd.DataFrame(rows)[["config", "tp_r", "sl_mult", "partial", "n", "win", "avgW", "avgL", "PF", "meanR",
                                "sharpe", "ddR", "p_boot", "p_bonf", "tpd", "pass"]]
    grid.to_csv(OUT / "grid_dev.csv", index=False)

    passing = grid[grid["pass"]]
    best = (passing if len(passing) else grid).sort_values("meanR", ascending=False).iloc[0]
    bdf = per_cfg[best.config]
    bdf.groupby(["window", "symbol"]).r.agg(
        n="count", win=lambda x: float((x > 0).mean()), meanR="mean", sumR="sum").reset_index().to_csv(
        OUT / "best_per_slot.csv", index=False)

    # Match check
    w2, pf2, dd2 = metrics_independent(bdf.r.tolist())
    match = abs(w2 - best.win) < 5e-5 and abs(pf2 - best.PF) < 5e-5 and abs(dd2 - best.ddR) < 5e-5
    print(f"match check ({best.config}): win {best.win:.4f}/{w2:.4f} PF {best.PF:.4f}/{pf2:.4f} "
          f"DD {best.ddR:.4f}/{dd2:.4f} -> {'MATCH' if match else 'MISMATCH'}")

    # Hand-check: 5 trades of the best config, mixed exit reasons, against raw (unprepared) M1 rows.
    pick = pd.concat([bdf[bdf.reason == rr].head(2) for rr in (1, 2, 3)]).head(5)
    ent_by_key = {(str(e.day), e.symbol, e.window): e for e in entries}
    hc = []
    raw_cache: dict[str, pd.DataFrame] = {}
    for _, t in pick.iterrows():
        e = ent_by_key[(t.day, t.symbol, t.window)]
        if t.symbol not in raw_cache:
            raw_df = load_m1_symbol(t.symbol)
            raw_df.index = raw_df["ts_utc"].to_numpy(np.int64)
            raw_cache[t.symbol] = raw_df[~raw_df.index.duplicated()].sort_index()
        raw = raw_cache[t.symbol]
        b = bars[t.symbol]
        d = best.sl_mult * e.d_orig
        bar = raw.loc[b.ts[int(t.exit_i)]]
        hc.append({
            "day": t.day, "symbol": t.symbol, "side": "BUY" if e.side == 1 else "SELL",
            "fill_ny": str(pd.Timestamp(b.ts[e.fill_i], tz="UTC").tz_convert(NY))[:16],
            "entry": e.entry, "SL": e.entry - e.side * d, "TP": e.entry + e.side * best.tp_r * d,
            "exit_bar_ny": str(pd.Timestamp(b.ts[int(t.exit_i)], tz="UTC").tz_convert(NY))[:16],
            "exit_reason": {1: "SL", 2: "TP", 3: "time"}[int(t.reason)],
            "raw_bid_o/h/l/c": f"{bar.bid_o}/{bar.bid_h}/{bar.bid_l}/{bar.bid_c}",
            "raw_ask_o/h/l/c": f"{bar.ask_o}/{bar.ask_h}/{bar.ask_l}/{bar.ask_c}",
            "R": round(float(t.r), 4),
        })
    pd.DataFrame(hc).to_csv(OUT / "hand_check.csv", index=False)

    # FTMO Monte Carlo: best config and original config.
    mc = []
    for cfg in dict.fromkeys([best.config, "TP2.0/SL1.0/-"]):
        df = per_cfg[cfg]
        day = pd.to_datetime(df.exit_ts, utc=True).dt.tz_convert(NY).dt.date.to_numpy()
        mc.append({"config": cfg, **ftmo_mc(df.r.to_numpy(), day)})
    pd.DataFrame(mc).to_csv(OUT / "ftmo_mc.csv", index=False)
    print("done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
