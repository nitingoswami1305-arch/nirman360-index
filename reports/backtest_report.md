# NIRMAN 360 — 5-Year Backtest & 10,000-Run Monte Carlo Report
**Run:** 04 Dec 2026, 22:28 IST · **Test Period:** 2021-12-24 to 2026-12-04 (4.9 years)  
**Rules Tested:** Stage-1 ≥ 60/75 · Close > SMA200 · 20d Turnover ≥ ₹10 Cr · 2×ATR(14) Trailing Stop · 1% Risk & 10% Cap · 0.25% Cost/Slippage per side

## 1. Strategy vs Nifty 500 Buy & Hold (₹1,00,000 Start)
| Metric | NIRMAN 360 Scanner | Nifty 500 Buy & Hold |
|---|---|---|
| Ending Value | **₹276,304** | ₹164,109 |
| Total Return | **+176.3%** | +64.1% |
| CAGR (Yearly) | **+22.82%** | +10.54% |
| Max Drawdown | **-25.71%** | -18.84% |
| Calmar Ratio | **0.89** | 0.56 |
| Sharpe Ratio | **1.21** | — |

## 2. Trade Statistics
- **Total Closed Trades:** 583
- **Win Rate:** 37.2%
- **Average Win:** +14.87% · **Average Loss:** -5.61%
- **Profit Factor:** 1.51
- **Average Holding Period:** 27.1 days

## 3. Monte Carlo Stress Test (10,000 Random Runs)
- **Probability of Profit:** 99.9%
- **Median Ending Value:** ₹296,067
- **Worst-Case (5th Percentile) Ending Value:** ₹164,096
- **Median Max Drawdown:** -13.40%
- **Worst-Case (95% Confidence) Max Drawdown:** -21.83%

## 4. Honest Limitations
- Current Nifty 500 constituent list use ki gayi hai (delisted stocks unavailable on free Yahoo Finance — halka survivorship bias ho sakta hai).
- Historical point-in-time P4 fundamentals free API par nahi milte, isliye yeh backtest Stage-1 Technical + Liquidity + Crash Cap + Trailing Stop rules par hai.

_Disclaimer: Yeh ek personal analytical backtest hai, SEBI-registered investment advice nahi. Past performance future returns ki guarantee nahi hai._
