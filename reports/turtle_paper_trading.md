# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)
Start: 2026-12-10 · Last bar: 2026-12-29 · Paper capital: ₹1,00,000 (no real money)

⚠️ Sample chhota hai (0 closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). Kam se kam 20+ trades ke baad real pattern dekhna.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | **₹98,045** |
| Return since start | **-1.96%** |
| Nifty 500 (same period) | -1.89% |
| Max drawdown (paper equity) | -3.78% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 5 / 5 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |
|---|---|---:|---:|---:|---:|---:|---|
| CRAFTSMAN | 2026-12-11 | 12602.00 | 1 | 11992.00 | 13641.00 | +8.24% | HOLD |
| CUPID | 2026-12-11 | 469.00 | 42 | 371.00 | 379.30 | -19.13% | HOLD |
| ETERNAL | 2026-12-11 | 403.00 | 49 | 363.25 | 412.35 | +2.32% | HOLD |
| NH | 2026-12-11 | 2079.20 | 9 | 1847.00 | 1918.90 | -7.71% | HOLD |
| SAILIFE | 2026-12-11 | 2020.00 | 9 | 1810.30 | 2240.00 | +10.89% | HOLD |

## 3. Queued entries for next session (Max 5 Total Positions)
| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |
|---|---:|---:|---:|
| DIVISLAB | 13253.00 | 11847.00 | 1 |
| ENDURANCE | 3070.60 | 2487.00 | 6 |
| TIMKEN | 3297.40 | 2936.60 | 6 |
_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used (S14 Champion — Independent Set)
- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >2% gap-up).
- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.
- **Sizing:** Max 5 positions · 20% equal weight each · 0.25% cost/slippage per side.
- _Paper trading hai, asli paisa nahi. Investment advice nahi._
