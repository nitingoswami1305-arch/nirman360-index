# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-30 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (18 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹92,245 |
| Return since start | -7.75% |
| Nifty 500 (same period) | -2.59% |
| Max drawdown (paper equity) | -7.93% |
| Closed trades | 18 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -5.61% |
| Profit factor | 0.00 |
| Open positions | 10 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| BELRISE | 2026-12-22 | 283.87 | 35 | 273.22 | 276.01 | -2.77% |
| ENGINERSIN | 2026-12-22 | 330.53 | 30 | 317.38 | 336.80 | +1.90% |
| GROWW | 2026-12-30 | 247.64 | 40 | 238.47 | 253.88 | +2.52% |
| HONASA | 2026-12-18 | 561.00 | 17 | 537.40 | 572.95 | +2.13% |
| MINDACORP | 2026-12-15 | 792.31 | 12 | 776.64 | 816.00 | +2.99% |
| MOTILALOFS | 2026-12-30 | 1330.00 | 7 | 1249.10 | 1325.00 | -0.38% |
| PRIVISCL | 2026-12-29 | 4209.00 | 2 | 4000.65 | 4068.20 | -3.35% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 2107.24 | 2230.00 | +10.83% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5147.13 | 5511.50 | +4.67% |
| SONACOMS | 2026-12-30 | 1013.40 | 9 | 982.07 | 1034.00 | +2.03% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| CPPLUS | 4791.31 | 4432.69 | 2 |
| GROWW | 257.69 | 242.27 | 38 |
| HONASA | 584.20 | 544.92 | 17 |
| AETHER | 2182.25 | 2028.25 | 4 |
| SONACOMS | 1049.51 | 997.57 | 9 |
| MINDACORP | 839.80 | 786.28 | 11 |
| MOTILALOFS | 1330.00 | 1249.10 | 7 |
| IOC | 146.64 | 141.36 | 68 |
| AEGISLOG | 1642.88 | 1516.40 | 6 |
| COFORGE | 2353.00 | 2210.76 | 4 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
| RUBICON | 2026-12-30 | 2233.60 | 2026-12-30 | 2075.44 | 4 | -676 | -7.54% | 0 | STOP (entry day) |
| BSE | 2026-12-21 | 4381.86 | 2026-12-30 | 4139.00 | 2 | -528 | -6.01% | 9 | STOP |
| ACUTAAS | 2026-12-07 | 4265.40 | 2026-12-30 | 4268.47 | 2 | -37 | -0.43% | 23 | STOP |
| FLUOROCHEM | 2026-12-11 | 5679.00 | 2026-12-29 | 5343.00 | 1 | -364 | -6.39% | 18 | STOP |
| RUBICON | 2026-12-17 | 2162.76 | 2026-12-28 | 2042.39 | 4 | -524 | -6.04% | 11 | STOP |
| BLS | 2026-12-22 | 295.01 | 2026-12-22 | 272.31 | 33 | -796 | -8.16% | 0 | STOP (entry day) |
| BLS | 2026-12-18 | 284.71 | 2026-12-22 | 271.74 | 35 | -503 | -5.03% | 4 | STOP |
| EIHOTEL | 2026-12-15 | 375.40 | 2026-12-22 | 349.68 | 26 | -716 | -7.32% | 7 | STOP |
| TECHM | 2026-12-15 | 972.80 | 2026-12-17 | 918.60 | 10 | -589 | -6.04% | 2 | STOP |
| BANKBARODA | 2026-12-09 | 296.84 | 2026-12-16 | 285.90 | 33 | -409 | -4.17% | 7 | STOP |

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
