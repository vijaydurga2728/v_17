"""Pre-reg §6 checks: independent sweep recount + charts for hand-checking.

1. Recompute, without the engine, how many (day, KZ) pairs have a live level breached by >= 1 tick in the KZ,
   and how many of those breaches stay within 1.0 x ATR(M15) until the KZ ends or the first M5 close back
   above the level. Compare with the engine's 'sweep' counts.
2. Draw M5 charts for 10 random 'no_sweep' KZs, 6 random 'too_deep' KZs and every order.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from v17.c26.clock import ny_ns, ny_wall
from v17.c26.data import TICK, build_feed, load_m1
from v17.c26.setup import LONDON, NY_AM, kz_levels, make_views

OUT = Path("out/c26/count/charts")


def chart(v, feed, day: dt.date, kz: str, title: str, setup: dict | None, path: Path) -> None:
    a, b = ny_ns(day - dt.timedelta(days=1), "20:00"), ny_ns(day, "11:30")
    m5 = feed.m5
    i, j = np.searchsorted(m5.start, a), np.searchsorted(m5.start, b)
    x = ny_wall(m5.start[i:j])
    fig, ax = plt.subplots(figsize=(16, 7))
    for k in range(i, j):
        t = x[k - i]
        col = "tab:green" if m5.c[k] >= m5.o[k] else "tab:red"
        ax.vlines(t, m5.l[k], m5.h[k], color=col, lw=0.8)
        ax.vlines(t, min(m5.o[k], m5.c[k]), max(m5.o[k], m5.c[k]), color=col, lw=3)
    for kz_name, w in (("london", LONDON), ("ny_am", NY_AM)):
        ax.axvspan(
            ny_wall(np.array([ny_ns(day, w[0])]))[0],
            ny_wall(np.array([ny_ns(day, w[1])]))[0],
            color="gold" if kz_name == kz else "lightgrey",
            alpha=0.25,
        )
    levels, dead = kz_levels(v, day, kz)
    for lv in levels:
        ax.axhline(lv.price * v.side, color="blue", ls="--", lw=1)
        ax.text(
            x[0],
            lv.price * v.side,
            f" {lv.name} {lv.price * v.side:.1f}",
            color="blue",
            va="bottom",
        )
    if setup:
        for key, colr in (("entry", "black"), ("stop", "red"), ("target", "green")):
            ax.axhline(float(setup[key]) * v.side, color=colr, lw=1.2)
            ax.text(x[-1], float(setup[key]) * v.side, f" {key}", color=colr)
    ax.set_title(f"{title}  dead={dead}")
    fig.tight_layout()
    fig.savefig(path, dpi=80)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    feed = build_feed(load_m1(allow_oos=False))
    lv, sv = make_views(feed)
    days = pd.read_csv("out/c26/count/days.csv")
    setups = pd.read_csv("out/c26/count/setups.csv")
    biased = days[days.bias != 0]

    # 1. independent recount
    n_breach = {"london": 0, "ny_am": 0}
    n_shallow = {"london": 0, "ny_am": 0}
    for _, r in biased.iterrows():
        d = dt.date.fromisoformat(r.day)
        v = lv if r.bias == 1 else sv
        for kz, w in (("london", LONDON), ("ny_am", NY_AM)):
            levels, _ = kz_levels(v, d, kz)
            k0, k1 = ny_ns(d, w[0]), ny_ns(d, w[1])
            i0, i1 = v.idx(k0), v.idx(k1)
            lows = v.l[i0:i1]
            hit = [x for x in levels if (lows < x.price - TICK).any()]
            if not hit:
                continue
            n_breach[kz] += 1
            first = min(hit, key=lambda x: int(np.argmax(lows < x.price - TICK)))
            t = int(np.argmax(lows < first.price - TICK))
            q = feed.m15.last_closed(int(v.ts[i0 + t]))
            atr = feed.atr_m15[q]
            depth = first.price - lows[t:].min()
            if depth <= atr:
                n_shallow[kz] += 1
    print("independent breach count:", n_breach)
    print("breach with whole-KZ depth <= 1 ATR15:", n_shallow)
    print("engine per-KZ 'sweep' reach (from funnel.json) should equal breach count")

    # 2. charts
    rng = np.random.default_rng(26)
    for kz in ("london", "ny_am"):
        ns = biased[biased[f"{kz}_reason"] == "no_sweep"]
        for _, r in ns.iloc[rng.choice(len(ns), 5, replace=False)].iterrows():
            d = dt.date.fromisoformat(r.day)
            chart(
                lv if r.bias == 1 else sv,
                feed,
                d,
                kz,
                f"{r.day} {kz} NO_SWEEP bias={r.bias}",
                None,
                OUT / f"nosweep_{r.day}_{kz}.png",
            )
        td = biased[biased[f"{kz}_notes"].fillna("").str.contains("too_deep")]
        for _, r in td.iloc[rng.choice(len(td), 3, replace=False)].iterrows():
            d = dt.date.fromisoformat(r.day)
            chart(
                lv if r.bias == 1 else sv,
                feed,
                d,
                kz,
                f"{r.day} {kz} TOO_DEEP bias={r.bias}",
                None,
                OUT / f"toodeep_{r.day}_{kz}.png",
            )
    for _, s in setups.iterrows():
        d = dt.date.fromisoformat(s.day)
        v = lv if s.side == 1 else sv
        chart(
            v,
            feed,
            d,
            s.kz,
            f"{s.day} {s.kz} ORDER side={s.side} ref={s.ref} rr={s.rr:.2f}",
            s.to_dict(),
            OUT / f"order_{s.day}_{s.kz}.png",
        )
    print("charts in", OUT)


if __name__ == "__main__":
    main()
