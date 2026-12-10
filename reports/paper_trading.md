# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-10 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (2 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹99,031 |
| Return since start | -0.97% |
| Nifty 500 (same period) | +0.19% |
| Max drawdown (paper equity) | -1.33% |
| Closed trades | 2 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -7.55% |
| Profit factor | 0.00 |
| Open positions | 10 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |
|---|---|---|---|---|---|---|
| ACUTAAS | 2026-12-07 | 4265.40 | 2 | 4071.83 | 4277.00 | +0.27% |
| BANKBARODA | 2026-12-09 | 296.84 | 33 | 282.36 | 294.80 | -0.69% |
| BANKINDIA | 2026-12-08 | 177.92 | 56 | 169.96 | 178.45 | +0.30% |
| CUPID | 2026-12-07 | 446.50 | 22 | 433.91 | 470.10 | +5.29% |
| GAIL | 2026-12-08 | 199.36 | 50 | 192.68 | 201.38 | +1.01% |
| GESHIP | 2026-12-09 | 1725.00 | 5 | 1614.06 | 1624.00 | -5.86% |
| MAHABANK | 2026-12-08 | 101.42 | 98 | 98.87 | 105.44 | +3.96% |
| SAILIFE | 2026-12-08 | 2012.03 | 4 | 1899.11 | 2031.90 | +0.99% |
| SANSERA | 2026-12-09 | 5265.62 | 1 | 5021.19 | 5363.50 | +1.86% |
| ZENTEC | 2026-12-10 | 2046.85 | 4 | 1894.79 | 2040.20 | -0.32% |

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| MAHABANK | 106.57 | 99.75 | 93 |
| CUPID | 477.15 | 440.95 | 20 |
| SAILIFE | 2062.38 | 1929.60 | 4 |
| BANKINDIA | 184.00 | 172.40 | 54 |
| ACE | 1368.00 | 1286.54 | 7 |
| GESHIP | 1750.00 | 1624.84 | 5 |
| ETERNAL | 412.75 | 391.51 | 24 |
| HCLTECH | 1604.80 | 1507.64 | 6 |
| FLUOROCHEM | 5679.00 | 5303.84 | 1 |
| SANSERA | 5478.60 | 5106.18 | 1 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---|---|---|---|---|---|---|---|
| IGIL | 2026-12-07 | 503.00 | 2026-12-10 | 461.68 | 19 | -831 | -8.67% | 3 | STOP |
| GESHIP | 2026-12-08 | 1748.54 | 2026-12-09 | 1644.36 | 5 | -563 | -6.43% | 1 | STOP |

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
