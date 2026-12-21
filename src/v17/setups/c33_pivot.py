"""Cycle 33: pivot support and resistance (Kakushadze & Serur 2018, section 3.14).

Rules and conventions: docs/superpowers/specs/2026-12-21-c33-pivot-prereg.md (sections 1-3, 11).
Pure functions only. Prices are M1 mid; every fill pays half spread plus slippage against the trade.
"""

from __future__ import annotations

import glob
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from v17.backtest.cost import COST_MODEL, PIP_SCALE

TARGET_K: tuple[float, ...] = (1.5, 1.75, 2.0)
FRACTIONS: tuple[float, ...] = (0.50, 0.25, 0.25)
SWAP_R_PER_NIGHT = 0.02
FX_COMMISSION_PER_UNIT = 0.00006  # $6 per 100,000 units round trip, in USD per unit
NS_PER_DAY = 86_400_000_000_000

PAIRED = {"USA500IDXUSD", "USA30IDXUSD", "USDJPY", "AUDUSD"}
PARQUET = {"USATECHIDXUSD", "EURUSD", "GBPUSD"}
INDICES = {"USA500IDXUSD", "USA30IDXUSD", "USATECHIDXUSD"}
SYMBOLS = ("USA500IDXUSD", "USATECHIDXUSD", "USA30IDXUSD", "EURUSD", "GBPUSD", "USDJPY", "AUDUSD")
INDEX_FIRST_TRADE_DAY = np.datetime64("2018-04-16")
INDEX_LOAD_FROM_DAY = np.datetime64("2018-04-12")


@dataclass(frozen=True)
class Costs:
    hs: float  # half spread, price units
    sl: float  # slippage per fill, price units
    fx_commission: bool  # True: commission per trade = FX_COMMISSION_PER_UNIT (x E for JPY quote)
    jpy_quote: bool
    swap_r: float  # R per night per unit fraction

    def commission(self, entry: float) -> float:
        if not self.fx_commission:
            return 0.0
        return FX_COMMISSION_PER_UNIT * entry if self.jpy_quote else FX_COMMISSION_PER_UNIT


def costs_for(symbol: str, spread_mult: float = 1.0, swap_r: float = SWAP_R_PER_NIGHT) -> Costs:
    model = COST_MODEL[symbol]
    pip = 1.0 / PIP_SCALE[symbol]
    return Costs(
        hs=float(model["spread_pips"]) * pip / 2.0 * spread_mult,
        sl=float(model["slippage_pips_per_side"]) * pip,
        fx_commission=symbol not in INDICES,
        jpy_quote=symbol.endswith("JPY"),
        swap_r=swap_r,
    )


@dataclass
class Market:
    """M1 mid bars grouped into NY 17:00 days, with the pivot levels of each day."""

    ts: np.ndarray  # int64 ns UTC, bar open
    o: np.ndarray
    h: np.ndarray
    lo: np.ndarray
    c: np.ndarray
    day: np.ndarray  # datetime64[D] per day
    start: np.ndarray  # first bar index per day
    end: np.ndarray  # one past last bar index per day
    piv_c: np.ndarray  # per day, from previous day; nan for the first day
    piv_r: np.ndarray
    piv_s: np.ndarray


