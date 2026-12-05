# NIRMAN 360 — Market Index & Stock Scanner

A disciplined, rules-based analytical framework for Indian equities (Nifty 50 / Nifty 500) designed for drawdown protection and systematic stock shortlisting.

> **Disclaimer:** Personal analytical framework only — NOT SEBI-registered investment advice.

## Automated Schedule (Mon–Fri, IST)
- **19:30 IST** — `nirman360_engine.py` → updates `reports/latest_report.md` & `data/nirman360_daily_log.csv` (Market Index v4.0: 10 pillars, caps, 3-day smoothing, hysteresis, exposure target).
- **19:45 IST** — `scanner.py` → updates `reports/top_stocks.md` & `data/stock_scanner.csv` (Nifty 500 Stock Scanner v1.2: 4 hard gates, 5 pillars, Setup, Entry Zone, 2×ATR(14) Stop-Loss, ₹1L budget cap, 10% single-stock cap, max 2 stocks/sector).
- **Manual** — `backtest.py` → updates `reports/backtest_report.md` & `data/backtest_trades.csv` (5-year historical backtest + 10,000-run 5-day block-bootstrap stress test).

## Risk Limits
- Per-trade risk: `≤ 1%` of capital (`2×ATR(14)` trailing stop)
- Single stock cap: `≤ 10%` of capital
- Single sector cap: `≤ 25%` (enforced as max 2 stocks/sector in scanner)
- Pre-entry manual check: ASM/GSM status, Promoter Pledge `≤ 25%`, and upcoming earnings window.

## Known Limitations
- NSE runner IPs may intermittently block P6 (5Y Valuation) and P9 (Option Chain); P5/P7 require 20–26 sessions of accumulated daily history in `data/`.
- `backtest.py` uses current Nifty 500 constituents (significant survivorship bias) and Stage-1 technical rules only.
- 
