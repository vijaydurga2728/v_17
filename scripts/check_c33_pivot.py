"""Cycle 33 independent re-implementation: plain per-bar state machine.

Imports nothing from v17.setups.c33_pivot. Reads the same data files and cost.py constants (inputs).
Rules: docs/superpowers/specs/2026-12-21-c33-pivot-prereg.md sections 1-3 and 11.

Usage: python scripts/check_c33_pivot.py SYMBOL OUT_CSV [--spread-mult 1.0] [--period dev|holdout]
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
from zoneinfo import ZoneInfo

import pyarrow.parquet as pq

from v17.backtest.cost import COST_MODEL, PIP_SCALE

NY = ZoneInfo("America/New_York")
PAIRED = {"USA500IDXUSD", "USA30IDXUSD", "USDJPY", "AUDUSD"}
INDICES = {"USA500IDXUSD", "USA30IDXUSD", "USATECHIDXUSD"}
KS = [1.5, 1.75, 2.0]
FR = [0.5, 0.25, 0.25]


def read_bars(symbol):
    rows = []
    if symbol in PAIRED:
        for f in sorted(glob.glob(f"data/bars_m1_paired/{symbol}/**/*.parquet", recursive=True)):
            t = pq.read_table(f).to_pydict()
            for i in range(len(t["ts_utc"])):
                o = (t["bid_o"][i] + t["ask_o"][i]) / 2.0
                h = (t["bid_h"][i] + t["ask_h"][i]) / 2.0
                lo = (t["bid_l"][i] + t["ask_l"][i]) / 2.0
                c = (t["bid_c"][i] + t["ask_c"][i]) / 2.0
                v = t["bid_volume"][i] + t["ask_volume"][i]
                rows.append((t["ts_utc"][i], o, h, lo, c, v))
    else:
        for f in sorted(glob.glob(f"data/parquet/{symbol}/1m/**/*.parquet", recursive=True)):
            tab = pq.read_table(f)
            ts = tab.column("ts").cast("int64").to_pylist()  # microseconds UTC
            cols = [tab.column(k).to_pylist() for k in ("open", "high", "low", "close", "volume")]
            for i in range(len(ts)):
                rows.append((ts[i] * 1000, cols[0][i], cols[1][i], cols[2][i], cols[3][i], cols[4][i]))
    rows = [r for r in rows if not (r[1] == r[2] == r[3] == r[4] and r[5] == 0)]
    rows.sort(key=lambda r: r[0])
    out, last = [], None
    for r in rows:
        if r[0] != last:
            out.append(r)
            last = r[0]
    return out


_offset_cache = {}


def trading_day(ts_ns):
    hour_key = ts_ns // 3_600_000_000_000
    off = _offset_cache.get(hour_key)
    if off is None:
        u = dt.datetime.fromtimestamp(hour_key * 3600, tz=dt.timezone.utc)
        off = u.astimezone(NY).utcoffset()
        _offset_cache[hour_key] = off
    u = dt.datetime(1970, 1, 1) + dt.timedelta(microseconds=ts_ns // 1000)
    return (u + off + dt.timedelta(hours=7)).date()


def run(symbol, spread_mult=1.0, swap=0.02, period="dev"):
    pip = 1.0 / PIP_SCALE[symbol]
    cm = COST_MODEL[symbol]
    hs = float(cm["spread_pips"]) * pip / 2.0 * spread_mult
    sl = float(cm["slippage_pips_per_side"]) * pip
    if period == "dev":
        lo_day = dt.date(2018, 4, 12) if symbol in INDICES else None
        hi_day = dt.date(2023, 12, 29)
        first_trade = dt.date(2018, 4, 16) if symbol in INDICES else None
    else:
        lo_day, hi_day, first_trade = dt.date(2023, 12, 29), dt.date(2100, 1, 1), dt.date(2024, 1, 1)

    bars = []
    for r in read_bars(symbol):
        d = trading_day(r[0])
        if d > hi_day or (lo_day is not None and d < lo_day):
            continue
        bars.append((r[0], r[1], r[2], r[3], r[4], d))

    trades = []
    prev_day = None
    cur_h = cur_l = cur_c = None
    piv = None  # (C, R, S) of current day
    pos = None
    day_count = 0

    def close(i, frac, price, why):
        px = price - pos["side"] * (hs + sl)
        pos["fills"].append((bars[i][0], frac, px, why, bars[i][5]))
        pos["rem"] -= frac

    def finish(i, why):
        nonlocal pos
        side, e, dd = pos["side"], pos["e"], pos["d"]
        pnl = sum(f[1] * side * (f[2] - e) for f in pos["fills"]) / dd
        comm = 0.0
        if symbol not in INDICES:
            comm = 0.00006 * e if symbol.endswith("JPY") else 0.00006
        nights = sum(f[1] * (f[4] - pos["day"]).days for f in pos["fills"])
        trades.append({
            "symbol": symbol, "side": side, "entry_ts": pos["ts"], "exit_ts": bars[i][0],
            "exit_reason": why, "r": pnl - comm / dd - swap * nights, "n_fills": len(pos["fills"]),
        })
        pos = None

    for i, (ts, o, h, lo, c, d) in enumerate(bars):
        new_day = d != prev_day
        if new_day:
            if prev_day is not None:
                pc = (cur_h + cur_l + cur_c) / 3.0
                piv = (pc, 2 * pc - cur_l, 2 * pc - cur_h)
            day_count += 1
            prev_day, cur_h, cur_l = d, h, lo
        else:
            cur_h, cur_l = max(cur_h, h), min(cur_l, lo)
        cur_c = c

        if pos is not None and pos["be_from"] is not None and i >= pos["be_from"]:
            pos["stop"], pos["be_from"], pos["be"] = pos["e"], None, True

        if new_day and pos is not None:
            side = pos["side"]
            if (side > 0 and o <= pos["stop"]) or (side < 0 and o >= pos["stop"]):
                close(i, pos["rem"], o, "breakeven" if pos["be"] else "stop")
                finish(i, "breakeven" if pos["be"] else "stop")
            else:
                C, R, S = piv
                sig = 1 if o > C else (-1 if o < C else 0)
                if sig == -side:
                    close(i, pos["rem"], o, "reverse")
                    finish(i, "reverse")
                elif sig == side:
                    pos["q"] = R if side > 0 else S
                    if (side > 0 and o >= pos["q"]) or (side < 0 and o <= pos["q"]):
                        close(i, pos["rem"], o, "paper")
                        finish(i, "paper")

        if new_day and pos is None and piv is not None and (first_trade is None or d >= first_trade):
            C, R, S = piv
            side = 1 if C < o < R else (-1 if S < o < C else 0)
            if side != 0:
                e = o + side * (hs + sl)
                stop = S if side > 0 else R
                pos = {"side": side, "e": e, "stop": stop, "d": side * (e - stop), "q": R if side > 0 else S,
                       "ts": ts, "day": d, "fills": [], "rem": 1.0, "pend": [0, 1, 2], "be_from": None,
                       "be": False}

        if pos is None:
            continue
        side, e = pos["side"], pos["e"]
        if (side > 0 and lo <= pos["stop"]) or (side < 0 and h >= pos["stop"]):
            px = min(pos["stop"], o) if side > 0 else max(pos["stop"], o)
            why = "breakeven" if pos["be"] else "stop"
            close(i, pos["rem"], px, why)
            finish(i, why)
            continue
        fav = h if side > 0 else lo
        lv = [(side * (e + side * KS[p] * pos["d"] - e), 0, e + side * KS[p] * pos["d"], p) for p in pos["pend"]]
        lv.append((side * (pos["q"] - e), 1, pos["q"], -1))
        lv.sort()
        for _, _, level, p in lv:
            if not ((side > 0 and fav >= level) or (side < 0 and fav <= level)):
                continue
            px = max(level, o) if side > 0 else min(level, o)
            if p == -1:
                close(i, pos["rem"], px, "paper")
                finish(i, "paper")
                break
            close(i, FR[p], px, f"t{KS[p]}")
            pos["pend"].remove(p)
            if p == 0:
                pos["be_from"] = i + 1
            if not pos["pend"] and pos["rem"] <= 1e-12:
                finish(i, f"t{KS[p]}")
                break

    if pos is not None:
        i = len(bars) - 1
        close(i, pos["rem"], bars[i][4], "period_end")
        finish(i, "period_end")
    return trades


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("symbol")
    ap.add_argument("out")
    ap.add_argument("--spread-mult", type=float, default=1.0)
    ap.add_argument("--swap", type=float, default=0.02)
    ap.add_argument("--period", default="dev")
    a = ap.parse_args()
    tr = run(a.symbol, a.spread_mult, a.swap, a.period)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(tr[0].keys()))
        w.writeheader()
        w.writerows(tr)
    print(a.symbol, len(tr))


if __name__ == "__main__":
    main()
