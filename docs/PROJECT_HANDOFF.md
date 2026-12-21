# v17 — Project Handoff (read this first)

**Date:** 2026-12-16
**Audience:** an engineer or quant researcher taking over this repository with no prior context.
**Read time:** about 20 minutes. Every other document in the repo is optional detail after this one.

---

## 1. What this project is, in one paragraph

v17 is a local, Python-based **trading-strategy research lab plus a MetaTrader 5 (MT5) execution layer**. The owner's goal is to pass an **FTMO prop-firm challenge ($10k account)**, get funded, and draw monthly payouts. The project started (2026-10-28) as a single automated ICT/Smart-Money-Concepts bot for EURUSD/GBPUSD. It became a disciplined research pipeline that has tested **32 strategy "cycles"** (ICT, ORB, gap fade, RSI(2), IBS, Donchian, pairs trading, VIX filters, portfolios, third-party repos). **No strategy has passed the validation gate.** The software infrastructure works and is the main reusable asset. The open problem is finding a real, cost-surviving edge. It is not a coding problem.

## 2. Current status (honest)

| Item | State |
|---|---|
| Infrastructure (data, backtest, fills, walk-forward, Monte Carlo, risk, MT5 gateway, CLI) | Built and tested, about 159 test files. |
| Strategy that passes the gate | **None.** |
| Live trading | **Do not run live.** No strategy has a `GATE_PASSED` result. |
| `scripts/live_ftmo_runner.py` | Its docstring says "verified Cycle 22 portfolio". **That is false.** Cycle 22 was shelved (0/24 exit configs passed, best PF 1.00). Treat this script as plumbing only. |
| RSI(2) forward paper test (cycle 14) | Manual polling on an MT5 demo. 2 trades so far, both losses (about −4.45R). Frozen kill rules in `docs/superpowers/specs/2026-12-04-c14-forward-kill-rules.md`. |
| ICT family | Closed. Ten versions failed, including an unchanged run of a public repo (cycle 32: PF 0.90 over 723 trades, random-direction p = 0.45). |
| Manual hand-trading log | Rules frozen (`src/v17/journal.py`, `scripts/manual_log_report.py`). Owner declined to trade it; inactive. |

## 3. The owner's goals and constraints

These constraints decide which strategies are viable. Do not design around them.

- **Account:** FTMO Standard, $10,000 challenge. Budget for 1–2 attempts only.
- **Risk:** 0.5% of equity per trade ($50).
- **FTMO rules:** 10% profit target (phase 1), 5% (phase 2); 5% max daily loss; 10% max overall loss; minimum 4 trading days; consistency rule (best day ≤ 30% of total profit). The constants live in exactly one file: `src/v17/risk/ftmo_rules.py`. Re-check them against ftmo.com before any live use.
- **Instruments preferred:** index CFDs (US100/NAS100, US500, US30) because FTMO charges $0 commission on them. FX majors cost about $6/lot round trip.
- **Style preferred:** about 1 trade per day per instrument, so the consistency rule is easy to meet.
- **Hardware:** a Windows laptop next to the MT5 terminal. No VPS, no cloud.
- **Honesty:** the owner wants failures reported plainly and early. No "nearly profitable". A strategy either passes every gate or it is not profitable.
- **No discretionary overrides** once a strategy is live.

## 4. Architecture

Ten modules, built in order M1 to M10. Full design: `docs/SPEC.md`, `docs/ARCHITECTURE.md`. ADRs: `docs/decisions/`.

```
M1 Data ─▶ M2 Market Structure ─▶ M3 Setup Engines ─┐
                                                     ├─▶ M5 Backtest ─▶ M6 Validation Gate ─▶ [LIVE UNLOCK]
                                   M4 Risk Engine ───┘
M7 MT5 Gateway ─▶ M8 Live Runner (needs M3, M4) ─────▶ Runtime
M9 Observability (logs, SQLite, Telegram, reports) — cross-cutting
M10 Config + CLI — entry points
```

Design principles (enforced):

- **Pure and deterministic** in M1–M6. Side effects only in M7 (MT5), M8 (scheduler), M9 (I/O).
- **Dependencies injected:** clock, config, logger, data source, gateway. No `datetime.now()` outside `v17.common.clock`.
- **UTC everywhere in storage.** Convert to New York or London time only at display and scheduling boundaries.
- **Seams only where two implementations exist:** `MT5Gateway` and `FakeMT5`, `SystemClock` and `FrozenClock`, Telegram and null alerter.
- **Live unlock is a file:** `data/state/GATE_PASSED`, written only by `v17 validate`. `data/state/KILL` stops new entries.
- **MT5 calls run on one dedicated thread** with a command queue, because the `MetaTrader5` package is not thread-safe.

