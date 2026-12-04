"""SB-AM research engine: c22-equivalent baseline + experiment A (sweep variant).

Independent of c22's module except for reusing its *primitives* (bars, M5 build, pivots, day
context, costs, exit sim). The detection logic is re-implemented here with a `sweep_mode` switch:

    sweep_mode="wick"    -> c22 baseline (level merely penetrated by the bar extreme)
    sweep_mode="reclaim" -> experiment A arm 1 (penetrated AND closed back beyond the level)

Scope: NY AM 10:00-11:00 only. `run_slot_am(..., "wick")` reproduces c22.run_slot_c22 on the AM
window trade-for-trade (regression anchor); the reclaim arm changes only the sweep condition.

Bad-bar handling (spec 2.1): rows with ask < bid on any OHLC are dropped before `prepare`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from v17.setups.c22_silver_bullet import (
    BODY_RATIO_MIN,
    MAX_TARGET_R,
    MIN_RR,
    NY,
    PIVOT_LEFT,
    PIVOT_RIGHT,
    RANGE_ATR_MULT,
    SESSION_ENDS,
    SPECS,
    SPREAD_BUFFER_MULT,
    WINDOWS,
    Bars,
    DayContext,
    M5Bars,
    Setup,
    Spec,
    build_daily_df,
    build_m5,
    compute_day_context,
    execute_trade_m1,
    latest_confirmed_pivot,
    net_r,
    pivot_flags,
    prepare,
)

WINDOW = "AM"
REJECT_CODES = (
    "NO_CONTEXT", "DOL_NEUTRAL", "ADR_EXHAUSTED", "NEWS", "WINDOW_TOO_SHORT",
    "NO_SETUP", "SESSION_TOO_SHORT", "NOT_FILLED",
)


def load_clean(sym: str, loader) -> tuple[Bars, int]:
    """Load M1 bars for `sym`, drop crossed/odd bars (ask<bid), return (Bars, n_dropped)."""
    df = loader(sym)
    bad = (df.ask_o < df.bid_o) | (df.ask_h < df.bid_h) | (df.ask_l < df.bid_l) | (df.ask_c < df.bid_c)
    n_bad = int(bad.sum())
    if n_bad:
        df = df[~bad].reset_index(drop=True)
    return prepare(df), n_bad


def find_setup_am(
    m5: M5Bars,
    ph5: np.ndarray,
    pl5: np.ndarray,
    m5_start_idx: int,
    m5_end_idx: int,
    ctx: DayContext,
    sp: Spec,
    current_spread: float,
    sweep_mode: str = "wick",
) -> Setup | None:
    """c22 find_setup with a sweep-definition switch. All else identical to c22."""
    if ctx.dol_side == 0 or ctx.adr_exhausted:
        return None
    target_side = ctx.dol_side
    sweep_start_idx = max(0, m5_start_idx - 6)
    for k in range(sweep_start_idx, m5_end_idx):
        if not np.isfinite(m5.atr[k]) or m5.atr[k] <= 0:
            continue
        if target_side == 1:
            pivot_idx = latest_confirmed_pivot(pl5, k, right=PIVOT_RIGHT)
            if pivot_idx < 0:
                continue
            sweep_level = m5.l[pivot_idx]
            if not (m5.l[k] < sweep_level):
                continue
            if sweep_mode == "reclaim" and not (m5.c[k] > sweep_level):
                continue
            anchor_px = m5.l[k]
        else:
            pivot_idx = latest_confirmed_pivot(ph5, k, right=PIVOT_RIGHT)
            if pivot_idx < 0:
                continue
            sweep_level = m5.h[pivot_idx]
            if not (m5.h[k] > sweep_level):
                continue
            if sweep_mode == "reclaim" and not (m5.c[k] < sweep_level):
                continue
            anchor_px = m5.h[k]

        disp_start_k2 = max(k + 1, m5_start_idx)
        for k2 in range(disp_start_k2, min(k + 8, m5_end_idx)):
            rng2 = m5.h[k2] - m5.l[k2]
            if rng2 <= 0:
                continue
            if abs(m5.c[k2] - m5.o[k2]) / rng2 < BODY_RATIO_MIN:
                continue
            if rng2 < RANGE_ATR_MULT * m5.atr[k2 - 1]:
                continue
            if target_side == 1:
                opp = latest_confirmed_pivot(ph5, k2, right=PIVOT_RIGHT)
                if opp < 0 or opp < k2 - 24:
                    continue
                if not (m5.c[k2] > m5.h[opp]):
                    continue
                anchor_px = min(anchor_px, float(np.min(m5.l[k:k2 + 1])))
            else:
                opp = latest_confirmed_pivot(pl5, k2, right=PIVOT_RIGHT)
                if opp < 0 or opp < k2 - 24:
                    continue
                if not (m5.c[k2] < m5.l[opp]):
                    continue
                anchor_px = max(anchor_px, float(np.max(m5.h[k:k2 + 1])))

            k3 = k2 + 1
            if k3 >= len(m5.o):
                continue
            k1 = k2 - 1
            if target_side == 1:
                if not (m5.l[k3] > m5.h[k1]):
                    continue
                entry_px = m5.h[k1]
                sl_px = anchor_px - SPREAD_BUFFER_MULT * current_spread
                risk_dist = entry_px - sl_px
            else:
                if not (m5.h[k3] < m5.l[k1]):
                    continue
                entry_px = m5.l[k1]
                sl_px = anchor_px + SPREAD_BUFFER_MULT * current_spread
                risk_dist = sl_px - entry_px
            if risk_dist < sp.min_stop or risk_dist > sp.max_stop:
                continue
            tp_px = entry_px + target_side * (MAX_TARGET_R * risk_dist)
            rr = abs(tp_px - entry_px) / risk_dist
            if rr < MIN_RR:
                continue
            return Setup(target_side, k, anchor_px, k3, int(m5.m1_end_idx[k3]),
                         entry_px, sl_px, tp_px, risk_dist, rr)
    return None


def find_setup_am_sep(
    m5: M5Bars,
    ph5: np.ndarray,
    pl5: np.ndarray,
    m5_start_idx: int,
    m5_end_idx: int,
    ctx: DayContext,
    sp: Spec,
    current_spread: float,
    sweep_mode: str = "wick",
) -> Setup | None:
    """Experiment B arm 1: displacement and MSS are SEPARATE events.

    Sweep -> a displacement candle (kd) that leaves a valid directional FVG (kd-1,kd,kd+1)
    -> then a LATER candle (km >= kd) whose CLOSE breaks the opposing confirmed swing (MSS).
    The order arms only once BOTH the FVG has formed and the MSS has confirmed
    (c3_close = the later of kd+1 and km). Entry = proximal FVG edge, SL = swept/displacement
    extreme +- buffer, TP = 2R. All else identical to baseline.
    """
    if ctx.dol_side == 0 or ctx.adr_exhausted:
        return None
    side = ctx.dol_side
    for k in range(max(0, m5_start_idx - 6), m5_end_idx):
        if not np.isfinite(m5.atr[k]) or m5.atr[k] <= 0:
            continue
        if side == 1:
            piv = latest_confirmed_pivot(pl5, k, right=PIVOT_RIGHT)
            if piv < 0 or not (m5.l[k] < m5.l[piv]):
                continue
            if sweep_mode == "reclaim" and not (m5.c[k] > m5.l[piv]):
                continue
            base_anchor = m5.l[k]
        else:
            piv = latest_confirmed_pivot(ph5, k, right=PIVOT_RIGHT)
            if piv < 0 or not (m5.h[k] > m5.h[piv]):
                continue
            if sweep_mode == "reclaim" and not (m5.c[k] < m5.h[piv]):
                continue
            base_anchor = m5.h[k]

        for kd in range(max(k + 1, m5_start_idx), min(k + 8, m5_end_idx)):
            rng = m5.h[kd] - m5.l[kd]
            if rng <= 0 or abs(m5.c[kd] - m5.o[kd]) / rng < BODY_RATIO_MIN:
                continue
            if rng < RANGE_ATR_MULT * m5.atr[kd - 1]:
                continue
            k1, k3 = kd - 1, kd + 1
            if k3 >= len(m5.o):
                continue
            if side == 1 and not (m5.l[k3] > m5.h[k1]):
                continue
            if side == -1 and not (m5.h[k3] < m5.l[k1]):
                continue
            # separate MSS: first later candle to close through the opposing confirmed swing
            mss_k = -1
            for km in range(kd, m5_end_idx):
                opp = latest_confirmed_pivot(ph5 if side == 1 else pl5, km, right=PIVOT_RIGHT)
                if opp < 0 or opp < km - 24:
                    continue
                if (side == 1 and m5.c[km] > m5.h[opp]) or (side == -1 and m5.c[km] < m5.l[opp]):
                    mss_k = km
                    break
            if mss_k < 0:
                continue
            arm = max(k3, mss_k)
            if arm >= len(m5.o):
                continue
            if side == 1:
                anchor = min(base_anchor, float(np.min(m5.l[k:arm + 1])))
                entry = m5.h[k1]
                sl = anchor - SPREAD_BUFFER_MULT * current_spread
                risk = entry - sl
            else:
                anchor = max(base_anchor, float(np.max(m5.h[k:arm + 1])))
                entry = m5.l[k1]
                sl = anchor + SPREAD_BUFFER_MULT * current_spread
                risk = sl - entry
            if risk < sp.min_stop or risk > sp.max_stop:
                continue
            tp = entry + side * MAX_TARGET_R * risk
            rr = abs(tp - entry) / risk
            if rr < MIN_RR:
                continue
            return Setup(side, k, anchor, arm, int(m5.m1_end_idx[arm]), entry, sl, tp, risk, rr)
    return None


def run_slot_am(b: Bars, symbol: str, start_date: str, end_date: str,
                calendar_df: pd.DataFrame | None = None, sweep_mode: str = "wick",
                mss_mode: str = "same") -> pd.DataFrame:
    """AM-window backtest for one instrument. wick mode == c22.run_slot_c22 on AM."""
    from v17.data.calendar.blackout import SYMBOL_CURRENCY_MAP, is_in_blackout

    m5 = build_m5(b)
    ph5, pl5 = pivot_flags(m5.h, m5.l, PIVOT_LEFT, PIVOT_RIGHT)
    daily_df = build_daily_df(b)
    sp = SPECS[symbol]
    (sh, sm), (eh, em) = WINDOWS[WINDOW]
    (end_h, end_m) = SESSION_ENDS[WINDOW]
    currencies = SYMBOL_CURRENCY_MAP.get(symbol, ["USD"])
    trades = []
    for day in pd.date_range(start_date, end_date, freq="B"):
        d = day.date()
        ctx = compute_day_context(b, d, WINDOW, daily_df)
        if ctx is None or ctx.dol_side == 0 or ctx.adr_exhausted:
            continue
        d0 = pd.Timestamp(d).tz_localize(NY).tz_convert("UTC").value
        ws = d0 + (sh * 3600 + sm * 60) * 10**9
        we = d0 + (eh * 3600 + em * 60) * 10**9
        se = d0 + (end_h * 3600 + end_m * 60) * 10**9
        if calendar_df is not None and not calendar_df.empty and is_in_blackout(ws, calendar_df, currencies):
            continue
        m5_start = int(np.searchsorted(m5.ts_start, ws))
        m5_end = int(np.searchsorted(m5.ts_close, we))
        if m5_end <= m5_start + 2:
            continue
        m1_ws = np.searchsorted(b.ts, ws)
        cur_spread = float(b.ask_c[m1_ws] - b.bid_c[m1_ws]) if m1_ws < len(b.ts) else 0.0001
        finder = find_setup_am_sep if mss_mode == "separate" else find_setup_am
        setup = finder(m5, ph5, pl5, m5_start, m5_end, ctx, sp, cur_spread, sweep_mode)
        if setup is None:
            continue
        m1_start_fill = setup.c3_close_m1 + 1
        m1_sess_end = int(np.searchsorted(b.ts, se)) - 1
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
        exit_i, reason, exit_px = execute_trade_m1(
            fill_i, m1_sess_end, setup.side, setup.sl_px, setup.tp_px,
            b.bid_o, b.bid_h, b.bid_l, b.bid_c, b.ask_o, b.ask_h, b.ask_l, b.ask_c)
        trades.append({
            "day": d, "symbol": symbol, "window": WINDOW, "sweep_mode": sweep_mode,
            "mss_mode": mss_mode, "side": setup.side,
            "entry": setup.entry_px, "sl": setup.sl_px, "tp": setup.tp_px, "risk_dist": setup.risk_dist,
            "rr": setup.rr, "fill_i": fill_i, "exit_i": exit_i, "reason": reason,
            "r": net_r(setup.side, setup.entry_px, exit_px, reason, setup.risk_dist, sp),
        })
    return pd.DataFrame(trades)
