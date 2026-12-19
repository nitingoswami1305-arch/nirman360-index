#!/usr/bin/env python3
"""
NIRMAN 360 — Automatic Stock Scanner (v1.4)
Changes in v1.4:
  - Added Martin Luk Fast Mover Tag: ADR_20% (>= 4.0%) & Ret_3M% (>= 20.0%) as a non-blocking tag/column.
  - Shown in Watchlist, Auto Trade Plan, and data/stock_scanner.csv.
  - Does NOT alter v1.3 scoring, P4 rules, budget caps, or paper_trader.py compatibility.
Kept from v1.3:
  1. Buy-at price is the trigger you actually buy at (Breakout: close +1.5%, Range: 20-day high).
  2. Stop-loss = buy-at − 2×ATR14, the same rule the backtest uses.
  3. Plan skips are listed with a reason.
  4. Writes data/trade_plan.csv, which paper_trader.py reads.
Outputs: reports/top_stocks.md, data/stock_scanner.csv, data/trade_plan.csv
"""

import json
import logging
import math
import os
import time
from collections import Counter
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import requests
import yfinance as yf

# ============================== CONFIG ==============================
UNIVERSE_FILE = "universe/nifty500.csv"
NSE_N500_URL = "https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv"
REPORT_FILE = "reports/top_stocks.md"
CSV_FILE = "data/stock_scanner.csv"
PLAN_FILE = "data/trade_plan.csv"
PLAN_META_FILE = "data/trade_plan_meta.json"

IST = timezone(timedelta(hours=5, minutes=30))
PERIOD = "2y"
BATCH_SIZE = 80
MIN_COVERAGE = 0.80

RS_BENCH = "^CRSLDX"
CRASH_INDEX = "^NSEI"
CRASH_DRAWDOWN = -0.10

MIN_SESSIONS = 252
W52 = 252
MIN_TURNOVER_CR = 10.0
CAPITAL = 100_000         # ₹1 lakh total portfolio budget
RISK_PCT = 0.01           # 1% max risk per trade
MAX_STOCK_PCT = 0.10      # 10% max capital per single stock (₹10,000)
MAX_PER_SECTOR = 2        # Max 2 stocks per sector (<= 20% sector cap, strictly under 25% rule)
MAX_P4_MISSING = 1        # >= 2 missing fundamental fields -> excluded from Watchlist/Trade Plan

N_FUNDAMENTAL = 40
TOP_TRADE = 10            # Max 10 stocks x 10% = ₹1,00,000 budget
BAND_A, BAND_B = 80, 65

# Fast Mover Tag Thresholds (Martin Luk Momentum Overlay)
FAST_MOVER_ADR = 4.0      # 20-day Average Daily Range >= 4.0%
FAST_MOVER_RET3M = 20.0   # 3-Month (63d) Return >= 20.0%

COLS = [
    "Rank", "Symbol", "Sector", "Status", "Band", "Setup", "Momentum_Tag",
    "Final", "Stage1",
    "P1", "P2", "P3", "P4", "P5",
    "Close", "H20", "Turnover_Cr", "SMA200", "Dist52W_pct",
    "ADR_20%", "Ret_3M%",
    "P1_MA", "P1_Struct", "P1_52W",
    "RS21", "RS63", "RS126",
    "UpDown20", "VolInterest", "P3a", "P3b",
    "ATR14", "ATR_pct", "Falls10",
    "P4_rev", "P4_eg", "P4_roe", "P4_de", "P4_val", "P4_missing",
    "Reason", "DataDate",
]

log = logging.getLogger("scanner")


def sma(s, n):
    return s.rolling(n).mean()


def ret(s, n):
    return float(s.iloc[-1] / s.iloc[-1 - n] - 1.0)


def atr14(df):
    prev = df["Close"].shift(1)
    tr = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - prev).abs(),
        (df["Low"] - prev).abs(),
    ], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()


def _num(x):
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) else f


def _bin(x, cuts):
    for lo, pts in cuts:
        if x >= lo:
            return pts
    return 0


