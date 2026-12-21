"""Cycle 32: run ICT-NT's ICTStrategy unchanged on our US500 mid bars (pre-registration section 1).

Runs in the isolated NautilusTrader 1.221.0 environment, not the project venv:
    <sandbox>/venv/Scripts/python.exe scripts/c32_run_engine.py <ict-nt repo path> <out dir> [start] [end]
Writes positions.csv, orders.csv and fills.csv to <out dir>.
"""

from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
ICTNT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
START = pd.Timestamp(sys.argv[3], tz="UTC") if len(sys.argv) > 3 else None
END = pd.Timestamp(sys.argv[4], tz="UTC") if len(sys.argv) > 4 else None
sys.path.insert(0, str(ICTNT))

from nautilus_trader.backtest.engine import BacktestEngine, BacktestEngineConfig  # noqa: E402
from nautilus_trader.common.config import LoggingConfig  # noqa: E402
from nautilus_trader.model import BarType, InstrumentId, Venue  # noqa: E402
from nautilus_trader.model.currencies import USD  # noqa: E402
from nautilus_trader.model.enums import AccountType, OmsType  # noqa: E402
from nautilus_trader.model.identifiers import Symbol  # noqa: E402
from nautilus_trader.model.instruments import Equity  # noqa: E402
from nautilus_trader.model.objects import Money, Price, Quantity  # noqa: E402
from nautilus_trader.persistence.wranglers import BarDataWrangler  # noqa: E402

from core.enums import MoneyManagementType  # noqa: E402
from strategies.ict.ict_strategy import ICTStrategy, ICTStrategyConfig  # noqa: E402


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    iid = InstrumentId.from_str("US500.SIM")
    instrument = Equity(
        instrument_id=iid,
        raw_symbol=Symbol("US500"),
        currency=USD,
        price_precision=3,
        price_increment=Price.from_str("0.001"),
        lot_size=Quantity.from_int(1),
        min_quantity=Quantity.from_int(1),
        max_quantity=Quantity.from_int(1_000_000),
        ts_event=0,
        ts_init=0,
        margin_init=Decimal("0"),
        margin_maint=Decimal("0"),
        maker_fee=Decimal("0"),
        taker_fee=Decimal("0"),
    )
    bars = pd.read_parquet(REPO / "out" / "c32" / "bars_mid.parquet")
    bars.index = pd.to_datetime(bars["ts_close"], unit="ns", utc=True)
    if START is not None:
        bars = bars[bars.index >= START]
    if END is not None:
        bars = bars[bars.index < END]
    bars = bars[["open", "high", "low", "close", "volume"]].round(3)

    base = BarType.from_str(f"{iid}-1-MINUTE-LAST-EXTERNAL")

    def bt(spec: str) -> BarType:
        return BarType.from_str(f"{iid}-{spec}-LAST-INTERNAL@1-MINUTE-EXTERNAL")

    engine = BacktestEngine(BacktestEngineConfig(logging=LoggingConfig(log_level="ERROR")))
    engine.add_venue(
        venue=Venue("SIM"),
        oms_type=OmsType.NETTING,
        account_type=AccountType.MARGIN,
        base_currency=USD,
        starting_balances=[Money(100_000_000, USD)],
    )
    engine.add_instrument(instrument)
    engine.add_data(BarDataWrangler(base, instrument).process(bars))

    # Notebook config (notebooks/ict_strategy_backtest.ipynb), instrument and bar types renamed only.
    config = ICTStrategyConfig(
        instrument_id=iid,
        base_bar_type=base,
        weekly_bar_type=bt("1-WEEK"),
        daily_bar_type=bt("1-DAY"),
        is_backtest=True,
        liquidity_pool_bar_type=bt("1-DAY"),
        liquidity_pool_lower_timeframe_bar_type=bt("1-HOUR"),
        liquidity_pool_time_delta=pd.Timedelta(hours=24),
        liquidity_pool_min_lower_timeframe_count=3,
        liquidity_pool_extremums_count=1,
        liquidity_pool_upper_period_window=3,
        liquidity_pool_lower_period_window=3,
        turtle_soup_analysis_chain_bar_type=[bt("1-HOUR"), bt("15-MINUTE"), bt("5-MINUTE")],
        turtle_soup_stop_loss_bar_type=bt("1-HOUR"),
        turtle_soup_bars_count=4,
        retries_count_on_stop_out=3,
        sl_shift=4.0,
        risk_reward_ratio=2.0,
        expected_target_bar_type=bt("1-HOUR"),
        expected_target_left=10,
        expected_target_right=10,
        liquidity_pool_reuse_bar_type=bt("1-HOUR"),
        liquidity_pool_uses_count=1,
        sma_exit_bar_type=bt("30-MINUTE"),
        sma_exit_period=10,
        money_management_type=MoneyManagementType.FIXED_LOT,
        fixed_lot=10.0,
        fixed_risk_percent=1.0,
    )
    engine.add_strategy(ICTStrategy(config))
    engine.run()

    engine.trader.generate_positions_report().to_csv(OUT / "positions.csv")
    engine.trader.generate_orders_report().to_csv(OUT / "orders.csv")
    engine.trader.generate_order_fills_report().to_csv(OUT / "fills.csv")
    engine.dispose()


if __name__ == "__main__":
    main()
