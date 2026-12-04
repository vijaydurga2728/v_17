"""Regression tests for scripts/live_ftmo_runner.py calendar sync and spread gate."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from unittest import mock

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))

import live_ftmo_runner as R  # noqa: E402


def test_spread_at_limit_is_allowed_despite_float_error() -> None:
    # Real EURUSD case from execution_audit.jsonl 2026-11-23: 1.0 pip rejected.
    spread = 0.00010000000000021103  # exact logged value of ask - bid
    assert spread > 0.0001  # the float artefact that caused the bug
    assert not R.spread_exceeds_limit(spread, 0.0001, 0.00001)


def test_spread_above_limit_is_rejected() -> None:
    assert R.spread_exceeds_limit(0.00011, 0.0001, 0.00001)


class _Resp:
    def __init__(self, payload: list[dict]) -> None:
        self._b = json.dumps(payload).encode()

    def __enter__(self) -> "_Resp":
        return self

    def __exit__(self, *a: object) -> None:
        return None

    def read(self) -> bytes:
        return self._b


FEED = [
    {"title": "Core PCE", "country": "USD", "date": "2026-11-25T08:30:00-05:00", "impact": "High"},
    {"title": "AUD CPI", "country": "AUD", "date": "2026-11-24T19:30:00-05:00", "impact": "High"},
    {"title": "Speech", "country": "USD", "date": "2026-11-25T10:00:00-05:00", "impact": "Low"},
]


def test_stale_cache_is_refetched(tmp_path: Path) -> None:
    cache = tmp_path / "cal.json"
    cache.write_text(json.dumps({"timestamp": time.time() - 5 * 86400, "events": [{"x": 1}]}))
    cal = R.LiveEconomicCalendar(cache)
    with mock.patch("urllib.request.urlopen", return_value=_Resp(FEED)) as m:
        cal.sync()
    assert m.call_count == 1
    assert [e["title"] for e in cal.events] == ["Core PCE"]


def test_empty_week_does_not_refetch_every_poll(tmp_path: Path) -> None:
    cal = R.LiveEconomicCalendar(tmp_path / "cal.json")
    with mock.patch("urllib.request.urlopen", return_value=_Resp([])) as m:
        cal.sync()
        cal.sync()
        cal.sync()
    assert m.call_count == 1
    assert cal.events == []


def test_failed_fetch_backs_off(tmp_path: Path) -> None:
    cal = R.LiveEconomicCalendar(tmp_path / "cal.json")
    with mock.patch("urllib.request.urlopen", side_effect=OSError("down")) as m:
        cal.sync()
        cal.sync()
    assert m.call_count == 1


def _rates(times: list[int]) -> np.ndarray:
    return np.array([(t,) for t in times], dtype=[("time", "i8")])


def test_closed_bars_only_drops_forming_m1_and_partial_m5() -> None:
    base = 1_800_000_000 - (1_800_000_000 % 300)  # M5-aligned server time
    r = _rates([base + 60 * i for i in range(8)])  # 8 M1 bars, last one forming
    now = base + 60 * 7 + 30  # 30s into bar 7
    out = R.closed_bars_only(r, now)
    # bars 0-4 form a closed M5 bucket; bars 5-6 are a partial bucket; bar 7 is forming
    assert list(out["time"]) == [base + 60 * i for i in range(5)]


def test_setup_invalid_if_anchor_broken_before_fill() -> None:
    bid_l = np.array([1.10, 1.0990])  # bar 1 breaks anchor 1.0995
    bid_h = np.array([1.11, 1.11])
    ask_l, ask_h = bid_l + 0.0001, bid_h + 0.0001
    assert not R.setup_still_valid(1, 1.0980, 1.0995, bid_l, bid_h, ask_l, ask_h, 0)


def test_setup_invalid_if_entry_already_touched() -> None:
    bid_l = np.array([1.1000, 1.1010])
    bid_h = np.array([1.1050, 1.1060])
    ask_l, ask_h = bid_l + 0.0001, bid_h + 0.0001
    # sell setup: entry 1.1045, anchor 1.1100 -> bid_h 1.1050 touched entry
    assert not R.setup_still_valid(-1, 1.1045, 1.1100, bid_l, bid_h, ask_l, ask_h, 0)


def test_setup_valid_when_untouched() -> None:
    bid_l = np.array([1.1000, 1.1010])
    bid_h = np.array([1.1020, 1.1030])
    ask_l, ask_h = bid_l + 0.0001, bid_h + 0.0001
    assert R.setup_still_valid(-1, 1.1045, 1.1100, bid_l, bid_h, ask_l, ask_h, 0)


# ---- BUG-001 / BUG-002 / POT-001 regression tests ---------------------------------
from datetime import UTC, datetime  # noqa: E402
from types import SimpleNamespace as NS  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402


def _deal(pos_id: int, entry: int, profit: float, t: int, magic: int = 0, comment: str = "") -> NS:
    return NS(position_id=pos_id, entry=entry, profit=profit, commission=0.0, swap=0.0, fee=0.0,
              time=t, magic=magic, comment=comment)


def test_is_bot_owned_magic_legacy_comment_and_foreign() -> None:
    assert R.is_bot_owned(NS(magic=R.BOT_MAGIC, comment=""))
    assert R.is_bot_owned(NS(magic=0, comment="C22_AM"))
    assert not R.is_bot_owned(NS(magic=0, comment="manual"))
    assert not R.is_bot_owned(NS(magic=123, comment="OtherEA"))


def test_compute_daily_pnl_counts_only_bot_positions_today() -> None:
    day = 1_800_000_000
    deals = [
        _deal(1, 0, 0.0, day + 10, magic=R.BOT_MAGIC),   # bot entry today
        _deal(1, 1, -60.0, day + 20),                     # its SL exit: magic 0, still counted
        _deal(2, 0, 0.0, day + 30, comment="manual"),    # foreign entry
        _deal(2, 1, -500.0, day + 40),                    # foreign loss: ignored
        _deal(3, 0, 0.0, day - 90_000, magic=R.BOT_MAGIC),
        _deal(3, 1, -70.0, day - 80_000),                 # bot loss yesterday: ignored
    ]
    positions = [NS(magic=R.BOT_MAGIC, comment="", profit=-25.0, swap=0.0),
                 NS(magic=0, comment="manual", profit=-999.0, swap=0.0)]
    assert R.compute_daily_pnl(deals, positions, day) == -85.0


class _FakeMT5:
    ORDER_FILLING_FOK, ORDER_FILLING_IOC, ORDER_FILLING_RETURN = 0, 1, 2
    SYMBOL_FILLING_FOK, SYMBOL_FILLING_IOC = 1, 2
    ORDER_TIME_GTC = 0
    TRADE_ACTION_DEAL = 1
    ORDER_TYPE_BUY, ORDER_TYPE_SELL = 0, 1
    POSITION_TYPE_BUY, POSITION_TYPE_SELL = 0, 1
    TRADE_RETCODE_DONE = 10009

    def __init__(self, deals=None, positions=None) -> None:
        self.deals, self.positions, self.sent = deals, positions or [], []

    def account_info(self):
        return NS(equity=10_000.0)

    def symbol_info_tick(self, s):
        return NS(time=int(datetime.now(UTC).timestamp()), bid=1.1, ask=1.1001)

    def symbol_info(self, s):
        return NS(filling_mode=2)  # IOC only, as on IC Markets

    def history_deals_get(self, a, b):
        return self.deals

    def positions_get(self, symbol=None, ticket=None):
        if ticket is not None:
            return [p for p in self.positions if p.ticket == ticket]
        return self.positions

    def orders_get(self, symbol=None):
        return []

    def order_send(self, req):
        self.sent.append(req)
        return NS(retcode=self.TRADE_RETCODE_DONE, comment="done")

    def last_error(self):
        return (0, "")


def _engine(fake: _FakeMT5) -> R.FTMOLiveEngine:
    e = object.__new__(R.FTMOLiveEngine)
    e.mt5, e.dry_run = fake, False
    e.state = {"date": "", "trades_today": 0, "daily_pnl": 0.0}
    return e


def test_circuit_breaker_trips_on_real_losses() -> None:
    now = int(datetime.now(UTC).timestamp())
    deals = [_deal(7, 0, 0.0, now - 5, magic=R.BOT_MAGIC), _deal(7, 1, -120.0, now - 1)]
    ok, msg = _engine(_FakeMT5(deals=deals)).audit_ftmo_limits()
    assert not ok and "CIRCUIT BREAKER" in msg


def test_circuit_breaker_fails_closed_when_history_unreadable() -> None:
    ok, msg = _engine(_FakeMT5(deals=None)).audit_ftmo_limits()
    assert not ok and "cannot read" in msg


def test_market_filling_type_picks_ioc_when_only_ioc_supported() -> None:
    assert R.market_filling_type(NS(filling_mode=2), _FakeMT5) == _FakeMT5.ORDER_FILLING_IOC
    assert R.market_filling_type(NS(filling_mode=1), _FakeMT5) == _FakeMT5.ORDER_FILLING_FOK


def test_close_position_request_has_filling_magic_deviation() -> None:
    fake = _FakeMT5(positions=[NS(ticket=5, symbol="US30", volume=0.5, type=0, magic=R.BOT_MAGIC, comment="")])
    assert _engine(fake).close_position(5, "EOD")
    req = fake.sent[-1]
    assert req["type_filling"] == _FakeMT5.ORDER_FILLING_IOC
    assert req["magic"] == R.BOT_MAGIC and req["deviation"] > 0


def test_eod_flatten_only_touches_bot_positions() -> None:
    bot = NS(ticket=1, symbol="US30", volume=0.5, type=0, magic=R.BOT_MAGIC, comment="", price_open=1, sl=0.9, tp=2)
    manual = NS(ticket=2, symbol="US30", volume=1.0, type=0, magic=0, comment="", price_open=1, sl=0.9, tp=2)
    fake = _FakeMT5(positions=[bot, manual])
    _engine(fake).manage_open_positions(datetime(2026, 11, 30, 16, 31, tzinfo=ZoneInfo("America/New_York")))
    assert [r["position"] for r in fake.sent] == [1]


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _isolate_live_log_dir(tmp_path, monkeypatch):
    """Never let tests write to the real out/live_ftmo audit log or state."""
    monkeypatch.setattr(R, "LOG_DIR", tmp_path)
