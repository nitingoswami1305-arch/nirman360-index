# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)
Start: 2026-12-10 · Last bar: 2026-12-31 · Paper capital: ₹1,00,000 (no real money)

⚠️ Sample chhota hai (1 closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). Kam se kam 20+ trades ke baad real pattern dekhna.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | **₹95,026** |
| Return since start | **-4.97%** |
| Nifty 500 (same period) | -1.95% |
| Max drawdown (paper equity) | -6.11% |
| Closed trades | 1 |
| Win rate | 0.0% |
| Avg win / avg loss | — / -38.05% |
| Profit factor | 0.00 |
| Open positions | 5 / 5 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |
|---|---|---:|---:|---:|---:|---:|---|
| CRAFTSMAN | 2026-12-11 | 12602.00 | 1 | 12000.00 | 14001.00 | +11.10% | HOLD |
| DIVISLAB | 2026-12-31 | 13235.00 | 1 | 12076.00 | 13080.00 | -1.17% | HOLD |
| ETERNAL | 2026-12-11 | 403.00 | 49 | 367.65 | 417.00 | +3.47% | HOLD |
| NH | 2026-12-11 | 2079.20 | 9 | 1847.00 | 2003.60 | -3.64% | HOLD |
| SAILIFE | 2026-12-11 | 2020.00 | 9 | 1835.00 | 2186.30 | +8.23% | HOLD |

## 3. Queued entries for next session (Max 5 Total Positions)
| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |
|---|---:|---:|---:|
| AEGISLOG | 1660.60 | 1334.70 | 12 |
| JYOTICNC | 1229.80 | 1096.00 | 16 |
| ENDURANCE | 3148.60 | 2487.00 | 6 |
| TBOTEK | 1660.60 | 1456.10 | 12 |
_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._

## 4. Last 10 closed trades
| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| CUPID | 2026-12-11 | 469.00 | 2026-12-31 | 292.00 | 42 | -7,514 | -38.05% | 20 | 20D_LOW |

## 5. Rules used (S14 Champion — Independent Set)
- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >2% gap-up).
- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.
- **Sizing:** Max 5 positions · 20% equal weight each · 0.25% cost/slippage per side.
- _Paper trading hai, asli paisa nahi. Investment advice nahi._
