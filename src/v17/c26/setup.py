"""Pre-reg §5 rules B1-B6, R1-R2, S1-S2, M1-M3, F1-F3, T1-T2: bias, levels and the setup funnel.

Shorts are the exact mirror of longs, so every rule is written once for longs and run on a `View`. The
short view negates prices (high <-> -low), which turns "sweep a high, break a swing low, bearish FVG" into
the long rules. No look-ahead: every check uses only candles whose `end` is <= the decision time.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from v17.c26.clock import ny_ns
from v17.c26.data import TICK, Candles, Feed

LONDON = ("02:00", "05:00")
NY_AM = ("08:30", "11:00")

# Source-spec defaults (pre-reg §4: only these can pass).
SWEEP_MAX_ATR15 = 1.0
DISP_MULT = 1.5
DISP_LOOKBACK = 20
MSS_MAX_BARS = 12
FVG_MIN_ATR5 = 0.15
STOP_BUF_ATR5 = 0.1
MIN_RR = 2.0
STOP_MIN_ATR15, STOP_MAX_ATR15 = 0.3, 1.5
EQH_TOL_ATR_H1 = 0.1
EQH_LOOKBACK_NS = 5 * 24 * 3600 * 10**9


def _flip(c: Candles) -> Candles:
    return Candles(c.start, c.end, -c.o, -c.l, -c.h, -c.c)


def _swings(c: Candles) -> tuple[np.ndarray, np.ndarray]:
    """B1: 3-bar fractal pivots (strict). Pivot i is confirmed when candle i+1 closes."""
    h, lo = c.h, c.l
    sh = np.zeros(len(c), dtype=bool)
    sl = np.zeros(len(c), dtype=bool)
    if len(c) >= 3:
        sh[1:-1] = (h[1:-1] > h[:-2]) & (h[1:-1] > h[2:])
        sl[1:-1] = (lo[1:-1] < lo[:-2]) & (lo[1:-1] < lo[2:])
    return sh, sl


def _structure(c: Candles, sh: np.ndarray, sl: np.ndarray) -> np.ndarray:
    """B2: after each candle closes, +1/-1 = direction of the last close beyond the latest confirmed swing."""
    out = np.zeros(len(c), dtype=np.int8)
    last_h = last_l = np.nan
    state = 0
    for i in range(len(c)):
        if i >= 1 and sh[i - 1]:
            last_h = c.h[i - 1]
        if i >= 1 and sl[i - 1]:
            last_l = c.l[i - 1]
        if c.c[i] > last_h:
            state = 1
        elif c.c[i] < last_l:
            state = -1
        out[i] = state
    return out


@dataclass
class View:
    """Price data seen from the long side (short view = negated prices)."""

    side: int
    ts: np.ndarray
    h: np.ndarray  # M1 bid high (view)
    l: np.ndarray  # noqa: bid low (view)
    c: np.ndarray  # M1 bid close (view)
    spread: np.ndarray  # M1 ask_c - bid_c (>= 0, side independent)
    m5: Candles
    m15: Candles
    h1: Candles
    h4: Candles
    atr_m5: np.ndarray
    atr_m15: np.ndarray
    atr_h1: np.ndarray
    daily: pd.DataFrame
    m5_sh: np.ndarray = field(init=False)
    h1_sh: np.ndarray = field(init=False)
    h4_sh: np.ndarray = field(init=False)
    h4_sl: np.ndarray = field(init=False)
    h4_state: np.ndarray = field(init=False)
    m5_body: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        self.m5_sh, _ = _swings(self.m5)
        self.h1_sh, _ = _swings(self.h1)
        self.h4_sh, self.h4_sl = _swings(self.h4)
        self.h4_state = _structure(self.h4, self.h4_sh, self.h4_sl)
        self.m5_body = np.abs(self.m5.c - self.m5.o)

    def idx(self, t_ns: int) -> int:
        return int(np.searchsorted(self.ts, t_ns, side="left"))

    def hi(self, a: int, b: int) -> float:
        i, j = self.idx(a), self.idx(b)
        return float(self.h[i:j].max()) if j > i else float("nan")

    def lo(self, a: int, b: int) -> float:
        i, j = self.idx(a), self.idx(b)
        return float(self.l[i:j].min()) if j > i else float("nan")


def make_views(f: Feed) -> tuple[View, View]:
    spread = f.ask["c"] - f.bid["c"]
    long = View(
        1,
        f.ts,
        f.bid["h"],
        f.bid["l"],
        f.bid["c"],
        spread,
        f.m5,
        f.m15,
        f.h1,
        f.h4,
        f.atr_m5,
        f.atr_m15,
        f.atr_h1,
        f.daily,
    )
    d = f.daily
    neg_daily = pd.DataFrame({"o": -d.o, "h": -d.l, "l": -d.h, "c": -d.c}, index=d.index)
    short = View(
        -1,
        f.ts,
        -f.bid["l"],
        -f.bid["h"],
        -f.bid["c"],
        spread,
        _flip(f.m5),
        _flip(f.m15),
        _flip(f.h1),
        _flip(f.h4),
        f.atr_m5,
        f.atr_m15,
        f.atr_h1,
        neg_daily,
    )
    return long, short


@dataclass
class Bias:
    ok: bool
    reason: str
    mid: float = float("nan")
    dol: float = float("nan")
    dol_name: str = ""


def _prev_session(v: View, day: dt.date) -> int:
    """Position of the previous trading date in the daily table, or -1."""
    pos = int(v.daily.index.searchsorted(pd.Timestamp(day))) - 1
    return pos


def bias_long(v: View, day: dt.date) -> Bias:
    """B2-B6 for the long side at 00:00 NY on `day`."""
    t0 = ny_ns(day, "00:00")
    k = v.h4.last_closed(t0)
    if k < 2:
        return Bias(False, "no_history")
    if v.h4_state[k] != 1:
        return Bias(False, "h4_not_bull")
    # B3: last completed swing low -> swing high (confirmed pivots only: pivot p confirmed by candle p+1).
    piv_h = np.flatnonzero(v.h4_sh[:k])  # pivots p with p+1 <= k
    piv_l = np.flatnonzero(v.h4_sl[:k])
    if not len(piv_h):
        return Bias(False, "no_dealing_range")
    ph = int(piv_h[-1])
    lows_before = piv_l[piv_l < ph]
    if not len(lows_before):
        return Bias(False, "no_dealing_range")
    pl = int(lows_before[-1])
    mid = (v.h4.h[ph] + v.h4.l[pl]) / 2
    p = _prev_session(v, day)
    if p < 0:
        return Bias(False, "no_prev_day")
    prev = v.daily.iloc[p]
    if not prev.c > mid:
        return Bias(False, "conflict_daily_vs_h4", mid)
    # B6: draw on liquidity, every candidate untraded-through as of t0.
    p0 = float(v.c[v.idx(t0) - 1])
    prev_day = v.daily.index[p].date()
    prev_end = ny_ns(prev_day, "17:00")
    cands: list[tuple[float, str]] = []
    if v.hi(prev_end, t0) <= prev.h:
        cands.append((float(prev.h), "PDH"))
    wk = pd.Timestamp(day).isocalendar()
    idx = v.daily.index
    iso = idx.isocalendar()
    this_week = (iso.year.to_numpy() == wk.year) & (iso.week.to_numpy() == wk.week)
    before = idx < pd.Timestamp(day)
    pw_mask = before & ~this_week
    if pw_mask.any():
        last_pw = idx[pw_mask][-1]
        lw = last_pw.isocalendar()
        sel = (iso.year.to_numpy() == lw.year) & (iso.week.to_numpy() == lw.week)
        pwh = float(v.daily.h[sel].max())
        if v.hi(ny_ns(last_pw.date(), "17:00"), t0) <= pwh:
            cands.append((pwh, "PWH"))
    j = v.h1.last_closed(t0)
    atr = v.atr_h1[j] if j >= 0 else np.nan
    if np.isfinite(atr):
        piv = [int(q) for q in np.flatnonzero(v.h1_sh[:j]) if v.h1.start[q] >= t0 - EQH_LOOKBACK_NS]
        best = np.inf
        for a_i, a in enumerate(piv):
            for b in piv[a_i + 1 :]:
                ha, hb = v.h1.h[a], v.h1.h[b]
                if abs(ha - hb) > EQH_TOL_ATR_H1 * atr:
                    continue
                lvl = max(ha, hb)
                between = v.h1.h[a + 1 : b].max() if b > a + 1 else -np.inf
                if between > lvl or v.hi(v.h1.end[b + 1] if b + 1 < len(v.h1) else t0, t0) > lvl:
                    continue
                best = min(best, lvl) if lvl > p0 else best
        if np.isfinite(best):
            cands.append((float(best), "EQH"))
    above = [(x, n) for x, n in cands if x > p0]
    if not above:
        return Bias(False, "no_dol", mid)
    dol, name = min(above)
    return Bias(True, "ok", mid, dol, name)


@dataclass
class Level:
    name: str
    price: float
    opposite: float  # T1: other side of the swept level's range


@dataclass
class KZResult:
    kz: str
    stage: str  # furthest stage reached: no_level / no_sweep / sweep / mss / fvg / order
    reason: str
    setup: dict[str, object] | None = None
    notes: list[str] = field(default_factory=list)


def kz_levels(v: View, day: dt.date, kz: str) -> tuple[list[Level], list[str]]:
    """R1/R2: reference levels on the bias side still untaken when the KZ opens."""
    prev_cal = day - dt.timedelta(days=1)
    t0 = ny_ns(day, "00:00")
    out: list[Level] = []
    dead: list[str] = []
    if kz == "london":
        a, b = ny_ns(prev_cal, "20:00"), t0
        lvl = Level("ASIA_LOW", v.lo(a, b), v.hi(a, b))
        if v.lo(t0, ny_ns(day, LONDON[0])) < lvl.price - TICK:
            dead.append("ASIA_LOW:taken_pre_kz")
        else:
            out.append(lvl)
        return out, dead
    a, b = ny_ns(day, LONDON[0]), ny_ns(day, LONDON[1])
    ldn = Level("LONDON_LOW", v.lo(a, b), v.hi(a, b))
    if v.lo(b, ny_ns(day, NY_AM[0])) < ldn.price - TICK:
        dead.append("LONDON_LOW:taken_pre_kz")
    else:
        out.append(ldn)
    p = _prev_session(v, day)
    if p >= 0:
        prev = v.daily.iloc[p]
        pdl = Level("PDL", float(prev.l), float(prev.h))
        prev_end = ny_ns(v.daily.index[p].date(), "17:00")
        if v.lo(prev_end, ny_ns(day, NY_AM[0])) < pdl.price - TICK:
            dead.append("PDL:taken_pre_kz")
        else:
            out.append(pdl)
    return out, dead


_RANK = {"no_level": 0, "no_sweep": 1, "sweep": 2, "mss": 3, "fvg": 4, "order": 5}


def run_kz(v: View, day: dt.date, kz: str, bias: Bias) -> KZResult:  # noqa: PLR0915
    """S1-T2 for one kill zone on the long view. Stops at the first order placed (G3)."""
    window = LONDON if kz == "london" else NY_AM
    k0, k1 = ny_ns(day, window[0]), ny_ns(day, window[1])
    levels, dead_notes = kz_levels(v, day, kz)
    res = KZResult(kz, "no_level", "no_live_level", notes=list(dead_notes))
    if not levels:
        return res
    res.stage, res.reason = "no_sweep", "no_sweep"
    m5 = v.m5
    i0 = int(np.searchsorted(m5.start, k0, side="left"))
    i1 = int(np.searchsorted(m5.end, k1, side="right"))  # candles with end <= k1
    live = sorted(levels, key=lambda x: -x.price)  # nearest level first
    act: Level | None = None
    sweep_low = 0.0
    sweep_bar_i = -1
    atr15 = np.nan

    def bump(stage: str, reason: str) -> None:
        if _RANK[stage] >= _RANK[res.stage]:
            res.stage, res.reason = stage, reason

    j = i0
    while j < i1:
        lo_j = m5.l[j]
        if act is None:
            hit = [lv for lv in live if lo_j < lv.price - TICK]
            if hit:
                # S1: first M1 breach inside the candle decides which level was swept.
                a, b = v.idx(m5.start[j]), v.idx(m5.end[j])
                first_t = {lv.name: int(np.argmax(v.l[a:b] < lv.price - TICK)) for lv in hit}
                act = min(hit, key=lambda lv: (first_t[lv.name], -lv.price))
                live = [lv for lv in live if lv not in hit]
                breach_ns = int(v.ts[a + first_t[act.name]])
                q = v.m15.last_closed(breach_ns)
                atr15 = v.atr_m15[q] if q >= 0 else np.nan
                sweep_low, sweep_bar_i = lo_j, j
                bump("sweep", "no_mss")
                if not np.isfinite(atr15) or act.price - sweep_low > SWEEP_MAX_ATR15 * atr15:
                    res.notes.append(f"{act.name}:too_deep")
                    act = None
            j += 1
            continue
        # active sweep
        if lo_j < sweep_low:
            sweep_low, sweep_bar_i = lo_j, j
            live = [lv for lv in live if not lo_j < lv.price - TICK] if live else live
            if act.price - sweep_low > SWEEP_MAX_ATR15 * atr15:
                res.notes.append(f"{act.name}:too_deep")
                act = None
                j += 1
                continue
        if j - sweep_bar_i + 1 > MSS_MAX_BARS:
            res.notes.append(f"{act.name}:mss_expired")
            act = None
            continue  # re-test this candle as a possible new breach
        piv = np.flatnonzero(v.m5_sh[:sweep_bar_i])
        mss = False
        if len(piv) and j > sweep_bar_i and j >= DISP_LOOKBACK:
            ref_hi = m5.h[int(piv[-1])]
            avg_body = v.m5_body[j - DISP_LOOKBACK : j].mean()
            mss = m5.c[j] > ref_hi and v.m5_body[j] >= DISP_MULT * avg_body
        if not mss:
            j += 1
            continue
        bump("mss", "no_fvg")
        m = j
        setup = _fvg_order(v, act, bias, sweep_low, sweep_bar_i, m, i1, atr15)
        if isinstance(setup, str):
            res.notes.append(f"{act.name}:{setup}")
            if setup.startswith(("rr", "stop", "no_target")):
                bump("fvg", setup)
            act = None
            j = m + 1
            continue
        setup.update(
            kz=kz,
            ref=act.name,
            ref_price=act.price,
            sweep_low=sweep_low,
            sweep_bar=int(m5.start[sweep_bar_i]),
            mss_bar=int(m5.start[m]),
            mss_level=float(ref_hi),
            bias_mid=bias.mid,
            dol=bias.dol,
            dol_name=bias.dol_name,
            atr15=float(atr15),
        )
        res.stage, res.reason, res.setup = "order", "order", setup
        return res
    return res


def _fvg_order(
    v: View, act: Level, bias: Bias, sweep_low: float, sb: int, m: int, i1: int, atr15: float
) -> dict[str, object] | str:
    """F1-F3, T1-T2. Returns the order dict or a rejection reason."""
    m5 = v.m5

    def pick(last3: int) -> tuple[int, float] | None:
        leg_high = float(m5.h[sb : last3 + 1].max())
        disc = sweep_low + 0.5 * (leg_high - sweep_low)
        best: tuple[int, float] | None = None
        for k3 in range(sb + 2, last3 + 1):
            top, bot = m5.l[k3], m5.h[k3 - 2]
            if top <= bot or top - bot < FVG_MIN_ATR5 * v.atr_m5[k3] or top > disc:
                continue
            if best is None or top < best[1]:
                best = (k3, float(top))
        return best

    got = pick(m)
    order_bar = m
    if got is None and m + 1 < i1:
        got = pick(m + 1)
        order_bar = m + 1
    if got is None:
        return "no_fvg"
    k3, entry = got
    t_order = int(m5.end[order_bar])
    spread = float(v.spread[v.idx(t_order) - 1])
    atr5 = float(v.atr_m5[order_bar])
    stop = sweep_low - (spread + STOP_BUF_ATR5 * atr5)
    risk = entry - stop
    targets = [x for x in (act.opposite, bias.dol) if x > entry]
    if not targets:
        return "no_target"
    target = min(targets)
    rr = (target - entry) / risk
    if not STOP_MIN_ATR15 * atr15 <= risk <= STOP_MAX_ATR15 * atr15:
        return "stop_out_of_bounds"
    if rr < MIN_RR:
        return "rr_below_2"
    return {
        "side": v.side,
        "fvg_top": entry,
        "fvg_bottom": float(m5.h[k3 - 2]),
        "fvg_c3": int(m5.start[k3]),
        "order_ns": t_order,
        "entry": entry,
        "stop": stop,
        "target": target,
        "target_name": "DOL" if target == bias.dol else "OPPOSITE",
        "rr": rr,
        "risk_pts": risk,
        "spread": spread,
        "atr5": atr5,
    }
