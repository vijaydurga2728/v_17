# External filter data: VIX family and CFTC COT

Date: 2026-12-08. Loader: `src/v17/data/external.py`. Tests: `tests/unit/test_external_data.py`.
Files live in `data/external/` (git-ignored). Re-run the commands below to refresh.

## Download

```bash
mkdir -p data/external/vix data/external/cot
cd data/external/vix
for f in VIX VIX3M VIX9D VXN; do
  curl -sfL -A "Mozilla/5.0" -o ${f}_History.csv \
    https://cdn.cboe.com/api/global/us_indices/daily_prices/${f}_History.csv
done
cd ../cot
curl -sfL -A "Mozilla/5.0" -O https://www.cftc.gov/files/dea/history/fin_fut_txt_2006_2016.zip
for y in $(seq 2017 2026); do
  curl -sfL -A "Mozilla/5.0" -O https://www.cftc.gov/files/dea/history/fut_fin_txt_$y.zip
done
```

The current year's zip is updated weekly; download it again to refresh.

## Coverage (downloaded 2026-12-08)

| Series | First | Last | Rows |
|---|---|---|---|
| VIX | 1990-01-02 | 2026-12-07 | 9,332 |
| VIX3M | 2009-09-18 | 2026-12-07 | 4,331 |
| VIX9D | 2011-01-04 | 2026-12-07 | 4,005 |
| VXN | 2009-09-14 | 2026-12-07 | 4,337 |
| COT TFF, 10 contracts | 2006-06-13 | 2026-12-01 | 1,066-1,069 each |

COT contracts (keyed by CFTC code, because names change over time): E-mini S&P 500 `13874A`,
E-mini Nasdaq-100 `209742`, DJIA x $5 `124603`, EUR `099741`, GBP `096742`, AUD `232741`,
NZD `112741`, JPY `097741`, CHF `092741`, CAD `090741`. JPY, CHF and CAD futures are signed
-1 so that net positioning points in the direction of USDJPY, USDCHF and USDCAD.

## No-lookahead rules

- VIX family: a close dated D (16:15 ET) is used from D + 1 day. Bars close 17:00 NY, so this
  gives up one evening of information but never uses a value before it existed.
- COT: positions are as of Tuesday and normally released Friday 15:30 ET (Monday after a Friday
  holiday). A report is used from report date + 7 days.
- Shutdown backlogs: the history files show no gaps, because delayed reports were filled in
  later. Reports dated inside these windows are used only from the date the CFTC was current:

| Window (report dates) | Used from | Basis |
|---|---|---|
| 2013-09-25 to 2013-11-19 | 2013-12-02 | Shutdown 2013-10-01 to 10-16; catch-up date not verified, late date chosen |
| 2018-12-19 to 2019-03-05 | 2019-03-12 | CFTC release 7864-19; first current report expected 2019-03-08 (secondary source) |
| 2025-09-24 to 2026-01-20 | 2026-01-27 | Publication interrupted 2025-10-01 to 11-12; CFTC projected current by 2026-01-23 |

These dates are later than the true releases, so a backtest may use COT data slightly later
than a live trader could. That is the safe direction.

## Sources

- CBOE index history: https://cdn.cboe.com/api/global/us_indices/daily_prices/
- CFTC TFF history: https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm
- CFTC shutdown notices: https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalSpecialAnnouncements/index.htm
- CFTC release 7864-19 (2019 schedule): https://www.cftc.gov/PressRoom/PressReleases/7864-19

## Not included

Economic surprise data: no clean free source. Citi's index is paid (Bloomberg or Refinitiv).
