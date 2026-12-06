# NIRMAN 360 — Market Index & Stock Scanner

A rules-based analytical framework for Indian equities (Nifty 50 / Nifty 500), built for drawdown control and systematic stock shortlisting.

> **Disclaimer:** Personal analytical framework only. Not SEBI-registered investment advice. Past performance does not guarantee future returns.

## What is in the repo

- **Market index engine** (`nirman360_engine.py`): 10 pillars, scored 0–100, mapped to a band and an exposure target (rules v4.0).
- **Stock scanner** (`scanner.py`): Nifty 500 screen with a Stage-1 technical score, P4 fundamentals for the top 40, and a budget-capped trade plan.
- **Paper trader** (`paper_trader.py`): replays each day's trade plan with no real money, so the rules get a forward test. Runs after the scanner.
- **Backtest** (`backtest.py`): 5-year test of the Stage-1 technical rules, with a block-bootstrap check.

## Workflows (GitHub Actions)

| Workflow | When | Writes |
|---|---|---|
| `nirman360_daily.yml` | Mon–Fri 19:30 IST, or manual | `reports/latest_report.md`, `data/nirman360_daily_log.csv`, `data/state.json` |
| `scanner.yml` | Mon–Fri 19:45 IST, or manual | `reports/top_stocks.md`, `data/stock_scanner.csv`, `data/trade_plan.csv`, `reports/paper_trading.md` and the paper-trade data files |
| `backtest.yml` | Manual only | `reports/backtest_report.md`, `data/backtest_trades.csv` |

All three share one concurrency group (`nirman360-repo-write`), so they never write to the branch at the same time. Each commit step skips the commit when nothing changed, and otherwise runs `git pull --rebase` before pushing.

The workflows live in `.github/workflows/`. GitHub ignores any YAML file at the repo root.

## Setup

No secrets are needed.

```bash
pip install -r requirements.txt
python nirman360_engine.py --selftest   # rule tests, no network
python nirman360_engine.py              # daily report + CSV log
python scanner.py                       # stock scan
python backtest.py                      # 5-year backtest (slow)
```

## How the engine behaves

- **One session, one update.** Re-running on the same date replaces that day's log row and starts again from the pre-day state. Streak counters and the 3-day smoothing are applied once per session.
- **Status:** `FULL`, `PARTIAL`, `LOW CONFIDENCE` or `INCOMPLETE`, based on how many pillar points are missing. The safety pillars (P1, P2, P4) must be present for a final band.
- **Raw score** uses only the pillars that have data. The report states "based on X/100 pillar points" next to it. Read that note before using the raw number.
- **History-based pillars fill in over time:** P5 (FII/DII flows) needs 20 sessions of history; P7 (turnover) needs 26.
- **NSE-dependent pillars:** P6 (valuation) and P9 (option chain) use NSE endpoints, which often block cloud IPs. When they fail, the pillar is marked missing, and the Actions log shows the HTTP status or error. The token and full URLs are never logged.
- **P10 (events and shock):** a one-day Brent move of 5% or more, or a one-day VIX rise of 15% or more, starts a 3-day shock window. A major event within the next 7 calendar days (`events_calendar.json`) also sets the flag.

## How the scanner behaves

- Every Nifty 500 name that passes the technical gates gets a Stage-1 score. P4 fundamentals are fetched only for the top 40 by Stage-1 score, so a name outside that group has no P4 and cannot reach the watchlist.
- A name with more than 1 missing P4 input is marked `P4_INCOMPLETE`. It stays out of the watchlist and trade plan and is listed under Data Quality.
- **Trade plan:** ₹1 lakh total budget, 1% risk per trade, at most 10% of capital in one stock, at most 2 names per sector, at most 10 names. The plan shows total spend and the total loss if every stop is hit.
- **Buy at:** Breakout names: close + 1.5%. Range names: the 20-day high (breakout trigger). Qty is sized on that price, so the 10% cap holds at the trigger.
- **Stop-loss:** buy-at − 2×ATR(14). This is the same rule the backtest uses. Names that cannot buy even one share within the 10% cap are listed with the reason.
- **Sector** comes from Yahoo Finance. Names with no sector share an `Unknown` bucket, so at most 2 of them can be in the plan.
- **Crash cap:** if Nifty 50 is below its 200-day average and at least 10% below its 52-week high, the scanner gives no fresh buys.
- The pre-entry checks (ASM/GSM status, promoter pledge ≤ 25%, results date) are manual. The report includes a checklist for them.

## How the paper trader behaves

- It starts from the first bar it sees and does not replay history. Paper capital is ₹1 lakh.
- Each day's plan becomes buy-stop orders for the next session. An order fills at max(open, Buy at) when the day's high reaches Buy at. It is skipped if the open is more than 1% above Buy at. An order lasts one session only.
- Stops are intraday, like a real stop-loss order: a low at or below the stop sells at the stop; an open below the stop sells at the open. The stop trails up to the highest close − 2×ATR(14) and never moves down.
- Costs are 0.25% per side, the same as the backtest. Max 10 positions.
- Re-running with no new bars changes nothing. The state file is the single source; the CSVs and the report are rebuilt from it.
- Sample size: fewer than 30 closed trades is a rough read only. The report says so.
- Check it with `python paper_trader.py --selftest` (no network, 12 checks).

## How to read the backtest

- It tests the **Stage-1 technical rules only**. P4 fundamentals are not included, because free sources do not give point-in-time fundamentals.
- **Survivorship bias is significant.** The universe is today's Nifty 500 applied to past dates. Real CAGR would be lower than the figure shown.
- The **block-bootstrap section** resamples observed 5-day portfolio return blocks. It shows a historical range, not the probability of future profit.

## Known limits

- Data comes from Yahoo Finance and NSE's public endpoints. Both are unofficial and can change or block requests.
- The build environment for this version could not reach either endpoint. Live behaviour (especially P6, P9 and the P3 sector tickers) has not been verified end to end.
- P3 uses two sector tickers, `NIFTY_POWER.NS` and `NIFTY_CONSR_DURBL.NS`, that still need checking against Yahoo.
- P10 treats a 5% Brent move as a shock in both directions. A fall in Brent is usually good for India, so this may need to change. This is an open design choice.
- The engine and the scanner define the crash cap with different inputs, so they are not identical.
- The backtest opens a trade at the next day's open. The live plan and the paper trader enter only when the buy-at trigger is reached. The two are close but not identical.
- The paper trader needs Yahoo data each run. If Yahoo is down, that run changes nothing and the next run catches up on the missed bars.
- `requirements.txt` sets minimum versions only. Pin exact versions once a run is confirmed.
