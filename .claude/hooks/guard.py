"""Claude Code hook guard for v17.

Usage (from .claude/settings.json):
    guard.py pre   -> PreToolUse: blocks unsafe tool calls (exit 2 + reason on stderr)
    guard.py stop  -> Stop: blocks finishing while unit tests fail after src/tests changes

Rules enforced (see .claude/CLAUDE.md "Hooks required"):
  1. Bash: no live runner (live_ftmo_runner / `v17 live`) unless data/state/GATE_PASSED exists.
  2. Bash: no command that touches MT5 credentials or reads .env.
  3. Edit/Write: no edits to frozen files (RULES.md, ftmo_rules.py, validation thresholds,
     an existing out/cNN/VERDICT.md). Creating a new VERDICT.md is allowed.
  4. Read/Grep/Glob/Bash: no access to holdout partitions.
  5. Stop: unit tests must pass when src/ or tests/ has uncommitted changes.
  6. Bash: no `python scripts/run_cNN_*.py` or `check_cNN_*.py` unless cycle NN has a
     committed, unmodified pre-registration in docs/superpowers/specs/ and a row in
     docs/research/trial_log.csv. This catches slips; it is not proof against bypass.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])

LIVE_RE = re.compile(r"live_ftmo_runner|\bv17(\.exe)?\s+live\b")
SECRET_RE = re.compile(
    r"MT5_PASSWORD|MT5_LOGIN|TELEGRAM_TOKEN"
    r"|(^|[\s\"'/\\=])\.env(?![.\w])"  # .env but not .env.example
)
HOLDOUT_RE = re.compile(r"[\\/]holdout([\\/]|$)|\bholdout[\\/]", re.IGNORECASE)
FROZEN = [
    re.compile(r"(^|/)docs/RULES\.md$"),
    re.compile(r"(^|/)src/v17/risk/ftmo_rules\.py$"),
    re.compile(r"(^|/)src/v17/validation/thresholds\.py$"),
]
VERDICT_RE = re.compile(r"(^|/)out/c[^/]+/VERDICT\.md$")
# A Python interpreter that executes a cycle run or check script (not `git add`, `ruff`, ...).
CYCLE_RUN_RE = re.compile(
    r"\bpy(?:thon)?(?:\.exe)?[\"']?\s+(?:-[^m\s]\S*\s+)*[\"']?[^\s\"']*?"
    r"\b(?:run|check)_c(\d+[a-z]?)_\w*\.py",
    re.IGNORECASE,
)
SPEC_DIR = "docs/superpowers/specs"
TRIAL_LOG = "docs/research/trial_log.csv"


def block(reason: str) -> None:
    print(f"BLOCKED by .claude/hooks/guard.py: {reason}", file=sys.stderr)
    sys.exit(2)


def norm(path: str) -> str:
    p = path.replace("\\", "/")
    root = str(ROOT).replace("\\", "/").rstrip("/")
    if p.lower().startswith(root.lower() + "/"):
        p = p[len(root) + 1 :]
    return p


def cycle_of(cmd: str) -> str | None:
    """Return the cycle id ("43", "4b") if cmd runs a cycle run/check script, else None."""
    m = CYCLE_RUN_RE.search(cmd)
    return m.group(1).lower() if m else None


def spec_files(cycle: str, paths: list[str]) -> list[str]:
    """Pre-registration files of a cycle among paths. Drafts do not count."""
    name_re = re.compile(rf"(^|[-_/])c(?:ycle)?{re.escape(cycle)}[-_.]", re.IGNORECASE)
    return [p for p in paths if name_re.search(p.rsplit("/", 1)[-1]) and "draft" not in p.lower()]


def prereg_problem(
    cycle: str, tracked: list[str], dirty: list[str], logged: set[str]
) -> str | None:
    """Why cycle may not run yet, or None. tracked/dirty are repo paths under SPEC_DIR."""
    if not spec_files(cycle, tracked):
        return f"cycle c{cycle} has no committed pre-registration in {SPEC_DIR}/"
    changed = spec_files(cycle, dirty)
    if changed:
        return f"cycle c{cycle} pre-registration has uncommitted changes: {', '.join(changed)}"
    if f"c{cycle}" not in logged:
        return f"cycle c{cycle} has no row in {TRIAL_LOG}"
    return None


def git_lines(*args: str) -> list[str]:
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False)
    if out.returncode != 0:
        block(f"git {' '.join(args)} failed; cannot verify the pre-registration (rule 6).")
    return [line for line in out.stdout.splitlines() if line.strip()]


def check_prereg(cycle: str) -> None:
    tracked = git_lines("ls-files", "--", SPEC_DIR)
    # Porcelain lines are "XY path"; untracked spec files show up here too.
    status = git_lines("status", "--porcelain", "--", SPEC_DIR)
    dirty = [line[3:].strip().strip('"') for line in status]
    log = ROOT / TRIAL_LOG
    logged = set()
    if log.exists():
        logged = {
            line.split(",", 1)[0].strip().lower()
            for line in log.read_text(encoding="utf-8").splitlines()
        }
    problem = prereg_problem(cycle, tracked, dirty, logged)
    if problem:
        block(f"{problem}. Pre-register and commit before any run (rule 6).")


def pre(data: dict) -> None:
    tool = data.get("tool_name", "")
    inp = data.get("tool_input") or {}

    if tool in ("Bash", "PowerShell"):
        cmd = inp.get("command", "")
        if LIVE_RE.search(cmd) and not (ROOT / "data/state/GATE_PASSED").exists():
            block("live trading command without data/state/GATE_PASSED (rule 1).")
        if SECRET_RE.search(cmd):
            block("command touches MT5/Telegram credentials or .env (rule 2).")
        if HOLDOUT_RE.search(cmd):
            block("command references a holdout partition (rule 4).")
        cycle = cycle_of(cmd)
        if cycle:
            check_prereg(cycle)
        return

    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        raw = inp.get("file_path") or inp.get("notebook_path") or ""
        p = norm(raw)
        if any(r.search(p) for r in FROZEN):
            block(f"{p} is frozen; changes need owner approval and an ADR (rule 3).")
        if VERDICT_RE.search(p) and Path(raw).exists():
            block(f"{p} is a published verdict; do not overwrite it (rule 3).")
        if HOLDOUT_RE.search(raw):
            block("write into a holdout partition (rule 4).")
        return

    if tool in ("Read", "Grep", "Glob"):
        target = " ".join(str(inp.get(k, "")) for k in ("file_path", "path", "pattern", "glob"))
        if HOLDOUT_RE.search(target):
            block("read of a holdout partition (rule 4).")


def stop(data: dict) -> None:
    if data.get("stop_hook_active"):
        return  # already blocked once this turn; avoid an endless loop
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", "src", "tests"],
        cwd=ROOT, capture_output=True, text=True,
    )
    if status.returncode != 0 or not status.stdout.strip():
        return
    py = ROOT / ".venv/Scripts/python.exe"
    if not py.exists():
        py = Path(sys.executable)
    result = subprocess.run(
        [str(py), "-m", "pytest", "tests/unit", "-q", "-x", "-p", "no:cacheprovider"],
        cwd=ROOT, capture_output=True, text=True,
    )
    if result.returncode != 0:
        tail = "\n".join(result.stdout.strip().splitlines()[-15:])
        block(f"unit tests fail with uncommitted src/tests changes (rule 5):\n{tail}")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "pre"
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        data = {}
    if mode == "stop":
        stop(data)
    else:
        pre(data)


if __name__ == "__main__":
    main()
