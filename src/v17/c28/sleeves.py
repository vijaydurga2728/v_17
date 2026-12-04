"""Cycle 28 sleeve signals (PREREG §3). Literature defaults, no tuning.

Every function maps closes known at the decision close t to a target {-1, 0, +1} per instrument, indexed by t.
The engine fills the change at 18:30 NY of the next session. Inputs at t never use data after t.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from v17.backtest.rsi2_runner import _rsi_wilder, _sma
from v17.c28.data import month_ends

CCYS = ("USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF")
# currency -> (USD pair, sign of the pair position that is long the currency)
PAIR_OF = {"EUR": ("EURUSD", 1), "GBP": ("GBPUSD", 1), "AUD": ("AUDUSD", 1), "NZD": ("NZDUSD", 1),
           "JPY": ("USDJPY", -1), "CAD": ("USDCAD", -1), "CHF": ("USDCHF", -1)}
INDICES = ("NAS100", "SPX500", "US30")
N_SLOTS = {"C1": 4, "C2": 4, "C3": 3, "C4": 4, "X1": 12, "X2": 3}


def monthly_rates(rate_dir: Path = Path("out/c28")) -> pd.DataFrame:
    """FRED monthly 3-month rates (percent), columns = currencies, index = first day of month."""
    cols = {c: pd.read_csv(rate_dir / f"rate_{c}.csv", index_col=0, parse_dates=True).iloc[:, 0] for c in CCYS}
    return pd.DataFrame(cols).sort_index().ffill()


def rate_known_at(rates: pd.DataFrame, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Rate in force on each date = the FRED value of the previous calendar month (published by then)."""
    prev_month = (dates.to_period("M") - 1).to_timestamp()
    out = rates.reindex(rates.index.union(prev_month.unique())).ffill().reindex(prev_month)
    out.index = dates
    return out


def _monthly_hold(sig_at_me: pd.DataFrame, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Signals set at month-end closes, held (forward-filled) until the next month-end."""
    return sig_at_me.reindex(dates).ffill().fillna(0.0)


def c1_carry_trend(close: pd.DataFrame, rates: pd.DataFrame) -> pd.DataFrame:
    """C1: long top-2 / short bottom-2 carry currencies vs USD, only when the pair trend agrees (200-day SMA)."""
    pairs = [p for p, _ in PAIR_OF.values()]
    px = close[pairs].ffill()
    sma200 = px.rolling(200, min_periods=200).mean()
    dates = px.index
    me = dates[month_ends(dates)]
    r = rate_known_at(rates, me)
    sig = pd.DataFrame(0.0, index=me, columns=pairs)
    for t in me:
        if r.loc[t].isna().any():
            continue  # rates not yet available (FRED series start 2014-01): no position
        order = r.loc[t].sort_values(ascending=False).index.tolist()
        for ccy, side in [(c, 1) for c in order[:2]] + [(c, -1) for c in order[-2:]]:
            if ccy == "USD":
                continue  # PREREG: USD in top/bottom -> no position for that slot
            pair, orient = PAIR_OF[ccy]
            d = side * orient
            c, s = px.at[t, pair], sma200.at[t, pair]
            if np.isfinite(s) and (c - s) * d > 0:
                sig.at[t, pair] = d
    return _monthly_hold(sig, dates)


def c2_fx_momentum(close: pd.DataFrame, rates: pd.DataFrame) -> pd.DataFrame:
    """C2: rank 7 currencies by past 1-month excess return vs USD; long top-2, short bottom-2."""
    pairs = [p for p, _ in PAIR_OF.values()]
    px = close[pairs].ffill()
    dates = px.index
    me = dates[month_ends(dates)]
    pme = px.loc[me]
    r = rate_known_at(rates, me)
    sig = pd.DataFrame(0.0, index=me, columns=pairs)
    for k in range(1, len(me)):
        t, t0 = me[k], me[k - 1]
        if r.loc[t0].isna().any():
            continue  # rates not yet available: no position
        xs = {}
        for ccy, (pair, orient) in PAIR_OF.items():
            spot = (pme.at[t, pair] / pme.at[t0, pair] - 1.0) * orient
            xs[ccy] = spot + (r.at[t0, ccy] - r.at[t0, "USD"]) / 100 / 12
        order = sorted(xs, key=xs.__getitem__, reverse=True)
        for ccy, side in [(c, 1) for c in order[:2]] + [(c, -1) for c in order[-2:]]:
            pair, orient = PAIR_OF[ccy]
            sig.at[t, pair] = side * orient
    return _monthly_hold(sig, dates)


def c3_turn_of_month(close: pd.DataFrame) -> pd.DataFrame:
    """C3: long each index from the close of the month's last session to the close of the 3rd session."""
    out = {}
    for sym in INDICES:
        s = close[sym].dropna()
        d = s.index
        last = month_ends(d)
        per = d.to_period("M")
        rank_in_month = pd.Series(1, index=d).groupby(per).cumsum().to_numpy()  # 1 = first session
        held = last | (rank_in_month == 1) | (rank_in_month == 2)
        out[sym] = pd.Series(held.astype(float), index=d)
    return pd.DataFrame(out).reindex(close.index).ffill().fillna(0.0)


def c4_faber(close: pd.DataFrame) -> pd.DataFrame:
    """C4: long if the month-end close > 10-month SMA of month-end closes, else flat."""
    out = {}
    for sym in (*INDICES, "WTI"):
        s = close[sym].dropna()
        me = s[month_ends(s.index)]
        sig = (me > me.rolling(10, min_periods=10).mean()).astype(float)
        sig[me.rolling(10, min_periods=10).mean().isna()] = 0.0
        out[sym] = sig.reindex(s.index).ffill().fillna(0.0)
    return pd.DataFrame(out).reindex(close.index).ffill().fillna(0.0)


def x1_tsmom(close: pd.DataFrame) -> pd.DataFrame:
    """X1: sign of the 12-month return excluding the most recent month, per instrument, held 1 month."""
    out = {}
    for sym in close.columns:
        s = close[sym].dropna()
        me = s[month_ends(s.index)]
        ret = me.shift(1) / me.shift(12) - 1.0
        sig = np.sign(ret).fillna(0.0)
        out[sym] = sig.reindex(s.index).ffill().fillna(0.0)
    return pd.DataFrame(out).reindex(close.index).ffill().fillna(0.0)


def x2_rsi2(close: pd.DataFrame) -> pd.DataFrame:
    """X2: Connors RSI(2) long-only; enter close > SMA200 and RSI2 < 10; exit close > SMA5 or 10 sessions."""
    out = {}
    for sym in INDICES:
        s = close[sym].dropna()
        c = s.to_numpy(float)
        rsi, sma200, sma5 = _rsi_wilder(c, 2), _sma(c, 200), _sma(c, 5)
        tgt = np.zeros(len(c))
        held = 0
        for i in range(len(c)):
            if held:
                held += 1
                if c[i] > sma5[i] or held > 10:
                    held = 0
            elif np.isfinite(sma200[i]) and c[i] > sma200[i] and rsi[i] < 10:
                held = 1
            tgt[i] = 1.0 if held else 0.0
        out[sym] = pd.Series(tgt, index=s.index)
    return pd.DataFrame(out).reindex(close.index).ffill().fillna(0.0)


def all_targets(close: pd.DataFrame, rates: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {
        "C1": c1_carry_trend(close, rates), "C2": c2_fx_momentum(close, rates), "C3": c3_turn_of_month(close),
        "C4": c4_faber(close), "X1": x1_tsmom(close), "X2": x2_rsi2(close),
    }
