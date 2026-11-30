#!/usr/bin/env python3
"""
NIRMAN 360 Market Index — v4.0 Automated Live Engine
Supports:
  python nirman360_engine.py --selftest   (runs v4.0 boundary unit tests)
  python nirman360_engine.py              (runs live EOD collection -> data/ & reports/)
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests
import yfinance as yf

IST = ZoneInfo("Asia/Kolkata")
RULE_VERSION = "v4.0"

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
REPORT_DIR = ROOT_DIR / "reports"
DATA_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

CSV_LOG_PATH = DATA_DIR / "nirman360_daily_log.csv"
STATE_PATH = DATA_DIR / "state.json"
REPORT_MD_PATH = REPORT_DIR / "latest_report.md"

BANDS = [
    (80, 100, "Strong Bull Market", 85.0, 100.0),
    (65, 79, "Positive Market", 65.0, 85.0),
    (50, 64, "Neutral / Selective", 45.0, 65.0),
    (35, 49, "Weak Market", 20.0, 45.0),
    (0, 34, "High-Risk / Defensive", 0.0, 20.0),
]


def score_p1_trend(n50_c, n50_s20, n50_s50, n50_s200, n500_c, n500_s20, n500_s50, n500_s200, last_21):
    a = (2 if n50_c > n50_s200 else 0) + (2 if n50_c > n50_s50 else 0) + (1 if n50_c > n50_s20 else 0)
    b = (2 if n500_c > n500_s200 else 0) + (2 if n500_c > n500_s50 else 0) + (1 if n500_c > n500_s20 else 0)
    prev_20 = last_21[-21:-1]
    h20, l20, c_t = max(prev_20), min(prev_20), last_21[-1]
    if c_t < l20:
        c = 0
    elif c_t > h20:
        c = 5
    else:
        hh = max(last_21[-10:]) > max(last_21[-20:-10])
        hl = min(last_21[-10:]) > min(last_21[-20:-10])
        c = 4 if (hh and hl) else (2 if (hh or hl) else 0)
    return a + b + c


def score_p2_breadth(pct50, pct200, h5, l5, adv5, dec5):
    a = 5 if pct50 >= 60 else (4 if pct50 >= 50 else (2 if pct50 >= 35 else 0))
    b = 4 if pct200 >= 60 else (3 if pct200 >= 50 else (1 if pct200 >= 35 else 0))
    if (h5 + l5) < 25:
        c = 1
    elif l5 == 0:
        c = 3
    else:
        r = h5 / l5
        c = 3 if r >= 2.0 else (2 if r >= 1.0 else (1 if r >= 0.5 else 0))
    if dec5 == 0 and adv5 > 0:
        d = 3
    elif adv5 == 0 and dec5 == 0:
        d = 1
    else:
        r = adv5 / dec5
        d = 3 if r >= 1.5 else (2 if r >= 1.0 else (1 if r >= 0.67 else 0))
    return a + b + c + d


def score_p4_volatility(vix, vix_5d_pct, gaps_10d, falls_10d):
    s_lvl = 4 if vix < 14 else (2 if vix < 18 else (1 if vix <= 22 else 0))
    s_chg = 2 if vix_5d_pct <= -5.0 else (1 if vix_5d_pct < 10.0 else 0)
    s_gap = 2 if gaps_10d == 0 else (1 if gaps_10d == 1 else 0)
    s_fal = 2 if falls_10d == 0 else (1 if falls_10d == 1 else 0)
    return s_lvl + s_chg + s_gap + s_fal


def score_p8_global(sp_5d, us10y_bps, inr_5d, brent_5d):
    a = 2 if sp_5d >= 1.0 else (0 if sp_5d <= -1.0 else 1)
    b = 2 if us10y_bps <= -10.0 else (0 if us10y_bps >= 10.0 else 1)
    c = 2 if inr_5d <= -0.3 else (0 if inr_5d >= 0.3 else 1)
    d = 2 if brent_5d <= -3.0 else (0 if brent_5d >= 3.0 else 1)
    return a + b + c + d


def run_selftest():
    assert score_p4_volatility(13.99, -5.0, 0, 0) == 10
    assert score_p4_volatility(14.0, 0.0, 1, 1) == 5
    assert score_p4_volatility(22.01, 10.0, 2, 2) == 0
    assert score_p2_breadth(60, 60, 20, 10, 150, 100) == 15
    print("v4.0 boundary self-test PASSED")


def yf_hist(ticker: str, period: str = "2y") -> pd.DataFrame:
    df = yf.download(ticker, period=period, auto_adjust=True, progress=False, threads=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df.dropna(subset=["Close"])


def nse_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.nseindia.com/",
    })
    try:
        s.get("https://www.nseindia.com", timeout=15)
        time.sleep(0.5)
    except Exception:
        pass
    return s


def run_daily():
    now_ist = dt.datetime.now(IST)
    today = now_ist.date()
    sess = nse_session()

    # Holiday / weekend check
    market_open = today.weekday() < 5
    try:
        r = sess.get("https://www.nseindia.com/api/holiday-master?type=trading", timeout=15)
        if r.status_code == 200:
            t_str = today.strftime("%d-%b-%Y").lower()
            for item in r.json().get("CM", []):
                if str(item.get("tradingDate", "")).strip().lower() == t_str:
                    market_open = False
    except Exception:
        pass

    if not market_open:
        msg = f"# NIRMAN 360 Market Index ({RULE_VERSION})\n\n* **As of:** {now_ist.strftime('%d-%b-%Y %H:%M IST')} | **Market:** Closed (Weekend/Holiday)\n"
        REPORT_MD_PATH.write_text(msg, encoding="utf-8")
        print("Market Closed — report written.")
        return

    df50 = yf_hist("^NSEI", "2y")
    df500 = yf_hist("^CRSLDX", "2y")
    dfvix = yf_hist("^INDIAVIX", "3mo")

    c50 = df50["Close"].astype(float)
    c500 = df500["Close"].astype(float)
    p1 = score_p1_trend(
        float(c50.iloc[-1]), float(c50.tail(20).mean()), float(c50.tail(50).mean()), float(c50.tail(200).mean()),
        float(c500.iloc[-1]), float(c500.tail(20).mean()), float(c500.tail(50).mean()), float(c500.tail(200).mean()),
        c50.tail(21).tolist(),
    )

    vix_c = dfvix["Close"].astype(float)
    vix_lvl = float(vix_c.iloc[-1])
    vix_5d = (vix_lvl / float(vix_c.iloc[-6]) - 1.0) * 100.0
    gaps = sum(1 for i in range(-10, 0) if abs(float(df50["Open"].iloc[i]) / float(c50.iloc[i - 1]) - 1.0) > 0.01)
    falls = sum(1 for i in range(-10, 0) if (float(c50.iloc[i]) / float(c50.iloc[i - 1]) - 1.0) <= -0.015)
    p4 = score_p4_volatility(vix_lvl, vix_5d, gaps, falls)

    # P2 Market Breadth (Nifty 500 constituents)
    p2: Optional[int] = None
    pct50 = pct200 = None
    try:
        r_list = sess.get("https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv", timeout=20)
        if r_list.status_code == 200:
            syms = pd.read_csv(io.StringIO(r_list.text))["Symbol"].dropna().astype(str).tolist()
            frames = []
            for i in range(0, len(syms), 100):
                chunk = [f"{x}.NS" for x in syms[i:i+100]]
                raw = yf.download(chunk, period="15mo", auto_adjust=True, progress=False, threads=True)
                if raw is not None and not raw.empty:
                    frames.append(raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]])
            if frames:
                closes = pd.concat(frames, axis=1)
                closes = closes.loc[:, ~closes.columns.duplicated()].dropna(axis=1, how="all")
                valid = [col for col in closes.columns if len(closes[col].dropna()) >= 252 and (closes[col].dropna() > 0).all()]
                if len(valid) >= 0.9 * len(syms):
                    sub = closes[valid]
                    above50 = sum(1 for col in valid if sub[col].dropna().iloc[-1] > sub[col].dropna().tail(50).mean())
                    above200 = sum(1 for col in valid if sub[col].dropna().iloc[-1] > sub[col].dropna().tail(200).mean())
                    pct50 = above50 / len(valid) * 100.0
                    pct200 = above200 / len(valid) * 100.0
                    h5 = sum(int((sub[col].dropna().iloc[-5:] > sub[col].dropna().iloc[-257:-5].max()).sum()) for col in valid)
                    l5 = sum(int((sub[col].dropna().iloc[-5:] < sub[col].dropna().iloc[-257:-5].min()).sum()) for col in valid)
                    diffs = sub.diff().iloc[-5:]
                    adv5 = int((diffs > 0).sum().sum())
                    dec5 = int((diffs < 0).sum().sum())
                    p2 = score_p2_breadth(pct50, pct200, h5, l5, adv5, dec5)
    except Exception:
        p2 = None

    # P8 Global Macro
    sp = yf_hist("^GSPC", "1mo")["Close"]
    tnx = yf_hist("^TNX", "1mo")["Close"]
    fx = yf_hist("INR=X", "1mo")["Close"]
    br = yf_hist("BZ=F", "1mo")["Close"]
    p8 = score_p8_global(
        (float(sp.iloc[-1]) / float(sp.iloc[-6]) - 1.0) * 100.0,
        (float(tnx.iloc[-1]) - float(tnx.iloc[-6])) * 100.0,
        (float(fx.iloc[-1]) / float(fx.iloc[-6]) - 1.0) * 100.0,
        (float(br.iloc[-1]) / float(br.iloc[-6]) - 1.0) * 100.0,
    )

    avail = [("P1", p1, 15), ("P4", p4, 10), ("P8", p8, 8)]
    if p2 is not None:
        avail.append(("P2", p2, 15))
    raw_score = math.floor(sum(s for _, s, _ in avail) / sum(m for _, _, m in avail) * 100)
    status = "PARTIAL" if p2 is not None else "INCOMPLETE"

    report_text = (
        f"# NIRMAN 360 Market Index Report ({RULE_VERSION})\n\n"
        f"- **As of:** {now_ist.strftime('%d-%b-%Y %H:%M IST')} | **Market:** Open | **Rule:** {RULE_VERSION}\n"
        f"- **Raw:** {raw_score}/100 ({'provisional' if status == 'INCOMPLETE' else 'partial'}) | **Data status:** {status}\n"
        f"- **P1 Trend:** {p1}/15 | **P2 Breadth:** {p2 if p2 is not None else 'DATA MISSING'}/15 | **P4 Volatility:** {p4}/10 | **P8 Global:** {p8}/8\n"
    )
    REPORT_MD_PATH.write_text(report_text, encoding="utf-8")

    write_header = not CSV_LOG_PATH.exists()
    with CSV_LOG_PATH.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if write_header:
            w.writerow(["date_ist", "rule_version", "status", "p1", "p2", "p4", "p8", "raw_score"])
        w.writerow([now_ist.strftime("%d-%b-%Y %H:%M IST"), RULE_VERSION, status, p1, p2 if p2 is not None else "DATA MISSING", p4, p8, raw_score])
    print(f"Generated {REPORT_MD_PATH} and updated {CSV_LOG_PATH} (status={status}, raw={raw_score})")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        run_selftest()
    else:
        run_daily()
