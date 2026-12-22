# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-22 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (13 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹92,960 |
| Return since start | -7.04% |
| Nifty 500 (same period) | -1.15% |
| Max drawdown (paper equity) | -7.22% |
| Closed trades | 13 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -5.74% |
| Profit factor | 0.00 |
| Open positions | 10 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4158.48 | 4443.50 | +4.18% |
| BELRISE | 2026-12-22 | 283.87 | 35 | 265.25 | 278.84 | -1.77% |
| BSE | 2026-12-21 | 4381.86 | 2 | 4121.48 | 4285.90 | -2.19% |
| ENGINERSIN | 2026-12-22 | 330.53 | 30 | 305.21 | 327.70 | -0.86% |
| FLUOROCHEM | 2026-12-11 | 5679.00 | 1 | 5334.41 | 5465.80 | -3.75% |
| HONASA | 2026-12-18 | 561.00 | 17 | 531.46 | 569.45 | +1.51% |
| MINDACORP | 2026-12-15 | 792.31 | 12 | 773.21 | 815.50 | +2.93% |
| RUBICON | 2026-12-17 | 2162.76 | 4 | 2042.39 | 2092.90 | -3.23% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 2021.86 | 2118.10 | +5.27% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5057.58 | 5219.60 | -0.87% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| BSE | 4386.90 | 4126.52 | 2 |
| GROWW | 247.64 | 232.66 | 40 |
| ACUTAAS | 4510.15 | 4225.13 | 2 |
| HONASA | 581.30 | 538.66 | 17 |
| ENGINERSIN | 331.90 | 306.58 | 30 |
| PRIVISCL | 4196.00 | 3992.96 | 2 |
| LTTS | 4780.45 | 4523.41 | 2 |
| LAURUSLABS | 2902.90 | 2724.28 | 3 |
| HAL | 5965.00 | 5660.16 | 1 |
| RUBICON | 2233.60 | 2077.48 | 4 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
| BLS | 2026-12-22 | 295.01 | 2026-12-22 | 272.31 | 33 | -796 | -8.16% | 0 | STOP (entry day) |
| BLS | 2026-12-18 | 284.71 | 2026-12-22 | 271.74 | 35 | -503 | -5.03% | 4 | STOP |
| EIHOTEL | 2026-12-15 | 375.40 | 2026-12-22 | 349.68 | 26 | -716 | -7.32% | 7 | STOP |
| TECHM | 2026-12-15 | 972.80 | 2026-12-17 | 918.60 | 10 | -589 | -6.04% | 2 | STOP |
| BANKBARODA | 2026-12-09 | 296.84 | 2026-12-16 | 285.90 | 33 | -409 | -4.17% | 7 | STOP |
| MAHABANK | 2026-12-08 | 101.42 | 2026-12-16 | 100.11 | 98 | -178 | -1.79% | 8 | STOP |
| BANKINDIA | 2026-12-08 | 177.92 | 2026-12-16 | 170.23 | 56 | -480 | -4.80% | 8 | STOP |
| ZENTEC | 2026-12-10 | 2046.85 | 2026-12-15 | 1897.19 | 4 | -638 | -7.77% | 5 | STOP |
| GAIL | 2026-12-08 | 199.36 | 2026-12-15 | 192.96 | 50 | -369 | -3.69% | 7 | STOP |
| CUPID | 2026-12-07 | 446.50 | 2026-12-14 | 434.95 | 22 | -303 | -3.07% | 7 | STOP |

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
