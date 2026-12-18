# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)
Start: 2026-12-10 · Last bar: 2026-12-18 · Paper capital: ₹1,00,000 (no real money)

⚠️ Sample chhota hai (0 closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). Kam se kam 20+ trades ke baad real pattern dekhna.

## 1. Summary
| Metric | Value |
|---|---|
| Equity now | **₹100,942** |
| Return since start | **+0.94%** |
| Nifty 500 (same period) | +0.04% |
| Max drawdown (paper equity) | -1.66% |
| Closed trades | 0 |
| Win rate | — |
| Avg win / avg loss | — / — |
| Profit factor | — |
| Open positions | 5 / 5 |

## 2. Open positions
| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |
|---|---|---:|---:|---:|---:|---:|---|
| CRAFTSMAN | 2026-12-11 | 12602.00 | 1 | 11271.00 | 13348.00 | +5.92% | HOLD |
| CUPID | 2026-12-11 | 469.00 | 42 | 356.60 | 442.85 | -5.58% | HOLD |
| ETERNAL | 2026-12-11 | 403.00 | 49 | 356.50 | 410.25 | +1.80% | HOLD |
| NH | 2026-12-11 | 2079.20 | 9 | 1848.50 | 2115.90 | +1.77% | HOLD |
| SAILIFE | 2026-12-11 | 2020.00 | 9 | 1772.10 | 2112.30 | +4.57% | HOLD |

## 3. Queued entries for next session (Max 5 Total Positions)
| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |
|---|---:|---:|---:|
| ATHERENERG | 2200.10 | 1861.00 | 9 |
| RUBICON | 2191.00 | 1655.00 | 9 |
| ANANDRATHI | 2540.00 | 2349.40 | 7 |
| AETHER | 2015.60 | 1565.10 | 9 |
| NAVINFLUOR | 12090.00 | 9813.00 | 1 |
| HONASA | 572.30 | 507.75 | 34 |
| NYKAA | 385.00 | 349.30 | 51 |
| TORNTPHARM | 5264.00 | 4611.20 | 3 |
| ACE | 1380.90 | 1161.75 | 14 |
| MARICO | 972.00 | 905.15 | 20 |
_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._

## 4. Last 10 closed trades
_Abhi koi trade band nahi hua._

## 5. Rules used (S14 Champion — Independent Set)
- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >2% gap-up).
- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.
- **Sizing:** Max 5 positions · 20% equal weight each · 0.25% cost/slippage per side.
- _Paper trading hai, asli paisa nahi. Investment advice nahi._