def band(score):
    if score >= BAND_A:
        return "A+ Leader"
    if score >= BAND_B:
        return "B+ Watchlist"
    return "Ignore"


def _extract(raw, ysym):
    if raw is None or getattr(raw, "empty", True):
        return None
    try:
        frame = raw[ysym] if isinstance(raw.columns, pd.MultiIndex) else raw
        df = frame[["Open", "High", "Low", "Close", "Volume"]].astype(float)
    except (KeyError, TypeError, ValueError):
        return None
    df = df.dropna(subset=["Close"]).copy()
    if df.empty:
        return None
    df["High"] = df["High"].fillna(df["Close"])
    df["Low"] = df["Low"].fillna(df["Close"])
    df["Volume"] = df["Volume"].fillna(0.0)
    return df


def download(ysyms, retries=3):
    got, pending = {}, list(ysyms)
    for attempt in range(retries):
        if not pending:
            break
        failed = []
        for i in range(0, len(pending), BATCH_SIZE):
            chunk = pending[i:i + BATCH_SIZE]
            try:
                raw = yf.download(chunk, period=PERIOD, interval="1d", group_by="ticker",
                                  auto_adjust=True, progress=False, threads=True)
            except Exception as exc:
                log.warning("Batch download fail: %s", exc)
                raw = None
            for s in chunk:
                df = _extract(raw, s)
                if df is None:
                    failed.append(s)
                else:
                    got[s] = df
            time.sleep(1.5)
        pending = failed
        if pending and attempt < retries - 1:
            wait = 20 * (attempt + 1)
            log.info("%d symbols miss hue, %ds baad retry", len(pending), wait)
            time.sleep(wait)
    return got


def fetch_bench(sym):
    got = download([sym])
    if sym not in got:
        raise SystemExit(f"Benchmark {sym} ka data nahi aaya. Scan roka, retry karo.")
    return got[sym]


def fetch_info(ysym):
    for _ in range(2):
        try:
            info = yf.Ticker(ysym).info or {}
            if len(info) > 5:
                return info
        except Exception as exc:
            log.warning("%s info fail: %s", ysym, exc)
        time.sleep(4)
    return {}


def load_universe():
    if not os.path.exists(UNIVERSE_FILE):
        log.info("%s nahi mila — NSE se Nifty 500 list auto-download kar raha hoon...", UNIVERSE_FILE)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36",
            "Referer": "https://www.nseindia.com/",
        }
        r = requests.get(NSE_N500_URL, headers=headers, timeout=25)
        if r.status_code != 200 or "Symbol" not in r.text:
            raise SystemExit(f"NSE se Nifty 500 list download nahi hui (HTTP {r.status_code}).")
        os.makedirs(os.path.dirname(UNIVERSE_FILE), exist_ok=True)
        with open(UNIVERSE_FILE, "w", encoding="utf-8") as f:
            f.write(r.text)
    df = pd.read_csv(UNIVERSE_FILE)
    if "Symbol" not in df.columns:
        raise SystemExit("Universe CSV mein 'Symbol' column nahi hai.")
    syms = df["Symbol"].dropna().astype(str).str.strip().str.upper()
    return [s for s in dict.fromkeys(syms) if s and s != "NAN"]


def crash_cap(idx):
    c = idx["Close"]
    last = float(c.iloc[-1])
    s200 = float(sma(c, 200).iloc[-1])
    dd = last / float(c.iloc[-W52:].max()) - 1.0
    on = bool(last < s200 and dd <= CRASH_DRAWDOWN)
    return on, {"close": last, "sma200": s200, "dd": dd}


def clean_reason(df):
    c = df["Close"]
    if len(c) < MIN_SESSIONS:
        return f"sessions {len(c)} < {MIN_SESSIONS}"
    if (c <= 0).any():
        return "zero/negative price"
    rc = c.iloc[-MIN_SESSIONS:]
    same = (rc.diff() == 0).astype(int)
    run = same.groupby((same != same.shift()).cumsum()).cumsum()
    if run.max() >= 2:
        return "3+ din same close"
    return None


