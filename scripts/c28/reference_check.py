"""Cycle 28 Phase 1 verification: independent re-implementation vs the engine (PREREG §11).

Written from the PREREG text with plain Python loops. It does not import v17.c28.sleeves or v17.c28.engine logic;
it only reads the raw D1 frames, the FRED CSVs and the engine's output logs.

1. Sleeve targets: every sleeve, every date, every instrument must be identical.
2. Hand-check table: >= 12 trades per sleeve, spread over 2016-2021. For each: entry/exit fill price, sigma,
   units, gross P&L, commission and financing recomputed here and compared with the engine trade log.
3. Open-risk cap: on every entry date the open risk after fills is <= 3 %, and scaled entries fill it exactly.

Usage: PYTHONPATH=src python scripts/c28/reference_check.py
Outputs: out/c28/verify/handcheck_<sleeve>.csv, out/c28/verify/summary.txt
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import pandas as pd

from v17.c28 import data
from v17.c28.engine import Config, Costs
from v17.c28.run import FULL, run

OUT = Path("out/c28/verify")
CCYS = ["USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF"]
USD_PAIR = {"EUR": ("EURUSD", 1), "GBP": ("GBPUSD", 1), "AUD": ("AUDUSD", 1), "NZD": ("NZDUSD", 1),
            "JPY": ("USDJPY", -1), "CAD": ("USDCAD", -1), "CHF": ("USDCHF", -1)}
IDX = ["NAS100", "SPX500", "US30"]
SLOTS = {"C1": 4, "C2": 4, "C3": 3, "C4": 4, "X1": 12, "X2": 3}
R_PCT = 0.5
TOL = 1e-6


# ---------------------------------------------------------------- raw inputs as plain lists/dicts
def load_inputs() -> tuple[dict, list, dict, dict]:
    frames = {s: data.load(s) for s in data.ALL}
    own = {s: [(d, float(c)) for d, c in zip(fr.index, fr.c, strict=True)] for s, fr in frames.items()}
    union = sorted({d for s in own for d, _ in own[s]})
    ff: dict[str, dict] = {}
    for s in own:
        m = dict(own[s])
        last = math.nan
        ff[s] = {}
        for d in union:
            if d in m:
                last = m[d]
            ff[s][d] = last
    rates = {}
    for c in CCYS:
        with open(f"out/c28/rate_{c}.csv") as fh:
            rows = list(csv.reader(fh))[1:]
        rates[c] = {pd.Timestamp(a): float(b) for a, b in rows if b not in ("", ".")}
    return frames, union, ff, {"own": own, "rates": rates}


def rate_at(rates: dict, ccy: str, d: pd.Timestamp) -> float:
    """FRED value of the month before d's month (latest available at or before it)."""
    y, m = (d.year, d.month - 1) if d.month > 1 else (d.year - 1, 12)
    key = pd.Timestamp(y, m, 1)
    cands = [k for k in rates[ccy] if k <= key]
    return rates[ccy][max(cands)] if cands else math.nan


def is_month_end(dates: list, i: int) -> bool:
    return i == len(dates) - 1 or dates[i + 1].month != dates[i].month


# ---------------------------------------------------------------- reference sleeves
def ref_c1(union: list, ff: dict, rates: dict) -> dict:
    tgt = {p: {} for p, _ in USD_PAIR.values()}
    cur = dict.fromkeys(tgt, 0)
    for i, d in enumerate(union):
        if is_month_end(union, i):
            rk = {c: rate_at(rates, c, d) for c in CCYS}
            if any(math.isnan(v) for v in rk.values()):
                cur = dict.fromkeys(tgt, 0)
                for p in tgt:
                    tgt[p][d] = 0
                continue
            order = sorted(CCYS, key=lambda c: -rk[c])
            new = dict.fromkeys(tgt, 0)
            for c, side in [(order[0], 1), (order[1], 1), (order[-2], -1), (order[-1], -1)]:
                if c == "USD":
                    continue
                pair, orient = USD_PAIR[c]
                want = side * orient
                if i >= 199:
                    sma = sum(ff[pair][union[j]] for j in range(i - 199, i + 1)) / 200
                    px = ff[pair][d]
                    if (want > 0 and px > sma) or (want < 0 and px < sma):
                        new[pair] = want
            cur = new
        for p in tgt:
            tgt[p][d] = cur[p]
    return tgt


