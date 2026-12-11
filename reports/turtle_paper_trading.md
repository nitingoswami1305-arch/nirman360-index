# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)
Start: 2026-12-10 · Last bar: 2026-12-11 · Paper capital: ₹1,00,000 (no real money)

⚠️ Sample chhota hai (0 closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). Kam se kam 20+ trades ke baad real pattern dekhna.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | **₹101,033** |
| Return since start | **+1.03%** |
| Nifty 500 (same period) | +0.48% |
| Max drawdown (paper equity) | 0.00% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 5 / 5 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |
|---|---|---:|---:|---:|---:|---:|---|
| CRAFTSMAN | 2026-12-11 | 12602.00 | 1 | 10609.00 | 13606.00 | +7.97% | HOLD |
| CUPID | 2026-12-11 | 469.00 | 42 | 351.85 | 465.20 | -0.81% | HOLD |
| ETERNAL | 2026-12-11 | 403.00 | 49 | 356.50 | 408.00 | +1.24% | HOLD |
| NH | 2026-12-11 | 2079.20 | 9 | 1833.00 | 2103.40 | +1.16% | HOLD |
| SAILIFE | 2026-12-11 | 2020.00 | 9 | 1738.00 | 2014.20 | -0.29% | HOLD |

## 3. Queued entries for next session (Max 5 Total Positions)
| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |
|---|---:|---:|---:|
| MAHABANK | 107.16 | 90.00 | 186 |
| MARICO | 952.80 | 895.25 | 20 |
| MOTILALOFS | 1295.40 | 1184.55 | 15 |
| AXISBANK | 1467.50 | 1325.80 | 13 |
| INDIGO | 5820.00 | 5409.00 | 3 |
| PIDILITIND | 1638.00 | 1516.00 | 12 |
| BANKBARODA | 300.75 | 269.12 | 66 |
| ENDURANCE | 2757.80 | 2453.00 | 7 |
| CEATLTD | 3715.50 | 3445.00 | 5 |
| APOLLOTYRE | 456.80 | 408.15 | 43 |
_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used (S14 Champion — Independent Set)
- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >2% gap-up).
- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.
- **Sizing:** Max 5 positions · 20% equal weight each · 0.25% cost/slippage per side.
- _Paper trading hai, asli paisa nahi. Investment advice nahi._
