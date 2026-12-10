# NIRMAN 360 — 5-Strategy Tournament Report (v2.0)
**Run:** 10 Dec 2026, 21:53 IST · **Test Period:** 2021-12-30 to 2026-12-10 (4.9 years)  
**Fair Rules:** ₹1,00,000 Start · Max 10 Positions · 10% Cap/Stock · 0.25% Cost/Slippage per side · Zero Lookahead (T close -> T+1 Open)

## 1. Strategy Leaderboard (Sorted by Calmar Ratio)
| Strategy | End Value | CAGR | Max DD | Calmar | Sharpe | Trades | Win% | PF | Avg Hold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S1: NIRMAN 360 v1.1 (Baseline) 🏆 | ₹269,274 | **+22.18%** | -25.82% | **0.86** | 1.18 | 577 | 36.9% | 1.51 | 27.3d |
| S4: 52W-High Breakout (3xATR) | ₹206,405 | **+15.78%** | -18.96% | **0.83** | 0.98 | 301 | 42.5% | 1.62 | 47.7d |
| S2: NIRMAN 360 + Regime Shield | ₹246,862 | **+20.05%** | -26.16% | **0.77** | 1.12 | 513 | 39.6% | 1.60 | 27.2d |
| S3: Monthly Momentum Top-10 | ₹213,202 | **+16.55%** | -37.88% | **0.44** | 0.81 | 186 | 43.5% | 1.75 | 66.6d |
| S5: Uptrend Dip-Buyer (RSI2) | ₹142,773 | **+7.47%** | -23.82% | **0.31** | 0.50 | 1873 | 66.4% | 1.10 | 6.9d |
| Nifty 500 Buy & Hold | ₹162,457 | +10.31% | -18.84% | 0.55 | — | — | — | — | — |

## 2. Winner Stress Test: S1: NIRMAN 360 v1.1 (Baseline) (10,000 Runs, 5-Day Blocks)
- **Resampled Paths Above Start:** 98.6%
- **Median Ending Value:** ₹271,073
- **Worst-Case (5th Percentile) Ending Value:** ₹128,323
- **Median Max Drawdown:** -24.40%
- **Worst-Case (95% Confidence) Max Drawdown:** -39.65%

## 3. Critical Limitations
- **Survivorship Bias:** Current Nifty 500 constituents used across 5 years (real-world CAGR would be lower).
- **Technical-Only:** Free APIs lack historical point-in-time P4 fundamentals.

_Disclaimer: Yeh ek personal analytical backtest hai, SEBI-registered investment advice nahi._
