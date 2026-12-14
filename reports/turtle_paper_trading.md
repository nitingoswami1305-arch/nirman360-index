# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)
Start: 2026-12-10 · Last bar: 2026-12-14 · Paper capital: ₹1,00,000 (no real money)

⚠️ Sample chhota hai (0 closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). Kam se kam 20+ trades ke baad real pattern dekhna.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | **₹99,352** |
| Return since start | **-0.65%** |
| Nifty 500 (same period) | +0.46% |
| Max drawdown (paper equity) | -1.66% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 5 / 5 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |
|---|---|---:|---:|---:|---:|---:|---|
| CRAFTSMAN | 2026-12-11 | 12602.00 | 1 | 10895.00 | 13225.00 | +4.94% | HOLD |
| CUPID | 2026-12-11 | 469.00 | 42 | 351.85 | 437.75 | -6.66% | HOLD |
| ETERNAL | 2026-12-11 | 403.00 | 49 | 356.50 | 405.30 | +0.57% | HOLD |
| NH | 2026-12-11 | 2079.20 | 9 | 1833.00 | 2086.50 | +0.35% | HOLD |
| SAILIFE | 2026-12-11 | 2020.00 | 9 | 1738.00 | 2029.50 | +0.47% | HOLD |

## 3. Queued entries for next session (Max 5 Total Positions)
| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |
|---|---:|---:|---:|
| PPLPHARMA | 265.50 | 220.47 | 75 |
| RKFORGE | 854.50 | 735.05 | 23 |
| CYIENT | 1477.60 | 1065.80 | 13 |
| MOTILALOFS | 1309.50 | 1186.80 | 15 |
| COFORGE | 2286.50 | 1945.60 | 8 |
| ANGELONE | 406.00 | 331.35 | 49 |
| APOLLOHOSP | 9440.00 | 8534.50 | 2 |
| MINDACORP | 780.60 | 696.00 | 25 |
| MANKIND | 2805.00 | 2584.00 | 7 |
| SUNPHARMA | 1991.00 | 1851.50 | 10 |
_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used (S14 Champion — Independent Set)
- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >2% gap-up).
- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.
- **Sizing:** Max 5 positions · 20% equal weight each · 0.25% cost/slippage per side.
- _Paper trading hai, asli paisa nahi. Investment advice nahi._
