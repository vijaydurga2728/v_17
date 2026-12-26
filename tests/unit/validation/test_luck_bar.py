import csv
from pathlib import Path

import numpy as np
import pytest

from v17.validation.luck_bar import (
    COLUMNS,
    T_STAT_FLOOR,
    TrialLogError,
    daily_t_stat,
    luck_bar,
    required_t_stat,
    trials_for_cycle,
)

REPO_LOG = Path(__file__).resolve().parents[3] / "docs" / "research" / "trial_log.csv"


def _log(path: Path, rows: list[tuple[str, str]]) -> Path:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for cycle, variants in rows:
            w.writerow([cycle, "2026-01-01", "idea", variants, "exact", "FAILED", "src"])
    return path


def test_luck_bar_matches_simulated_best_of_n() -> None:
    rng = np.random.default_rng(7)
    best = rng.standard_normal((20_000, 100)).max(axis=1).mean()
    assert luck_bar(100) == pytest.approx(best, abs=0.05)


def test_luck_bar_rises_with_trials_and_floor_holds() -> None:
    assert luck_bar(1) == 0.0
    assert luck_bar(10) < luck_bar(100) < luck_bar(10_000)
    assert required_t_stat(10) == T_STAT_FLOOR == 3.0
    assert required_t_stat(10_000) == luck_bar(10_000) > 3.8


@pytest.mark.parametrize("n", [0, -1])
def test_required_t_stat_rejects_empty_count(n: int) -> None:
    with pytest.raises(ValueError):
        required_t_stat(n)


def test_daily_t_stat_hand_computed() -> None:
    # Day sums: 1, 2, 3 -> mean 2, sample sd 1, t = 2 * sqrt(3).
    t = daily_t_stat([0.5, 0.5, 2.0, 3.0], ["d1", "d1", "d2", "d3"])
    assert t == pytest.approx(2 * 3**0.5)


def test_daily_t_stat_not_inflated_by_same_day_copies() -> None:
    r, d = [1.0, -0.5, 0.8, 0.2], ["a", "b", "c", "d"]
    assert daily_t_stat(r * 5, d * 5) == pytest.approx(daily_t_stat(r, d))


def test_daily_t_stat_degenerate_is_zero() -> None:
    assert daily_t_stat([], []) == 0.0
    assert daily_t_stat([1.0], ["a"]) == 0.0
    assert daily_t_stat([1.0, 1.0], ["a", "b"]) == 0.0


def test_daily_t_stat_rejects_bad_input() -> None:
    with pytest.raises(ValueError):
        daily_t_stat([1.0], ["a", "b"])
    with pytest.raises(ValueError):
        daily_t_stat([1.0, float("nan")], ["a", "b"])


def test_trials_for_cycle_sums_every_row(tmp_path: Path) -> None:
    log = _log(tmp_path / "t.csv", [("c1", "4"), ("c2", "0"), ("c3", "6")])
    assert trials_for_cycle(log, "c3") == 10


def test_unlogged_or_zero_variant_cycle_is_refused(tmp_path: Path) -> None:
    log = _log(tmp_path / "t.csv", [("c1", "4"), ("c2", "0")])
    for cycle in ("c9", "c2"):
        with pytest.raises(TrialLogError):
            trials_for_cycle(log, cycle)


@pytest.mark.parametrize("variants", ["-1", "x", "", "1.5"])
def test_bad_variant_count_is_refused(tmp_path: Path, variants: str) -> None:
    with pytest.raises(TrialLogError):
        trials_for_cycle(_log(tmp_path / "t.csv", [("c1", variants)]), "c1")


def test_missing_log_and_duplicate_cycle_are_refused(tmp_path: Path) -> None:
    with pytest.raises(TrialLogError):
        trials_for_cycle(tmp_path / "none.csv", "c1")
    with pytest.raises(TrialLogError):
        trials_for_cycle(_log(tmp_path / "t.csv", [("c1", "1"), ("c1", "2")]), "c1")


def test_repo_log_history_never_shrinks() -> None:
    """c1-c34 total when the log was created. It may only go up."""
    assert trials_for_cycle(REPO_LOG, "c33") >= 379
    with REPO_LOG.open(newline="", encoding="utf-8") as f:
        logged = {row["cycle"] for row in csv.DictReader(f)}
    assert {f"c{i}" for i in range(1, 35)} <= logged
