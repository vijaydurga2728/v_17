"""Loaders for external filter data: CBOE volatility indices and CFTC COT.

COT here means the Traders in Financial Futures (TFF) futures-only report.
Every loader returns an ``available_from`` date: the first trading day on which a backtest
may use the row. Use :func:`align` to attach values to bar days; it never returns a row
before its ``available_from``.

Files (download instructions in docs/research/2026-12-08-external-filter-data.md):
    data/external/vix/{VIX,VIX3M,VIX9D,VXN}_History.csv   from cdn.cboe.com
    data/external/cot/*.zip                                CFTC TFF futures-only history files
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import pandas as pd

VIX_SERIES = ("VIX", "VIX3M", "VIX9D", "VXN")

# CFTC contract code -> (our bar symbol, sign). sign = -1 when the futures contract is the
# inverse of our symbol (long JPY futures = short USDJPY), so net positioning is expressed in
# the direction of our symbol.
COT_CONTRACTS: dict[str, tuple[str, int]] = {
    "13874A": ("USA500IDXUSD", 1),  # E-mini S&P 500
    "209742": ("USATECHIDXUSD", 1),  # E-mini Nasdaq-100
    "124603": ("USA30IDXUSD", 1),  # DJIA x $5
    "099741": ("EURUSD", 1),
    "096742": ("GBPUSD", 1),
    "232741": ("AUDUSD", 1),
    "112741": ("NZDUSD", 1),
    "097741": ("USDJPY", -1),
    "092741": ("USDCHF", -1),
    "090741": ("USDCAD", -1),
}

# Positions are as of Tuesday; release is normally Friday 15:30 ET, Monday after a Friday holiday.
COT_LAG_DAYS = 7

# Reports delayed by US government shutdowns: (first report date, last report date, known from).
# Every report dated inside a window is treated as known only from the third date, when the CFTC
# was current again (or later). Conservative by design.
#  - 2013: shutdown 2013-10-01 to 10-16; catch-up date not verified, so a late date is used.
#  - 2019: last normal release 2018-12-21 (data 12-18); first current report expected
#    Fri 2019-03-08 (data 03-05).
#  - 2025: publication interrupted 2025-10-01 to 11-12; the CFTC first projected being
#    current by 2026-01-23.
COT_SHUTDOWNS: tuple[tuple[str, str, str], ...] = (
    ("2013-09-25", "2013-11-19", "2013-12-02"),
    ("2018-12-19", "2019-03-05", "2019-03-12"),
    ("2025-09-24", "2026-01-20", "2026-01-27"),
)


def load_vix(root: Path) -> pd.DataFrame:
    """Daily closes of VIX, VIX3M, VIX9D, VXN (columns lower-case) and vix_ratio = VIX / VIX3M.

    A close is dated D (16:15 ET for VIX) and is usable from the next calendar day:
    available_from = D + 1 day.
    """
    frames = []
    for name in VIX_SERIES:
        path = root / f"{name}_History.csv"
        if not path.exists():
            raise FileNotFoundError(path)
        raw = pd.read_csv(path, usecols=["DATE", "CLOSE"])
        raw["date"] = pd.to_datetime(raw["DATE"], format="%m/%d/%Y")
        raw = raw.drop_duplicates("date", keep="last")
        close = raw.set_index("date")["CLOSE"].rename(name.lower())
        frames.append(close[close > 0])
    out = pd.concat(frames, axis=1).sort_index()
    out["vix_ratio"] = out["vix"] / out["vix3m"]
    out = out.reset_index()
    out["available_from"] = out["date"] + pd.Timedelta(days=1)
    return out


def cot_available_from(report_date: pd.Series) -> pd.Series:
    avail = report_date + pd.Timedelta(days=COT_LAG_DAYS)
    for start, end, current in COT_SHUTDOWNS:
        hit = (report_date >= pd.Timestamp(start)) & (report_date <= pd.Timestamp(end))
        avail = avail.mask(hit, pd.Timestamp(current))
    return avail


def load_cot(root: Path) -> pd.DataFrame:
    """TFF futures-only rows for the contracts in COT_CONTRACTS, one row per (symbol, report_date).

    Net columns are fractions of open interest, signed in the direction of our bar symbol.
    """
    files = sorted(root.glob("*.zip"))
    if not files:
        raise FileNotFoundError(f"no COT zip files in {root}")
    cols = {
        "CFTC_Contract_Market_Code": "code",
        "Report_Date_as_YYYY-MM-DD": "report_date",
        "Open_Interest_All": "oi",
        "Lev_Money_Positions_Long_All": "lev_long",
        "Lev_Money_Positions_Short_All": "lev_short",
        "Asset_Mgr_Positions_Long_All": "am_long",
        "Asset_Mgr_Positions_Short_All": "am_short",
        "Dealer_Positions_Long_All": "dealer_long",
        "Dealer_Positions_Short_All": "dealer_short",
    }
    frames = []
    for path in files:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            if len(names) != 1:
                raise ValueError(f"{path}: expected one file, found {names}")
            with z.open(names[0]) as fh:
                frames.append(
                    pd.read_csv(fh, usecols=list(cols), dtype={"CFTC_Contract_Market_Code": str})
                )
    df = pd.concat(frames, ignore_index=True).rename(columns=cols)
    df["code"] = df["code"].str.strip()
    df = df[df["code"].isin(COT_CONTRACTS)].copy()
    df["report_date"] = pd.to_datetime(df["report_date"], format="mixed").dt.normalize()
    df = df.drop_duplicates(["code", "report_date"], keep="last")
    df["symbol"] = df["code"].map(lambda c: COT_CONTRACTS[c][0])
    sign = df["code"].map(lambda c: COT_CONTRACTS[c][1])
    df["lev_net"] = sign * (df["lev_long"] - df["lev_short"]) / df["oi"]
    df["am_net"] = sign * (df["am_long"] - df["am_short"]) / df["oi"]
    df["dealer_net"] = sign * (df["dealer_long"] - df["dealer_short"]) / df["oi"]
    df["available_from"] = cot_available_from(df["report_date"])
    return df.sort_values(["symbol", "report_date"]).reset_index(drop=True)


def align(features: pd.DataFrame, days: pd.Series, columns: list[str]) -> pd.DataFrame:
    """For each bar day, the latest feature row with available_from <= day.

    Days before the first row get NaN. Rows are taken in available_from order, so a backlog
    released at once resolves to its newest report.
    """
    feats = features.sort_values(
        ["available_from", *([c for c in ("report_date", "date") if c in features])]
    )
    feats = feats.drop_duplicates("available_from", keep="last")[["available_from", *columns]]
    left = pd.DataFrame({"day": pd.to_datetime(days).values}).reset_index()
    out = pd.merge_asof(
        left.sort_values("day"),
        feats,
        left_on="day",
        right_on="available_from",
        direction="backward",
    )
    return out.sort_values("index").drop(columns="index").reset_index(drop=True)
