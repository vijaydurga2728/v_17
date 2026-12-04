"""Blind chart review of c22 Silver Bullet backtest trades.

Samples N trades from the 6 curated slots (seed fixed), recomputes each setup with
the same code path as run_slot_c22, asserts the entry matches the trade ledger,
and renders a 2-panel chart (H1 context + M5 setup) that ENDS at order
placement (candle-3 close). Outcomes go to a separate key file.

Outputs (out/c22/blind_review/):
  charts/NN.png   one chart per trade, no outcome shown
  index.html      review page: mark valid / invalid / unsure + note, download answers.json
  key.csv         id -> r, exit reason  (do NOT open before reviewing)
"""
from __future__ import annotations

import html
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from run_c22_silver_bullet import load_calendar_blackout_df, load_m1_symbol  # noqa: E402,F401
from v17.setups import c22_silver_bullet as sb  # noqa: E402

N_SAMPLE = 30
SEED = 42
CURATED = {(w, s) for w, s in sb.CURATED_SLOTS}
OUT = REPO / "out" / "c22" / "blind_review"
NY = "America/New_York"


def candles(ax, t, o, h, l, c, width) -> None:
    for i in range(len(t)):
        col = "#26a69a" if c[i] >= o[i] else "#ef5350"
        ax.vlines(t[i], l[i], h[i], color=col, lw=0.8)
        ax.add_patch(Rectangle((t[i] - width / 2, min(o[i], c[i])), width,
                               max(abs(c[i] - o[i]), 1e-9), color=col))


def to_num(ts_ns: np.ndarray) -> np.ndarray:
    return matplotlib.dates.date2num(pd.to_datetime(ts_ns, unit="ns", utc=True).tz_convert(NY).tz_localize(None))


