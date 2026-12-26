"""Rule 6 of .claude/hooks/guard.py: no cycle run before a committed pre-registration."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

GUARD_PATH = Path(__file__).resolve().parents[2] / ".claude" / "hooks" / "guard.py"
_spec = importlib.util.spec_from_file_location("v17_guard_hook", GUARD_PATH)
assert _spec is not None and _spec.loader is not None
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)

SPEC = "docs/superpowers/specs/2026-12-26-c41-gold-day-night-prereg.md"
OLD_SPEC = "docs/superpowers/specs/2026-11-16-cycle7-gap-continuation-prereg.md"
DRAFT = "docs/superpowers/specs/2026-12-26-c40-rebalancing-flow-hypothesis-DRAFT.md"


@pytest.mark.parametrize(
    ("cmd", "cycle"),
    [
        (r".venv\Scripts\python.exe scripts\run_c41_gold_day_night.py", "41"),
        ("python scripts/check_c41_gold_day_night.py out/c41/t.csv --spread-mult 1.0", "41"),
        ('& "C:/x/.venv/Scripts/python.exe" -u "scripts/run_c4b_gates.py"', "4b"),
        ("py scripts/run_c7_grid.py", "7"),
    ],
)
def test_cycle_of_finds_executed_cycle_scripts(cmd: str, cycle: str) -> None:
    assert guard.cycle_of(cmd) == cycle


@pytest.mark.parametrize(
    "cmd",
    [
        "git add scripts/run_c41_gold_day_night.py",
        "ruff check scripts/check_c41_gold_day_night.py",
        "python -m pytest tests/unit/test_c41_gold_day_night.py",
        "python scripts/diag_mt5.py",
        "python scripts/check_challenge_drawdown.py",
    ],
)
def test_cycle_of_ignores_other_commands(cmd: str) -> None:
    assert guard.cycle_of(cmd) is None


def test_committed_clean_logged_spec_passes() -> None:
    assert guard.prereg_problem("41", [SPEC], [], {"c41"}) is None
    assert guard.prereg_problem("7", [OLD_SPEC], [], {"c7"}) is None


def test_missing_spec_blocks() -> None:
    problem = guard.prereg_problem("43", [SPEC], [], {"c43"})
    assert problem is not None and "no committed pre-registration" in problem


def test_cycle_id_is_not_matched_as_a_prefix() -> None:
    # c4 must not be satisfied by a c41 spec.
    assert guard.prereg_problem("4", [SPEC], [], {"c4"}) is not None


def test_draft_does_not_count() -> None:
    assert guard.prereg_problem("40", [DRAFT], [], {"c40"}) is not None


def test_untracked_spec_blocks() -> None:
    # Written but never committed: absent from tracked, present in dirty.
    assert guard.prereg_problem("41", [], [SPEC], {"c41"}) is not None


def test_modified_spec_blocks() -> None:
    problem = guard.prereg_problem("41", [SPEC], [SPEC], {"c41"})
    assert problem is not None and "uncommitted changes" in problem


def test_missing_trial_log_row_blocks() -> None:
    problem = guard.prereg_problem("41", [SPEC], [], {"c40"})
    assert problem is not None and "trial_log" in problem
