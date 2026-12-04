"""Cycle 28 portfolio engine (PREREG §2, §5, implementation clarifications).

Daily loop over the union of sessions. At each session's 18:30 NY fill: execute target changes decided at the
previous close (closes first, then opens). At each 17:00 NY close: charge financing for positions held over the
rollover, mark to market (longs at bid, shorts at ask), record the worst case (every position at its adverse
extreme) and best case, then decide new targets from closes up to that close.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from v17.c28.data import FX, INDICES
from v17.c28.sleeves import N_SLOTS, rate_known_at

START_EQUITY = 10_000.0
TICK = {"USDJPY": 0.001, "NAS100": 0.01, "SPX500": 0.01, "US30": 0.01, "WTI": 0.001}
FX_TICK = 0.00001
FX_COMMISSION_PER_100K = 5.0
FILLER_END = pd.Timestamp("2018-04-12")
BASE_QUOTE = {"EURUSD": ("EUR", "USD"), "GBPUSD": ("GBP", "USD"), "USDJPY": ("USD", "JPY"),
              "AUDUSD": ("AUD", "USD"), "NZDUSD": ("NZD", "USD"), "USDCAD": ("USD", "CAD"),
              "USDCHF": ("USD", "CHF"), "EURGBP": ("EUR", "GBP")}


@dataclass
class Costs:
    stress_ticks: int = 1  # PREREG §9: gates use +1 tick per side
    fx_markup: float = 1.1  # %/yr per side
    idx_markup: float = 5.0  # %/yr
    wti_markup: float = 5.0  # %/yr over USD rate, both sides


@dataclass
class Config:
    sleeves: tuple[str, ...]
    r_pct: float  # risk unit r (% of equity per 2-sigma daily move at full sleeve allocation)
    costs: Costs = field(default_factory=Costs)
    open_risk_cap: float = 0.03
    throttle: bool = False  # D2 rescue only
    ewma_lambda: float = 0.94
    decide_from: pd.Timestamp = pd.Timestamp("2015-12-31")  # PREREG §4: 2015 warm-up, first fills in 2016


@dataclass
class Position:
    sleeve: str
    sym: str
    sign: int
    units: float
    entry_px: float
    entry_date: pd.Timestamp
    risk_frac: float  # notional * 2 sigma / equity at entry
    swap_paid: float = 0.0
    entry_equity: float = 0.0


def usd_per_quote(sym: str, px_row: pd.Series) -> float:
    """USD value of one unit of the quote currency."""
    if sym in ("EURUSD", "GBPUSD", "AUDUSD", "NZDUSD") or sym in (*INDICES, "WTI"):
        return 1.0
    if sym == "EURGBP":
        return float(px_row["GBPUSD"])
    return 1.0 / float(px_row[sym])  # USDJPY, USDCAD, USDCHF


def notional_usd(sym: str, units: float, price: float, px_row: pd.Series) -> float:
    if sym in ("USDJPY", "USDCAD", "USDCHF"):
        return abs(units)
    if sym == "EURGBP":
        return abs(units) * float(px_row["EURUSD"])
    return abs(units) * price


class Engine:
    def __init__(self, frames: dict[str, pd.DataFrame], targets: dict[str, pd.DataFrame], rates: pd.DataFrame,
                 cfg: Config) -> None:
        self.cfg = cfg
        self.f = frames
        self.syms = list(frames)
        self.dates = pd.DatetimeIndex(sorted(set().union(*[set(fr.index) for fr in frames.values()])))
        self.close = pd.DataFrame({s: fr.c for s, fr in frames.items()}).reindex(self.dates)
        self.close_ff = self.close.ffill()
        rets = self.close_ff.pct_change()
        self.sigma = np.sqrt((rets**2).ewm(alpha=1 - cfg.ewma_lambda, adjust=False, min_periods=60).mean())
        self.targets = {k: v.reindex(self.dates).ffill().fillna(0.0) for k, v in targets.items() if k in cfg.sleeves}
        self.rates = rate_known_at(rates, self.dates) / 100.0
        self.q = self._filler_ratios()

    def _filler_ratios(self) -> dict[str, tuple[float, float]]:
        """PREREG §6b: median (prev close - full low)/day range and (full high - prev close)/day range, 2019-2021."""
        out = {}
        for s in INDICES:
            fr = self.f[s]
            w = fr[(fr.index >= "2019-01-01") & (fr.index < "2022-01-01")]
            rng = (w.day_h - w.day_l).replace(0, np.nan)
            pc = w.c.shift(1)
            out[s] = (float(((pc - w.l) / rng).median()), float(((w.h - pc) / rng).median()))
        return out

    def _adverse(self, sym: str, d: pd.Timestamp, sign: int, prev_close: float) -> tuple[float, float]:
        """(adverse, favourable) price within session d for a position of `sign`."""
        fr = self.f[sym]
        lo, hi = float(fr.at[d, "l"]), float(fr.at[d, "h"])
        ask_hi, ask_lo = float(fr.at[d, "ask_h"]), float(fr.at[d, "ask_l"])
        if sym in INDICES and d < FILLER_END and np.isfinite(prev_close):
            rng = float(fr.at[d, "day_h"] - fr.at[d, "day_l"])
            qd, qu = self.q[sym]
            lo = min(lo, prev_close - qd * rng)
            hi = max(hi, prev_close + qu * rng)
            ask_hi = max(ask_hi, hi + (ask_hi - float(fr.at[d, "h"])))
            ask_lo = min(ask_lo, lo + (ask_lo - float(fr.at[d, "l"])))
        return (lo, hi) if sign > 0 else (ask_hi, ask_lo)

    def _pnl(self, p: Position, price: float, px_row: pd.Series) -> float:
        return p.sign * p.units * (price - p.entry_px) * usd_per_quote(p.sym, px_row)

    def _tick(self, sym: str) -> float:
        return TICK.get(sym, FX_TICK) * self.cfg.costs.stress_ticks

    def _swap_rate(self, p: Position, d: pd.Timestamp) -> float:
        """Annual financing rate (fraction, positive = cost) for position p on session d."""
        c, r = self.cfg.costs, self.rates.loc[d]
        if p.sym in BASE_QUOTE:
            b, q = BASE_QUOTE[p.sym]
            carry = (r[b] - r[q]) * p.sign
            return -carry + c.fx_markup / 100
        if p.sym == "WTI":
            return r["USD"] + c.wti_markup / 100
        if p.sign > 0:
            return r["USD"] + c.idx_markup / 100
        return max(c.idx_markup / 100 - r["USD"], 0.005)

    def run(self) -> tuple[pd.DataFrame, pd.DataFrame]:  # noqa: PLR0912, PLR0915
        cfg = self.cfg
        balance = hwm = last_equity = START_EQUITY
        throttled = False  # D2: set when equity < 96 % of HWM, cleared only at a new HWM
        open_pos: list[Position] = []
        current: dict[tuple[str, str], int] = {}
        orders: dict[tuple[str, str], int] = {}
        realized = dict.fromkeys(cfg.sleeves, 0.0)
        trades, recs = [], []
        prev_d: pd.Timestamp | None = None
        prev_close = self.close_ff.shift(1)
        for d in self.dates:
            px_row = self.close_ff.loc[d]
            opened = 0
            # 1) fills at 18:30 NY of session d for orders decided at the previous close
            pending: dict[tuple[str, str], int] = {}
            opens: list[tuple[tuple[str, str], int, float, float, float]] = []
            for key, tgt in orders.items():
                sleeve, sym = key
                fr = self.f[sym]
                if d not in fr.index:
                    pending[key] = tgt  # no session today for this symbol: order waits
                    continue
                bid, ask = float(fr.at[d, "fill_bid"]), float(fr.at[d, "fill_ask"])
                tk = self._tick(sym)
                for p in [p for p in open_pos if (p.sleeve, p.sym) == key]:
                    exit_px = bid - tk if p.sign > 0 else ask + tk
                    gross = self._pnl(p, exit_px, px_row)
                    comm = self._commission(p.sym, p.units)
                    balance += gross - comm
                    realized[sleeve] += gross - comm
                    trades.append({"sleeve": sleeve, "sym": sym, "sign": p.sign, "entry_date": p.entry_date,
                                   "exit_date": d, "entry_px": p.entry_px, "exit_px": exit_px, "units": p.units,
                                   "gross": gross, "swap": p.swap_paid, "commission": 2 * comm,
                                   "pnl": gross - 2 * comm - p.swap_paid, "risk_frac": p.risk_frac,
                                   "risk_usd": p.risk_frac * p.entry_equity, "open_at_end": False})
                    open_pos.remove(p)
                current[key] = 0
                if tgt != 0 and prev_d is not None:
                    opens.append((key, tgt, bid, ask, tk))
            # opens: requested risk scaled pro rata when the open-risk cap binds (PREREG §5)
            equity = last_equity
            r = cfg.r_pct / 100 * (0.5 if cfg.throttle and throttled else 1.0)
            req = []
            for key, tgt, bid, ask, tk in opens:
                sig = float(self.sigma.at[prev_d, key[1]])
                if np.isfinite(sig) and sig > 0:
                    req.append((key, tgt, bid, ask, tk, sig, 4 * r / N_SLOTS[key[0]]))
            room = cfg.open_risk_cap - sum(p.risk_frac for p in open_pos)
            want = sum(x[-1] for x in req)
            scale = min(1.0, max(room, 0.0) / want) if want > 0 else 0.0
            for key, tgt, bid, ask, tk, sig, risk in req:
                risk *= scale
                if risk <= 1e-9:
                    continue
                sleeve, sym = key
                entry_px = ask + tk if tgt > 0 else bid - tk
                units = self._units_from_notional(sym, risk * equity / (2 * sig), entry_px, px_row)
                comm = self._commission(sym, units)
                balance -= comm
                realized[sleeve] -= comm
                open_pos.append(Position(sleeve, sym, int(tgt), units, entry_px, d, risk, entry_equity=equity))
                current[key] = int(tgt)
                opened = 1
            orders = pending
            # 2) financing at the 17:00 NY rollover ending session d
            wd = d.dayofweek
            for p in open_pos:
                mult = 3 if (p.sym in BASE_QUOTE and wd == 2) or (p.sym not in BASE_QUOTE and wd == 4) else 1
                n = notional_usd(p.sym, p.units, float(px_row[p.sym]), px_row)
                cost = n * self._swap_rate(p, d) / 365 * mult
                p.swap_paid += cost
                balance -= cost
                realized[p.sleeve] -= cost
            # 3) mark to market at the close, worst and best case
            equity = worst = best = balance
            gross_n = 0.0
            unreal = dict.fromkeys(cfg.sleeves, 0.0)
            for p in open_pos:
                fr = self.f[p.sym]
                if d in fr.index:
                    mark = float(fr.at[d, "c"]) if p.sign > 0 else float(fr.at[d, "ask_c"])
                    adv, fav = self._adverse(p.sym, d, p.sign, float(prev_close.at[d, p.sym]))
                else:
                    mark = adv = fav = float(self.close_ff.at[d, p.sym])
                u = self._pnl(p, mark, px_row)
                unreal[p.sleeve] += u
                equity += u
                worst += self._pnl(p, adv, px_row)
                best += self._pnl(p, fav, px_row)
                gross_n += notional_usd(p.sym, p.units, mark, px_row)
            recs.append({"date": d, "equity": equity, "balance": balance, "worst": min(worst, equity),
                         "best": max(best, equity), "opened": opened, "n_open": len(open_pos),
                         "gross_lev": gross_n / equity if equity > 0 else np.nan,
                         **{f"v_{k}": realized[k] + unreal[k] for k in cfg.sleeves}})
            if equity >= hwm:
                hwm, throttled = equity, False
            elif equity < 0.96 * hwm:
                throttled = True
            last_equity = equity
            # 4) decisions at this close (none during the warm-up)
            for sleeve, tg in self.targets.items() if d >= cfg.decide_from else ():
                row = tg.loc[d]
                for sym, t in row.items():
                    t = int(t)
                    key = (sleeve, sym)
                    if t != current.get(key, 0):
                        orders[key] = t
                    else:
                        orders.pop(key, None)
            prev_d = d
        # positions still open at the last close: marked there (longs at bid, shorts at ask), no exit costs
        for p in open_pos:
            fr = self.f[p.sym]
            last = fr.index[-1]
            mark = float(fr.at[last, "c"]) if p.sign > 0 else float(fr.at[last, "ask_c"])
            gross = self._pnl(p, mark, self.close_ff.iloc[-1])
            comm = self._commission(p.sym, p.units)
            trades.append({"sleeve": p.sleeve, "sym": p.sym, "sign": p.sign, "entry_date": p.entry_date,
                           "exit_date": self.dates[-1], "entry_px": p.entry_px, "exit_px": mark, "units": p.units,
                           "gross": gross, "swap": p.swap_paid, "commission": comm,
                           "pnl": gross - comm - p.swap_paid, "risk_frac": p.risk_frac,
                           "risk_usd": p.risk_frac * p.entry_equity, "open_at_end": True})
        return pd.DataFrame(recs).set_index("date"), pd.DataFrame(trades)

    def _units_from_notional(self, sym: str, notional: float, price: float, px_row: pd.Series) -> float:
        if sym in ("USDJPY", "USDCAD", "USDCHF"):
            return notional
        if sym == "EURGBP":
            return notional / float(px_row["EURUSD"])
        return notional / price

    def _commission(self, sym: str, units: float) -> float:
        """Per side: half of $5 round trip per 100,000 base units (PREREG D3); indices/WTI zero."""
        if sym not in FX:
            return 0.0
        return FX_COMMISSION_PER_100K / 2 * abs(units) / 100_000


def as_of(d: str) -> pd.Timestamp:
    return pd.Timestamp(dt.date.fromisoformat(d))
