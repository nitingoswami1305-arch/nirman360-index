#!/usr/bin/env python3
"""
NIRMAN 360 — Paper Trader (v1.0)
Forward test of the scanner's trade plan. No real money.

Each run:
  1. Reads the plan written by scanner.py (data/trade_plan.csv + data/trade_plan_meta.json).
  2. Replays every daily bar after the last processed date, in order:
       a. Stops on open positions. Intraday low at or below the stop -> sold at the stop.
          If the open is already below the stop -> sold at the open.
       b. Buy-stop orders from the previous plan (valid for one session only).
          Filled at max(open, Buy_at) when the day's high reaches Buy_at.
          Skipped if the open is more than 1% above Buy_at (no chasing gaps).
       c. Trailing stop: stop = max(stop, highest close since entry - 2 x ATR14). Moves up only.
  3. Stores the new plan as buy-stop orders for the next session.
  4. Writes state, trades, equity and a report. State is the single source; CSVs are rebuilt from it.

Rules match scanner.py v1.3 and backtest.py where they overlap:
  stop = entry - 2 x ATR14, trail = highest close - 2 x ATR14, cost 0.25% per side, start ₹1,00,000.
Differences from backtest.py: entry happens only when the buy-stop trigger is reached (not at next open),
and stops are intraday (what a real stop-loss order does), not checked at the close.

Idempotent: re-running with no new bars changes nothing.
Outputs: data/paper_state.json, data/paper_trades.csv, data/paper_equity.csv, reports/paper_trading.md
"""

import json
import logging
import math
import os
import sys
from datetime import date

import pandas as pd

try:
    import yfinance as yf
except ImportError:  # the self-test and pure logic do not need it
    yf = None

PLAN_FILE = "data/trade_plan.csv"
PLAN_META_FILE = "data/trade_plan_meta.json"
STATE_FILE = "data/paper_state.json"
TRADES_FILE = "data/paper_trades.csv"
EQUITY_FILE = "data/paper_equity.csv"
REPORT_FILE = "reports/paper_trading.md"

BENCH = "^CRSLDX"          # Nifty 500 index, same benchmark as scanner.py
START_CAPITAL = 100_000.0
COST = 0.0025              # per side, same as backtest.py
MAX_POSITIONS = 10
GAP_GUARD = 0.01           # skip the buy if the open is more than 1% above Buy_at
STOP_ATR_MULT = 2.0
PERIOD = "1y"
MIN_TRADES_FOR_READ = 30

TRADE_COLS = ["Symbol", "EntryDate", "EntryPx", "ExitDate", "ExitPx", "Qty",
              "PnL_INR", "Return_pct", "HoldDays", "ExitReason"]
EQUITY_COLS = ["date", "cash", "open_value", "equity", "bench_close"]

log = logging.getLogger("paper_trader")


# ============================== pure logic (no I/O) ==============================

def atr14(df):
    prev = df["Close"].shift(1)
    tr = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - prev).abs(),
        (df["Low"] - prev).abs(),
    ], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()


def new_state():
    return {"start_date": None, "last_bar": None, "cash": START_CAPITAL,
            "positions": {}, "pending": [], "closed": [], "equity": []}


def next_day(all_dates, d):
    return next((x for x in all_dates if x > d), None)


def bar(frames, sym, d):
    df = frames.get(sym)
    if df is None or d not in df.index:
        return None
    return df.loc[d]


def make_orders(plan, plan_date):
    return [{"Symbol": str(p["Symbol"]), "plan_date": plan_date, "Buy_at": float(p["Buy_at"]),
             "Stop": float(p["Stop"]), "ATR14": float(p["ATR14"]), "Qty": int(p["Qty"])} for p in plan]


