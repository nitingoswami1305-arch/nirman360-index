# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-11 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (3 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹98,906 |
| Return since start | -1.09% |
| Nifty 500 (same period) | +0.67% |
| Max drawdown (paper equity) | -1.33% |
| Closed trades | 3 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -7.60% |
| Profit factor | 0.00 |
| Open positions | 10 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4079.29 | 4250.00 | -0.36% |
| BANKBARODA | 2026-12-09 | 296.84 | 33 | 285.78 | 300.75 | +1.32% |
| BANKINDIA | 2026-12-08 | 177.92 | 56 | 170.23 | 179.10 | +0.66% |
| CUPID | 2026-12-07 | 446.50 | 22 | 434.95 | 465.20 | +4.19% |
| FLUOROCHEM | 2026-12-11 | 5679.00 | 1 | 5303.84 | 5667.60 | -0.20% |
| GAIL | 2026-12-08 | 199.36 | 50 | 192.96 | 201.72 | +1.18% |
| MAHABANK | 2026-12-08 | 101.42 | 98 | 100.11 | 107.16 | +5.66% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 1902.01 | 2014.20 | +0.11% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5032.13 | 5404.10 | +2.63% |
| ZENTEC | 2026-12-10 | 2046.85 | 4 | 1897.19 | 1993.90 | -2.59% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| MAHABANK | 108.77 | 101.71 | 91 |
| BANKINDIA | 184.00 | 172.66 | 54 |
| CUPID | 475.00 | 439.84 | 21 |
| SAILIFE | 2050.00 | 1920.12 | 4 |
| INDHOTEL | 934.10 | 889.88 | 10 |
| FLUOROCHEM | 5679.00 | 5296.68 | 1 |
| SANSERA | 5478.60 | 5106.64 | 1 |
| HCLTECH | 1604.80 | 1509.58 | 6 |
| ACUTAAS | 4382.30 | 4111.58 | 2 |
| MARICO | 967.09 | 930.25 | 10 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
| GESHIP | 2026-12-09 | 1725.00 | 2026-12-11 | 1599.90 | 5 | -667 | -7.71% | 2 | STOP (gap) |
| IGIL | 2026-12-07 | 503.00 | 2026-12-10 | 461.68 | 19 | -831 | -8.67% | 3 | STOP |
| GESHIP | 2026-12-08 | 1748.54 | 2026-12-09 | 1644.36 | 5 | -563 | -6.43% | 1 | STOP |

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
