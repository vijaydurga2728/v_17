"""Manual demo trading log: validation and statistics.

Log file: journal/manual_trades.csv. Rules: docs/superpowers/specs/2026-12-08-manual-log-rules.md.
R = pnl_usd / risk_usd, where pnl_usd is the closed result from MT5 (spread, commission and swap
included) and risk_usd is the planned loss at the stop, written before entry.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

COLUMNS = [
    "id",
    "plan_time",
    "instrument",
    "setup",
    "direction",
    "planned_entry",
    "stop",
    "target",
    "risk_usd",
    "reason",
    "entry_time",
    "entry_price",
    "exit_time",
    "exit_price",
    "pnl_usd",
    "followed_plan",
    "notes",
]
REQUIRED_PLAN = ["id", "plan_time", "instrument", "setup", "direction", "planned_entry", "stop"]
REQUIRED_PLAN += ["target", "risk_usd", "reason"]
REQUIRED_CLOSED = [
    "entry_time",
    "entry_price",
    "exit_time",
    "exit_price",
    "pnl_usd",
    "followed_plan",
]

FIRST_CHECK, DECISION = 100, 200


@dataclass(frozen=True)
class Stats:
    n: int
    mean_r: float
    se_r: float
    t: float
    win_rate: float
    pf: float
    total_r: float
    max_dd_r: float


def load_log(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"log is missing columns: {missing}")
    return df


def _check_plan(tag: str, row: dict[str, str]) -> list[str]:
    errors = [f"{tag}: {c} is empty" for c in REQUIRED_PLAN if not row[c].strip()]
    if row["direction"] not in ("long", "short"):
        return [*errors, f"{tag}: direction must be long or short"]
    try:
        entry, stop = float(row["planned_entry"]), float(row["stop"])
        target, risk = float(row["target"]), float(row["risk_usd"])
    except ValueError:
        return [*errors, f"{tag}: planned_entry, stop, target and risk_usd must be numbers"]
    sign = 1 if row["direction"] == "long" else -1
    if sign * (entry - stop) <= 0:
        errors.append(f"{tag}: stop is on the wrong side of the planned entry")
    if sign * (target - entry) <= 0:
        errors.append(f"{tag}: target is on the wrong side of the planned entry")
    if risk <= 0:
        errors.append(f"{tag}: risk_usd must be above 0")
    return errors


def _check_close(tag: str, row: dict[str, str]) -> list[str]:
    errors = []
    closed = [c for c in REQUIRED_CLOSED if row[c].strip()]
    if closed and len(closed) < len(REQUIRED_CLOSED):
        errors.append(f"{tag}: partly closed; fill all of {REQUIRED_CLOSED}")
    if row["entry_time"].strip():
        try:
            plan_t, entry_t = pd.Timestamp(row["plan_time"]), pd.Timestamp(row["entry_time"])
        except ValueError:
            return [*errors, f"{tag}: plan_time and entry_time must be dates like 2026-12-09 09:31"]
        if plan_t > entry_t:
            errors.append(f"{tag}: plan_time is after entry_time (plan must come first)")
    if row["followed_plan"].strip() and row["followed_plan"] not in ("Y", "N"):
        errors.append(f"{tag}: followed_plan must be Y or N")
    return errors


def validate(df: pd.DataFrame) -> list[str]:
    """Problems that make a row unusable or break the plan-before-entry rule."""
    errors: list[str] = []
    seen: set[str] = set()
    for n, raw in enumerate(df[COLUMNS].to_dict("records"), start=2):
        row = {str(k): str(v) for k, v in raw.items()}
        tag = f"row {n} (id {row['id'] or '?'})"
        if row["id"] in seen:
            errors.append(f"{tag}: duplicate id")
        seen.add(row["id"])
        errors += _check_plan(tag, row)
        errors += _check_close(tag, row)
    return errors


def closed_r(df: pd.DataFrame) -> pd.DataFrame:
    """Closed trades in entry order with an r column."""
    done = df[df["pnl_usd"].str.strip() != ""].copy()
    done["r"] = done["pnl_usd"].astype(float) / done["risk_usd"].astype(float)
    done["entry_ts"] = pd.to_datetime(done["entry_time"])
    return done.sort_values("entry_ts").reset_index(drop=True)


def stats(r: np.ndarray) -> Stats:
    n = len(r)
    if n == 0:
        return Stats(0, math.nan, math.nan, math.nan, math.nan, math.nan, 0.0, 0.0)
    mean = float(r.mean())
    se = float(r.std(ddof=1) / math.sqrt(n)) if n > 1 else math.nan
    loss = -r[r < 0].sum()
    total = np.concatenate([[0.0], np.cumsum(r)])
    return Stats(
        n=n,
        mean_r=mean,
        se_r=se,
        t=mean / se if se and se > 0 else math.nan,
        win_rate=float((r > 0).mean()),
        pf=float(r[r > 0].sum() / loss) if loss > 0 else math.inf,
        total_r=float(r.sum()),
        max_dd_r=float((np.maximum.accumulate(total) - total).max()),
    )


def decision(all_trades: Stats, followed_share: float) -> str:
    """Status under the rules file (sections 3-4)."""
    if all_trades.n < FIRST_CHECK:
        return f"KEEP LOGGING: {all_trades.n} of {FIRST_CHECK} trades for the first check"
    if all_trades.mean_r <= 0:
        return "STOP: mean R is not above 0 at the first check or later"
    if all_trades.n < DECISION:
        return f"KEEP LOGGING: first check passed; {all_trades.n} of {DECISION} trades"
    go = all_trades.mean_r >= 0.10 and all_trades.t >= 2.0 and followed_share >= 0.90
    if go:
        return "GO: rules met for one FTMO attempt"
    return "NOT YET: decision rules not met (see rules file section 4)"
