# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)
Start: 2026-12-10 · Last bar: 2026-12-17 · Paper capital: ₹1,00,000 (no real money)

⚠️ Sample chhota hai (0 closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). Kam se kam 20+ trades ke baad real pattern dekhna.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | **₹100,678** |
| Return since start | **+0.68%** |
| Nifty 500 (same period) | -0.34% |
| Max drawdown (paper equity) | -1.66% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 5 / 5 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |
|---|---|---:|---:|---:|---:|---:|---|
| CRAFTSMAN | 2026-12-11 | 12602.00 | 1 | 11085.00 | 13433.00 | +6.59% | HOLD |
| CUPID | 2026-12-11 | 469.00 | 42 | 356.60 | 430.95 | -8.11% | HOLD |
| ETERNAL | 2026-12-11 | 403.00 | 49 | 356.50 | 412.35 | +2.32% | HOLD |
| NH | 2026-12-11 | 2079.20 | 9 | 1848.50 | 2076.60 | -0.13% | HOLD |
| SAILIFE | 2026-12-11 | 2020.00 | 9 | 1750.40 | 2157.00 | +6.78% | HOLD |

## 3. Queued entries for next session (Max 5 Total Positions)
| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |
|---|---:|---:|---:|
| ATHERENERG | 2175.00 | 1861.00 | 9 |
| ANANDRATHI | 2505.00 | 2349.40 | 7 |
| NAVINFLUOR | 11959.00 | 9813.00 | 1 |
| GLENMARK | 3291.00 | 2601.90 | 6 |
| INOXINDIA | 2686.40 | 2066.00 | 7 |
| ZYDUSLIFE | 1333.50 | 1152.10 | 14 |
| POONAWALLA | 536.15 | 488.35 | 37 |
| BIOCON | 430.00 | 355.50 | 46 |
| BLS | 280.50 | 214.05 | 71 |
_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used (S14 Champion — Independent Set)
- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >2% gap-up).
- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.
- **Sizing:** Max 5 positions · 20% equal weight each · 0.25% cost/slippage per side.
- _Paper trading hai, asli paisa nahi. Investment advice nahi._