### Source map (`src/v17/`)

| Folder | Module | What is in it |
|---|---|---|
| `data/` | M1 | Dukascopy CSV ingest (bid+ask, stitched), Parquet store, resampling (`resample_paired`), economic-calendar blackout, external data loaders (`external.py`: VIX, COT). |
| `structure/` | M2 | FVG, order block, swings, BOS/CHoCH, MSS, liquidity, HTF bias, ATR, session VWAP. Wraps `smartmoneyconcepts`. |
| `smc_sb/` | M2/M3 | A later, self-contained Silver Bullet/SMC engine (cycle 21+). |
| `setups/` | M3 | One file per strategy, mostly prefixed by cycle number (`c9_pdh_pdl.py`, `rsi2_engines.py`, `c30_pairs.py`, ...). Each returns signals. |
| `risk/` | M4 | Position sizing, daily guard, drawdown guard, consistency rule, FTMO constants. |
| `backtest/` | M5 | Event loop, fills (`fills.py`: stop and market fills, slippage required), cost model (`cost.py`), walk-forward, Monte Carlo, per-strategy runners. |
| `validation/` | M6 | Gate thresholds, MCPT (Monte Carlo permutation tests, including "scheme 1" random-entry null), paired-alpha, stats. |
| `mt5/` | M7 | `gateway.py` (real), `fake.py` (`FakeMT5`), `protocol.py`. |
| `live/` | M8 | Runner, bar builder, preflight checks, state machine, kill switch, RSI2 demo. |
| `obs/` | M9 | Alerter, SQLite store (Alembic migrations in `migrations/`), reports, Telegram bot. |
| `c23_visual/`, `viz/` | — | Chart and annotation export used to show the owner trades visually. |
| `common/` | — | DTOs (Pydantic), clock, errors, instrument specs, paths, timeframes. |
| `cli.py`, `config.py` | M10 | Typer CLI (`v17 ...`) and Pydantic settings. |

Other folders:

- `scripts/` — one-off runners for each cycle (`run_cNN_*.py`), reference re-implementations (`cNN_reference_check.py`), diagnostics, MT5 demo poll. This is where most research happens.
- `tests/` — `unit/`, `property/` (Hypothesis), `integration/` (real data on disk, marker `integration`), `contract/`, `fixtures/`.
- `docs/superpowers/specs/` and `docs/superpowers/plans/` — pre-registrations and verdicts for each cycle. **This is the research log.**
- `out/cNN/` — results of each cycle, usually with a `VERDICT.md`.
- `data/` — gitignored market data (see section 6).

## 5. Setup and commands

```powershell
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"        # add ",c9" for pinned market calendar + numba
copy .env.example .env                       # then fill in secrets locally
.venv\Scripts\v17 --help
.venv\Scripts\python.exe -m pytest           # unit + property tests
.venv\Scripts\python.exe -m pytest -m integration   # needs data on disk
```

- Python 3.11+ (the machine runs a newer one). Lint and type tools: `ruff`, `black`, `mypy` (configs in repo).
- Secrets (`MT5_LOGIN`, `MT5_PASSWORD`, `MT5_SERVER`, Telegram token and chat id) go in `.env` only. Never commit them, never log them, never paste them in chat.
- Load `.env` with `load_dotenv(path, override=True)`. Windows had stale MT5 variables at user scope that silently won otherwise.

CLI contract (from the spec): `v17 ingest`, `v17 ingest-calendar`, `v17 backtest`, `v17 walkforward`, `v17 montecarlo`, `v17 validate`, `v17 paper`, `v17 live` (refuses without `GATE_PASSED`), `v17 report`, `v17 kill`. Later cycles mostly use `scripts/run_cNN_*.py` instead of the CLI.

## 6. Data

- **Source:** Dukascopy M1 bid and ask CSVs, stitched and stored as Parquet. Mid = (bid+ask)/2, spread kept.
- **Symbols on disk:** 7 FX majors plus EURGBP, NAS100 (`USATECHIDXUSD`), SPX (`USA500IDXUSD`), US30 (`USA30IDXUSD`), and partial DE40, XAUUSD, WTI, DXY.
- **Caches:** `data/bars_m1_paired`, `bars_m5`, `bars_h1`, `bars_d1*` (several daily-close conventions: UTC, NY 17:00, RTH, FX-NY). Many caches split into `dev/` and `holdout/` partitions. `V17_BARS_ROOT` overrides the root.
- **Calendar:** ForexFactory history in `data/calendar/` for news blackouts.

