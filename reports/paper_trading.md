# NIRMAN 360 — Paper Trading (forward test)

**Start:** 2026-12-04 · **Last bar:** 2026-12-04 · **Paper capital:** ₹100,000 (no real money)

> ⚠️ Sample chhota hai (0 closed trades). Ye ek rough idea hai, koi faisla isse mat lo. Lagbhag 30+ trades ke baad hi pattern dekhna shuru karo.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | ₹100,000 |
| Return since start | +0.00% |
| Nifty 500 (same period) | +0.00% |
| Max drawdown (paper equity) | 0.00% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 0 |

## 2. Open positions
_Koi open position nahi._

## 3. Orders for next session
| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |
|---|---|---|---|
| CUPID | 446.50 | 413.38 | 22 |
| KOTAKBANK | 537.90 | 514.08 | 18 |
| PETRONET | 350.17 | 335.21 | 28 |
| EIHOTEL | 364.70 | 342.96 | 27 |
| ACE | 1368.00 | 1281.92 | 7 |
| MAHABANK | 101.42 | 95.12 | 98 |
| INDHOTEL | 925.75 | 882.49 | 10 |
| IGIL | 503.00 | 461.68 | 19 |
| HINDUNILVR | 2240.10 | 2138.88 | 4 |
| ACUTAAS | 4232.80 | 3944.96 | 2 |
_Gap-up 1% se zyada ho to order skip hoga._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used
- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × 1.01.
- Stop: Buy_at − 2×ATR14 at entry, then trails to highest close − 2×ATR14 (never down).
- Max 10 positions · Cost 0.25% per side · Orders valid for one session.
- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).

_Paper trading hai, asli paisa nahi. Investment advice nahi._