def ref_c2(union: list, ff: dict, rates: dict) -> dict:
    tgt = {p: {} for p, _ in USD_PAIR.values()}
    cur = dict.fromkeys(tgt, 0)
    prev_me = None
    for i, d in enumerate(union):
        if is_month_end(union, i):
            if prev_me is not None and any(math.isnan(rate_at(rates, c, prev_me)) for c in CCYS):
                cur = dict.fromkeys(tgt, 0)
            elif prev_me is not None:
                xs = {}
                for c, (pair, orient) in USD_PAIR.items():
                    spot = (ff[pair][d] / ff[pair][prev_me] - 1) * orient
                    xs[c] = spot + (rate_at(rates, c, prev_me) - rate_at(rates, "USD", prev_me)) / 1200
                order = sorted(xs, key=lambda c: -xs[c])
                cur = dict.fromkeys(tgt, 0)
                for c, side in [(order[0], 1), (order[1], 1), (order[-2], -1), (order[-1], -1)]:
                    pair, orient = USD_PAIR[c]
                    cur[pair] = side * orient
            prev_me = d
        for p in tgt:
            tgt[p][d] = cur[p]
    return tgt


def _spread_to_union(own_t: dict, union: list) -> dict:
    out, last = {}, 0
    for d in union:
        if d in own_t:
            last = own_t[d]
        out[d] = last
    return out


def ref_c3(union: list, own: dict) -> dict:
    tgt = {}
    for s in IDX:
        ds = [d for d, _ in own[s]]
        t = {}
        k = 0
        for i, d in enumerate(ds):
            k = 1 if i == 0 or ds[i - 1].month != d.month else k + 1
            t[d] = 1 if (is_month_end(ds, i) or k in (1, 2)) else 0
        tgt[s] = _spread_to_union(t, union)
    return tgt


def ref_c4(union: list, own: dict) -> dict:
    tgt = {}
    for s in [*IDX, "WTI"]:
        ds = [d for d, _ in own[s]]
        cs = [c for _, c in own[s]]
        me_px: list[float] = []
        t, cur = {}, 0
        for i, d in enumerate(ds):
            if is_month_end(ds, i):
                me_px.append(cs[i])
                cur = 1 if len(me_px) >= 10 and cs[i] > sum(me_px[-10:]) / 10 else 0
            t[d] = cur
        tgt[s] = _spread_to_union(t, union)
    return tgt


def ref_x1(union: list, own: dict) -> dict:
    tgt = {}
    for s in own:
        ds = [d for d, _ in own[s]]
        cs = [c for _, c in own[s]]
        me_px: list[float] = []
        t, cur = {}, 0
        for i, d in enumerate(ds):
            if is_month_end(ds, i):
                me_px.append(cs[i])
                if len(me_px) >= 13:
                    r = me_px[-2] / me_px[-13] - 1
                    cur = (r > 0) - (r < 0)
                else:
                    cur = 0
            t[d] = cur
        tgt[s] = _spread_to_union(t, union)
    return tgt


def ref_rsi2(cs: list[float]) -> list[float]:
    """Wilder RSI(2): first average = simple mean of the first 2 changes, then Wilder smoothing."""
    out = [math.nan] * len(cs)
    g = [max(cs[i] - cs[i - 1], 0.0) for i in range(1, len(cs))]
    lo = [max(cs[i - 1] - cs[i], 0.0) for i in range(1, len(cs))]
    ag, al = (g[0] + g[1]) / 2, (lo[0] + lo[1]) / 2
    for i in range(2, len(cs)):
        if i > 2:
            ag = (ag + g[i - 1]) / 2
            al = (al + lo[i - 1]) / 2
        out[i] = 50.0 if ag == al == 0 else 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def ref_x2(union: list, own: dict) -> dict:
    tgt = {}
    for s in IDX:
        ds = [d for d, _ in own[s]]
        cs = [c for _, c in own[s]]
        rsi = ref_rsi2(cs)
        t, held = {}, 0
        for i, d in enumerate(ds):
            sma200 = sum(cs[i - 199: i + 1]) / 200 if i >= 199 else math.nan
            sma5 = sum(cs[i - 4: i + 1]) / 5 if i >= 4 else math.nan
            if held:
                held += 1
                if cs[i] > sma5 or held > 10:
                    held = 0
            elif not math.isnan(sma200) and cs[i] > sma200 and rsi[i] < 10:
                held = 1
            t[d] = 1 if held else 0
        tgt[s] = _spread_to_union(t, union)
    return tgt