def evaluate(df, bench_close):
    reason = clean_reason(df)
    if reason:
        return "REJECT", "Clean Data: " + reason, None

    t_cr = float((df["Close"] * df["Volume"]).iloc[-20:].mean()) / 1e7
    if t_cr < MIN_TURNOVER_CR:
        return "REJECT", f"Liquidity: 20d turnover ₹{t_cr:.1f} Cr < ₹10 Cr", None

    c = df["Close"]
    if not float(c.iloc[-1]) > float(sma(c, 200).iloc[-1]):
        return "REJECT", "Trend: Close <= SMA200", None

    tech = technical(df, bench_close)
    tech["Turnover_Cr"] = round(t_cr, 2)
    return "PASS", "", tech


def technical(df, bench_close):
    c, h, l, v = df["Close"], df["High"], df["Low"], df["Volume"]
    last = float(c.iloc[-1])
    b = bench_close.reindex(c.index).ffill().bfill()

    s20, s50, s200 = (float(sma(c, n).iloc[-1]) for n in (20, 50, 200))
    ma_pts = 4 * int(last > s200) + 4 * int(last > s50) + 2 * int(last > s20)

    h20 = float(h.iloc[-21:-1].max())
    if last > h20:
        struct_pts = 10
        setup_lbl = "Breakout"
    else:
        hi, lo = h.iloc[-20:], l.iloc[-20:]
        hh = float(hi.iloc[10:].max()) > float(hi.iloc[:10].max())
        hl = float(lo.iloc[10:].min()) > float(lo.iloc[:10].min())
        if hh and hl:
            struct_pts, setup_lbl = 7, "Range HH+HL"
        elif hh or hl:
            struct_pts, setup_lbl = 4, "Range"
        else:
            struct_pts, setup_lbl = 0, "Weak Range"

    hi52 = float(h.iloc[-W52:].max())
    dist52 = (hi52 - last) / hi52 * 100
    prox_pts = 5 if dist52 <= 10 else 3 if dist52 <= 20 else 1
    p1 = ma_pts + struct_pts + prox_pts

    def rs(n):
        return (ret(c, n) - ret(b, n)) * 100

    rs21, rs63, rs126 = rs(21), rs(63), rs(126)
    p2 = ((12 if rs63 >= 15 else 8 if rs63 >= 5 else 4 if rs63 >= 0 else 0)
          + (8 if rs21 >= 5 else 5 if rs21 >= 0 else 2 if rs21 >= -3 else 0)
          + (5 if rs126 > 0 else 0))

    chg = c.diff().iloc[-20:]
    vol = v.iloc[-20:]
    up_v = float(vol[chg > 0].sum())
    dn_v = float(vol[chg < 0].sum())
    if dn_v > 0:
        ud = up_v / dn_v
    else:
        ud = float("inf") if up_v > 0 else float("nan")
    p3a = 10 if ud >= 1.5 else 6 if ud >= 1.15 else 3 if ud >= 0.9 else 0

    v5, v20 = float(v.iloc[-5:].mean()), float(v.iloc[-20:].mean())
    vol_int = v5 / v20 if v20 > 0 else 0.0
    r5 = ret(c, 5)
    p3b = 5 if (vol_int >= 1.2 and r5 > 0) else 3 if vol_int >= 1.0 else 1
    p3 = p3a + p3b

    atr = float(atr14(df).iloc[-1])
    atr_pct = atr / last * 100
    p5a = 6 if atr_pct <= 2.5 else 4 if atr_pct <= 4.0 else 1
    falls = int((c.pct_change().iloc[-10:] <= -0.05).sum())
    p5b = 4 if falls == 0 else 2 if falls == 1 else 0
    p5 = p5a + p5b

    # --- Martin Luk Fast Mover Tag (Non-blocking tie-breaker) ---
    adr_20 = float((((h - l) / c) * 100.0).rolling(20).mean().iloc[-1])
    ret_3m = ret(c, 63) * 100.0
    momentum_tag = "⚡ Fast Mover" if (adr_20 >= FAST_MOVER_ADR and ret_3m >= FAST_MOVER_RET3M) else "-"

    return {
        "Setup": setup_lbl,
        "Momentum_Tag": momentum_tag,
        "ADR_20%": round(adr_20, 2),
        "Ret_3M%": round(ret_3m, 1),
        "Close": round(last, 2),
        "H20": round(h20, 2),
        "SMA200": round(s200, 2),
        "Dist52W_pct": round(dist52, 2),
        "P1_MA": ma_pts, "P1_Struct": struct_pts, "P1_52W": prox_pts, "P1": p1,
        "RS21": round(rs21, 2), "RS63": round(rs63, 2), "RS126": round(rs126, 2), "P2": p2,
        "UpDown20": round(ud, 2) if math.isfinite(ud) else None, "P3a": p3a,
        "VolInterest": round(vol_int, 2), "P3b": p3b, "P3": p3,
        "ATR14": round(atr, 2), "ATR_pct": round(atr_pct, 2), "Falls10": falls, "P5": p5,
        "Stage1": p1 + p2 + p3 + p5,
    }


