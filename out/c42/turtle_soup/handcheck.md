# Cycle 42 hand-check table: turtle_soup

Times are New York, the open time of the bar. Prices are mid prices in index points. Signal = the bar at whose close the order was created. R = (exit - fill, in the trade's direction, less two fill costs) / |order - stop|. One row picked at random for each market and exit reason.

| Market | Session | Side | Signal bar | Fill bar | Exit bar | Order | Fill | Stop | Target | Exit | Reason | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| US100 | 08:30 | buy | Tue 2020-10-13 09:45 | 09:50 | 10:55 | 12086.55 | 12086.55 | 12037.56 | 12221.68 | 12131.24 | time | +0.863 |
| US100 | 08:30 | buy | Mon 2021-03-01 08:30 | 08:35 | 10:15 | 13060.64 | 13060.64 | 13037.63 | 13125.48 | 13125.48 | target | +2.714 |
| US100 | 13:30 | buy | Fri 2022-10-14 14:25 | 14:30 | 14:40 | 10747.74 | 10747.74 | 10722.33 | 10802.30 | 10722.33 | stop | -1.094 |
| US500 | 08:30 | buy | Thu 2018-11-15 09:20 | 09:25 | 09:30 | 2686.11 | 2686.11 | 2679.94 | 2706.74 | 2679.94 | stop | -1.195 |
| US500 | 08:30 | sell | Mon 2021-01-25 10:30 | 10:35 | 10:55 | 3856.26 | 3856.26 | 3860.17 | 3838.34 | 3838.34 | target | +4.273 |
| US500 | 08:30 | buy | Thu 2021-03-04 10:20 | 10:25 | 10:55 | 3805.82 | 3805.82 | 3789.65 | 3866.52 | 3823.31 | time | +1.007 |
| US30 | 08:30 | buy | Mon 2018-06-18 09:40 | 09:45 | 10:55 | 24877.51 | 24877.51 | 24818.77 | 25127.77 | 24907.50 | time | +0.459 |
| US30 | 08:30 | buy | Wed 2018-09-26 09:10 | 09:15 | 10:55 | 26502.51 | 26502.51 | 26491.80 | 26550.80 | 26550.80 | target | +4.227 |
| US30 | 13:30 | sell | Wed 2019-05-22 13:55 | 14:00 | 14:30 | 25808.49 | 25808.49 | 25821.19 | 25759.19 | 25821.19 | stop | -1.236 |
