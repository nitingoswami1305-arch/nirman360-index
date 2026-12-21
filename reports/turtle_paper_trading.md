# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)
Start: 2026-12-10 · Last bar: 2026-12-21 · Paper capital: ₹1,00,000 (no real money)

⚠️ Sample chhota hai (0 closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). Kam se kam 20+ trades ke baad real pattern dekhna.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | **₹98,824** |
| Return since start | **-1.18%** |
| Nifty 500 (same period) | -0.81% |
| Max drawdown (paper equity) | -2.19% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 5 / 5 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |
|---|---|---:|---:|---:|---:|---:|---|
| CRAFTSMAN | 2026-12-11 | 12602.00 | 1 | 11304.00 | 13025.00 | +3.36% | HOLD |
| CUPID | 2026-12-11 | 469.00 | 42 | 357.75 | 431.70 | -7.95% | HOLD |
| ETERNAL | 2026-12-11 | 403.00 | 49 | 360.35 | 401.40 | -0.40% | HOLD |
| NH | 2026-12-11 | 2079.20 | 9 | 1868.00 | 1977.50 | -4.89% | HOLD |
| SAILIFE | 2026-12-11 | 2020.00 | 9 | 1775.00 | 2151.50 | +6.51% | HOLD |

## 3. Queued entries for next session (Max 5 Total Positions)
| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |
|---|---:|---:|---:|
| BELRISE | 279.67 | 231.50 | 71 |
| HAL | 5762.50 | 4755.00 | 3 |
| ENGINERSIN | 325.65 | 287.00 | 61 |
| DATAPATTNS | 5190.70 | 4108.00 | 3 |
| PRIVISCL | 4181.20 | 3546.00 | 4 |
| ANURAS | 1440.70 | 1263.70 | 13 |
| POLYMED | 1885.80 | 1525.10 | 10 |
_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used (S14 Champion — Independent Set)
- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >2% gap-up).
- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.
- **Sizing:** Max 5 positions · 20% equal weight each · 0.25% cost/slippage per side.
- _Paper trading hai, asli paisa nahi. Investment advice nahi._
