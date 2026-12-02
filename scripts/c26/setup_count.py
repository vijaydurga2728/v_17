"""Pre-reg §6: stage-by-stage setup count on the in-sample period (no P&L, no news stage).

Writes out/c26/count/{days.csv,setups.csv,funnel.json}. Kill rule: < 200 orders -> shelve.
Run from the worktree root:  PYTHONPATH=src python scripts/c26/setup_count.py
"""

from __future__ import annotations

import json
import subprocess
from collections import Counter
from pathlib import Path

import pandas as pd

from v17.c26.data import build_feed, load_m1
from v17.c26.setup import _RANK, bias_long, make_views, run_kz

OUT = Path("out/c26/count")
KILL = 200


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    feed = build_feed(load_m1(allow_oos=False))
    lv, sv = make_views(feed)
    days, setups = [], []
    for d in feed.sessions:
        bl, bs = bias_long(lv, d), bias_long(sv, d)
        row: dict[str, object] = {
            "day": d.isoformat(),
            "year": d.year,
            "bias": 0,
            "bias_reason": f"L:{bl.reason}|S:{bs.reason}",
        }
        if bl.ok or bs.ok:
            v, b = (lv, bl) if bl.ok else (sv, bs)
            row.update(bias=v.side, bias_reason="ok", dol=b.dol, dol_name=b.dol_name)
            best = "no_level"
            for kz in ("london", "ny_am"):
                r = run_kz(v, d, kz, b)
                row[f"{kz}_stage"], row[f"{kz}_reason"] = r.stage, r.reason
                row[f"{kz}_notes"] = ";".join(r.notes)
                best = max(best, r.stage, key=_RANK.__getitem__)
                if r.setup:
                    setups.append({"day": d.isoformat(), **r.setup})
            row["day_stage"] = best
        else:
            row["day_stage"] = "no_bias"
        days.append(row)
    dd = pd.DataFrame(days)
    ss = pd.DataFrame(setups)
    dd.to_csv(OUT / "days.csv", index=False)
    ss.to_csv(OUT / "setups.csv", index=False)
    order = ["no_level", "no_sweep", "sweep", "mss", "fvg", "order"]
    biased = dd[dd.bias != 0]
    funnel = {
        "valid_days": len(dd),
        "excluded_days": dict(Counter(feed.excluded.values())),
        "bias_ok": len(biased),
        "bias_long": int((dd.bias == 1).sum()),
        "bias_short": int((dd.bias == -1).sum()),
        "bias_reject_reasons": dict(Counter(r for r in dd.bias_reason if r != "ok")),
        # days whose best KZ reached at least each stage
        "days_reaching": {
            s: int(biased.day_stage.map(_RANK).ge(_RANK[s]).sum()) for s in order[1:]
        },
        "per_kz_reaching": {
            kz: {s: int(biased[f"{kz}_stage"].map(_RANK).ge(_RANK[s]).sum()) for s in order[1:]}
            for kz in ("london", "ny_am")
        },
        "per_kz_final_reason": {
            kz: dict(Counter(biased[f"{kz}_reason"])) for kz in ("london", "ny_am")
        },
        "orders_total": len(ss),
        "orders_per_year": {str(k): int(v) for k, v in Counter(ss.day.str[:4]).items()}
        if len(ss)
        else {},
        "orders_per_kz": dict(Counter(ss.kz)) if len(ss) else {},
        "orders_per_side": {str(k): int(v) for k, v in Counter(ss.side).items()} if len(ss) else {},
        "kill_threshold": KILL,
        "verdict": "PASS_COUNT" if len(ss) >= KILL else "SHELVE",
        "git": subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True
        ).stdout.strip(),
    }
    (OUT / "funnel.json").write_text(json.dumps(funnel, indent=2))
    print(json.dumps(funnel, indent=2))


if __name__ == "__main__":
    main()
