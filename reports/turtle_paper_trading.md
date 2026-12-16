# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)
Start: 2026-12-10 · Last bar: 2026-12-16 · Paper capital: ₹1,00,000 (no real money)

⚠️ Sample chhota hai (0 closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). Kam se kam 20+ trades ke baad real pattern dekhna.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | **₹99,932** |
| Return since start | **-0.07%** |
| Nifty 500 (same period) | -0.46% |
| Max drawdown (paper equity) | -1.66% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 5 / 5 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |
|---|---|---:|---:|---:|---:|---:|---|
| CRAFTSMAN | 2026-12-11 | 12602.00 | 1 | 10991.00 | 13296.00 | +5.51% | HOLD |
| CUPID | 2026-12-11 | 469.00 | 42 | 351.85 | 445.90 | -4.93% | HOLD |
| ETERNAL | 2026-12-11 | 403.00 | 49 | 356.50 | 406.95 | +0.98% | HOLD |
| NH | 2026-12-11 | 2079.20 | 9 | 1848.50 | 2056.70 | -1.08% | HOLD |
| SAILIFE | 2026-12-11 | 2020.00 | 9 | 1738.00 | 2068.80 | +2.42% | HOLD |

## 3. Queued entries for next session (Max 5 Total Positions)
| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |
|---|---:|---:|---:|
| RUBICON | 2130.80 | 1640.00 | 9 |
| GLENMARK | 3125.20 | 2601.90 | 6 |
| TORNTPHARM | 5184.50 | 4592.60 | 3 |
| DATAPATTNS | 5049.00 | 4040.00 | 3 |
| ASTERDM | 872.85 | 725.10 | 22 |
| SUNPHARMA | 2084.30 | 1851.50 | 9 |
| CHOICEIN | 789.85 | 709.50 | 25 |
| LT | 4290.00 | 4080.00 | 4 |
| BLS | 248.37 | 214.05 | 80 |
_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used (S14 Champion — Independent Set)
- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >2% gap-up).
- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.
- **Sizing:** Max 5 positions · 20% equal weight each · 0.25% cost/slippage per side.
- _Paper trading hai, asli paisa nahi. Investment advice nahi._
