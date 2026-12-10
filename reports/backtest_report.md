# NIRMAN 360 — 5-Year A/B Backtest Report (v1.1 vs v1.2 Upgraded)
**Run:** 10 Dec 2026, 21:41 IST · **Test Period:** 2021-12-30 to 2026-12-10 (4.9 years)  
**v1.2 Upgrades Tested:** Vol-Adjusted Momentum Rank (Skip-1M) · No >10% Extension above SMA20 · Candle Close ≥ 0.60 · VCP Tightness (ATR14/ATR50 ≤ 1.15 & SMA50 > SMA200) · 10-Day Stop Cool-off · Nifty 500 > SMA200 Regime Filter

## 1. Side-by-Side Comparison (₹1,00,000 Start)
| Metric | v1.1 Baseline | v1.2 Upgraded (Quant+VCP) | Nifty 500 Buy & Hold |
|---|---|---|---|
| Ending Value | ₹255,749 | **₹122,568** | ₹162,457 |
| Total Return | +155.7% | **+22.6%** | +62.5% |
| CAGR (Yearly) | +20.91% | **+4.20%** | +10.31% |
| Max Drawdown | -27.83% | **-36.41%** | -18.84% |
| Calmar Ratio | 0.75 | **0.12** | 0.55 |
| Sharpe Ratio | 1.12 | **0.35** | — |
| Closed Trades | 581 | **514** | — |
| Win Rate | 36.8% | **38.3%** | — |
| Avg Win / Avg Loss | +14.93% / -5.73% | **+10.10% / -5.52%** | — |
| Profit Factor | 1.48 | **1.11** | — |
| Avg Hold Days | 27.1 | **26.4** | — |

### A/B Verdict
**v1.1 BASELINE STRONGER** — Naye filters zyada strict ho gaye. Purane v1.1 rules par hi tike raho.

## 2. v1.2 Block-Bootstrap Stress Test (10,000 Runs, 5-Day Blocks)
_Note: Resamples observed historical 5-day portfolio return blocks (preserves crash correlation). Historical stress range only, NOT a future profit guarantee._
- **Resampled Paths Above Start:** 71.3%
- **Median Ending Value:** ₹121,761
- **Worst-Case (5th Percentile) Ending Value:** ₹67,726
- **Median Max Drawdown:** -27.76%
- **Worst-Case (95% Confidence) Max Drawdown:** -48.69%

## 3. Critical Limitations & Biases (Read Before Trading)
- **Significant Survivorship Bias:** Current Nifty 500 constituents are used across the 5-year window because free Yahoo Finance data excludes historically delisted or demoted stocks. Real-world CAGR would be lower.
- **Technical-Only Backtest:** Point-in-time historical P4 fundamentals are not available via free APIs; live `scanner.py` additionally enforces P4 fundamentals and a 2-stock/sector cap.

_Disclaimer: Yeh ek personal analytical backtest hai, SEBI-registered investment advice nahi. Past performance future returns ki guarantee nahi hai._
