#!/usr/bin/env python3
"""
NIRMAN 360 — Turtle v2 Stock Scanner (S14 Champion: 50D High Entry / 20D Low Exit)
Completely separate from scanner.py — never touches existing scanner or paper trade files.

Rules (Matched to Tournament #1 Winner S14: +39.78% CAGR, PF 2.49, Calmar 1.35):
  - Universe: NSE Nifty 500 (universe/nifty500.csv)
  - Hard Gates: Close > SMA200, 20d Avg Turnover >= ₹10 Cr, Market Crash Cap OFF
  - Signal: Close > Previous 50-Day High (fresh Turtle breakout)
  - Ranking: Volatility-Adjusted 6M+12M Momentum (MomScore), tie-break RS63
  - Sizing: Max 5 Positions x 20% Equal Weight (₹1,00,000 capital)
  - Exit Stop: 20-Day Low (updated daily)

Outputs:
  - reports/turtle_top_stocks.md
  - data/turtle_trade_plan.csv
  - data/turtle_trade_plan_meta.json
"""

import json
import logging
import math
import os
import tempfile
import time
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import requests
import yfinance as yf

# ============================== CONFIG ==============================
UNIVERSE_FILE = "universe/nifty500.csv"
NSE_N500_URL = "https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv"
REPORT_FILE = "reports/turtle_top_stocks.md"
PLAN_CSV = "data/turtle_trade_plan.csv"
PLAN_META = "data/turtle_trade_plan_meta.json"

IST = timezone(timedelta(hours=5, minutes=30))
PERIOD = "18mo"
BATCH_SIZE = 80
CAPITAL = 100_000.0
MAX_POSITIONS = 5
WEIGHT_PCT = 1.0 / MAX_POSITIONS   # 20% per stock
MIN_TURNOVER_CR = 10.0

RS_BENCH = "^CRSLDX"
CRASH_INDEX = "^NSEI"

log = logging.getLogger("turtle_scanner")


def load_universe():
    if not os.path.exists(UNIVERSE_FILE):
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36",
            "Referer": "https://www.nseindia.com/",
        }
        r = requests.get(NSE_N500_URL, headers=headers, timeout=25)
        if r.status_code != 200 or "Symbol" not in r.text:
            raise SystemExit(f"NSE Nifty 500 list download failed (HTTP {r.status_code}).")
        os.makedirs(os.path.dirname(UNIVERSE_FILE), exist_ok=True)
        with open(UNIVERSE_FILE, "w", encoding="utf-8") as f:
            f.write(r.text)
    df = pd.read_csv(UNIVERSE_FILE)
    syms = df["Symbol"].dropna().astype(str).str.strip().str.upper()
    return [s for s in dict.fromkeys(syms) if s and s != "NAN"]


def _clean_ohlcv(frame):
    df = frame[["Open", "High", "Low", "Close", "Volume"]].astype(float).dropna(subset=["Close"])
    if len(df) < 260:
        return None
    df["Open"] = df["Open"].fillna(df["Close"])
    df["High"] = df["High"].fillna(df["Close"])
    df["Low"] = df["Low"].fillna(df["Close"])
    df["Volume"] = df["Volume"].fillna(0.0)
    if getattr(df.index, "tz", None) is not None:
        df.index = df.index.tz_localize(None)
    return df


def download_single(sym):
    for attempt in range(4):
        try:
            frame = yf.Ticker(sym).history(period=PERIOD, interval="1d", auto_adjust=True)
            if frame is not None and not getattr(frame, "empty", True):
                cleaned = _clean_ohlcv(frame)
                if cleaned is not None:
                    return cleaned
        except Exception as exc:
            log.warning("Single download %s attempt %d fail: %s", sym, attempt + 1, exc)
        time.sleep(2.0 * (attempt + 1))
    return None