def ny_day(ts_ns: np.ndarray) -> np.ndarray:
    """NY trading day of each bar: date of (New York local time + 7 hours)."""
    local = pd.DatetimeIndex(ts_ns.astype("datetime64[ns]"), tz="UTC").tz_convert("America/New_York")
    naive = local.tz_localize(None).asi8 + 7 * 3_600_000_000_000
    return (naive // NS_PER_DAY).astype("datetime64[D]")


def pivots(day_h: np.ndarray, day_l: np.ndarray, day_c: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """C, R, S for each day from the previous day's high, low, close (eqs. 325-327)."""
    pc = (day_h + day_l + day_c) / 3.0
    pr = 2.0 * pc - day_l
    ps = 2.0 * pc - day_h
    nan = np.array([np.nan])
    return (np.concatenate([nan, pc[:-1]]), np.concatenate([nan, pr[:-1]]), np.concatenate([nan, ps[:-1]]))


def build_market(ts: np.ndarray, o: np.ndarray, h: np.ndarray, lo: np.ndarray, c: np.ndarray) -> Market:
    days_per_bar = ny_day(ts)
    change = np.flatnonzero(np.diff(days_per_bar.astype(np.int64))) + 1
    start = np.concatenate([[0], change]).astype(np.int64)
    end = np.concatenate([change, [len(ts)]]).astype(np.int64)
    day = days_per_bar[start]
    day_h = np.maximum.reduceat(h, start)
    day_l = np.minimum.reduceat(lo, start)
    day_c = c[end - 1]
    pc, pr, ps = pivots(day_h, day_l, day_c)
    return Market(ts, o, h, lo, c, day, start, end, pc, pr, ps)


def load_mid(symbol: str, first_day: np.datetime64 | None, last_day: np.datetime64) -> pd.DataFrame:
    """M1 mid bars with filler bars dropped, restricted to NY days first_day..last_day."""
    if symbol in PAIRED:
        files = sorted(glob.glob(f"data/bars_m1_paired/{symbol}/**/*.parquet", recursive=True))
        df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
        out = pd.DataFrame({"ts": df["ts_utc"].to_numpy(np.int64)})
        for k in ("o", "h", "l", "c"):
            out[k] = (df[f"bid_{k}"].to_numpy() + df[f"ask_{k}"].to_numpy()) / 2.0
        vol = (df["bid_volume"] + df["ask_volume"]).to_numpy()
    elif symbol in PARQUET:
        files = sorted(glob.glob(f"data/parquet/{symbol}/1m/**/*.parquet", recursive=True))
        df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
        out = pd.DataFrame({"ts": df["ts"].dt.tz_convert("UTC").dt.tz_localize(None).astype("datetime64[ns]").astype(np.int64)})
        out["o"], out["h"], out["l"], out["c"] = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
        vol = df["volume"].to_numpy()
    else:
        raise ValueError(f"unknown symbol {symbol}")
    filler = (out["o"] == out["h"]) & (out["o"] == out["l"]) & (out["o"] == out["c"]) & (vol == 0)
    out = out[~filler.to_numpy()].sort_values("ts").drop_duplicates("ts").reset_index(drop=True)
    d = ny_day(out["ts"].to_numpy())
    keep = d <= last_day
    if first_day is not None:
        keep &= d >= first_day
    out = out[keep].reset_index(drop=True)
    out.attrs["filler_dropped"] = int(filler.sum())
    return out


@dataclass
class Trade:
    symbol: str
    side: int
    entry_day_idx: int
    entry_bar: int
    entry: float
    stop: float
    d: float
    fills: list[tuple[int, float, float, str]] = field(default_factory=list)  # (bar, fraction, price, reason)
    r: float = 0.0
    exit_bar: int = -1
    exit_reason: str = ""
    exit_at_day_open: bool = False


def _exit_fill(side: int, price: float, k: Costs) -> float:
    return price - side * (k.hs + k.sl)


def simulate_life(m: Market, di: int, side: int, k: Costs, symbol: str = "") -> Trade:
    """Life of one trade entered at the first bar of day di. Section 11 order of events."""
    b0 = int(m.start[di])
    entry = m.o[b0] + side * (k.hs + k.sl)
    stop = m.piv_s[di] if side > 0 else m.piv_r[di]
    t = Trade(symbol, side, di, b0, entry, stop, side * (entry - stop))
    q = m.piv_r[di] if side > 0 else m.piv_s[di]
    targets = [entry + side * kk * t.d for kk in TARGET_K]
    pending = [0, 1, 2]
    remaining = 1.0
    be_next = False

    def close_all(bar: int, price: float, reason: str, at_open: bool) -> None:
        nonlocal remaining
        t.fills.append((bar, remaining, _exit_fill(side, price, k), reason))
        remaining = 0.0
        t.exit_bar, t.exit_reason, t.exit_at_day_open = bar, reason, at_open

    last_bar = len(m.o) - 1
    for dj in range(di, len(m.day)):
        s0, s1 = int(m.start[dj]), int(m.end[dj])
        if dj > di:
            op = m.o[s0]
            if be_next:
                stop, be_next = entry, False
            if side * (op - stop) <= 0:
                close_all(s0, op, "breakeven" if stop == entry else "stop", True)
                break
            sig = np.sign(op - m.piv_c[dj])
            if sig == -side:
                close_all(s0, op, "reverse", True)
                break
            if sig == side:
                q = m.piv_r[dj] if side > 0 else m.piv_s[dj]
                if side * (op - q) >= 0:
                    close_all(s0, op, "paper", True)
                    break
        j = s0
        while j < s1 and remaining > 0:
            if be_next and j > t.fills[-1][0]:
                stop, be_next = entry, False
            lo_seg, hi_seg = m.lo[j:s1], m.h[j:s1]
            adverse = lo_seg if side > 0 else hi_seg
            favour = hi_seg if side > 0 else lo_seg
            stop_hit = side * (adverse - stop) <= 0
            levels = [(targets[p], p) for p in pending] + [(q, -1)]
            lvl_hit = np.zeros(len(lo_seg), dtype=bool)
            for lv, _ in levels:
                lvl_hit |= side * (favour - lv) >= 0
            ev = stop_hit | lvl_hit
            if not ev.any():
                break
            jj = j + int(np.argmax(ev))
            if side * (m.lo[jj] - stop if side > 0 else m.h[jj] - stop) <= 0:
                px = min(stop, m.o[jj]) if side > 0 else max(stop, m.o[jj])
                close_all(jj, px, "breakeven" if stop == entry else "stop", False)
                break
            fav = m.h[jj] if side > 0 else m.lo[jj]
            touched = sorted((side * (lv - entry), p == -1, lv, p) for lv, p in levels if side * (fav - lv) >= 0)
            for _, _, lv, p in touched:
                px = max(lv, m.o[jj]) if side > 0 else min(lv, m.o[jj])
                if p == -1:
                    close_all(jj, px, "paper", False)
                    break
                t.fills.append((jj, FRACTIONS[p], _exit_fill(side, px, k), f"t{TARGET_K[p]}"))
                remaining -= FRACTIONS[p]
                pending.remove(p)
                if p == 0:
                    be_next = True
                if not pending and remaining <= 1e-12:
                    remaining = 0.0
                    t.exit_bar, t.exit_reason = jj, f"t{TARGET_K[p]}"
            j = jj + 1
        if remaining <= 0:
            break
    if remaining > 0:
        close_all(last_bar, m.c[last_bar], "period_end", False)
    _score(t, m, k)
    return t


def _score(t: Trade, m: Market, k: Costs) -> None:
    entry_day = m.day[t.entry_day_idx]
    bars = np.array([f[0] for f in t.fills])
    bar_day = m.day[np.searchsorted(m.start, bars, side="right") - 1]
    pnl = sum(f * t.side * (px - t.entry) for _, f, px, _ in t.fills) / t.d
    nights = sum(f[1] * int((bd - entry_day).astype(int)) for f, bd in zip(t.fills, bar_day))
    t.r = pnl - k.commission(t.entry) / t.d - k.swap_r * nights


def entry_ok(m: Market, di: int) -> int:
    """Side allowed at day di's open: +1, -1 or 0 (no trade)."""
    c, r, s = m.piv_c[di], m.piv_r[di], m.piv_s[di]
    if np.isnan(c):
        return 0
    op = m.o[m.start[di]]
    if c < op < r:
        return 1
    if s < op < c:
        return -1
    return 0


def run_symbol(m: Market, k: Costs, symbol: str, first_trade_day: np.datetime64 | None = None) -> list[Trade]:
    trades: list[Trade] = []
    di = 0
    if first_trade_day is not None:
        di = int(np.searchsorted(m.day, first_trade_day))
    while di < len(m.day):
        side = entry_ok(m, di)
        if side == 0:
            di += 1
            continue
        t = simulate_life(m, di, side, k, symbol)
        trades.append(t)
        exit_day = int(np.searchsorted(m.start, t.exit_bar, side="right") - 1)
        di = exit_day if t.exit_at_day_open else exit_day + 1
    return trades


def trades_frame(trades: list[Trade], m: Market) -> pd.DataFrame:
    rows = []
    for t in trades:
        rows.append({
            "symbol": t.symbol, "side": t.side,
            "entry_ts": int(m.ts[t.entry_bar]), "exit_ts": int(m.ts[t.exit_bar]),
            "entry_day": str(m.day[t.entry_day_idx]), "entry": t.entry, "stop": t.stop, "d": t.d,
            "n_fills": len(t.fills), "exit_reason": t.exit_reason, "r": t.r,
            "fills": ";".join(f"{int(m.ts[b])}:{f:.2f}:{px:.6f}:{why}" for b, f, px, why in t.fills),
        })
    return pd.DataFrame(rows)


def profit_factor(r: np.ndarray) -> float:
    pos, neg = r[r > 0].sum(), -r[r < 0].sum()
    return float(pos / neg) if neg > 0 else float("inf")


def max_drawdown(daily_r: np.ndarray) -> float:
    eq = np.cumsum(daily_r)
    return float(np.max(np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:] - eq)) if len(eq) else 0.0
