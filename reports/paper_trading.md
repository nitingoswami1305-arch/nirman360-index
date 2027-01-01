# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-31 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (19 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹92,237 |
| Return since start | -7.76% |
| Nifty 500 (same period) | -1.76% |
| Max drawdown (paper equity) | -7.94% |
| Closed trades | 19 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -5.54% |
| Profit factor | 0.00 |
| Open positions | 10 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ENGINERSIN | 2026-12-22 | 330.53 | 30 | 317.38 | 338.80 | +2.50% |
| GROWW | 2026-12-30 | 247.64 | 40 | 238.47 | 249.00 | +0.55% |
| HONASA | 2026-12-18 | 561.00 | 17 | 541.83 | 582.00 | +3.74% |
| IOC | 2026-12-31 | 146.64 | 68 | 141.95 | 147.30 | +0.45% |
| MINDACORP | 2026-12-15 | 792.31 | 12 | 776.64 | 816.20 | +3.02% |
| MOTILALOFS | 2026-12-30 | 1330.00 | 7 | 1269.65 | 1352.00 | +1.65% |
| PRIVISCL | 2026-12-29 | 4209.00 | 2 | 4000.65 | 4109.70 | -2.36% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 2107.24 | 2186.30 | +8.66% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5147.13 | 5486.90 | +4.20% |
| SONACOMS | 2026-12-30 | 1013.40 | 9 | 982.07 | 1034.00 | +2.03% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| GROWW | 253.88 | 238.16 | 39 |
| HONASA | 584.20 | 544.02 | 17 |
| IOC | 149.51 | 144.15 | 66 |
| SANSERA | 5611.00 | 5236.44 | 1 |
| CPPLUS | 4848.50 | 4477.84 | 2 |
| MOTILALOFS | 1358.90 | 1276.54 | 7 |
| ETERNAL | 423.25 | 404.73 | 23 |
| AEGISLOG | 1685.51 | 1555.65 | 5 |
| ACUTAAS | 4568.00 | 4268.08 | 2 |
| AETHER | 2198.00 | 2041.66 | 4 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
| BELRISE | 2026-12-22 | 283.87 | 2026-12-31 | 273.22 | 35 | -422 | -4.23% | 9 | STOP |
| RUBICON | 2026-12-30 | 2233.60 | 2026-12-30 | 2075.44 | 4 | -676 | -7.54% | 0 | STOP (entry day) |
| BSE | 2026-12-21 | 4381.86 | 2026-12-30 | 4139.00 | 2 | -528 | -6.01% | 9 | STOP |
| ACUTAAS | 2026-12-07 | 4265.40 | 2026-12-30 | 4268.47 | 2 | -37 | -0.43% | 23 | STOP |
| FLUOROCHEM | 2026-12-11 | 5679.00 | 2026-12-29 | 5343.00 | 1 | -364 | -6.39% | 18 | STOP |
| RUBICON | 2026-12-17 | 2162.76 | 2026-12-28 | 2042.39 | 4 | -524 | -6.04% | 11 | STOP |
| BLS | 2026-12-22 | 295.01 | 2026-12-22 | 272.31 | 33 | -796 | -8.16% | 0 | STOP (entry day) |
| BLS | 2026-12-18 | 284.71 | 2026-12-22 | 271.74 | 35 | -503 | -5.03% | 4 | STOP |
| EIHOTEL | 2026-12-15 | 375.40 | 2026-12-22 | 349.68 | 26 | -716 | -7.32% | 7 | STOP |
| TECHM | 2026-12-15 | 972.80 | 2026-12-17 | 918.60 | 10 | -589 | -6.04% | 2 | STOP |

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
