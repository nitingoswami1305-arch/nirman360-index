# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)
Start: 2026-12-10 · Last bar: 2026-12-15 · Paper capital: ₹1,00,000 (no real money)

⚠️ Sample chhota hai (0 closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). Kam se kam 20+ trades ke baad real pattern dekhna.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | **₹99,679** |
| Return since start | **-0.32%** |
| Nifty 500 (same period) | +0.37% |
| Max drawdown (paper equity) | -1.66% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 5 / 5 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |
|---|---|---:|---:|---:|---:|---:|---|
| CRAFTSMAN | 2026-12-11 | 12602.00 | 1 | 10991.00 | 12957.00 | +2.82% | HOLD |
| CUPID | 2026-12-11 | 469.00 | 42 | 351.85 | 442.25 | -5.70% | HOLD |
| ETERNAL | 2026-12-11 | 403.00 | 49 | 356.50 | 408.60 | +1.39% | HOLD |
| NH | 2026-12-11 | 2079.20 | 9 | 1848.50 | 2066.80 | -0.60% | HOLD |
| SAILIFE | 2026-12-11 | 2020.00 | 9 | 1738.00 | 2076.30 | +2.79% | HOLD |

## 3. Queued entries for next session (Max 5 Total Positions)
| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |
|---|---:|---:|---:|
| LAURUSLABS | 2826.50 | 2214.80 | 7 |
| RUBICON | 2051.20 | 1640.00 | 9 |
| GLENMARK | 3083.10 | 2600.20 | 6 |
| RKFORGE | 913.70 | 735.05 | 21 |
| PPLPHARMA | 272.76 | 220.47 | 73 |
| APOLLOHOSP | 9576.50 | 8675.00 | 2 |
| MANKIND | 2822.10 | 2584.00 | 7 |
| ASTERDM | 856.10 | 725.10 | 23 |
| SUNPHARMA | 2042.60 | 1851.50 | 9 |
| EICHERMOT | 8460.00 | 7610.50 | 2 |
_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used (S14 Champion — Independent Set)
- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >2% gap-up).
- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.
- **Sizing:** Max 5 positions · 20% equal weight each · 0.25% cost/slippage per side.
- _Paper trading hai, asli paisa nahi. Investment advice nahi._