# ---------------------------------------------------------------- reference trade arithmetic
def ref_sigma(union: list, ff: dict, sym: str, d: pd.Timestamp) -> float:
    """EWMA lambda 0.94 of squared close-to-close returns over union dates up to d, seeded with the first
    squared return, NaN before 60 returns."""
    var, n = None, 0
    for i in range(1, len(union)):
        a, b = ff[sym][union[i - 1]], ff[sym][union[i]]
        if math.isnan(a) or math.isnan(b):
            continue
        r = b / a - 1
        var = r * r if var is None else 0.94 * var + 0.06 * r * r
        n += 1
        if union[i] == d:
            break
    return math.sqrt(var) if n >= 60 else math.nan


def usd_quote(sym: str, ff: dict, d: pd.Timestamp) -> float:
    if sym == "EURGBP":
        return ff["GBPUSD"][d]
    if sym in ("USDJPY", "USDCAD", "USDCHF"):
        return 1 / ff[sym][d]
    return 1.0


def notional(sym: str, units: float, px: float, ff: dict, d: pd.Timestamp) -> float:
    if sym in ("USDJPY", "USDCAD", "USDCHF"):
        return units
    if sym == "EURGBP":
        return units * ff["EURUSD"][d]
    return units * px


def tick(sym: str) -> float:
    return {"USDJPY": 0.001, "NAS100": 0.01, "SPX500": 0.01, "US30": 0.01, "WTI": 0.001}.get(sym, 0.00001)


def fin_rate(sym: str, sign: int, rates: dict, d: pd.Timestamp) -> float:
    usd = rate_at(rates, "USD", d) / 100
    if sym in data.FX:
        b, q = sym[:3], sym[3:]
        return -(rate_at(rates, b, d) - rate_at(rates, q, d)) / 100 * sign + 0.011
    if sym == "WTI" or sign > 0:
        return usd + 0.05
    return max(0.05 - usd, 0.005)


