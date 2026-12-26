# Cycle 42 hand-check table: silver_bullet

Times are New York, the open time of the bar. Prices are mid prices in index points. Signal = the bar at whose close the order was created. R = (exit - fill, in the trade's direction, less two fill costs) / |order - stop|. One row picked at random for each market and exit reason.

| Market | Session | Side | Signal bar | Fill bar | Exit bar | Order | Fill | Stop | Target | Exit | Reason | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| US100 | 14:00 | sell | Tue 2018-05-22 14:42 | 14:48 | 14:54 | 6918.40 | 6918.40 | 6921.84 | 6911.33 | 6911.33 | target | +1.360 |
| US100 | 03:00 | sell | Mon 2018-10-08 03:18 | 03:21 | 04:42 | 7387.40 | 7387.40 | 7415.79 | 7329.89 | 7373.45 | time | +0.407 |
| US100 | 10:00 | sell | Wed 2020-12-16 10:15 | 10:24 | 10:33 | 12607.33 | 12607.33 | 12616.05 | 12571.18 | 12616.05 | stop | -1.275 |
| US500 | 14:00 | buy | Mon 2020-11-02 14:24 | 14:27 | 15:42 | 3294.30 | 3294.30 | 3285.36 | 3315.17 | 3293.70 | time | -0.201 |
| US500 | 14:00 | buy | Mon 2021-10-11 14:09 | 14:18 | 14:24 | 4381.67 | 4381.67 | 4379.36 | 4389.91 | 4379.36 | stop | -1.519 |
| US500 | 03:00 | buy | Mon 2023-01-09 03:45 | 03:48 | 04:03 | 3898.45 | 3898.45 | 3897.36 | 3901.71 | 3901.71 | target | +1.895 |
| US30 | 03:00 | sell | Wed 2018-10-03 03:27 | 03:48 | 04:42 | 26851.50 | 26851.50 | 26866.67 | 26773.67 | 26851.50 | time | -0.198 |
| US30 | 03:00 | sell | Tue 2020-11-10 03:12 | 03:15 | 04:24 | 29192.20 | 29192.20 | 29336.02 | 28873.51 | 29336.02 | stop | -1.021 |
| US30 | 14:00 | buy | Fri 2022-11-18 14:03 | 14:09 | 15:09 | 33614.40 | 33614.40 | 33566.66 | 33719.82 | 33719.82 | target | +2.145 |
