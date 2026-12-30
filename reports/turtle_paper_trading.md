# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)
Start: 2026-12-10 · Last bar: 2026-12-30 · Paper capital: ₹1,00,000 (no real money)

⚠️ Sample chhota hai (0 closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). Kam se kam 20+ trades ke baad real pattern dekhna.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | **₹94,856** |
| Return since start | **-5.14%** |
| Nifty 500 (same period) | -2.77% |
| Max drawdown (paper equity) | -6.11% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 5 / 5 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |
|---|---|---:|---:|---:|---:|---:|---|
| CRAFTSMAN | 2026-12-11 | 12602.00 | 1 | 12000.00 | 14193.00 | +12.62% | HOLD |
| CUPID | 2026-12-11 | 469.00 | 42 | 371.00 | 292.05 | -37.73% | EXIT NEXT OPEN |
| ETERNAL | 2026-12-11 | 403.00 | 49 | 367.65 | 413.50 | +2.61% | HOLD |
| NH | 2026-12-11 | 2079.20 | 9 | 1847.00 | 1914.20 | -7.94% | HOLD |
| SAILIFE | 2026-12-11 | 2020.00 | 9 | 1827.00 | 2230.00 | +10.40% | HOLD |

## 3. Queued entries for next session (Max 5 Total Positions)
| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |
|---|---:|---:|---:|
| DIVISLAB | 13290.00 | 12076.00 | 1 |
| SANSERA | 5511.50 | 4903.60 | 3 |
| SONACOMS | 1034.00 | 930.05 | 19 |
| CPPLUS | 4720.50 | 4123.00 | 4 |
| AETHER | 2150.00 | 1818.80 | 9 |
| GLENMARK | 3412.50 | 2885.60 | 5 |
| AEGISLOG | 1618.60 | 1272.90 | 12 |
| SUNPHARMA | 2206.20 | 1872.40 | 9 |
| GROWW | 253.88 | 224.65 | 78 |
| BIOCON | 448.40 | 362.05 | 44 |
_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used (S14 Champion — Independent Set)
- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >2% gap-up).
- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.
- **Sizing:** Max 5 positions · 20% equal weight each · 0.25% cost/slippage per side.
- _Paper trading hai, asli paisa nahi. Investment advice nahi._
