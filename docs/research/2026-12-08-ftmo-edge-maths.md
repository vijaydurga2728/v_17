# FTMO edge maths: how much edge does a $10k 2-step attempt need?

Date: 2026-12-08. Script: `scripts/ftmo_edge_math.py`. Full grid: `out/ftmo_math/grid.json`.

## Model

- One trade per trading day. Win +b R with probability p, else -1 R. E = expectancy in R per trade after
  costs. b = 1 and b = 2 tested. Risk per trade 0.25%, 0.5%, 1% of the starting balance, fixed.
- Rules assumed (third-party sources, **not verified on ftmo.com**): challenge +10%, verification +5%;
  5% daily and 10% total loss from the starting balance; no time limit (each phase capped at 2 years,
  capped = failed); funded: 80% split, payout every 14 days, balance reset after payout, fee refunded with
  the first payout; 1 year funded. Fee $155 (sources range about $100-$185).
- 20,000 paths per cell. Trades are independent: no losing streak clustering, no gaps, no slippage beyond E.

## Results at 0.5% risk, fee $155

| E (R/trade) | PF (b=2) | Pass both (b=2) | Payout in 1 year (b=2) | EV per attempt (b=2) | Pass both (b=1) |
|---|---|---|---|---|---|
| -0.05 | 0.93 | 12% | 9% | -$96 | 3% |
| 0.00 | 1.00 | 31% | 26% | +$67 | 23% |
| +0.05 | 1.08 | 56% | 51% | +$414 | 66% |
| +0.10 | 1.16 | 78% | 74% | +$914 | 94% |
| +0.20 | 1.33 | 96% | 95% | +$2,004 | 100% |

## Findings

1. The FTMO bar is lower than our gates. A real edge of +0.05 to +0.10 R per trade (PF about 1.1-1.2)
   passes most attempts at 0.5% risk. Our cycle gates asked for PF >= 1.30, which is about +0.2 R.
2. The hard part is proving a small edge is real. With b = 2 the per-trade standard deviation is about
   1.4 R. Showing E > 0 at two standard errors needs about (2 x 1.4 / E)^2 trades: about 3,100 trades for
   E = 0.05 and about 800 for E = 0.10. Daily strategies with 1 trade a day take 3-12 years to get there.
3. Zero edge has a slightly positive mean but a losing median. At E = 0 the mean is +$67 to +$129 per
   attempt (FTMO absorbs funded losses), but the median attempt loses the fee. Random entries pay costs, so
   their real E is below 0; at E = -0.05 the mean is -$96 at 0.5% risk. This is a lottery, not a plan.
4. Higher risk helps weak edges pass but makes outcomes more random; at 1% risk and E = 0.10, b = 2, the
   median attempt still loses the fee.

## Limits

- Real trade results cluster (losing streaks, gaps), which lowers pass rates below these figures.
- Fee, split, payout timing and limits must be checked on ftmo.com before any purchase.