def download_all(ysyms):
    got = {}
    if len(ysyms) <= 5:
        for s in ysyms:
            df = download_single(s)
            if df is not None:
                got[s] = df
            time.sleep(0.5)
        return got

    for i in range(0, len(ysyms), BATCH_SIZE):
        chunk = ysyms[i:i + BATCH_SIZE]
        raw = None
        for attempt in range(3):
            try:
                raw = yf.download(
                    chunk, period=PERIOD, interval="1d", group_by="ticker",
                    auto_adjust=True, progress=False, threads=False,
                )
                if raw is not None and not getattr(raw, "empty", True):
                    break
            except Exception as exc:
                log.warning("Batch attempt %d fail: %s", attempt + 1, exc)
            time.sleep(2.0 * (attempt + 1))
        if raw is None or getattr(raw, "empty", True):
            continue
        for s in chunk:
            try:
                frame = raw[s] if isinstance(raw.columns, pd.MultiIndex) else raw
                cleaned = _clean_ohlcv(frame)
                if cleaned is not None:
                    got[s] = cleaned
            except Exception:
                continue
        time.sleep(1.0)
    return got


def evaluate_stock(sym, df, bench_close):
    c, h, l, v = df["Close"], df["High"], df["Low"], df["Volume"]
    b = bench_close.reindex(c.index).ffill().bfill()

    s200 = c.rolling(200).mean().iloc[-1]
    t_cr = (c * v).rolling(20).mean().iloc[-1] / 1e7
    close_now = float(c.iloc[-1])

    if math.isnan(s200) or math.isnan(t_cr) or close_now <= s200 or t_cr < MIN_TURNOVER_CR:
        return None

    h50_prev = float(h.shift(1).rolling(50).max().iloc[-1])
    l20_now = float(l.rolling(20).min().iloc[-1])
    if math.isnan(h50_prev) or math.isnan(l20_now) or h50_prev <= 0:
        return None

    is_breakout = close_now > h50_prev
    dist_h50_pct = (close_now / h50_prev - 1.0) * 100.0

    log_ret = np.log(c / c.shift(1))
    ann_vol = float(log_ret.rolling(252).std().iloc[-1] * math.sqrt(252))
    ret_6m = float(c.iloc[-1] / c.iloc[-127] - 1.0) if len(c) >= 127 else float("nan")
    ret_12m = float(c.iloc[-1] / c.iloc[-253] - 1.0) if len(c) >= 253 else float("nan")
    mom_score = (0.5 * ret_6m + 0.5 * ret_12m) / ann_vol if (ann_vol and ann_vol > 0 and not math.isnan(ret_12m)) else -999.0
    rs63 = float((c.iloc[-1] / c.iloc[-64] - b.iloc[-1] / b.iloc[-64]) * 100.0) if len(c) >= 64 else -999.0

    qty = int((CAPITAL * WEIGHT_PCT) // close_now)
    stop_pct = (1.0 - l20_now / close_now) * 100.0

    return {
        "Symbol": sym,
        "Close": round(close_now, 2),
        "High50_Prev": round(h50_prev, 2),
        "Low20_Stop": round(l20_now, 2),
        "Stop_Pct": round(stop_pct, 2),
        "Dist_H50_Pct": round(dist_h50_pct, 2),
        "MomScore": round(mom_score, 3),
        "RS63": round(rs63, 2),
        "Turnover_Cr": round(float(t_cr), 1),
        "Qty": qty,
        "IsBreakout": is_breakout,
    }


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    now = datetime.now(IST)
    try:
        yf.set_tz_cache_location(tempfile.mkdtemp(prefix="yf_turtle_"))
    except Exception:
        pass
    log.info("NIRMAN 360 Turtle Scanner (S14) starting...")

    universe = load_universe()
    bench_data = download_all([RS_BENCH, CRASH_INDEX])
    if RS_BENCH not in bench_data or CRASH_INDEX not in bench_data:
        raise SystemExit("Benchmark download failed.")

    rs_df = bench_data[RS_BENCH]
    idx_df = bench_data[CRASH_INDEX]
    last_bar_date = str(rs_df.index[-1].date())

    n50_c = idx_df["Close"]
    n50_s200 = float(n50_c.rolling(200).mean().iloc[-1])
    n50_dd = float(n50_c.iloc[-1] / n50_c.rolling(252).max().iloc[-1] - 1.0)
    crash_on = (float(n50_c.iloc[-1]) < n50_s200) and (n50_dd <= -0.10)

    ysyms = [s + ".NS" for s in universe]
    raw_stocks = download_all(ysyms)
    log.info("Downloaded %d / %d stocks", len(raw_stocks), len(universe))

    breakouts = []
    near_watch = []
    for sym in universe:
        df = raw_stocks.get(sym + ".NS")
        if df is None:
            continue
        res = evaluate_stock(sym, df, rs_df["Close"])
        if res is None:
            continue
        if res["IsBreakout"]:
            breakouts.append(res)
        elif -3.0 <= res["Dist_H50_Pct"] <= 0.0:
            near_watch.append(res)

    breakouts.sort(key=lambda x: (-x["MomScore"], -x["RS63"], x["Symbol"]))
    near_watch.sort(key=lambda x: (-x["MomScore"], -x["RS63"], x["Symbol"]))

    plan_rows = [] if crash_on else [r for r in breakouts if r["Qty"] > 0][:15]

    os.makedirs(os.path.dirname(PLAN_CSV), exist_ok=True)
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)

    plan_cols = ["Symbol", "SignalClose", "Low20_Stop", "MomScore", "RS63", "Qty"]
    pd.DataFrame([
        {
            "Symbol": r["Symbol"],
            "SignalClose": r["Close"],
            "Low20_Stop": r["Low20_Stop"],
            "MomScore": r["MomScore"],
            "RS63": r["RS63"],
            "Qty": r["Qty"],
        }
        for r in plan_rows
    ], columns=plan_cols).to_csv(PLAN_CSV, index=False)

    with open(PLAN_META, "w", encoding="utf-8") as f:
        json.dump({
            "plan_date": last_bar_date,
            "run_ist": f"{now:%Y-%m-%d %H:%M IST}",
            "crash_cap_on": crash_on,
            "nifty50_close": round(float(n50_c.iloc[-1]), 2),
            "nifty50_sma200": round(n50_s200, 2),
            "breakout_count": len(breakouts),
        }, f, indent=2)

    lines = [
        "# NIRMAN 360 — Turtle v2 Scanner (S14 Champion: 50D High / 20D Low)",
        f"**Run:** {now:%d %b %Y, %H:%M IST} · **Market Bar:** {last_bar_date} · **Crash Cap:** {'ON (NO NEW BUYS)' if crash_on else 'OFF'}  ",
        f"**Rules:** Close > SMA200 · 20d Turnover ≥ ₹{MIN_TURNOVER_CR:.0f} Cr · Fresh 50-Day High Breakout · Ranked by 6M+12M Vol-Adj Momentum · Max {MAX_POSITIONS} Positions (20% each)",
        "",
        f"## 1. Fresh 50-Day High Breakouts ({len(breakouts)} found — Top 15 Queued)",
    ]
    if crash_on:
        lines.append("⚠️ **Market Crash Cap ON** (Nifty 50 < SMA200 aur 52W High se ≥10% neeche) — naye orders paused hain.")
    elif not plan_rows:
        lines.append("_Aaj koi naya 50-Day High breakout nahi mila._")
    else:
        lines += [
            "| Rank | Symbol | Close ₹ | 50D High ₹ | 20D Low Stop ₹ | Stop % | MomScore | RS63 % | Qty (₹20k) |",
            "|---:|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for idx, r in enumerate(plan_rows, 1):
            lines.append(
                f"| {idx} | **{r['Symbol']}** | {r['Close']:.2f} | {r['High50_Prev']:.2f} | "
                f"{r['Low20_Stop']:.2f} | -{r['Stop_Pct']:.1f}% | {r['MomScore']:.2f} | "
                f"{r['RS63']:+.1f}% | {r['Qty']} |"
            )

    lines += [
        "",
        f"## 2. Watchlist — 50-Day High ke 3% Kareeb (Top 10)",
    ]
    if near_watch:
        lines += [
            "| Symbol | Close ₹ | 50D High ₹ | Distance | MomScore | RS63 % |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for r in near_watch[:10]:
            lines.append(
                f"| {r['Symbol']} | {r['Close']:.2f} | {r['High50_Prev']:.2f} | "
                f"{r['Dist_H50_Pct']:+.2f}% | {r['MomScore']:.2f} | {r['RS63']:+.1f}% |"
            )
    else:
        lines.append("_Koi stock 3% range mein nahi._")

    lines += [
        "",
        "_Disclaimer: Yeh ek personal analytical scanner hai, SEBI-registered investment advice nahi._",
    ]
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    log.info("Turtle scan complete: %d breakouts, %d queued -> %s", len(breakouts), len(plan_rows), REPORT_FILE)


if __name__ == "__main__":
    main()
