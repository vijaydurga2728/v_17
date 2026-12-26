# Cycle 42 hand-check table: turtle_soup

Times are New York, the open time of the bar. Prices are mid prices in index points. Signal = the bar at whose close the order was created. R = (exit - fill, in the trade's direction, less two fill costs) / |order - stop|. One row picked at random for each market and exit reason.

| Market | Session | Side | Signal bar | Fill bar | Exit bar | Order | Fill | Stop | Target | Exit | Reason | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| US100 | 08:30 | sell | Wed 2019-03-06 09:15 | 09:20 | 09:45 | 7162.59 | 7162.59 | 7171.17 | 7144.09 | 7144.09 | target | +1.877 |
| US100 | 13:30 | sell | Thu 2021-05-13 14:20 | 14:25 | 15:30 | 13107.86 | 13107.86 | 13171.11 | 12926.75 | 13171.11 | stop | -1.038 |
| US100 | 13:30 | sell | Fri 2023-12-08 14:50 | 14:55 | 15:55 | 16095.30 | 16095.30 | 16114.19 | 16044.90 | 16082.80 | time | +0.535 |
| US500 | 13:30 | sell | Wed 2019-01-23 15:20 | 15:30 | 15:55 | 2635.69 | 2635.69 | 2643.21 | 2613.17 | 2639.00 | time | -0.599 |
| US500 | 08:30 | sell | Wed 2019-11-06 08:40 | 08:45 | 09:35 | 3077.99 | 3077.99 | 3080.05 | 3069.69 | 3069.69 | target | +3.449 |
| US500 | 08:30 | buy | Thu 2021-11-18 10:00 | 10:05 | 10:05 | 4694.71 | 4694.71 | 4688.47 | 4707.44 | 4688.47 | stop | -1.192 |
| US30 | 08:30 | sell | Wed 2020-05-06 09:05 | 09:15 | 09:55 | 24016.16 | 24016.16 | 24062.05 | 23854.60 | 23854.60 | target | +3.455 |
| US30 | 08:30 | sell | Fri 2020-08-21 09:55 | 10:00 | 10:55 | 27805.01 | 27805.01 | 27862.90 | 27607.97 | 27801.99 | time | +0.000 |
| US30 | 08:30 | sell | Wed 2023-09-13 08:55 | 09:00 | 09:30 | 34662.00 | 34662.00 | 34724.99 | 34534.25 | 34724.99 | stop | -1.048 |
