# Cycle 42 hand-check table: silver_bullet

Times are New York, the open time of the bar. Prices are mid prices in index points. Signal = the bar at whose close the order was created. R = (exit - fill, in the trade's direction, less two fill costs) / |order - stop|. One row picked at random for each market and exit reason.

| Market | Session | Side | Signal bar | Fill bar | Exit bar | Order | Fill | Stop | Target | Exit | Reason | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| US100 | 10:00 | sell | Fri 2018-12-28 10:27 | 10:30 | 11:42 | 6266.21 | 6266.21 | 6352.46 | 6043.37 | 6299.40 | time | -0.413 |
| US100 | 03:00 | buy | Mon 2020-07-27 03:39 | 03:51 | 04:36 | 10519.49 | 10519.49 | 10512.26 | 10542.62 | 10542.62 | target | +2.866 |
| US100 | 03:00 | sell | Fri 2020-09-11 03:51 | 03:54 | 03:54 | 11308.04 | 11308.04 | 11312.79 | 11276.22 | 11312.79 | stop | -1.505 |
| US500 | 14:00 | sell | Fri 2020-02-14 14:42 | 14:45 | 15:36 | 3373.81 | 3373.81 | 3374.53 | 3364.86 | 3374.53 | stop | -2.650 |
| US500 | 14:00 | buy | Mon 2020-10-26 14:06 | 14:12 | 15:42 | 3385.39 | 3385.39 | 3376.40 | 3437.07 | 3391.41 | time | +0.536 |
| US500 | 03:00 | buy | Wed 2023-05-17 03:39 | 03:42 | 04:21 | 4112.08 | 4112.08 | 4108.81 | 4120.54 | 4120.54 | target | +2.217 |
| US30 | 14:00 | sell | Thu 2020-02-13 14:12 | 14:15 | 15:33 | 29510.54 | 29510.54 | 29535.04 | 29440.80 | 29440.80 | target | +2.724 |
| US30 | 10:00 | sell | Fri 2020-08-28 10:36 | 10:39 | 11:36 | 28516.53 | 28516.53 | 28590.33 | 28273.28 | 28590.33 | stop | -1.041 |
| US30 | 03:00 | buy | Wed 2022-01-12 03:54 | 03:57 | 04:42 | 36237.01 | 36237.01 | 36201.61 | 36335.40 | 36285.06 | time | +1.272 |
