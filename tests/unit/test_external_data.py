"""External filter data loaders: VIX family and CFTC TFF, with no-lookahead alignment."""

from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from v17.data.external import COT_LAG_DAYS, align, cot_available_from, load_cot, load_vix


def write_vix(root: Path) -> None:
    rows = {
        "VIX": [20.0, 30.0, 25.0],
        "VIX3M": [22.0, 25.0, 25.0],
        "VIX9D": [18.0, 35.0, 24.0],
        "VXN": [24.0, 33.0, 28.0],
    }
    for name, closes in rows.items():
        df = pd.DataFrame(
            {
                "DATE": ["03/02/2020", "03/03/2020", "03/04/2020"],
                "OPEN": closes,
                "HIGH": closes,
                "LOW": closes,
                "CLOSE": closes,
            }
        )
        df.to_csv(root / f"{name}_History.csv", index=False)


def test_vix_ratio_and_next_day_availability(tmp_path):
    write_vix(tmp_path)
    v = load_vix(tmp_path)
    assert v["vix_ratio"].tolist() == pytest.approx([20 / 22, 30 / 25, 1.0])
    assert (v["available_from"] - v["date"]).eq(pd.Timedelta(days=1)).all()


def test_align_vix_uses_previous_day_only(tmp_path):
    write_vix(tmp_path)
    v = load_vix(tmp_path)
    days = pd.Series(pd.to_datetime(["2020-03-02", "2020-03-03", "2020-03-04", "2020-03-06"]))
    got = align(v, days, ["vix", "vix_ratio"])
    assert np.isnan(got["vix"].iloc[0])  # 03-02 close not known on 03-02
    assert got["vix"].tolist()[1:] == [20.0, 30.0, 25.0]


def tff_zip(path: Path, rows: list[dict]) -> None:
    cols = [
        "Market_and_Exchange_Names",
        "Report_Date_as_YYYY-MM-DD",
        "CFTC_Contract_Market_Code",
        "Open_Interest_All",
        "Dealer_Positions_Long_All",
        "Dealer_Positions_Short_All",
        "Asset_Mgr_Positions_Long_All",
        "Asset_Mgr_Positions_Short_All",
        "Lev_Money_Positions_Long_All",
        "Lev_Money_Positions_Short_All",
    ]
    df = pd.DataFrame([{c: r.get(c, 0) for c in cols} for r in rows])
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("FinFutYY.txt", df.to_csv(index=False))


def row(code: str, date: str, lev_long: int, lev_short: int, oi: int = 1000) -> dict:
    return {
        "Market_and_Exchange_Names": "X",
        "Report_Date_as_YYYY-MM-DD": date,
        "CFTC_Contract_Market_Code": code,
        "Open_Interest_All": oi,
        "Lev_Money_Positions_Long_All": lev_long,
        "Lev_Money_Positions_Short_All": lev_short,
    }


def test_cot_filters_contracts_and_signs_inverse_fx(tmp_path):
    tff_zip(
        tmp_path / "a.zip",
        [
            row("13874A", "2024-01-02", 300, 100),
            row("097741", "2024-01-02", 300, 100),  # long JPY futures = short USDJPY
            row("999999", "2024-01-02", 1, 1),
        ],
    )
    c = load_cot(tmp_path)
    assert sorted(c["symbol"]) == ["USA500IDXUSD", "USDJPY"]
    assert c.set_index("symbol")["lev_net"].to_dict() == pytest.approx(
        {"USA500IDXUSD": 0.2, "USDJPY": -0.2}
    )


def test_cot_parses_old_and_new_date_formats_and_drops_duplicates(tmp_path):
    tff_zip(tmp_path / "old.zip", [row("13874A", "1/10/2012 12:00:00 AM", 100, 0)])
    tff_zip(
        tmp_path / "new.zip",
        [row("13874A", "2012-01-10", 200, 0), row("13874A", "2012-01-17", 300, 0)],
    )
    c = load_cot(tmp_path)
    assert c["report_date"].dt.strftime("%Y-%m-%d").tolist() == ["2012-01-10", "2012-01-17"]


def test_cot_normal_lag_and_shutdown_backlog():
    dates = pd.Series(pd.to_datetime(["2024-01-02", "2019-01-08", "2025-10-07", "2026-01-27"]))
    got = cot_available_from(dates)
    assert got.iloc[0] == pd.Timestamp("2024-01-02") + pd.Timedelta(days=COT_LAG_DAYS)
    assert got.iloc[1] == pd.Timestamp("2019-03-12")
    assert got.iloc[2] == pd.Timestamp("2026-01-27")
    assert got.iloc[3] == pd.Timestamp("2026-02-03")


def test_align_cot_backlog_keeps_old_value_until_release(tmp_path):
    tff_zip(
        tmp_path / "a.zip",
        [
            row("13874A", "2018-12-11", 100, 0),
            row("13874A", "2019-01-08", 200, 0),
            row("13874A", "2019-02-05", 300, 0),
        ],
    )
    c = load_cot(tmp_path)
    days = pd.Series(pd.to_datetime(["2018-12-17", "2018-12-18", "2019-02-20", "2019-03-12"]))
    got = align(c, days, ["lev_net"])
    assert np.isnan(got["lev_net"].iloc[0])
    assert got["lev_net"].tolist()[1:] == pytest.approx([0.1, 0.1, 0.3])