**Data traps (each one has already caused a wrong result):**

1. **Fake overnight index prices before 2018-04-12.** NAS100/SPX/US30 feeds repeat the last price from about 16:15 to 02:00 NY. Any feature that uses overnight index prices (Asian range, overnight H1/H4 structure, 17:00 daily high/low, 18:00 gaps) must start at 2018-04-12 or later. RTH-only and close-only features may use earlier data.
2. **Daily bar convention.** UTC daily bars include Sunday stubs. MT5 brokers use New York 17:00 closes. Backtest and live must use the same convention.
3. **DE40/XAU timezone bug** was found in cycle 29. Check session times on any new symbol.
4. **Spreads in `cost.py` for some symbols are placeholders.** Verify against the actual FTMO account before trusting any result.
5. **Holdout partitions are sacred.** Open a holdout once, after the dev gate passes, never to tune.

## 7. How research is done here (the protocol)

This protocol is the most important part of the project. Follow it for every new strategy.

1. **Write a pre-registration** in `docs/superpowers/specs/` and commit it **before any run**. It locks: the source (paper, book, repo), every rule, every parameter, data range, costs, gates, and what "shelve" means. If the source leaves a rule unstated (for example, stop placement), **ask the owner**. Do not invent it.
2. **Write implementation conventions** (also committed before the run) for anything the code must decide.
3. **Code with unit tests** on hand-made fixtures.
4. **Independent re-implementation** (a second, separate script) must match trade-for-trade on real data.
5. **Hand-check table** of a few trades the owner can read.
6. **Only then report results**, with run id, costs, and spread assumptions.
7. **One rescue test maximum** per strategy, pre-registered and grounded in theory. If it fails, shelve. No second filter.
8. **Shelve means stop.** Write the verdict in `out/cNN/VERDICT.md` and the status in the docs.

### Gates (summary of `docs/RULES.md`, 52 rules)

- **Code integrity:** no lookahead in signals or fills; entry at next bar open; same-bar stop and target means the stop wins; live and backtest parity.
- **Sample:** at least 200 out-of-sample trades; at least 30 per fold.
- **Edge:** OOS profit factor (PF) ≥ 1.8 for "profitable" (cycles used a Tier 1 gate around PF ≥ 1.3); Monte Carlo 5th-percentile PF > 1.0; 95th-percentile drawdown ≤ 8%.
- **Luck test:** permutation or random-entry test. Use **mean R as the main statistic**; PF gets inflated by market drift in trending indices.
- **Cost realism:** real broker spread, at least 0.3 pip slippage per side, commission when it applies; must still pass with spreads raised 50% and 100%.
- **Pre-live:** 60 days of paper trading on the same account type, then one week of dry-run against real MT5 with at least 95% signal match.

## 8. What has been tried (all failed or shelved)

| Cycle | Strategy | Result |
|---|---|---|
| 1–3 | ICT Silver Bullet; opening-range breakout (ORB); gap fade | Shelved. |
| 4B | RSI(2) on NAS100 | Failed broker-aligned revalidation (luck p = 0.32, holdout DD 10.2R). |
| 5–6 | FX pairs trading; SPX-led FX M5 | All configs PF < 1.0. |
| 7 | SPX gap continuation D1 | 0/36 pass (best PF 1.298). |
| 8 | Donchian trend WTI/DXY | WTI PF 3.26 but luck p = 0.154; not significant. |
| 9 | PDH/PDL sweep NAS100 M15 | Best PF 1.05. |
| 10 | Intraday momentum NAS100 | PF 1.21, DD 21R; PF 0.98 with 1 point extra cost. |
| 11–14 | RSI(2) on SPX/US30, FX, Connors version, fresh 1991–2011 data | Passes on old data; edge decayed 70–85% by 2016–2024. Cycle 14 now in forward paper test. |
| 15–16 | IBS long/short on indices and FX | Shorts lose in every period. |
| 17–21, 23, 26 | ICT Silver Bullet v2 to v5, SMC spec, FTMO ICT variant | All 0 passes. Cycle 23 produced 0 trades. |
| 22 | Silver Bullet multi-asset with exit study | 0/24 pass, best PF 1.00. |
| 27 | 5-minute ORB breakout | Dropped before running; replication net +0.002R. |
| 28 | Daily 4-sleeve portfolio | Fails dev; expected value −$97 per challenge. |
| 29 | DE40 breakout | PF 1.04. |
| 30 | Daily pairs trading | PF 0.35, 49 trades. |
| 31 | VIX/VIX3M term-structure exit filter on US500 | Worse than random (p = 0.97). |
| 32 | Third-party ICT-NT repo, unchanged | PF 0.90, 723 trades, p = 0.45. Their README contradicts their own notebook. |