def score_p4(info):
    missing = []

    def get(key):
        v = _num(info.get(key))
        if v is None:
            missing.append(key)
        return v

    sector = str(info.get("sector") or "Unknown").strip()
    is_fin = sector == "Financial Services"
    parts = {}

    rev = get("revenueGrowth")
    parts["rev"] = 0 if rev is None else _bin(rev * 100, [(15, 5), (5, 3), (0, 1)])

    eg, eps = get("earningsGrowth"), get("trailingEps")
    if eg is None or eps is None or eps <= 0:
        parts["eg"] = 0
    else:
        parts["eg"] = _bin(eg * 100, [(20, 5), (5, 3), (0, 1)])

    roe = get("returnOnEquity")
    parts["roe"] = 0 if roe is None else _bin(roe * 100, [(18, 5), (12, 3), (8, 1)])

    if is_fin:
        parts["de"] = None
    else:
        de = get("debtToEquity")
        if de is None:
            parts["de"] = 0
        else:
            de = de / 100.0
            parts["de"] = 0 if de < 0 else (5 if de <= 0.3 else 3 if de <= 0.8 else 0)

    pe = get("trailingPE")
    peg = _num(info.get("pegRatio"))
    if pe is not None and pe <= 0:
        parts["val"] = 0
    elif (pe is not None and pe <= 25) or (peg is not None and 0 < peg <= 1.2):
        parts["val"] = 5
    elif pe is not None:
        parts["val"] = 3 if pe <= 40 else 1
    else:
        parts["val"] = 0

    comps = [v for v in parts.values() if v is not None]
    max_pts = 5 * len(comps)
    pts = round(sum(comps) / max_pts * 25) if max_pts else 0
    return pts, parts, missing, sector


