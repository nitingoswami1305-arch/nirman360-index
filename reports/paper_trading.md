# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-08 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (0 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹98,671 |
| Return since start | -1.33% |
| Nifty 500 (same period) | +0.92% |
| Max drawdown (paper equity) | -1.33% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 8 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4050.00 | 4295.20 | +0.70% |
| BANKINDIA | 2026-12-08 | 177.92 | 56 | 166.90 | 176.07 | -1.04% |
| CUPID | 2026-12-07 | 446.50 | 22 | 420.71 | 443.50 | -0.67% |
| GAIL | 2026-12-08 | 199.36 | 50 | 192.21 | 201.00 | +0.82% |
| GESHIP | 2026-12-08 | 1748.54 | 5 | 1644.36 | 1656.20 | -5.28% |
| IGIL | 2026-12-07 | 503.00 | 19 | 461.68 | 476.25 | -5.32% |
| MAHABANK | 2026-12-08 | 101.42 | 98 | 95.18 | 100.12 | -1.28% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 1875.93 | 2007.70 | -0.22% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| BANKINDIA | 178.71 | 167.25 | 55 |
| GESHIP | 1725.00 | 1614.06 | 5 |
| SAILIFE | 2037.82 | 1901.72 | 4 |
| BANKBARODA | 296.84 | 282.04 | 33 |
| ACUTAAS | 4359.00 | 4072.00 | 2 |
| GAIL | 204.01 | 195.21 | 49 |
| SANSERA | 5265.62 | 4913.98 | 1 |
| CUPID | 454.00 | 420.70 | 22 |
| CPPLUS | 4592.47 | 4261.19 | 2 |
| ASAHIINDIA | 1258.30 | 1187.20 | 7 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
