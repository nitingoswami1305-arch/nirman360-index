# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-29 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (15 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹93,697 |
| Return since start | -6.30% |
| Nifty 500 (same period) | -1.70% |
| Max drawdown (paper equity) | -7.22% |
| Closed trades | 15 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -5.81% |
| Profit factor | 0.00 |
| Open positions | 9 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4268.47 | 4468.30 | +4.76% |
| BELRISE | 2026-12-22 | 283.87 | 35 | 273.22 | 287.73 | +1.36% |
| BSE | 2026-12-21 | 4381.86 | 2 | 4139.00 | 4232.70 | -3.40% |
| ENGINERSIN | 2026-12-22 | 330.53 | 30 | 317.38 | 343.15 | +3.82% |
| HONASA | 2026-12-18 | 561.00 | 17 | 537.40 | 565.50 | +0.80% |
| MINDACORP | 2026-12-15 | 792.31 | 12 | 776.64 | 816.60 | +3.07% |
| PRIVISCL | 2026-12-29 | 4209.00 | 2 | 4000.65 | 4168.50 | -0.96% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 2107.24 | 2240.00 | +11.33% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5077.78 | 5266.30 | +0.01% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| ACUTAAS | 4568.00 | 4296.48 | 2 |
| GROWW | 247.64 | 233.18 | 40 |
| MINDACORP | 835.10 | 781.82 | 11 |
| MOTILALOFS | 1330.00 | 1249.06 | 7 |
| SAILIFE | 2258.00 | 2114.64 | 4 |
| RUBICON | 2233.60 | 2075.44 | 4 |
| HONASA | 584.20 | 545.24 | 17 |
| ENGINERSIN | 344.75 | 318.99 | 29 |
| SONACOMS | 1013.40 | 962.54 | 9 |
| EMAMILTD | 439.29 | 414.97 | 22 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
| FLUOROCHEM | 2026-12-11 | 5679.00 | 2026-12-29 | 5343.00 | 1 | -364 | -6.39% | 18 | STOP |
| RUBICON | 2026-12-17 | 2162.76 | 2026-12-28 | 2042.39 | 4 | -524 | -6.04% | 11 | STOP |
| BLS | 2026-12-22 | 295.01 | 2026-12-22 | 272.31 | 33 | -796 | -8.16% | 0 | STOP (entry day) |
| BLS | 2026-12-18 | 284.71 | 2026-12-22 | 271.74 | 35 | -503 | -5.03% | 4 | STOP |
| EIHOTEL | 2026-12-15 | 375.40 | 2026-12-22 | 349.68 | 26 | -716 | -7.32% | 7 | STOP |
| TECHM | 2026-12-15 | 972.80 | 2026-12-17 | 918.60 | 10 | -589 | -6.04% | 2 | STOP |
| BANKBARODA | 2026-12-09 | 296.84 | 2026-12-16 | 285.90 | 33 | -409 | -4.17% | 7 | STOP |
| MAHABANK | 2026-12-08 | 101.42 | 2026-12-16 | 100.11 | 98 | -178 | -1.79% | 8 | STOP |
| BANKINDIA | 2026-12-08 | 177.92 | 2026-12-16 | 170.23 | 56 | -480 | -4.80% | 8 | STOP |
| ZENTEC | 2026-12-10 | 2046.85 | 2026-12-15 | 1897.19 | 4 | -638 | -7.77% | 5 | STOP |

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