def close_position(state, sym, d, px, why):
    pos = state["positions"].pop(sym)
    proceeds = pos["qty"] * px * (1 - COST)
    state["cash"] += proceeds
    pnl = proceeds - pos["entry_cost"]
    return {
        "Symbol": sym, "EntryDate": pos["entry_date"], "EntryPx": round(pos["entry_px"], 2),
        "ExitDate": d, "ExitPx": round(px, 2), "Qty": pos["qty"],
        "PnL_INR": round(pnl, 2), "Return_pct": round(pnl / pos["entry_cost"] * 100, 2),
        "HoldDays": (date.fromisoformat(d) - date.fromisoformat(pos["entry_date"])).days,
        "ExitReason": why,
    }


def snapshot(state, frames, d):
    open_value = 0.0
    for sym, pos in state["positions"].items():
        b = bar(frames, sym, d)
        px = float(b["Close"]) if b is not None else pos["last_close"]
        open_value += pos["qty"] * px
    bb = bar(frames, BENCH, d)
    return {"date": d, "cash": round(state["cash"], 2), "open_value": round(open_value, 2),
            "equity": round(state["cash"] + open_value, 2),
            "bench_close": round(float(bb["Close"]), 2) if bb is not None else None}


def process_day(state, frames, all_dates, d, closed_now):
    # a. stops on open positions (trailing level set at the previous close)
    for sym in list(state["positions"]):
        pos = state["positions"][sym]
        b = bar(frames, sym, d)
        if b is None:
            continue
        if float(b["Open"]) <= pos["stop"]:
            closed_now.append(close_position(state, sym, d, float(b["Open"]), "STOP (gap)"))
        elif float(b["Low"]) <= pos["stop"]:
            closed_now.append(close_position(state, sym, d, pos["stop"], "STOP"))

    # b. buy-stop orders from the previous plan. Each order is valid for one session only.
    orders, state["pending"] = state["pending"], []
    for o in orders:
        if next_day(all_dates, o["plan_date"]) != d:
            continue
        sym = o["Symbol"]
        b = bar(frames, sym, d)
        if b is None or sym in state["positions"] or len(state["positions"]) >= MAX_POSITIONS:
            continue
        b_open, b_high, b_low = float(b["Open"]), float(b["High"]), float(b["Low"])
        if b_high < o["Buy_at"] or b_open > o["Buy_at"] * (1 + GAP_GUARD):
            continue
        fill = max(b_open, o["Buy_at"])
        per_share = fill * (1 + COST)
        qty = min(o["Qty"], int(state["cash"] // per_share))
        if qty <= 0:
            continue
        cost = qty * per_share
        state["cash"] -= cost
        stop = fill - STOP_ATR_MULT * o["ATR14"]
        state["positions"][sym] = {
            "qty": qty, "entry_date": d, "entry_px": fill, "entry_cost": cost,
            "stop": stop, "high_close": fill, "last_close": fill,
        }
        # same-day check: an intraday low below the new stop counts as a stop-out
        if b_low <= stop:
            px = b_open if b_open <= stop else stop
            closed_now.append(close_position(state, sym, d, px, "STOP (entry day)"))

    # c. end of day: trail the stops (move up only)
    for sym, pos in state["positions"].items():
        b = bar(frames, sym, d)
        if b is None:
            continue
        close, atr = float(b["Close"]), float(b["ATR14"])
        pos["last_close"] = close
        pos["high_close"] = max(pos["high_close"], close)
        if not math.isnan(atr) and atr > 0:
            pos["stop"] = max(pos["stop"], pos["high_close"] - STOP_ATR_MULT * atr)


def simulate(state, frames, all_dates, plan, plan_date):
    """Advance `state` over every bar after state['last_bar'].

    frames:     {symbol: DataFrame indexed by ISO date with Open, High, Low, Close, ATR14}
                plus BENCH (Close only) for the benchmark.
    all_dates:  sorted ISO dates across all frames.
    plan:       plan rows for plan_date (scanner's trade_plan.csv), may be empty.
    Returns (state, closed_trades_this_run, equity_rows_this_run).
    """
    closed_now, equity_now = [], []

    if state["last_bar"] is None:
        # First run: start from the latest bar. Do not replay old history.
        start = all_dates[-1]
        state["last_bar"] = start
        state["start_date"] = start
        equity_now.append(snapshot(state, frames, start))
    else:
        for d in [x for x in all_dates if x > state["last_bar"]]:
            process_day(state, frames, all_dates, d, closed_now)
            equity_now.append(snapshot(state, frames, d))
            state["last_bar"] = d

    # Orders for the next session. Only from a plan made on or after the last processed bar.
    if plan_date is not None and plan_date >= state["last_bar"]:
        state["pending"] = make_orders(plan, plan_date)
    else:
        state["pending"] = []
    return state, closed_now, equity_now


# ============================== report ==============================

def drawdown_pct(values):
    peak, worst = -math.inf, 0.0
    for v in values:
        peak = max(peak, v)
        if peak > 0:
            worst = min(worst, (v / peak - 1) * 100)
    return worst


def build_report(state):
    closed = state["closed"]
    eq = state["equity"]
    n = len(closed)
    wins = [c for c in closed if c["PnL_INR"] > 0]
    losses = [c for c in closed if c["PnL_INR"] <= 0]
    win_rate = len(wins) / n * 100 if n else None
    avg_win = sum(c["Return_pct"] for c in wins) / len(wins) if wins else None
    avg_loss = sum(c["Return_pct"] for c in losses) / len(losses) if losses else None
    gross_loss = abs(sum(c["PnL_INR"] for c in losses))
    gross_win = sum(c["PnL_INR"] for c in wins)
    pf = gross_win / gross_loss if gross_loss > 0 else None

    last_eq = eq[-1]["equity"] if eq else START_CAPITAL
    ret = (last_eq / START_CAPITAL - 1) * 100
    bench_ret = None
    if eq and eq[0]["bench_close"] and eq[-1]["bench_close"]:
        bench_ret = (eq[-1]["bench_close"] / eq[0]["bench_close"] - 1) * 100
    mdd = drawdown_pct([e["equity"] for e in eq]) if eq else 0.0

    def f(x, spec="{:.2f}", none="—"):
        return none if x is None else spec.format(x)

    L = ["# NIRMAN 360 — Paper Trading (forward test)", ""]
    L.append(f"**Start:** {state['start_date']} · **Last bar:** {state['last_bar']} · "
             f"**Paper capital:** ₹{START_CAPITAL:,.0f} (no real money)")
    L.append("")
    if n < MIN_TRADES_FOR_READ:
        L.append(f"> ⚠️ Sample chhota hai ({n} closed trades). Ye ek rough idea hai, koi faisla isse mat lo. "
                 f"Lagbhag {MIN_TRADES_FOR_READ}+ trades ke baad hi pattern dekhna shuru karo.")
        L.append("")

    L.append("## 1. Summary")
    L.append("| Metric | Value |")
    L.append("|---|---|")
    L.append(f"| Equity now | ₹{last_eq:,.0f} |")
    L.append(f"| Return since start | {f(ret, '{:+.2f}%')} |")
    L.append(f"| Nifty 500 (same period) | {f(bench_ret, '{:+.2f}%')} |")
    L.append(f"| Max drawdown (paper equity) | {f(mdd, '{:.2f}%')} |")
    L.append(f"| Closed trades | {n} |")
    L.append(f"| Win rate | {f(win_rate, '{:.1f}%')} |")
    L.append(f"| Avg win / avg loss | {f(avg_win, '{:+.2f}%')} / {f(avg_loss, '{:+.2f}%')} |")
    L.append(f"| Profit factor | {f(pf, '{:.2f}')} |")
    L.append(f"| Open positions | {len(state['positions'])} |")
    L.append("")

    L.append("## 2. Open positions")
    if state["positions"]:
        L.append("| Symbol | Entry date | Entry ₹ | Qty | Stop ₹ | Last close ₹ | Unrealised |")
        L.append("|---|---|---|---|---|---|---|")
        for sym, pos in sorted(state["positions"].items()):
            unreal = (pos["last_close"] / pos["entry_px"] - 1) * 100
            L.append(f"| {sym} | {pos['entry_date']} | {pos['entry_px']:.2f} | {pos['qty']} | "
                     f"{pos['stop']:.2f} | {pos['last_close']:.2f} | {unreal:+.2f}% |")
    else:
        L.append("_Koi open position nahi._")
    L.append("")

    L.append("## 3. Orders for next session")
    if state["pending"]:
        L.append("| Symbol | Buy at ₹ | Stop (plan) ₹ | Qty |")
        L.append("|---|---|---|---|")
        for o in state["pending"]:
            L.append(f"| {o['Symbol']} | {o['Buy_at']:.2f} | {o['Stop']:.2f} | {o['Qty']} |")
        L.append("_Gap-up 1% se zyada ho to order skip hoga._")
    else:
        L.append("_Koi order nahi (Crash Cap ON, ya plan stale)._")
    L.append("")

    L.append("## 4. Last 10 closed trades")
    if closed:
        L.append("| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |")
        L.append("|---|---|---|---|---|---|---|---|---|---|")
        for c in closed[-10:][::-1]:
            L.append(f"| {c['Symbol']} | {c['EntryDate']} | {c['EntryPx']:.2f} | {c['ExitDate']} | "
                     f"{c['ExitPx']:.2f} | {c['Qty']} | {c['PnL_INR']:+,.0f} | {c['Return_pct']:+.2f}% | "
                     f"{c['HoldDays']} | {c['ExitReason']} |")
    else:
        L.append("_Abhi koi trade band nahi hua._")
    L.append("")

    L.append("## 5. Rules used")
    L.append(f"- Entry: buy-stop at Buy_at. Filled at max(open, Buy_at). Skipped if open > Buy_at × {1 + GAP_GUARD:.2f}.")
    L.append(f"- Stop: Buy_at − {STOP_ATR_MULT:.0f}×ATR14 at entry, then trails to highest close − {STOP_ATR_MULT:.0f}×ATR14 (never down).")
    L.append(f"- Max {MAX_POSITIONS} positions · Cost {COST * 100:.2f}% per side · Orders valid for one session.")
    L.append("- Backtest se farq: entry sirf trigger par; stop intraday (real stop-loss order jaisa).")
    L.append("")
    L.append("_Paper trading hai, asli paisa nahi. Investment advice nahi._")
    return "\n".join(L) + "\n"


# ============================== I/O ==============================

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return new_state()


def save_state(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)


def write_outputs(state):
    os.makedirs("data", exist_ok=True)
    os.makedirs("reports", exist_ok=True)
    pd.DataFrame(state["closed"], columns=TRADE_COLS).to_csv(TRADES_FILE, index=False)
    pd.DataFrame(state["equity"], columns=EQUITY_COLS).to_csv(EQUITY_FILE, index=False)
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(build_report(state))


def read_plan():
    if not os.path.exists(PLAN_META_FILE) or not os.path.exists(PLAN_FILE):
        log.warning("Plan files nahi mile (%s, %s). Is run me naye orders nahi banenge.", PLAN_FILE, PLAN_META_FILE)
        return None, []
    with open(PLAN_META_FILE, encoding="utf-8") as f:
        plan_date = json.load(f).get("plan_date")
    df = pd.read_csv(PLAN_FILE)
    return plan_date, df.to_dict("records")


def extract(raw, ticker):
    try:
        df = raw[ticker] if isinstance(raw.columns, pd.MultiIndex) else raw
        df = df[["Open", "High", "Low", "Close"]].dropna(subset=["Close"])
        return df if len(df) else None
    except Exception:
        return None


def fetch(syms):
    if yf is None:
        raise RuntimeError("yfinance is not installed")
    tickers = [s + ".NS" for s in syms] + [BENCH]
    raw = yf.download(tickers, period=PERIOD, interval="1d", group_by="ticker",
                      auto_adjust=True, progress=False, threads=True)
    frames = {}
    for s in syms:
        df = extract(raw, s + ".NS")
        if df is None:
            log.warning("%s: bars nahi mile, is run me skip", s)
            continue
        df = df.copy()
        df["ATR14"] = atr14(df)
        df.index = [pd.Timestamp(x).date().isoformat() for x in df.index]
        frames[s] = df
    bench = extract(raw, BENCH)
    if bench is not None:
        bench = bench.copy()
        bench.index = [pd.Timestamp(x).date().isoformat() for x in bench.index]
        frames[BENCH] = bench
    return frames


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    plan_date, plan = read_plan()
    state = load_state()

    syms = sorted({str(p["Symbol"]) for p in plan}
                  | set(state["positions"])
                  | {o["Symbol"] for o in state["pending"]})
    frames = fetch(syms)
    all_dates = sorted({d for df in frames.values() for d in df.index})
    if BENCH not in frames or not all_dates:
        log.error("Benchmark ya price data nahi mila. State change nahi hua.")
        return 0

    state, closed, equity = simulate(state, frames, all_dates, plan, plan_date)
    state["closed"].extend(closed)
    state["equity"].extend(equity)
    save_state(state)
    write_outputs(state)
    log.info("Paper trader: last bar %s, equity ₹%.0f, closed this run %d, open %d",
             state["last_bar"], state["equity"][-1]["equity"], len(closed), len(state["positions"]))
    return 0


# ============================== self-test (no network) ==============================

def _frame(rows):
    return pd.DataFrame(rows, columns=["d", "Open", "High", "Low", "Close", "ATR14"]).set_index("d")


def _bench(dates):
    return _frame([(d, 100.0, 101.0, 99.0, 100.0, 0.0) for d in dates])


def run_selftest():
    results = []

    def check(name, cond):
        results.append(bool(cond))
        print(("PASS " if cond else "FAIL ") + name)

    dates = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07", "2026-12-08"]
    plan = [{"Symbol": "AAA", "Buy_at": 100.0, "Stop": 96.0, "ATR14": 2.0, "Qty": 10}]

    def fresh(last):
        s = new_state()
        s["last_bar"], s["start_date"] = last, last
        return s

    def two_runs(bars, run2_bars_extra=None, cash=None):
        """Run 1 ends at 2026-12-02 and places the order. Run 2 replays the later bars."""
        frames = {"AAA": _frame(bars), BENCH: _bench(dates)}
        st = fresh("2026-12-01")
        if cash is not None:
            st["cash"] = cash
        st, _, _ = simulate(st, frames, dates[:2], plan, "2026-12-02")
        st, closed, eq = simulate(st, frames, dates, [], "2026-12-08")
        return st, closed, eq

    base_bars = [
        ("2026-12-01", 99, 99.5, 98, 99, 2),
        ("2026-12-02", 99, 101, 98.5, 100.5, 2),
        ("2026-12-03", 99.5, 101, 99, 100.8, 2),   # buy-stop at 100 fills
        ("2026-12-04", 101.2, 103, 100.5, 102.5, 2),
        ("2026-12-07", 98.5, 99.2, 98, 98.8, 2),   # gaps below trailing stop (99)
        ("2026-12-08", 99, 100, 98.5, 99.5, 2),
    ]

    # 1. entry on next session, trailing stop, gap-down stop-out
    st, closed, _ = two_runs(base_bars)
    check("1a. one closed trade", len(closed) == 1)
    if closed:
        t = closed[0]
        check("1b. entry at buy-stop 100 on 2026-12-03", t["EntryDate"] == "2026-12-03" and abs(t["EntryPx"] - 100.0) < 1e-6)
        check("1c. gap stop exit at open 98.5", abs(t["ExitPx"] - 98.5) < 1e-6 and t["ExitReason"] == "STOP (gap)")
        check("1d. P&L with 0.25% cost each side (about -19.96)", abs(t["PnL_INR"] - (-19.96)) < 0.05)
    check("1e. no open positions and no pending orders after exit", not st["positions"] and not st["pending"])

    # 2. gap above the guard (open > Buy_at x 1.01): no entry
    gap_bars = [b if b[0] != "2026-12-03" else ("2026-12-03", 102, 103, 101.5, 102.5, 2) for b in base_bars]
    st, closed, _ = two_runs(gap_bars)
    check("2. gap-up above 1% guard -> no entry", not closed and not st["positions"])

    # 3. intraday stop (open above stop, low below): exit at the stop level, not the low
    intraday = [
        ("2026-12-01", 99, 99.5, 98, 99, 2),
        ("2026-12-02", 99, 101, 98.5, 100.5, 2),
        ("2026-12-03", 99.5, 101, 99, 100.8, 2),
        ("2026-12-04", 100, 100.5, 96.5, 97, 2),   # stop after 12-03 EOD = 100.8 - 4 = 96.8
        ("2026-12-07", 97, 98, 96, 97.5, 2),
        ("2026-12-08", 97, 98, 96, 97.5, 2),
    ]
    st, closed, _ = two_runs(intraday)
    check("3. intraday stop exits at stop 96.8", len(closed) == 1 and abs(closed[0]["ExitPx"] - 96.8) < 1e-6)

    # 4. order valid for one session only: no fill on the later bar
    late = [
        ("2026-12-01", 99, 99.5, 98, 99, 2),
        ("2026-12-02", 99, 101, 98.5, 100.5, 2),
        ("2026-12-03", 99, 99.5, 98, 99, 2),       # no trigger; order expires
        ("2026-12-04", 100, 101.5, 99.5, 101, 2),  # would trigger, but order is gone
        ("2026-12-07", 101, 102, 100, 101, 2),
        ("2026-12-08", 101, 102, 100, 101, 2),
    ]
    st, closed, _ = two_runs(late)
    check("4. order expires after one session", not closed and not st["positions"])

    # 5. cash limit: qty is cut to what cash can pay for
    st, _, _ = two_runs(base_bars, cash=500.0)
    st2 = fresh("2026-12-01"); st2["cash"] = 500.0
    frames = {"AAA": _frame(base_bars), BENCH: _bench(dates)}
    st2, _, _ = simulate(st2, frames, dates[:2], plan, "2026-12-02")
    st2, closed2, _ = simulate(st2, frames, dates[:3], [], "2026-12-03")
    check("5. qty limited by cash (500 / 100.25 = 4)", len(closed2) == 0 and st2["positions"].get("AAA", {}).get("qty") == 4)

    # 6. idempotent: replaying the same bars changes nothing
    st, closed, eq = two_runs(base_bars)
    before = json.dumps(st, sort_keys=True)
    frames = {"AAA": _frame(base_bars), BENCH: _bench(dates)}
    st, closed_again, eq_again = simulate(st, frames, dates, [], "2026-12-08")
    check("6. re-run on same bars: no new trades or equity rows", not closed_again and not eq_again
          and json.dumps(st, sort_keys=True) == before)

    # 7. first run starts from the latest bar and does not replay history
    frames = {"AAA": _frame(base_bars), BENCH: _bench(dates)}
    st = new_state()
    st, closed, eq = simulate(st, frames, dates, plan, "2026-12-08")
    check("7. first run: start at last bar, no replay, orders for next session",
          st["start_date"] == "2026-12-08" and not closed and len(eq) == 1 and len(st["pending"]) == 1)

    # 8. report builds from a state with trades and open positions
    text = build_report(st)
    check("8. report renders", "Paper Trading" in text and "Summary" in text)

    print(f"\n{sum(results)}/{len(results)} checks passed")
    if not all(results):
        sys.exit(1)
    print("paper_trader self-test PASSED")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        run_selftest()
    else:
        sys.exit(main())
