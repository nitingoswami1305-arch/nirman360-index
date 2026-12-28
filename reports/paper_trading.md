# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-28 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (14 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹94,205 |
| Return since start | -5.80% |
| Nifty 500 (same period) | -1.37% |
| Max drawdown (paper equity) | -7.22% |
| Closed trades | 14 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -5.76% |
| Profit factor | 0.00 |
| Open positions | 9 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4263.85 | 4490.20 | +5.27% |
| BELRISE | 2026-12-22 | 283.87 | 35 | 273.22 | 289.56 | +2.00% |
| BSE | 2026-12-21 | 4381.86 | 2 | 4134.25 | 4222.50 | -3.64% |
| ENGINERSIN | 2026-12-22 | 330.53 | 30 | 315.12 | 341.15 | +3.21% |
| FLUOROCHEM | 2026-12-11 | 5679.00 | 1 | 5343.00 | 5519.90 | -2.80% |
| HONASA | 2026-12-18 | 561.00 | 17 | 536.85 | 574.30 | +2.37% |
| MINDACORP | 2026-12-15 | 792.31 | 12 | 776.64 | 820.15 | +3.51% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 2104.53 | 2218.00 | +10.24% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5076.33 | 5349.80 | +1.60% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| ACUTAAS | 4568.00 | 4291.78 | 2 |
| GROWW | 247.64 | 233.10 | 40 |
| MINDACORP | 835.10 | 782.34 | 11 |
| MOTILALOFS | 1330.00 | 1249.84 | 7 |
| PRIVISCL | 4209.00 | 3995.62 | 2 |
| SAILIFE | 2258.00 | 2111.94 | 4 |
| ENGINERSIN | 342.80 | 316.76 | 29 |
| AUROPHARMA | 1978.00 | 1894.88 | 5 |
| INOXINDIA | 2783.90 | 2570.34 | 3 |
| ETERNAL | 414.00 | 394.70 | 24 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
| RUBICON | 2026-12-17 | 2162.76 | 2026-12-28 | 2042.39 | 4 | -524 | -6.04% | 11 | STOP |
| BLS | 2026-12-22 | 295.01 | 2026-12-22 | 272.31 | 33 | -796 | -8.16% | 0 | STOP (entry day) |
| BLS | 2026-12-18 | 284.71 | 2026-12-22 | 271.74 | 35 | -503 | -5.03% | 4 | STOP |
| EIHOTEL | 2026-12-15 | 375.40 | 2026-12-22 | 349.68 | 26 | -716 | -7.32% | 7 | STOP |
| TECHM | 2026-12-15 | 972.80 | 2026-12-17 | 918.60 | 10 | -589 | -6.04% | 2 | STOP |
| BANKBARODA | 2026-12-09 | 296.84 | 2026-12-16 | 285.90 | 33 | -409 | -4.17% | 7 | STOP |
| MAHABANK | 2026-12-08 | 101.42 | 2026-12-16 | 100.11 | 98 | -178 | -1.79% | 8 | STOP |
| BANKINDIA | 2026-12-08 | 177.92 | 2026-12-16 | 170.23 | 56 | -480 | -4.80% | 8 | STOP |
| ZENTEC | 2026-12-10 | 2046.85 | 2026-12-15 | 1897.19 | 4 | -638 | -7.77% | 5 | STOP |
| GAIL | 2026-12-08 | 199.36 | 2026-12-15 | 192.96 | 50 | -369 | -3.69% | 7 | STOP |

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
