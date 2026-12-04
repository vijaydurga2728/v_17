"""PREREG §5: altering bars after t leaves every signal and size at <= t unchanged (dev caches required)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from v17.c28 import data, sleeves
from v17.c28.engine import Config, Engine

pytestmark = pytest.mark.skipif(not Path("out/c28/cache/d1_EURUSD_dev.parquet").exists(),
                                reason="dev caches not built")

CUTS = ("2016-06-15", "2017-12-29", "2019-03-01", "2020-03-16", "2021-07-30")


@pytest.fixture(scope="module")
def base() -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    return {s: data.load(s) for s in data.ALL}, sleeves.monthly_rates()


def _perturb(frames: dict[str, pd.DataFrame], cut: pd.Timestamp, seed: int) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    out = {}
    for s, fr in frames.items():
        fr = fr.copy()
        after = fr.index > cut
        k = np.exp(rng.normal(0, 0.05, after.sum()))
        for col in ("o", "h", "l", "c", "ask_h", "ask_l", "ask_c", "fill_bid", "fill_ask", "day_h", "day_l"):
            if col in fr:
                fr.loc[after, col] = fr.loc[after, col].to_numpy() * k
        out[s] = fr
    return out


@pytest.mark.parametrize("cut", CUTS)
def test_targets_and_sigma_unchanged_up_to_t(base, cut: str) -> None:  # noqa: ANN001
    frames, rates = base
    t = pd.Timestamp(cut)
    a = sleeves.all_targets(data.panel("c", frames), rates)
    pf = _perturb(frames, t, 7)
    b = sleeves.all_targets(data.panel("c", pf), rates)
    for k in a:
        pd.testing.assert_frame_equal(a[k].loc[:t], b[k].loc[:t], check_exact=True)
    cfg = Config(sleeves=("C1",), r_pct=0.5)
    ea, eb = Engine(frames, a, rates, cfg), Engine(pf, b, rates, cfg)
    pd.testing.assert_frame_equal(ea.sigma.loc[:t], eb.sigma.loc[:t], check_exact=True)


def test_perturbation_changes_future() -> None:
    """Sanity: the perturbation is not a no-op."""
    fr = pd.DataFrame({"c": [1.0, 2.0, 3.0]}, index=pd.date_range("2020-01-01", periods=3))
    out = _perturb({"X": fr}, pd.Timestamp("2020-01-01"), 7)["X"]
    assert out.c.iloc[0] == 1.0 and (out.c.iloc[1:] != fr.c.iloc[1:]).all()
