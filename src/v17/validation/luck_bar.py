"""Luck-bar gate: the t-stat a result needs, given everything the project has tried (ADR 0010).

Trying many worthless ideas makes the best one look good. `luck_bar(n)` is the t-stat expected
from the luckiest of n ideas with no edge. A result must beat it, and never less than 3.0.
"""
from __future__ import annotations

import csv
import math
from collections import defaultdict
from collections.abc import Hashable, Sequence
from pathlib import Path
from statistics import NormalDist, fmean, stdev
from typing import Final

COLUMNS: Final = ("cycle", "date", "hypothesis", "variants", "evidence", "outcome", "source")
T_STAT_FLOOR: Final = 3.0
_EULER_GAMMA: Final = 0.5772156649015329


class TrialLogError(ValueError):
    """The trial log is missing, malformed, or does not list the cycle being validated."""


def luck_bar(trials: int) -> float:
    """Expected best t-stat among `trials` independent ideas with no edge (Bailey et al. 2014)."""
    if trials < 2:
        return 0.0
    z = NormalDist().inv_cdf
    return (1 - _EULER_GAMMA) * z(1 - 1 / trials) + _EULER_GAMMA * z(1 - 1 / (trials * math.e))


def required_t_stat(trials: int) -> float:
    if trials < 1:
        raise ValueError(f"trials must be >= 1, got {trials}")
    return max(T_STAT_FLOOR, luck_bar(trials))


def daily_t_stat(r: Sequence[float], day: Sequence[Hashable]) -> float:
    """t-stat of net R summed per day, over days with at least one trade.

    Trades on the same day in related markets move together, so counting each one separately
    would overstate the evidence. Use the exit day.
    """
    if len(r) != len(day):
        raise ValueError(f"{len(r)} trades but {len(day)} days")
    totals: defaultdict[Hashable, float] = defaultdict(float)
    for value, d in zip(r, day, strict=True):
        if not math.isfinite(value):
            raise ValueError(f"non-finite R: {value}")
        totals[d] += float(value)
    sums = list(totals.values())
    if len(sums) < 2:
        return 0.0
    sd = stdev(sums)
    return fmean(sums) / sd * math.sqrt(len(sums)) if sd > 0 else 0.0


def trials_for_cycle(log: Path, cycle: str) -> int:
    """Total variants ever tried. Refuses if `cycle` itself has not been logged."""
    if not log.exists():
        raise TrialLogError(f"trial log not found: {log}")
    counts: dict[str, int] = {}
    with log.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise TrialLogError(f"unexpected columns in {log}: {reader.fieldnames}")
        for row in reader:
            name, variants = row["cycle"], row["variants"] or ""
            if name in counts:
                raise TrialLogError(f"duplicate cycle in trial log: {name}")
            if not (variants.isascii() and variants.isdigit()):
                raise TrialLogError(f"bad variant count for {name}: {variants!r}")
            counts[name] = int(variants)
    if counts.get(cycle, 0) < 1:
        raise TrialLogError(f"cycle {cycle} is not in the trial log with at least 1 variant")
    return sum(counts.values())
