"""Report on the manual demo trading log.

Usage: python scripts/manual_log_report.py [path/to/manual_trades.csv]
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from v17.journal import Stats, closed_r, decision, load_log, stats, validate  # noqa: E402


def line(label: str, st: Stats) -> str:
    return (
        f"{label:<22} n={st.n:<4} mean={st.mean_r:+.3f}R se={st.se_r:.3f} t={st.t:+.2f} "
        f"win={st.win_rate:.0%} PF={st.pf:.2f} total={st.total_r:+.1f}R maxDD={st.max_dd_r:.1f}R"
    )


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "journal" / "manual_trades.csv"
    df = load_log(path)
    errors = validate(df)
    if errors:
        print("LOG ERRORS (fix before trusting the numbers):")
        for e in errors:
            print("  -", e)
    done = closed_r(df)
    open_n = len(df) - len(done)
    print(f"{path}: {len(df)} planned, {len(done)} closed, {open_n} open or not taken")
    if done.empty:
        print(decision(stats(done["r"].to_numpy()), 0.0))
        return 1 if errors else 0
    all_s = stats(done["r"].to_numpy())
    followed = done["followed_plan"] == "Y"
    share = float(followed.mean())
    print(line("all trades", all_s))
    print(line("followed plan", stats(done.loc[followed, "r"].to_numpy())))
    print(line("broke plan", stats(done.loc[~followed, "r"].to_numpy())))
    print(f"followed plan: {share:.0%}")
    for setup, g in done.groupby("setup"):
        print(line(f"setup {setup}", stats(g["r"].to_numpy())))
    print(decision(all_s, share))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
