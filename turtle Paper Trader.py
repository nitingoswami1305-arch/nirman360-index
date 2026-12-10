#!/usr/bin/env python3
"""
NIRMAN 360 — Turtle v2 Paper Trader (S14 Champion: 50D High / 20D Low)
Independent forward test with its own virtual ₹1,00,000 capital.
Never touches existing paper_trader.py or reports/paper_trading.md.

Rules (Exact Match to Tournament Winner S14):
  - Capital: ₹1,00,000 · Max 5 Positions · 20% Weight per Stock · 0.25% Cost/Side
  - Entry: Fresh 50D-High breakout queued by turtle_scanner.py -> enters at next session Open
           (skipped if Open > SignalClose * 1.02 to avoid chasing big gaps)
  - Exit: If EOD Close < Previous 20-Day Low -> exits on next session Open
  - Idempotent: re-running on the same bar changes nothing.

Outputs:
  - data/turtle_paper_state.json
  - data/turtle_paper_trades.csv
  - data/turtle_paper_equity.csv
  - reports/turtle_paper_trading.md
"""

import json
import logging
import math
import os
import sys
import tempfile
import time
from datetime import date

import pandas as pd

try:
    import yfinance as yf
except ImportError:
    yf = None

PLAN_FILE = "data/turtle_trade_plan.csv"
PLAN_META_FILE = "data/turtle_trade_plan_meta.json"
STATE_FILE = "data/turtle_paper_state.json"
TRADES_FILE = "data/turtle_paper_trades.csv"
EQUITY_FILE = "data/turtle_paper_equity.csv"
REPORT_FILE = "reports/turtle_paper_trading.md"

BENCH = "^CRSLDX"
START_CAPITAL = 100_000.0
COST = 0.0025
MAX_POSITIONS = 5
WEIGHT_PCT = 1.0 / MAX_POSITIONS  # 20% per stock
GAP_GUARD = 0.02                  # skip entry if next open > signal close + 2%
PERIOD = "6mo"
MIN_TRADES_FOR_READ = 20

TRADE_COLS = ["Symbol", "EntryDate", "EntryPx", "ExitDate", "ExitPx", "Qty",
              "PnL_INR", "Return_pct", "HoldDays", "ExitReason"]
EQUITY_COLS = ["date", "cash", "open_value", "equity", "bench_close"]

log = logging.getLogger("turtle_paper")


def new_state():
    return {
        "start_date": None, "last_bar": None, "cash": START_CAPITAL,
        "positions": {}, "pending_buys": [], "pending_sells": [],
        "closed": [], "equity": [],
    }


def bar(frames, sym, d):
    df = frames.get(sym)
    if df is None or d not in df.index:
        return None
    return df.loc[d]


def low20_prev(df, d):
    if df is None or d not in df.index:
        return None
    loc = df.index.get_loc(d)
    if isinstance(loc, slice):
        loc = loc.start
    if loc < 20:
        return None
    val = float(df["Low"].iloc[loc - 20:loc].min())
    return None if math.isnan(val) else val


