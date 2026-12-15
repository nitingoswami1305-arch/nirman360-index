# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-15 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (6 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹96,397 |
| Return since start | -3.60% |
| Nifty 500 (same period) | +0.56% |
| Max drawdown (paper equity) | -3.79% |
| Closed trades | 6 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -6.22% |
| Profit factor | 0.00 |
| Open positions | 10 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4086.00 | 4189.70 | -1.77% |
| BANKBARODA | 2026-12-09 | 296.84 | 33 | 285.90 | 296.45 | -0.13% |
| BANKINDIA | 2026-12-08 | 177.92 | 56 | 170.23 | 174.39 | -1.98% |
| EIHOTEL | 2026-12-15 | 375.40 | 26 | 348.28 | 369.95 | -1.45% |
| FLUOROCHEM | 2026-12-11 | 5679.00 | 1 | 5304.82 | 5565.20 | -2.00% |
| MAHABANK | 2026-12-08 | 101.42 | 98 | 100.11 | 104.26 | +2.80% |
| MINDACORP | 2026-12-15 | 792.31 | 12 | 741.12 | 797.55 | +0.66% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 1947.45 | 2076.30 | +3.19% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5040.19 | 5413.10 | +2.80% |
| TECHM | 2026-12-15 | 972.80 | 10 | 918.40 | 958.35 | -1.49% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| SAILIFE | 2107.44 | 1978.60 | 4 |
| MAHABANK | 107.56 | 100.42 | 92 |
| EIHOTEL | 393.30 | 365.72 | 25 |
| SANSERA | 5490.00 | 5117.08 | 1 |
| LAURUSLABS | 2868.90 | 2713.56 | 3 |
| ANGELONE | 410.85 | 380.79 | 24 |
| TECHM | 972.80 | 918.02 | 10 |
| HCLTECH | 1604.80 | 1510.98 | 6 |
| PRIVISCL | 4016.35 | 3819.07 | 2 |
| CUPID | 475.00 | 434.94 | 21 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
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
