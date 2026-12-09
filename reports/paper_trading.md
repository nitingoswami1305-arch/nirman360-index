# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-09 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (1 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹100,194 |
| Return since start | +0.19% |
| Nifty 500 (same period) | +1.00% |
| Max drawdown (paper equity) | -1.33% |
| Closed trades | 1 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -6.43% |
| Profit factor | 0.00 |
| Open positions | 10 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4068.88 | 4350.00 | +1.98% |
| BANKBARODA | 2026-12-09 | 296.84 | 33 | 282.04 | 294.50 | -0.79% |
| BANKINDIA | 2026-12-08 | 177.92 | 56 | 169.80 | 181.57 | +2.05% |
| CUPID | 2026-12-07 | 446.50 | 22 | 433.33 | 469.50 | +5.15% |
| GAIL | 2026-12-08 | 199.36 | 50 | 192.21 | 198.50 | -0.43% |
| GESHIP | 2026-12-09 | 1725.00 | 5 | 1614.06 | 1725.90 | +0.05% |
| IGIL | 2026-12-07 | 503.00 | 19 | 461.68 | 487.35 | -3.11% |
| MAHABANK | 2026-12-08 | 101.42 | 98 | 98.79 | 105.70 | +4.22% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 1878.98 | 2004.20 | -0.39% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5021.19 | 5391.80 | +2.40% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| MAHABANK | 107.29 | 100.37 | 93 |
| GESHIP | 1750.00 | 1632.10 | 5 |
| HCLTECH | 1628.67 | 1531.45 | 6 |
| BANKINDIA | 183.47 | 171.69 | 54 |
| ZENTEC | 2046.85 | 1894.79 | 4 |
| SANSERA | 5472.68 | 5102.06 | 1 |
| CUPID | 476.54 | 440.36 | 20 |
| PETRONET | 351.85 | 336.71 | 28 |
| ACUTAAS | 4377.00 | 4095.88 | 2 |
| ETERNAL | 408.39 | 386.75 | 24 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
| GESHIP | 2026-12-08 | 1748.54 | 2026-12-09 | 1644.36 | 5 | -563 | -6.43% | 1 | STOP |

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