def render(idx: int, tr: pd.Series, b: sb.Bars, m5: sb.M5Bars, ph5, pl5, daily, path: Path) -> dict:
    d = pd.Timestamp(tr["day"]).date()
    win = tr["window"]
    ctx = sb.compute_day_context(b, d, win, daily)
    (sh, sm), (eh, em) = sb.WINDOWS[win]
    d0 = pd.Timestamp(d).tz_localize(NY).tz_convert("UTC").value
    ws = d0 + (sh * 3600 + sm * 60) * 10**9
    we = d0 + (eh * 3600 + em * 60) * 10**9
    m5s = int(np.searchsorted(m5.ts_start, ws))
    m5e = int(np.searchsorted(m5.ts_close, we))
    i_ws = np.searchsorted(b.ts, ws)
    spread = float(b.ask_c[i_ws] - b.bid_c[i_ws])
    st = sb.find_setup(m5, ph5, pl5, m5s, m5e, ctx, sb.SPECS[tr["symbol"]], spread)
    assert st is not None and abs(st.entry_px - tr["entry"]) < 1e-9, f"setup mismatch {tr['day']} {tr['symbol']}"

    side = st.side
    k, k3 = st.sweep_m5, st.c3_m5
    k2, k1 = k3 - 1, k3 - 2
    piv = sb.latest_confirmed_pivot(pl5 if side == 1 else ph5, k, sb.PIVOT_RIGHT)
    opp = sb.latest_confirmed_pivot(ph5 if side == 1 else pl5, k2, sb.PIVOT_RIGHT)
    cut_ns = m5.ts_close[k3]  # order placement time: nothing after this is drawn

    fig = plt.figure(figsize=(22, 14))
    gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.25])
    ax_d, ax_h4, ax1 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[0, 2])
    ax2 = fig.add_subplot(gs[1, :])

    # --- HTF panels: Daily 60d, H4 15d, H1 3d. All cut at order placement (last candle partial). ---
    m = (b.ts >= d0 - 90 * 86400 * 10**9) & (b.ts < cut_ns)
    df = pd.DataFrame({"o": b.mid_o[m], "h": b.mid_h[m], "l": b.mid_l[m], "c": b.mid_c[m]},
                      index=pd.to_datetime(b.ts[m], unit="ns", utc=True).tz_convert(NY))
    agg = {"o": "first", "h": "max", "l": "min", "c": "last"}
    panels = [
        (ax_d, "1D", 60, 0.6, "%m-%d", "Daily (60 days, NY-midnight days, last = today so far)"),
        (ax_h4, "4h", 15, 0.1, "%m-%d", "H4 (15 days, NY-aligned 00/04/08/12/16/20)"),
        (ax1, "1h", 3, 0.03, "%m-%d %H:%M", "H1 (3 days)"),
    ]
    for ax, rule, ndays, width, fmt, title in panels:
        x = df[df.index >= pd.Timestamp(d, tz=NY) - pd.Timedelta(days=ndays)]
        if rule == "1D":
            x = x[x.index.dayofweek < 5]  # match c22 build_daily_df (weekday days only)
        bars_tf = x.resample(rule).agg(agg).dropna()
        tt = matplotlib.dates.date2num(bars_tf.index.tz_localize(None))
        candles(ax, tt, bars_tf.o.values, bars_tf.h.values, bars_tf.l.values, bars_tf.c.values, width)
        for y, lab in [(ctx.pdh, "PDH"), (ctx.pdl, "PDL")]:
            ax.axhline(y, color="#1565c0", ls="--", lw=1)
            ax.text(tt[0], y, f" {lab}", color="#1565c0", va="bottom", fontsize=9)
        ax.set_title(title, fontsize=10)
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter(fmt))
        ax.tick_params(axis="x", labelsize=8, rotation=30)

    # --- M5 setup: from 4h before window start up to candle-3 close ---
    a = int(np.searchsorted(m5.ts_start, ws - 4 * 3600 * 10**9))
    sl = slice(a, k3 + 1)
    t5 = to_num(m5.ts_start[sl]) + (2.5 / 1440)
    candles(ax2, t5, m5.o[sl], m5.h[sl], m5.l[sl], m5.c[sl], 0.0025)
    tn = lambda i: to_num(np.array([m5.ts_start[i]]))[0] + 2.5 / 1440  # noqa: E731
    ax2.axvspan(to_num(np.array([ws]))[0], t5[-1] + 0.002, color="#fff59d", alpha=0.35, label="Silver Bullet window")
    for y, lab, col in [(ctx.pdh, "PDH", "#1565c0"), (ctx.pdl, "PDL", "#1565c0"),
                        (ctx.asia_h, "Ref-range H", "#8e24aa"), (ctx.asia_l, "Ref-range L", "#8e24aa")]:
        ax2.axhline(y, color=col, ls=":", lw=1)
        ax2.text(t5[0], y, f" {lab}", color=col, va="bottom", fontsize=8)
    if piv >= 0:
        lvl = m5.l[piv] if side == 1 else m5.h[piv]
        ax2.hlines(lvl, tn(piv), tn(k), color="orange", lw=1.5)
        ax2.annotate("swept swing", (tn(piv), lvl), color="darkorange", fontsize=8,
                     xytext=(0, -12 if side == 1 else 6), textcoords="offset points")
    ax2.annotate("SWEEP", (tn(k), m5.l[k] if side == 1 else m5.h[k]), color="darkorange", fontsize=9,
                 fontweight="bold", xytext=(0, -16 if side == 1 else 8), textcoords="offset points", ha="center")
    if opp >= 0:
        lvl = m5.h[opp] if side == 1 else m5.l[opp]
        ax2.hlines(lvl, tn(opp), tn(k2), color="black", lw=1.2, ls="-.")
        ax2.annotate("MSS level", (tn(opp), lvl), fontsize=8, xytext=(0, 4), textcoords="offset points")
    ax2.annotate("DISPLACEMENT", (tn(k2), m5.h[k2] if side == 1 else m5.l[k2]), fontsize=8, ha="center",
                 xytext=(0, 8 if side == 1 else -14), textcoords="offset points", color="#2e7d32", fontweight="bold")
    fvg_lo, fvg_hi = (m5.h[k1], m5.l[k3]) if side == 1 else (m5.h[k3], m5.l[k1])
    ax2.add_patch(Rectangle((tn(k1) - 0.0017, fvg_lo), tn(k3) - tn(k1) + 0.012, fvg_hi - fvg_lo,
                            color="#42a5f5", alpha=0.35, label="FVG"))
    x_end = t5[-1] + 0.012
    for y, lab, col in [(st.entry_px, "ENTRY (limit)", "black"), (st.sl_px, "STOP", "red"), (st.tp_px, "TARGET 2R", "green")]:
        ax2.hlines(y, t5[-1] - 0.004, x_end, color=col, lw=1.6)
        ax2.text(x_end, y, f" {lab}", color=col, va="center", fontsize=9)
    ax2.set_xlim(t5[0] - 0.003, x_end + 0.02)
    ax2.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%H:%M"))
    ax2.set_title("M5 setup (chart ends at order placement — outcome hidden)")
    ax2.legend(loc="upper left", fontsize=8)
    dir_s = "BUY" if side == 1 else "SELL"
    fig.suptitle(f"#{idx:02d}  {tr['symbol']}  {win}  {d}  {dir_s}   |  DOL bias: "
                 f"{'buy-side' if ctx.dol_side == 1 else 'sell-side'}   (times NY)", fontsize=13)
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)
    return {"id": idx, "symbol": tr["symbol"], "window": win, "day": str(d), "dir": dir_s}


PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>c22 blind review</title>
<style>body{font-family:system-ui,sans-serif;max-width:1900px;margin:auto;padding:16px;background:#fafafa}
.card{background:#fff;border:1px solid #ddd;border-radius:8px;margin:18px 0;padding:12px}
img{width:100%%;height:auto}.row{display:flex;gap:16px;align-items:center;margin-top:8px;font-size:16px}
textarea{flex:1;height:44px}#bar{position:sticky;top:0;background:#fff;padding:8px;border-bottom:2px solid #333;z-index:9}
button{font-size:16px;padding:6px 14px}</style></head><body>
<div id="bar"><b>c22 blind review</b> — mark each setup as an ICT trader would, using only what the chart shows.
Answers auto-save in this browser. <span id="cnt"></span>
<button onclick="dl()">Download answers.json</button></div>
%s
<script>
const K='c22_blind_v1';let A=JSON.parse(localStorage.getItem(K)||'{}');
function upd(){localStorage.setItem(K,JSON.stringify(A));
document.getElementById('cnt').textContent=Object.values(A).filter(a=>a.v).length+' / %d marked';}
document.querySelectorAll('input[type=radio]').forEach(r=>{const id=r.name;if(A[id]&&A[id].v===r.value)r.checked=true;
r.onchange=()=>{A[id]=A[id]||{};A[id].v=r.value;upd();}});
document.querySelectorAll('textarea').forEach(t=>{const id=t.dataset.id;if(A[id])t.value=A[id].note||'';
t.oninput=()=>{A[id]=A[id]||{};A[id].note=t.value;upd();}});
function dl(){const b=new Blob([JSON.stringify(A,null,1)],{type:'application/json'});
const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='answers.json';a.click();}
upd();
</script></body></html>"""


def main() -> int:
    trades = pd.read_csv(REPO / "out" / "c22" / "live_slots_trades.csv")
    trades = trades[[(w, s) in CURATED for w, s in zip(trades.window, trades.symbol)]]
    sample = trades.sample(n=N_SAMPLE, random_state=SEED).reset_index(drop=True)
    (OUT / "charts").mkdir(parents=True, exist_ok=True)
    cache: dict[str, tuple] = {}
    meta, key = [], []
    for i, tr in sample.iterrows():
        sym = tr["symbol"]
        if sym not in cache:
            b = sb.prepare(load_m1_symbol(sym))
            m5 = sb.build_m5(b)
            ph5, pl5 = sb.pivot_flags(m5.h, m5.l, sb.PIVOT_LEFT, sb.PIVOT_RIGHT)
            cache[sym] = (b, m5, ph5, pl5, sb.build_daily_df(b))
        idx = i + 1
        meta.append(render(idx, tr, *cache[sym], OUT / "charts" / f"{idx:02d}.png"))
        key.append({"id": idx, "r": round(float(tr["r"]), 3), "reason": int(tr["reason"]), "period": tr["period"]})
        print(f"rendered #{idx:02d} {sym} {tr['window']} {tr['day']}", flush=True)
    cards = "".join(
        f'<div class="card"><b>#{m["id"]:02d}</b> {html.escape(m["symbol"])} {m["window"]} {m["day"]} {m["dir"]}'
        f'<img src="charts/{m["id"]:02d}.png" loading="lazy"><div class="row">'
        + "".join(f'<label><input type="radio" name="{m["id"]}" value="{v}"> {v}</label>'
                  for v in ("valid", "invalid", "unsure"))
        + f'<textarea data-id="{m["id"]}" placeholder="why (optional)"></textarea></div></div>'
        for m in meta
    )
    (OUT / "index.html").write_text(PAGE % (cards, N_SAMPLE), encoding="utf-8")
    pd.DataFrame(key).to_csv(OUT / "key.csv", index=False)
    (OUT / "sample.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    build_zip(meta)
    return 0


CRITERIA = [
    "1_htf_narrative", "2_liquidity_objective", "3_liquidity_raid", "4_displacement",
    "5_fvg", "6_premium_discount", "7_session_timing", "8_dol_alignment",
]

README = """# c22 Silver Bullet - blind chart review (30 trades)

Each chart ENDS at order placement (candle-3 close). Outcome is hidden on purpose.
Judge each setup as you would before entering. Do not ask for or look at results
until all 30 are scored. The criteria below are FROZEN before scoring starts.

## Chart layout (all times New York)
Top row (every panel cut at order placement; the last candle is partial):
- Daily: 60 days, weekday NY-midnight days (same day definition the c22 code uses for PDH/PDL).
- H4: 15 days, candles at 00/04/08/12/16/20 NY.
- H1: 3 days.
- PDH / PDL dashed blue on all three.

Bottom (M5 setup, from 4h before window start to candle-3 close):
- Yellow band: Silver Bullet window (AM 10:00-11:00 NY, PM 14:00-15:00 NY).
- PDH / PDL (blue dotted). Pre-window reference range H/L (purple dotted;
  AM = 00:00-09:30 NY, PM = 00:00-13:30 NY).
- Orange: swept swing level + SWEEP candle.
- Black dash-dot: MSS level (opposing swing that candle 2 closed through).
- DISPLACEMENT: candle 2 of the FVG.
- Blue box: FVG. ENTRY = proximal FVG edge (limit). STOP = sweep extreme + spread buffer.
  TARGET = fixed 2R.
- Title: draw-on-liquidity bias the code chose (buy-side / sell-side).

## Frozen review protocol
| Criterion              | Evaluation                                   |
| ---------------------- | -------------------------------------------- |
| 1. HTF narrative       | Daily + H4 + H1                              |
| 2. Liquidity objective | Visible liquidity pools                      |
| 3. Liquidity raid      | Confirmed sweep required                     |
| 4. Displacement        | Observable impulsive repricing               |
| 5. FVG                 | Valid entry reference                        |
| 6. Premium/discount    | Derived from pre-window range (rule below)   |
| 7. Session timing      | AM/PM, verified against chart time           |
| 8. Draw on liquidity   | Alignment with intended objective            |

Criterion 6 rule:
1. Local dealing range = pre-window range high and low (purple dotted lines).
2. EQ = (Range High + Range Low) / 2.
3. BUY: entry should develop in discount (below EQ). SELL: entry in premium (above EQ).
4. PDH/PDL are external liquidity references, not automatically the dealing-range boundaries.
5. Premium/discount alone does not validate a setup.

## Scoring (review_sheet.csv)
Score each criterion Y / N / ? (? = not assessable from the chart).
Then an overall verdict: valid / invalid / unsure, plus a short reason for any N.
Return the filled review_sheet.csv.
"""


def build_zip(meta: list[dict]) -> None:
    """Zip charts + blank review sheet + README. key.csv is deliberately excluded."""
    import csv
    import io
    import zipfile

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "symbol", "window", "date_ny", "direction", *CRITERIA,
                "verdict(valid/invalid/unsure)", "notes"])
    for m in meta:
        w.writerow([m["id"], m["symbol"], m["window"], m["day"], m["dir"], *[""] * len(CRITERIA), "", ""])
    with zipfile.ZipFile(OUT / "c22_blind_review_charts.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for m in meta:
            z.write(OUT / "charts" / f"{m['id']:02d}.png", f"charts/{m['id']:02d}.png")
        z.writestr("review_sheet.csv", buf.getvalue())
        z.writestr("README.md", README)


if __name__ == "__main__":
    sys.exit(main())