def trade_levels(r, remaining_budget):
    """Buy-at trigger, stop and size. Stop = buy-at − 2×ATR14, the same rule the backtest uses."""
    close, atr, h20 = r["Close"], r["ATR14"], r["H20"]
    buy_at = round(close * 1.015, 2) if r.get("Setup") == "Breakout" else round(h20, 2)
    stop = round(buy_at - 2 * atr, 2)
    risk_ps = buy_at - stop
    risk_pct = risk_ps / buy_at * 100
    qty_risk = int((CAPITAL * RISK_PCT) // risk_ps) if risk_ps > 0 else 0
    qty_cap = int((CAPITAL * MAX_STOCK_PCT) // buy_at)
    qty_rem = int(remaining_budget // buy_at)
    qty = min(qty_risk, qty_cap, qty_rem)
    return buy_at, stop, round(risk_pct, 2), qty, round(qty * buy_at, 2)


def build_trade_plan(watch):
    """Portfolio-compliant plan: <= ₹1,00,000 total, <= 10% per stock, <= 2 per sector, max TOP_TRADE names."""
    plan, skipped = [], []
    sector_counts = Counter()
    total_alloc = 0.0

    for r in watch:
        if len(plan) >= TOP_TRADE:
            break
        sec = r.get("Sector", "Unknown")
        if sector_counts[sec] >= MAX_PER_SECTOR:
            skipped.append((r["Symbol"], f"sector cap ({sec})"))
            continue
        buy_at, stop, risk, qty, alloc = trade_levels(r, CAPITAL - total_alloc)
        if qty <= 0:
            if buy_at > CAPITAL * MAX_STOCK_PCT:
                why = f"₹{buy_at:,.0f} par 10% cap (₹{CAPITAL * MAX_STOCK_PCT:,.0f}) me 1 share nahi"
            elif CAPITAL - total_alloc < buy_at:
                why = "budget bacha nahi"
            else:
                why = "risk limit me fit nahi"
            skipped.append((r["Symbol"], why))
            continue
        sector_counts[sec] += 1
        total_alloc += alloc
        plan.append({
            "Symbol": r["Symbol"], "Sector": sec, "Setup": r["Setup"],
            "Momentum_Tag": r.get("Momentum_Tag", "-"),
            "ADR_20%": r.get("ADR_20%", 0.0), "Ret_3M%": r.get("Ret_3M%", 0.0),
            "Score": r["Final"],
            "Buy_at": buy_at, "Stop": stop, "ATR14": round(r["ATR14"], 2),
            "Risk": risk, "Qty": qty, "Alloc": alloc,
        })
    return plan, round(total_alloc, 2), skipped


PLAN_COLS = ["plan_date", "Symbol", "Sector", "Setup", "Score", "Buy_at", "Stop", "ATR14", "Qty", "Alloc", "Risk_pct"]


def write_plan_csv(plan, last_bar):
    """Machine-readable plan for paper_trader.py. Overwritten every run; header only when Crash Cap is ON."""
    os.makedirs(os.path.dirname(PLAN_FILE), exist_ok=True)
    rows = [{"plan_date": str(last_bar), "Symbol": p["Symbol"], "Sector": p["Sector"], "Setup": p["Setup"],
             "Score": p["Score"], "Buy_at": p["Buy_at"], "Stop": p["Stop"], "ATR14": p["ATR14"],
             "Qty": p["Qty"], "Alloc": p["Alloc"], "Risk_pct": p["Risk"]} for p in plan]
    pd.DataFrame(rows, columns=PLAN_COLS).to_csv(PLAN_FILE, index=False)
    with open(PLAN_META_FILE, "w", encoding="utf-8") as f:
        json.dump({"plan_date": str(last_bar), "orders": len(rows)}, f)


def md_table(headers, rows):
    if not rows:
        return "_Koi row nahi._\n"
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    lines += ["| " + " | ".join(str(x) for x in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def write_outputs(now, last_bar, crash_on, crash, universe, prices, rows, scored, watch, p4_excluded):
    os.makedirs(os.path.dirname(CSV_FILE), exist_ok=True)
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)

    out = pd.DataFrame(list(rows.values()))
    out["DataDate"] = str(last_bar)
    out = out.reindex(columns=COLS).sort_values(
        ["Rank", "Stage1"], ascending=[True, False], na_position="last")
    out.to_csv(CSV_FILE, index=False)

    reasons = Counter(r["Reason"].split(":")[0] for r in rows.values() if r["Status"] == "REJECT")
    n_pass = sum(1 for r in rows.values() if r["Status"] in ("TECH_ONLY", "SCORED", "P4_INCOMPLETE"))
    no_data = [r["Symbol"] for r in rows.values() if r["Status"] == "NO_DATA"]
    errors = [f"{r['Symbol']} ({r['Reason']})" for r in rows.values() if r["Status"] == "ERROR"]
    partial = [f"{r['Symbol']} ({r['P4_missing']})" for r in scored if r.get("P4_missing")]
    coverage = len(prices) / max(len(universe), 1)

    plan, total_alloc, skipped = ([], 0.0, []) if crash_on else build_trade_plan(watch)
    write_plan_csv(plan, last_bar)

    banners = []
    if crash_on:
        banners.append("**NO FRESH BUY — CRASH CAP ON**")
    if coverage < MIN_COVERAGE:
        banners.append(f"DATA INCOMPLETE: {len(prices)}/{len(universe)} stocks ka data mila. Scores kam bharosemand.")
    if now.weekday() < 5 and last_bar < now.date():
        banners.append(f"CHECK: last bar {last_bar}, aaj {now.date()}. Market holiday ya stale data ho sakta hai.")

    L = ["# NIRMAN 360 — Top Stocks (v1.4)", ""]
    L.append(f"**Run:** {now:%d %b %Y, %H:%M} IST (approx) · **Data as of:** {last_bar}  ")
    L.append(f"**Universe:** {len(universe)} · **Data mila:** {len(prices)} · "
             f"**Gates pass:** {n_pass} · **P4 valid scored:** {len(scored)} · **P4 incomplete excluded:** {len(p4_excluded)}")
    L.append("")
    L += [f"> ⚠️ {b}" for b in banners]
    if banners:
        L.append("")

    L.append("## 1. Market Gate")
    L.append(f"Nifty 50: close **{crash['close']:,.0f}** · SMA200 **{crash['sma200']:,.0f}** · "
             f"52W high se **{crash['dd'] * 100:.1f}%**  ")
    L.append(f"Crash Cap: **{'ON' if crash_on else 'OFF'}**")
    L.append("")

    L.append("## 2. Gate Rejects")
    if reasons:
        L += [f"- {k}: {v}" for k, v in reasons.most_common()]
    else:
        L.append("- Koi reject nahi.")
    L.append("")

    L.append("## 3. Watchlist (score ≥ 65 & P4 missing ≤ 1)")
    L.append("_⚡ Fast Mover = 20d ADR ≥ 4.0% & 3M Return ≥ 20.0% (tie-breaker tag, score unchanged)._")
    L.append("")
    L.append(md_table(
        ["#", "Symbol", "Sector", "Setup", "Tag", "Band", "Score", "ADR%", "3M%", "P1", "P2", "P3", "P4", "P5", "Close"],
        [[r["Rank"], r["Symbol"], r["Sector"], r["Setup"], r.get("Momentum_Tag", "-"),
          r["Band"], r["Final"], f"{r.get('ADR_20%', 0):.1f}%", f"{r.get('Ret_3M%', 0):.1f}%",
          r["P1"], r["P2"], r["P3"], r["P4"], r["P5"], f"{r['Close']:.2f}"] for r in watch]))

    L.append(f"## 4. Auto Trade Plan — Budget-Capped (₹1,00,000 max · 1% risk · 10% stock cap · max {MAX_PER_SECTOR}/sector)")
    if crash_on:
        L.append("_Trade plan suspended — Crash Cap ON._")
    else:
        L.append("**Buy at:** Breakout = close +1.5% · Range = 20-din high (breakout trigger). "
                 "**Stop-loss** = Buy at − 2×ATR14 (backtest wala rule). Buy at se 1% se zyada upar khule to skip karo.")
        L.append("")
        L.append(md_table(
            ["#", "Symbol", "Sector", "Setup", "Tag", "Score", "Buy at (₹)", "Stop-Loss (₹)", "Risk %", "Qty", "Alloc (₹)"],
            [[i, p["Symbol"], p["Sector"], p["Setup"], p.get("Momentum_Tag", "-"), p["Score"],
              f"{p['Buy_at']:.2f}", f"{p['Stop']:.2f}", f"{p['Risk']:.2f}%", p["Qty"], f"₹{p['Alloc']:,.0f}"]
             for i, p in enumerate(plan, 1)]))
        L.append(f"**Total Allocated:** ₹{total_alloc:,.0f} / ₹{CAPITAL:,.0f} ({total_alloc / CAPITAL * 100:.1f}%) · "
                 f"**Cash Buffer:** ₹{CAPITAL - total_alloc:,.0f}")
        if skipped:
            L.append("**Plan se bahar (reason):** " + "; ".join(f"{s} — {why}" for s, why in skipped[:15]))
    L.append("")

    L.append("## 5. 30-Second Manual Check (Trade Plan stocks)")
    if not plan:
        L.append("_Lagu nahi._")
    for p in plan:
        sym = p["Symbol"]
        L.append(f"- [ ] **{sym}** ({p['Sector']}): ASM/GSM (NSE) · Promoter pledge ≤25% · Results date · "
                 f"[Screener](https://www.screener.in/company/{sym}/)")
    L.append("")

    L.append("## 6. Data Quality")
    L.append(f"- Data missing (NO_DATA): {len(no_data)}"
             + (f" — {', '.join(no_data[:30])}" if no_data else ""))
    L.append(f"- Calc errors: {len(errors)}"
             + (f" — {'; '.join(errors[:10])}" if errors else ""))
    L.append(f"- P4 incomplete excluded (≥2 missing fields): {len(p4_excluded)}"
             + (f" — {'; '.join(p4_excluded[:15])}" if p4_excluded else ""))
    L.append(f"- P4 partial (1 missing field = 0 marks): {len(partial)}"
             + (f" — {'; '.join(partial[:20])}" if partial else ""))
    L.append("")
    L.append("_Rules-based screen hai, investment advice nahi. Entry se pehle apna risk khud dekho._")

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")

    log.info("Report saved: %s | CSV: %s | Plan: %s", REPORT_FILE, CSV_FILE, PLAN_FILE)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    now = datetime.now(IST)
    universe = load_universe()
    log.info("Universe loaded: %d symbols", len(universe))

    bench = fetch_bench(RS_BENCH)
    nifty = fetch_bench(CRASH_INDEX)
    crash_on, crash = crash_cap(nifty)
    last_bar = nifty.index[-1].date()

    ysyms = [f"{s}.NS" for s in universe]
    prices = download(ysyms)
    log.info("Prices downloaded: %d / %d", len(prices), len(universe))

    rows = {}
    passed = []
    for sym in universe:
        ysym = f"{sym}.NS"
        if ysym not in prices:
            rows[sym] = {"Symbol": sym, "Status": "NO_DATA", "Reason": "No yfinance data"}
            continue
        try:
            status, reason, tech = evaluate(prices[ysym], bench["Close"])
        except Exception as exc:
            rows[sym] = {"Symbol": sym, "Status": "ERROR", "Reason": str(exc)[:60]}
            continue
        if status == "REJECT":
            rows[sym] = {"Symbol": sym, "Status": "REJECT", "Reason": reason}
        else:
            r = {"Symbol": sym, "Status": "TECH_ONLY", **tech}
            rows[sym] = r
            passed.append(r)

    passed.sort(key=lambda x: x["Stage1"], reverse=True)
    top_n = passed[:N_FUNDAMENTAL]

    scored, p4_excluded = [], []
    for r in top_n:
        sym = r["Symbol"]
        info = fetch_info(f"{sym}.NS")
        pts, parts, missing, sector = score_p4(info)
        r["Sector"] = sector
        r["P4"] = pts
        r["P4_rev"] = parts.get("rev")
        r["P4_eg"] = parts.get("eg")
        r["P4_roe"] = parts.get("roe")
        r["P4_de"] = parts.get("de")
        r["P4_val"] = parts.get("val")
        r["P4_missing"] = ",".join(missing)
        r["Final"] = r["Stage1"] + pts
        r["Band"] = band(r["Final"])

        if len(missing) > MAX_P4_MISSING:
            r["Status"] = "P4_INCOMPLETE"
            p4_excluded.append(f"{sym} ({len(missing)} missing)")
        else:
            r["Status"] = "SCORED"
            scored.append(r)
        time.sleep(0.4)

    scored.sort(key=lambda x: (x["Final"], x["Stage1"]), reverse=True)
    for idx, r in enumerate(scored, 1):
        r["Rank"] = idx

    watch = [r for r in scored if r["Final"] >= BAND_B]
    write_outputs(now, last_bar, crash_on, crash, universe, prices, rows, scored, watch, p4_excluded)


if __name__ == "__main__":
    main()










































































































































































































































































































































































































































































































































































