# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-14 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (4 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹96,977 |
| Return since start | -3.02% |
| Nifty 500 (same period) | +0.65% |
| Max drawdown (paper equity) | -3.21% |
| Closed trades | 4 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -6.47% |
| Profit factor | 0.00 |
| Open positions | 9 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4086.00 | 4282.00 | +0.39% |
| BANKBARODA | 2026-12-09 | 296.84 | 33 | 285.78 | 294.50 | -0.79% |
| BANKINDIA | 2026-12-08 | 177.92 | 56 | 170.23 | 173.11 | -2.70% |
| FLUOROCHEM | 2026-12-11 | 5679.00 | 1 | 5303.84 | 5586.90 | -1.62% |
| GAIL | 2026-12-08 | 199.36 | 50 | 192.96 | 200.88 | +0.76% |
| MAHABANK | 2026-12-08 | 101.42 | 98 | 100.11 | 103.98 | +2.52% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 1904.83 | 2029.50 | +0.87% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5032.70 | 5332.20 | +1.26% |
| ZENTEC | 2026-12-10 | 2046.85 | 4 | 1897.19 | 1914.60 | -6.46% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| MAHABANK | 107.16 | 99.86 | 93 |
| EIHOTEL | 375.40 | 348.28 | 26 |
| MINDACORP | 792.31 | 736.69 | 12 |
| ANGELONE | 412.09 | 381.83 | 24 |
| SAILIFE | 2050.00 | 1922.94 | 4 |
| GAIL | 203.00 | 194.08 | 49 |
| ACUTAAS | 4382.30 | 4118.30 | 2 |
| TECHM | 972.80 | 918.40 | 10 |
| COFORGE | 2320.80 | 2174.20 | 4 |
| MANKIND | 2847.07 | 2733.67 | 3 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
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
