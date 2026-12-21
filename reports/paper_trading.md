# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-21 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (10 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹95,143 |
| Return since start | -4.86% |
| Nifty 500 (same period) | -0.62% |
| Max drawdown (paper equity) | -5.21% |
| Closed trades | 10 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -5.41% |
| Profit factor | 0.00 |
| Open positions | 10 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4098.68 | 4356.10 | +2.13% |
| BLS | 2026-12-18 | 284.71 | 35 | 271.74 | 294.43 | +3.41% |
| BSE | 2026-12-21 | 4381.86 | 2 | 4112.14 | 4288.00 | -2.14% |
| EIHOTEL | 2026-12-15 | 375.40 | 26 | 349.68 | 361.45 | -3.72% |
| FLUOROCHEM | 2026-12-11 | 5679.00 | 1 | 5334.41 | 5543.90 | -2.38% |
| HONASA | 2026-12-18 | 561.00 | 17 | 531.46 | 559.85 | -0.20% |
| MINDACORP | 2026-12-15 | 792.31 | 12 | 772.70 | 820.10 | +3.51% |
| RUBICON | 2026-12-17 | 2162.76 | 4 | 2042.39 | 2079.40 | -3.85% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 2021.86 | 2151.50 | +6.93% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5048.63 | 5270.60 | +0.09% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| BSE | 4328.00 | 4058.28 | 2 |
| HONASA | 581.30 | 538.78 | 17 |
| ENGINERSIN | 330.53 | 304.85 | 30 |
| BLS | 295.01 | 272.31 | 33 |
| GROWW | 247.00 | 232.06 | 40 |
| SAILIFE | 2184.00 | 2039.90 | 4 |
| MINDACORP | 834.00 | 777.30 | 11 |
| BELRISE | 283.87 | 265.25 | 35 |
| PRIVISCL | 4243.92 | 4039.72 | 2 |
| MANKIND | 2864.70 | 2749.10 | 3 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
| TECHM | 2026-12-15 | 972.80 | 2026-12-17 | 918.60 | 10 | -589 | -6.04% | 2 | STOP |
| BANKBARODA | 2026-12-09 | 296.84 | 2026-12-16 | 285.90 | 33 | -409 | -4.17% | 7 | STOP |
| MAHABANK | 2026-12-08 | 101.42 | 2026-12-16 | 100.11 | 98 | -178 | -1.79% | 8 | STOP |
| BANKINDIA | 2026-12-08 | 177.92 | 2026-12-16 | 170.23 | 56 | -480 | -4.80% | 8 | STOP |
| ZENTEC | 2026-12-10 | 2046.85 | 2026-12-15 | 1897.19 | 4 | -638 | -7.77% | 5 | STOP |
| GAIL | 2026-12-08 | 199.36 | 2026-12-15 | 192.96 | 50 | -369 | -3.69% | 7 | STOP |
| CUPID | 2026-12-07 | 446.50 | 2026-12-14 | 434.95 | 22 | -303 | -3.07% | 7 | STOP |
| GESHIP | 2026-12-09 | 1725.00 | 2026-12-11 | 1599.90 | 5 | -667 | -7.71% | 2 | STOP (gap) |
| IGIL | 2026-12-07 | 503.00 | 2026-12-10 | 461.68 | 19 | -831 | -8.67% | 3 | STOP |
| GESHIP | 2026-12-08 | 1748.54 | 2026-12-09 | 1644.36 | 5 | -563 | -6.43% | 1 | STOP |

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
