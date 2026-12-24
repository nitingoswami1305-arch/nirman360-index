# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-24 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (13 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹94,730 |
| Return since start | -5.27% |
| Nifty 500 (same period) | -1.67% |
| Max drawdown (paper equity) | -7.22% |
| Closed trades | 13 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -5.74% |
| Profit factor | 0.00 |
| Open positions | 10 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4263.85 | 4540.00 | +6.44% |
| BELRISE | 2026-12-22 | 283.87 | 35 | 273.13 | 294.64 | +3.79% |
| BSE | 2026-12-21 | 4381.86 | 2 | 4132.20 | 4251.00 | -2.99% |
| ENGINERSIN | 2026-12-22 | 330.53 | 30 | 307.84 | 333.65 | +0.94% |
| FLUOROCHEM | 2026-12-11 | 5679.00 | 1 | 5334.41 | 5549.20 | -2.29% |
| HONASA | 2026-12-18 | 561.00 | 17 | 535.43 | 575.35 | +2.56% |
| MINDACORP | 2026-12-15 | 792.31 | 12 | 774.91 | 815.90 | +2.98% |
| RUBICON | 2026-12-17 | 2162.76 | 4 | 2042.39 | 2098.70 | -2.96% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 2104.14 | 2250.60 | +11.86% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5062.70 | 5393.20 | +2.42% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| HONASA | 584.20 | 543.28 | 17 |
| ACUTAAS | 4568.00 | 4291.84 | 2 |
| GROWW | 247.64 | 232.98 | 40 |
| SAILIFE | 2284.36 | 2137.90 | 4 |
| MINDACORP | 835.10 | 780.36 | 11 |
| BELRISE | 299.06 | 277.54 | 33 |
| MOTILALOFS | 1330.00 | 1248.44 | 7 |
| AETHER | 2105.00 | 1956.48 | 4 |
| ENGINERSIN | 334.45 | 308.63 | 29 |
| CPPLUS | 4681.80 | 4349.14 | 2 |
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