def close_position(state, sym, d, px, why):
    pos = state["positions"].pop(sym)
    proceeds = pos["qty"] * px * (1.0 - COST)
    state["cash"] += proceeds
    pnl = proceeds - pos["entry_cost"]
    return {
        "Symbol": sym,
        "EntryDate": pos["entry_date"],
        "EntryPx": round(pos["entry_px"], 2),
        "ExitDate": d,
        "ExitPx": round(px, 2),
        "Qty": pos["qty"],
        "PnL_INR": round(pnl, 2),
        "Return_pct": round(pnl / pos["entry_cost"] * 100.0, 2),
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
    return {
        "date": d,
        "cash": round(state["cash"], 2),
        "open_value": round(open_value, 2),
        "equity": round(state["cash"] + open_value, 2),
        "bench_close": round(float(bb["Close"]), 2) if bb is not None else None,
    }


def step_day(state, frames, d):
    # 1. Execute pending sells at today's Open
    for sym in list(state["pending_sells"]):
        if sym in state["positions"]:
            b = bar(frames, sym, d)
            if b is not None:
                px = float(b["Open"])
                state["closed"].append(close_position(state, sym, d, px, "20D_LOW"))
                state["pending_sells"].remove(sym)

    # 2. Execute pending buys from previous session plan at today's Open
    cur_eq = state["cash"] + sum(
        pos["qty"] * (float(bar(frames, s, d)["Open"]) if bar(frames, s, d) is not None else pos["last_close"])
        for s, pos in state["positions"].items()
    )
    remaining_orders = []
    for od in state["pending_buys"]:
        # Orders are valid for the session immediately following plan_date
        if od["plan_date"] >= d:
            remaining_orders.append(od)
            continue
        if len(state["positions"]) >= MAX_POSITIONS:
            continue
        sym = od["Symbol"]
        if sym in state["positions"]:
            continue
        b = bar(frames, sym, d)
        if b is None:
            continue
        op = float(b["Open"])
        sig_c = float(od["SignalClose"])
        if op <= 0 or (sig_c > 0 and op > sig_c * (1.0 + GAP_GUARD)):
            continue
        alloc = cur_eq * WEIGHT_PCT
        qty = min(int(alloc // (op * (1.0 + COST))), int(state["cash"] // (op * (1.0 + COST))))
        if qty <= 0:
            continue
        cost_total = qty * op * (1.0 + COST)
        state["cash"] -= cost_total
        l20 = low20_prev(frames.get(sym), d) or float(od["Low20_Stop"])
        state["positions"][sym] = {
            "entry_date": d,
            "entry_px": op,
            "entry_cost": cost_total,
            "qty": qty,
            "stop": round(l20, 2),
            "last_close": float(b["Close"]),
        }
    state["pending_buys"] = remaining_orders

    # 3. EOD mark-to-market & 20-Day Low exit check (triggers exit at NEXT Open)
    for sym, pos in state["positions"].items():
        b = bar(frames, sym, d)
        if b is None:
            continue
        cl = float(b["Close"])
        pos["last_close"] = cl
        l20 = low20_prev(frames.get(sym), d)
        if l20 is not None:
            pos["stop"] = round(l20, 2)
            if cl < l20 and sym not in state["pending_sells"]:
                state["pending_sells"].append(sym)

    if state["start_date"] is None:
        state["start_date"] = d
    state["last_bar"] = d
    state["equity"] = [e for e in state["equity"] if e["date"] != d]
    state["equity"].append(snapshot(state, frames, d))


def download_single(sym):
    for attempt in range(4):
        try:
            frame = yf.Ticker(sym).history(period=PERIOD, interval="1d", auto_adjust=True)
            if frame is not None and not getattr(frame, "empty", True):
                df = frame[["Open", "High", "Low", "Close"]].astype(float).dropna(subset=["Close"])
                if getattr(df.index, "tz", None) is not None:
                    df.index = df.index.tz_localize(None)
                df.index = [str(ts.date()) for ts in df.index]
                return df
        except Exception as exc:
            log.warning("Download %s attempt %d fail: %s", sym, attempt + 1, exc)
        time.sleep(1.5 * (attempt + 1))
    return None


def write_report(state):
    eq_list = state["equity"]
    eq_now = eq_list[-1]["equity"] if eq_list else START_CAPITAL
    ret_pct = (eq_now / START_CAPITAL - 1.0) * 100.0

    # Benchmark return since start
    b_ret_str = "—"
    if eq_list and eq_list[0].get("bench_close") and eq_list[-1].get("bench_close"):
        b_ret = (eq_list[-1]["bench_close"] / eq_list[0]["bench_close"] - 1.0) * 100.0
        b_ret_str = f"{b_ret:+.2f}%"

    # Max DD
    peak = START_CAPITAL
    max_dd = 0.0
    for e in eq_list:
        if e["equity"] > peak:
            peak = e["equity"]
        dd = (e["equity"] / peak - 1.0) * 100.0
        if dd < max_dd:
            max_dd = dd

    closed = state["closed"]
    n_cl = len(closed)
    wins = [t for t in closed if t["Return_pct"] > 0]
    losses = [t for t in closed if t["Return_pct"] <= 0]
    wr_str = f"{len(wins) / n_cl * 100.0:.1f}%" if n_cl else "—"
    aw_str = f"{sum(t['Return_pct'] for t in wins) / len(wins):+.2f}%" if wins else "—"
    al_str = f"{sum(t['Return_pct'] for t in losses) / len(losses):+.2f}%" if losses else "—"
    gw = sum(t["PnL_INR"] for t in wins)
    gl = abs(sum(t["PnL_INR"] for t in losses))
    pf_str = f"{gw / gl:.2f}" if (n_cl and gl > 0) else ("∞" if gw > 0 else "—")

    lines = [
        "# NIRMAN 360 — Turtle v2 Paper Trading (S14 Champion: 50D High / 20D Low)",
        f"Start: {state['start_date'] or '—'} · Last bar: {state['last_bar'] or '—'} · Paper capital: ₹1,00,000 (no real money)",
        "",
    ]
    if n_cl < MIN_TRADES_FOR_READ:
        lines.append(
            f"⚠️ Sample chhota hai ({n_cl} closed trades). Ye ek live forward test hai (alag ₹1,00,000 virtual capital). "
            f"Kam se kam {MIN_TRADES_FOR_READ}+ trades ke baad real pattern dekhna."
        )
        lines.append("")

    lines += [
        "## 1. Summary",
        "| Metric | Value |",
        "|---|---|",
        f"| Equity now | **₹{eq_now:,.0f}** |",
        f"| Return since start | **{ret_pct:+.2f}%** |",
        f"| Nifty 500 (same period) | {b_ret_str} |",
        f"| Max drawdown (paper equity) | {max_dd:.2f}% |",
        f"| Closed trades | {n_cl} |",
        f"| Win rate | {wr_str} |",
        f"| Avg win / avg loss | {aw_str} / {al_str} |",
        f"| Profit factor | {pf_str} |",
        f"| Open positions | {len(state['positions'])} / {MAX_POSITIONS} |",
        "",
        "## 2. Open positions",
    ]
    if not state["positions"]:
        lines.append("_Abhi koi open position nahi hai._")
    else:
        lines += [
            "| Symbol | Entry date | Entry ₹ | Qty | 20D Low Stop ₹ | Last close ₹ | Unrealised | Status |",
            "|---|---|---:|---:|---:|---:|---:|---|",
        ]
        for sym in sorted(state["positions"].keys()):
            p = state["positions"][sym]
            unr = (p["last_close"] / p["entry_px"] - 1.0) * 100.0
            st = "EXIT NEXT OPEN" if sym in state["pending_sells"] else "HOLD"
            lines.append(
                f"| {sym} | {p['entry_date']} | {p['entry_px']:.2f} | {p['qty']} | "
                f"{p['stop']:.2f} | {p['last_close']:.2f} | {unr:+.2f}% | {st} |"
            )

    lines += ["", "## 3. Queued entries for next session (Max 5 Total Positions)"]
    if not state["pending_buys"]:
        lines.append("_Koi naya 50D-High breakout queued nahi._")
    else:
        lines += [
            "| Symbol | Signal Close ₹ | 20D Low Stop ₹ | Qty (20%) |",
            "|---|---:|---:|---:|",
        ]
        for od in state["pending_buys"][:10]:
            lines.append(f"| {od['Symbol']} | {od['SignalClose']:.2f} | {od['Low20_Stop']:.2f} | {od['Qty']} |")
        lines.append("_Next open par fill hoga (agar open signal close se 2% se zyada gap-up na ho)._")

    lines += ["", "## 4. Last 10 closed trades"]
    if not closed:
        lines.append("_Abhi koi trade band nahi hua._")
    else:
        lines += [
            "| Symbol | Entry | Entry ₹ | Exit | Exit ₹ | Qty | P&L ₹ | Return | Days | Reason |",
            "|---|---|---:|---|---:|---:|---:|---:|---:|---|",
        ]
        for t in reversed(closed[-10:]):
            lines.append(
                f"| {t['Symbol']} | {t['EntryDate']} | {t['EntryPx']:.2f} | {t['ExitDate']} | "
                f"{t['ExitPx']:.2f} | {t['Qty']} | {t['PnL_INR']:+,.0f} | {t['Return_pct']:+.2f}% | "
                f"{t['HoldDays']} | {t['ExitReason']} |"
            )

    lines += [
        "",
        "## 5. Rules used (S14 Champion — Independent Set)",
        f"- **Entry:** Fresh 50-Day High breakout (`turtle_scanner.py`) -> enters at next session Open (skipped if >{GAP_GUARD*100:.0f}% gap-up).",
        "- **Exit:** EOD Close < Previous 20-Day Low -> exits at next session Open.",
        f"- **Sizing:** Max {MAX_POSITIONS} positions · 20% equal weight each · 0.25% cost/slippage per side.",
        "- _Paper trading hai, asli paisa nahi. Investment advice nahi._",
    ]
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def run_selftest():
    dates = [f"2026-01-{d:02d}" for d in range(1, 26)]
    df = pd.DataFrame({
        "Open": [100.0] * 20 + [102.0, 105.0, 108.0, 95.0, 94.0],
        "High": [102.0] * 20 + [105.0, 108.0, 110.0, 98.0, 96.0],
        "Low":  [99.0]  * 20 + [101.0, 104.0, 106.0, 94.0, 93.0],
        "Close":[101.0] * 20 + [104.0, 107.0, 109.0, 95.0, 94.0],
    }, index=dates)
    frames = {"TEST": df, BENCH: df}
    st = new_state()
    st["pending_buys"] = [{"Symbol": "TEST", "plan_date": dates[19], "SignalClose": 101.0, "Low20_Stop": 99.0, "Qty": 190}]
    step_day(st, frames, dates[20])  # enters at 102.0
    assert "TEST" in st["positions"], "Should enter on next open"
    step_day(st, frames, dates[21])
    step_day(st, frames, dates[22])
    step_day(st, frames, dates[23])  # Close 95 < 20D Low 99 -> queues sell
    assert "TEST" in st["pending_sells"], "Should queue sell when close < 20D low"
    step_day(st, frames, dates[24])  # exits at 94.0
    assert "TEST" not in st["positions"] and len(st["closed"]) == 1, "Should close at next open"
    assert st["closed"][0]["ExitReason"] == "20D_LOW"
    print("turtle_paper_trader selftest PASSED")


def main():
    if "--selftest" in sys.argv:
        run_selftest()
        return

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if yf is None:
        raise SystemExit("yfinance not installed")
    try:
        yf.set_tz_cache_location(tempfile.mkdtemp(prefix="yf_tpaper_"))
    except Exception:
        pass

    state = new_state()
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            state = json.load(f)

    plan_date = None
    plan_rows = []
    if os.path.exists(PLAN_META_FILE):
        with open(PLAN_META_FILE, "r", encoding="utf-8") as f:
            plan_date = json.load(f).get("plan_date")
    if os.path.exists(PLAN_FILE):
        pdf = pd.read_csv(PLAN_FILE)
        for _, r in pdf.iterrows():
            plan_rows.append({
                "Symbol": str(r["Symbol"]),
                "plan_date": plan_date or "",
                "SignalClose": float(r["SignalClose"]),
                "Low20_Stop": float(r["Low20_Stop"]),
                "Qty": int(r["Qty"]),
            })

    needed = set(state["positions"].keys()) | {o["Symbol"] for o in state["pending_buys"]} | {o["Symbol"] for o in plan_rows}
    frames = {}
    bench_df = download_single(BENCH)
    if bench_df is None or bench_df.empty:
        raise SystemExit("Benchmark download failed.")
    frames[BENCH] = bench_df
    all_dates = list(bench_df.index)

    for sym in sorted(needed):
        df = download_single(sym + ".NS")
        if df is not None:
            frames[sym] = df

    last_bar = state["last_bar"]
    if last_bar is None:
        # First run: anchor on latest bar (no backfill) and queue today's plan for next session
        d_today = plan_date if (plan_date in all_dates) else all_dates[-1]
        state["start_date"] = d_today
        state["last_bar"] = d_today
        state["equity"] = [snapshot(state, frames, d_today)]
    else:
        for d in all_dates:
            if d > last_bar:
                step_day(state, frames, d)

    # Queue today's scanner plan for next session (if plan_date >= last_bar)
    if plan_date and state["last_bar"] and plan_date >= state["last_bar"]:
        state["pending_buys"] = [o for o in plan_rows if o["Symbol"] not in state["positions"]]

    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    pd.DataFrame(state["closed"], columns=TRADE_COLS).to_csv(TRADES_FILE, index=False)
    pd.DataFrame(state["equity"], columns=EQUITY_COLS).to_csv(EQUITY_FILE, index=False)
    write_report(state)
    log.info("Turtle paper trader updated through %s -> %s", state["last_bar"], REPORT_FILE)


if __name__ == "__main__":
    main()