Details: `out/cNN/` and `docs/superpowers/specs/`. Research notes: `docs/research/` (start with `2026-12-08-ftmo-edge-maths.md`, which shows how much edge an FTMO pass needs).

### Lessons that cost the most

- **Published or popular edges rarely survive costs** on broker CFD data. Many "edges" were market drift.
- **Do not add "safety" rules the source does not have** (a time cap turned GBPUSD wins into −2.45R losses).
- **Do not copy direction assumptions across asset classes.** Indices drift up; FX does not.
- **Reporting before the independent re-implementation matched** destroyed the owner's trust. Verify first.
- **Third-party claims need checking.** Cycle 32's README did not match its own notebook.
- **Performance:** avoid creating a `pd.Timestamp` per bar; one runner hit 13 GB RAM. Use vectorized nanosecond conversion.
- **Windows traps:** two MT5 installs can both run `terminal64.exe`; `scripts/diag_mt5.py` shows which one Python attached to. A stray `__init__.py` under `tests/unit/data/calendar/` shadowed the stdlib `calendar`; do not recreate it.

## 9. Git and repo state

- Branches exist per cycle (`cycle5-...` to `cycle28-...`). Current work branch: `cycle23-visual`. Reusable infra branch history: `ensemble-h1-cycle4`. Default branch: `main`.
- Cycles 29–32 code, results and tests are **uncommitted** on the working tree (`src/v17/setups/c29_dax.py`, `c30_pairs.py`, `c31_vix.py`, `src/v17/data/external.py`, `src/v17/journal.py`, matching tests and `scripts/`). Commit or review them first.
- `out/live_ftmo/state.json` and `economic_calendar.json` are runtime files that change; do not treat them as source.
- The repo root has scratch files (`brain_scratch_compare.py`, `diagnostic.py`, `scratch/`, `test-output.txt`). They are not part of the system.

## 10. What a new builder should do

**Do first (1–2 days):**

1. Install, run the unit tests, confirm they pass on your machine.
2. Read `docs/RULES.md` and one complete cycle end to end: for example cycle 30 (`src/v17/setups/c30_pairs.py`, `scripts/run_c30_pairs.py`, `scripts/check_c30_pairs.py`, `out/c30/`). That shows the full protocol in small form.
3. Commit or discard the uncommitted cycle 29–32 work, with the owner's approval.

**Then pick one of these, with the owner:**

- **A. Continue the research** with a new, theory-grounded strategy class not yet tried (section 8). Use the protocol in section 7. Use `docs/research/2026-12-08-ftmo-edge-maths.md` to check first if the edge size needed is even realistic.
- **B. Consolidate the infrastructure.** Many cycles copied runners and gates (`c6_*`, `c9_*`, `c10_*`, MCPT variants). One generic runner + one gate module would cut maintenance. Do not change any frozen result while doing this.
- **C. Fix the live path.** If a strategy ever passes: rewrite `scripts/live_ftmo_runner.py` so it runs only the gated strategy, reads `GATE_PASSED`, and has a parity test against the backtest (rule R3).
- **D. Keep the cycle 14 paper test honest.** Poll by hand (`.venv\Scripts\python.exe scripts\demo_poll_mt5.py`) and apply the frozen kill rules.

**Never:**

- Never send live orders without a `GATE_PASSED` file written by `v17 validate`.
- Never lower a threshold, narrow a test window, or weaken a test to get a pass.
- Never tune on holdout data.
- Never reopen a shelved strategy without a new, written, owner-approved hypothesis.
- Never commit or log credentials.
- Never claim "profitable" without a run id, costs, and the full gate.

## 11. Where to look next

| Need | File |
|---|---|
| Original requirements | `docs/SPEC.md` |
| Module design, seams, state machine | `docs/ARCHITECTURE.md` |
| Interfaces | `docs/API.md` |
| The 52 pass/fail rules | `docs/RULES.md` |
| Design decisions | `docs/decisions/0001`–`0009` |
| Per-cycle pre-registrations and verdicts | `docs/superpowers/specs/`, `out/cNN/VERDICT.md` |
| FTMO maths and research notes | `docs/research/` |
| Agent brief for "find an edge" work | `docs/prompts/build-profitable-system-brief.md` |
