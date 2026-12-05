# NIRMAN 360 — 5-Year Backtest & Block-Bootstrap Stress Test (v1.1)
**Run:** 05 Dec 2026, 20:38 IST · **Test Period:** 2021-12-24 to 2026-12-04 (4.9 years)  
**Rules Tested:** Stage-1 ≥ 60/75 · Structure ≥ 7 (Breakout or Range HH+HL) · Close > SMA200 · 20d Turnover ≥ ₹10 Cr · Market Crash Cap · 2×ATR(14) Trailing Stop · 1% Risk & 10% Cap (max 10 positions) · 0.25% Cost/Slippage per side

## 1. Strategy vs Nifty 500 Buy & Hold (₹1,00,000 Start)
| Metric | NIRMAN 360 Scanner | Nifty 500 Buy & Hold |
|---|---|---|
| Ending Value | **₹271,286** | ₹164,109 |
| Total Return | **+171.3%** | +64.1% |
| CAGR (Yearly) | **+22.37%** | +10.54% |
| Max Drawdown | **-25.78%** | -18.84% |
| Calmar Ratio | **0.87** | 0.56 |
| Sharpe Ratio | **1.19** | — |

## 2. Trade Statistics
- **Total Closed Trades:** 584
- **Win Rate:** 37.2%
- **Average Win:** +14.84% · **Average Loss:** -5.65%
- **Profit Factor:** 1.50
- **Average Holding Period:** 27.1 days

## 3. Block-Bootstrap Stress Test (10,000 Runs, 5-Day Portfolio Blocks)
_Note: Resamples observed historical 5-day portfolio return blocks (preserves crash correlation). This is a historical stress range, NOT a true future profit probability._
- **Resampled Paths Above Start:** 98.6%
- **Median Ending Value:** ₹267,315
- **Worst-Case (5th Percentile) Ending Value:** ₹128,634
- **Median Max Drawdown:** -24.31%
- **Worst-Case (95% Confidence) Max Drawdown:** -39.31%

## 4. Critical Limitations & Biases (Read Before Trading)
- **Significant Survivorship Bias:** Current Nifty 500 constituents are used across the 5-year window because free Yahoo Finance data excludes historically delisted or demoted Nifty 500 stocks. Real-world CAGR would be meaningfully lower than shown above.
- **Technical-Only Backtest:** Point-in-time historical P4 fundamentals are not available via free APIs; live `scanner.py` additionally enforces P4 fundamentals and a 2-stock/sector cap.
- **Binary Crash Cap Only:** This backtest uses only the binary Crash Cap, not the full NIRMAN 360 v4.0 Market Index exposure scaling (0%–100%).

_Disclaimer: Yeh ek personal analytical backtest hai, SEBI-registered investment advice nahi. Past performance future returns ki guarantee nahi hai._
