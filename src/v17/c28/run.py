"""Cycle 28 wiring: load dev frames, build sleeve targets, run the engine."""

from __future__ import annotations

import pandas as pd

from v17.c28 import data, sleeves
from v17.c28.engine import Config, Engine

HEADLINE = ("C1", "C2", "C3", "C4")
FULL = (*HEADLINE, "X1", "X2")


def load_frames(holdout_hash: str | None = None) -> dict[str, pd.DataFrame]:
    return {s: data.load(s, holdout_hash=holdout_hash) for s in data.ALL}


def close_panel(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    return data.panel("c", frames)


def run(frames: dict[str, pd.DataFrame], cfg: Config, rates: pd.DataFrame | None = None
        ) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, pd.DataFrame]]:
    rates = sleeves.monthly_rates() if rates is None else rates
    targets = sleeves.all_targets(close_panel(frames), rates)
    recs, trades = Engine(frames, targets, rates, cfg).run()
    return recs, trades, targets
