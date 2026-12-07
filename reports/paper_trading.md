# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-07 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (0 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹99,913 |
| Return since start | -0.09% |
| Nifty 500 (same period) | +0.71% |
| Max drawdown (paper equity) | -0.09% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 3 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4044.13 | 4337.00 | +1.68% |
| CUPID | 2026-12-07 | 446.50 | 22 | 420.71 | 453.75 | +1.62% |
| IGIL | 2026-12-07 | 503.00 | 19 | 461.68 | 486.15 | -3.35% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| BANKINDIA | 177.92 | 166.90 | 56 |
| GESHIP | 1748.54 | 1644.36 | 5 |
| MAHABANK | 101.42 | 95.18 | 98 |
| CUPID | 460.56 | 427.52 | 21 |
| ACUTAAS | 4402.05 | 4109.19 | 2 |
| ACE | 1368.00 | 1282.32 | 7 |
| SAILIFE | 2012.03 | 1875.85 | 4 |
| INDHOTEL | 925.75 | 883.63 | 10 |
| GAIL | 199.36 | 190.68 | 50 |
| IGIL | 503.40 | 461.64 | 19 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
