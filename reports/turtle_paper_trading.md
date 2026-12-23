# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)
Start: 2026-12-10 · Last bar: 2026-12-23 · Paper capital: ₹1,00,000 (no real money)

⚠️ Sample chhota hai (0 closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). Kam se kam 20+ trades ke baad real pattern dekhna.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | **₹99,221** |
| Return since start | **-0.78%** |
| Nifty 500 (same period) | -0.97% |
| Max drawdown (paper equity) | -3.78% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 5 / 5 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |
|---|---|---:|---:|---:|---:|---:|---|
| CRAFTSMAN | 2026-12-11 | 12602.00 | 1 | 11360.00 | 13280.00 | +5.38% | HOLD |
| CUPID | 2026-12-11 | 469.00 | 42 | 358.15 | 408.25 | -12.95% | HOLD |
| ETERNAL | 2026-12-11 | 403.00 | 49 | 360.80 | 410.50 | +1.86% | HOLD |
| NH | 2026-12-11 | 2079.20 | 9 | 1847.00 | 1986.80 | -4.44% | HOLD |
| SAILIFE | 2026-12-11 | 2020.00 | 9 | 1775.00 | 2217.90 | +9.80% | HOLD |

## 3. Queued entries for next session (Max 5 Total Positions)
| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |
|---|---:|---:|---:|
| LAURUSLABS | 2881.30 | 2431.00 | 6 |
| ACUTAAS | 4525.00 | 3980.00 | 4 |
| BOSCHLTD | 3270.00 | 2430.50 | 6 |
| AEGISLOG | 1574.10 | 1175.20 | 12 |
| CYIENT | 1523.10 | 1135.20 | 13 |
| COHANCE | 600.20 | 482.00 | 33 |
| POLYMED | 2001.30 | 1525.10 | 9 |
| SJVN | 67.63 | 51.67 | 295 |
_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used (S14 Champion — Independent Set)
- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >2% gap-up).
- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.
- **Sizing:** Max 5 positions · 20% equal weight each · 0.25% cost/slippage per side.
- _Paper trading hai, asli paisa nahi. Investment advice nahi._