def check_trade(tr: pd.Series, frames: dict, union: list, ff: dict, rates: dict, prev_eq: dict) -> dict:
    s, d0, d1, sg = tr.sym, tr.entry_date, tr.exit_date, int(tr.sign)
    f0, f1 = frames[s].loc[d0], frames[s].loc[d1]
    entry = f0.fill_ask + tick(s) if sg > 0 else f0.fill_bid - tick(s)
    exitp = f1.fill_bid - tick(s) if sg > 0 else f1.fill_ask + tick(s)
    dec = union[union.index(d0) - 1]  # decision close = previous union session
    sig = ref_sigma(union, ff, s, dec)
    eq0 = prev_eq[d0]
    full_risk = 4 * R_PCT / 100 / SLOTS[tr.sleeve]
    units = tr.risk_frac * eq0 / (2 * sig) / (1.0 if s in ("USDJPY", "USDCAD", "USDCHF")
                                                  else ff["EURUSD"][d0] if s == "EURGBP" else entry)
    gross = sg * units * (exitp - entry) * usd_quote(s, ff, d1)
    comm = 2 * (2.5 * units / 1e5 if s in data.FX else 0.0)
    swap = 0.0
    for d in union[union.index(d0): union.index(d1)]:
        wd = d.dayofweek
        mult = 3 if (s in data.FX and wd == 2) or (s not in data.FX and wd == 4) else 1
        swap += notional(s, units, ff[s][d], ff, d) * fin_rate(s, sg, rates, d) / 365 * mult
    row = {"sleeve": tr.sleeve, "sym": s, "sign": sg, "entry_date": d0.date(), "exit_date": d1.date(),
           "entry_px_eng": tr.entry_px, "entry_px_ref": entry, "exit_px_eng": tr.exit_px, "exit_px_ref": exitp,
           "sigma_ref": sig, "risk_frac_eng": tr.risk_frac, "risk_full": full_risk,
           "units_eng": tr.units, "units_ref": units, "gross_eng": tr.gross, "gross_ref": gross,
           "comm_eng": tr.commission, "comm_ref": comm, "swap_eng": tr.swap, "swap_ref": swap}
    ok = (abs(entry - tr.entry_px) < 1e-9 and abs(exitp - tr.exit_px) < 1e-9
          and abs(units / tr.units - 1) < TOL and abs(gross - tr.gross) < 1e-4 + TOL * abs(gross)
          and abs(comm - tr.commission) < 1e-6 and abs(swap - tr.swap) < 1e-4 + TOL * abs(swap)
          and tr.risk_frac <= full_risk + 1e-12)
    row["match"] = "MATCH" if ok else "MISMATCH"
    return row


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    frames, union, ff, extra = load_inputs()
    own, rates = extra["own"], extra["rates"]
    lines: list[str] = []
    recs, trades, targets = run(frames, Config(sleeves=FULL, r_pct=R_PCT, costs=Costs()))

    # 1) targets
    ref = {"C1": ref_c1(union, ff, rates), "C2": ref_c2(union, ff, rates), "C3": ref_c3(union, own),
           "C4": ref_c4(union, own), "X1": ref_x1(union, own), "X2": ref_x2(union, own)}
    all_ok = True
    for k, cols in ref.items():
        eng = targets[k].reindex(union).ffill().fillna(0.0)
        bad = sum(int(eng.at[d, s]) != v for s, col in cols.items() for d, v in col.items())
        n = sum(len(col) for col in cols.values())
        lines.append(f"targets {k}: {n} cells, {bad} differ -> {'MATCH' if bad == 0 else 'MISMATCH'}")
        all_ok &= bad == 0

    # 2) hand-check trades
    prev_eq = dict(zip(recs.index[1:], recs.equity.iloc[:-1], strict=True))
    for k in FULL:
        tk = trades[(trades.sleeve == k) & ~trades.open_at_end].sort_values("entry_date").reset_index(drop=True)
        pick = tk.iloc[sorted({round(x) for x in [i * (len(tk) - 1) / 11 for i in range(12)]})]
        rows = [check_trade(tr, frames, union, ff, rates, prev_eq) for _, tr in pick.iterrows()]
        pd.DataFrame(rows).to_csv(OUT / f"handcheck_{k}.csv", index=False)
        nm = sum(r["match"] == "MATCH" for r in rows)
        lines.append(f"handcheck {k}: {nm}/{len(rows)} trades MATCH (of {len(tk)} engine trades)")
        all_ok &= nm == len(rows)

    # 3) open-risk cap
    worst_over, n_scaled, scaled_not_full = 0.0, 0, 0
    full = {k: 4 * R_PCT / 100 / SLOTS[k] for k in FULL}
    for d in sorted(trades.entry_date.unique()):
        live = trades[(trades.entry_date <= d) & ((trades.exit_date > d) | trades.open_at_end)]
        tot = live.risk_frac.sum()
        worst_over = max(worst_over, tot - 0.03)
        new = trades[trades.entry_date == d]
        if any(new.risk_frac < new.sleeve.map(full) - 1e-12):
            n_scaled += 1
            scaled_not_full += abs(tot - 0.03) > 1e-9
    lines.append(f"cap: max(open risk - 3%) = {worst_over:+.2e}; scaled entry days {n_scaled}, "
                 f"of which not filled to 3% exactly: {scaled_not_full}")
    all_ok &= worst_over <= 1e-9 and scaled_not_full == 0
    # 4) accounting: final equity = start + sum of trade P&L (open positions marked); worst <= equity <= best
    gap = recs.equity.iloc[-1] - (10_000.0 + trades.pnl.sum())
    order_ok = bool((recs.worst <= recs.equity + 1e-9).all() and (recs.best >= recs.equity - 1e-9).all())
    lines.append(f"accounting: final equity - (10k + sum pnl) = {gap:+.2e}; worst<=equity<=best all days: {order_ok}")
    all_ok &= abs(gap) < 1e-6 and order_ok
    lines.append("OVERALL: " + ("MATCH" if all_ok else "MISMATCH"))
    (OUT / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
