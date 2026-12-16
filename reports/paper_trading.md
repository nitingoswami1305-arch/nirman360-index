# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-16 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (9 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹95,267 |
| Return since start | -4.73% |
| Nifty 500 (same period) | -0.27% |
| Max drawdown (paper equity) | -4.92% |
| Closed trades | 9 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -5.34% |
| Profit factor | 0.00 |
| Open positions | 7 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4089.66 | 4205.00 | -1.42% |
| EIHOTEL | 2026-12-15 | 375.40 | 26 | 348.28 | 375.00 | -0.11% |
| FLUOROCHEM | 2026-12-11 | 5679.00 | 1 | 5317.89 | 5519.40 | -2.81% |
| MINDACORP | 2026-12-15 | 792.31 | 12 | 750.74 | 807.45 | +1.91% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 1949.68 | 2068.80 | +2.82% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5040.19 | 5271.70 | +0.12% |
| TECHM | 2026-12-15 | 972.80 | 10 | 918.60 | 945.00 | -2.86% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| RUBICON | 2162.76 | 2016.10 | 4 |
| EIHOTEL | 393.30 | 365.92 | 25 |
| SAILIFE | 2100.00 | 1973.38 | 4 |
| ANGELONE | 410.85 | 381.17 | 24 |
| SANSERA | 5500.00 | 5111.50 | 1 |
| ACUTAAS | 4382.30 | 4121.96 | 2 |
| HDFCBANK | 886.30 | 851.42 | 11 |
| TECHM | 978.90 | 924.70 | 10 |
| CUPID | 475.00 | 436.22 | 21 |
| COFORGE | 2302.60 | 2164.66 | 4 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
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
