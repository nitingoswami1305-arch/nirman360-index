
#!/usr/bin/env python3
"""
NIRMAN 360 Market Index — v4.0 Automated Live Engine (Production-Hardened)
Fixes:
  1. Schema-locked CSV log (auto-archives mismatched legacy CSV, prevents duplicate same-day rows).
  2. Idempotent same-day re-run protection (streaks, smoothing & shock window never double-count).
  3. P3 Sector Strength uses actual available offensive sector denominator (ok_off) instead of hardcoded 10.
  4. Clear diagnostic reasons for any missing pillar (NSE HTTP status or error is logged, never a token).
"""

from __future__ import annotations

import copy
import csv
import datetime as dt
import io
import json
import math
import sys
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests
try:
    import yfinance as yf
except ImportError:
    yf = None

IST = ZoneInfo("Asia/Kolkata")
RULE_VERSION = "v4.0"

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
REPORT_DIR = ROOT_DIR / "reports"
DATA_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

CSV_LOG_PATH = DATA_DIR / "nirman360_daily_log.csv"
CSV_LEGACY_PATH = DATA_DIR / "nirman360_daily_log_legacy.csv"
STATE_PATH = DATA_DIR / "state.json"
FLOW_HISTORY_PATH = DATA_DIR / "fii_dii_history.csv"
TURNOVER_HISTORY_PATH = DATA_DIR / "turnover_history.csv"
VALUATION_CACHE_PATH = DATA_DIR / "valuation_cache.json"
EVENTS_PATH = ROOT_DIR / "events_calendar.json"
REPORT_MD_PATH = REPORT_DIR / "latest_report.md"

CSV_COLUMNS = [
    "date_ist", "trade_date", "rule_version", "status",
    "raw", "smoothed", "final", "band", "exposure", "caps", "warnings",
] + [f"P{i}" for i in range(1, 11)]

PILLAR_MAX = {
    "P1": 15, "P2": 15, "P3": 12, "P4": 10, "P5": 10,
    "P6": 10, "P7": 8, "P8": 8, "P9": 7, "P10": 5,
}
SAFETY_PILLARS = {"P1", "P2", "P4"}
EVENT_WINDOW_DAYS = 7  # P10: a major event within this many calendar days (ahead of today) sets the shock flag
PILLAR_NAMES = {
    "P1": "Market Trend", "P2": "Market Breadth", "P3": "Sector Strength",
    "P4": "Volatility & Risk", "P5": "FII & DII Flow", "P6": "Valuation (weekly)",
    "P7": "Liquidity & Volume", "P8": "Global & Macro",
    "P9": "Derivatives & Sentiment", "P10": "Events & Shock",
}
BANDS = [
    (80, 100, "Strong Bull Market", 85.0, 100.0),
    (65, 79, "Positive Market", 65.0, 85.0),
    (50, 64, "Neutral / Selective", 45.0, 65.0),
    (35, 49, "Weak Market", 20.0, 45.0),
    (0, 34, "High-Risk / Defensive", 0.0, 20.0),
]


@dataclass
class PillarResult:
    key: str
    score: Optional[int]
    max_score: int
    exact_data: str
    reason: str
    warnings: List[str] = field(default_factory=list)


def score_p1_trend(n50_c, n50_s20, n50_s50, n50_s200, n500_c, n500_s20, n500_s50, n500_s200, last_21) -> Tuple[int, str]:
    a = (2 if n50_c > n50_s200 else 0) + (2 if n50_c > n50_s50 else 0) + (1 if n50_c > n50_s20 else 0)
    b = (2 if n500_c > n500_s200 else 0) + (2 if n500_c > n500_s50 else 0) + (1 if n500_c > n500_s20 else 0)
    prev_20 = last_21[-21:-1]
    h20, l20, c_t = max(prev_20), min(prev_20), last_21[-1]
    if c_t < l20:
        c, lbl = 0, "Breakdown"
    elif c_t > h20:
        c, lbl = 5, "Breakout"
    else:
        hh = max(last_21[-10:]) > max(last_21[-20:-10])
        hl = min(last_21[-10:]) > min(last_21[-20:-10])
        c = 4 if (hh and hl) else (2 if (hh or hl) else 0)
        lbl = f"Range (HH={hh}, HL={hl})"
    return a + b + c, f"N50={a}/5, N500={b}/5, Struct={c}/5 ({lbl})"


def score_p2_breadth(pct50, pct200, h5, l5, adv5, dec5) -> Tuple[int, str]:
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
    return a + b + c + d, f">SMA50={a}/5 ({pct50:.1f}%), >SMA200={b}/4 ({pct200:.1f}%), 52W={c}/3, A/D={d}/3"


def score_p3_sectors(n_off: int, ok_off: int, fmcg_rs: float, pharma_rs: float, it_rs: float) -> Tuple[int, bool, str]:
    """Uses actual available offensive sector count (ok_off) as denominator."""
    denom = max(ok_off, 1)
    off_s = (6 * n_off) // denom  # integer math: no float rounding at the boundaries
    def_out = (1 if fmcg_rs > 0 else 0) + (1 if pharma_rs > 0 else 0)
    def_s = 0 if def_out == 2 else (2 if def_out == 1 else 3)
    it_s = 3 if it_rs > 0 else 1
    total = off_s + def_s + it_s
    def_led = (fmcg_rs > 0 and pharma_rs > 0 and 10 * n_off <= 3 * denom)  # i.e. share <= 0.30
    if def_led:
        total = min(total, 4)
    return total, def_led, f"Off={off_s}/6 ({n_off}/{denom}), Def={def_s}/3, IT={it_s}/3"


def score_p4_volatility(vix, vix_5d_pct, gaps_10d, falls_10d) -> Tuple[int, str]:
    s_lvl = 4 if vix < 14 else (2 if vix < 18 else (1 if vix <= 22 else 0))
    s_chg = 2 if vix_5d_pct <= -5.0 else (1 if vix_5d_pct < 10.0 else 0)
    s_gap = 2 if gaps_10d == 0 else (1 if gaps_10d == 1 else 0)
    s_fal = 2 if falls_10d == 0 else (1 if falls_10d == 1 else 0)
    return s_lvl + s_chg + s_gap + s_fal, f"VIX={s_lvl}/4, 5d={s_chg}/2, Gaps={s_gap}/2, Falls={s_fal}/2"


def score_p5_flows(fii_5d, fii_20d, dii_5d, dii_20d, fii_long_pct) -> Tuple[int, str]:
    a = 2 if fii_5d >= 5000 else (0 if fii_5d <= -5000 else 1)
    b = 2 if fii_20d >= 15000 else (0 if fii_20d <= -15000 else 1)
    c = 1 if dii_5d > 0 else 0
    d = 1 if dii_20d > 0 else 0
    e = 4 if fii_long_pct >= 60 else (3 if fii_long_pct >= 50 else (1 if fii_long_pct >= 40 else 0))
    return a + b + c + d + e, f"FII5d={a}/2, FII20d={b}/2, DII={c+d}/2, Long%={e}/4"


def score_p6_valuation(pe_pct, pb_pct, mid_ratio, small_ratio) -> Tuple[int, str]:
    a = 5 if pe_pct <= 40 else (3 if pe_pct < 70 else (1 if pe_pct < 90 else 0))
    b = 2 if pb_pct <= 50 else (1 if pb_pct < 80 else 0)
    avg_r = (mid_ratio + small_ratio) / 2.0
    c = 3 if avg_r <= 1.00 else (1 if avg_r < 1.20 else 0)
    return a + b + c, f"PE%={a}/5, PB%={b}/2, Mid/Small={c}/3 ({avg_r:.2f}x)"


def score_p7_liquidity(t5_t20: float, d25: int) -> Tuple[int, str]:
    a = 4 if t5_t20 >= 1.05 else (2 if t5_t20 >= 0.90 else 1)
    b = 4 if d25 <= 2 else (2 if d25 <= 4 else 0)
    return a + b, f"T5/T20={a}/4, D25={b}/4"


def score_p8_global(sp_5d, us10y_bps, inr_5d, brent_5d) -> Tuple[int, str]:
    a = 2 if sp_5d >= 1.0 else (0 if sp_5d <= -1.0 else 1)
    b = 2 if us10y_bps <= -10.0 else (0 if us10y_bps >= 10.0 else 1)
    c = 2 if inr_5d <= -0.3 else (0 if inr_5d >= 0.3 else 1)
    d = 2 if brent_5d <= -3.0 else (0 if brent_5d >= 3.0 else 1)
    return a + b + c + d, f"SPX={a}/2, US10Y={b}/2, INR={c}/2, Brent={d}/2"


def score_p9_derivatives(pcr: float, pw: float, cw: float) -> Tuple[int, List[str], str]:
    w = []
    if 0.90 <= pcr <= 1.20:
        a = 4
    elif (0.80 <= pcr < 0.90) or (1.20 < pcr <= 1.30):
        a = 2
    elif pcr > 1.30:
        a = 2
        w.append("FEAR: contrarian watch")
    else:
        a = 0
        w.append("COMPLACENCY: caution")

    if pw > 0 and pw >= 1.2 * cw:
        b, lbl = 3, "Put writing support"
    elif cw > 0 and cw >= 1.2 * pw:
        b, lbl = 0, "Call writing resistance"
    elif pw <= 0 and cw <= 0:
        b, lbl = 1, "Unwinding"
    else:
        b, lbl = 2, "Balanced"
    return a + b, w, f"PCR={a}/4, OI={b}/3 ({lbl})"


def band_for_score(score: int):
    for lo, hi, name, e_lo, e_hi in BANDS:
        if lo <= score <= hi:
            return lo, hi, name, e_lo, e_hi
    return 0, 34, "High-Risk / Defensive", 0.0, 20.0


def apply_hysteresis(final_score: int, prev_band: Optional[str], any_cap_on: bool) -> str:
    _, _, direct_band, _, _ = band_for_score(final_score)
    if not prev_band:
        return direct_band
    order = [b[2] for b in reversed(BANDS)]
    if prev_band not in order:
        return direct_band
    prev_idx, direct_idx = order.index(prev_band), order.index(direct_band)
    if direct_idx == prev_idx:
        return prev_band
    boundaries = [35, 50, 65, 80]
    if direct_idx > prev_idx:
        curr = prev_idx
        while curr < direct_idx and final_score >= boundaries[curr] + 3:
            curr += 1
        return order[curr]
    if any_cap_on:
        return direct_band
    curr = prev_idx
    while curr > direct_idx and final_score <= boundaries[curr - 1] - 3:
        curr -= 1
    return order[curr]


def compute_exposure(final_score: int, band_name: str, prev_exp: Optional[float], crash_on: bool) -> float:
    for lo, hi, name, e_lo, e_hi in BANDS:
        if name == band_name:
            clamped = max(lo, min(hi, final_score))
            raw = e_lo + (clamped - lo) / (hi - lo) * (e_hi - e_lo)
            if prev_exp is not None and not crash_on and abs(raw - prev_exp) > 15.0:
                raw = prev_exp + (15.0 if raw > prev_exp else -15.0)
            return round(raw, 1)
    return 0.0


def run_selftest():
    assert score_p4_volatility(13.99, -5.0, 0, 0)[0] == 10
    assert score_p4_volatility(14.0, 0.0, 1, 1)[0] == 5
    assert score_p4_volatility(22.01, 10.0, 2, 2)[0] == 0
    assert score_p2_breadth(60, 60, 20, 10, 150, 100)[0] == 15
    assert score_p3_sectors(3, 7, 1.5, 8.1, 6.8)[0] == 5  # floor(6*3/7)=2 + 0 + 3 = 5 (3/7 > 0.30, not def-led)
    assert score_p3_sectors(2, 7, 1.5, 8.1, 6.8)[1] is True  # 2/7 <= 0.30 -> defensive-led
    assert apply_hysteresis(63, "Positive Market", False) == "Positive Market"
    assert apply_hysteresis(62, "Positive Market", False) == "Neutral / Selective"
    assert apply_hysteresis(63, "Positive Market", True) == "Neutral / Selective"
    # P3 boundary: 3/10 offensive sectors is exactly 30% -> defensive-led; 4/10 is not.
    assert score_p3_sectors(3, 10, 1.5, 8.1, 6.8)[1] is True
    assert score_p3_sectors(4, 10, 1.5, 8.1, 6.8)[1] is False
    # P6/P-sorting: NSE history must be ordered oldest -> newest before taking iloc[-1].
    _hist = pd.DataFrame({"EOD_TIMESTAMP": ["03-Dec-2026", "01-Dec-2026", "02-Dec-2026"], "v": [3, 1, 2]})
    assert sort_by_date(_hist, "selftest")["v"].tolist() == [1, 2, 3]
    print("v4.0 boundary self-test PASSED")


def warn(msg: str) -> None:
    """Log to stderr (shows in the Actions log). Never print tokens or full URLs here."""
    print(f"WARN: {msg}", file=sys.stderr)


class NSEClient:
    BASE = "https://www.nseindia.com"

    def __init__(self):
        self.s = requests.Session()
        self.s.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Referer": "https://www.nseindia.com/",
        })
        self.status: Dict[str, str] = {}   # request key -> HTTP code or error name
        try:
            self.s.get(self.BASE, timeout=15)
            time.sleep(0.5)
        except Exception as exc:
            warn(f"NSE homepage (cookie warm-up) failed: {type(exc).__name__}")

    def reason(self, key: str) -> str:
        return self.status.get(key, "not requested")

    def get_json(self, path: str) -> Optional[Any]:
        url = f"{self.BASE}{path}" if path.startswith("/") else path
        try:
            r = self.s.get(url, timeout=20)
            self.status[path] = f"HTTP {r.status_code}"
            if r.status_code == 200:
                return r.json()
        except Exception as exc:
            self.status[path] = type(exc).__name__
        return None

    def get_bytes(self, url: str) -> Optional[bytes]:
        try:
            r = self.s.get(url, timeout=25)
            self.status[url] = f"HTTP {r.status_code}, {len(r.content)} bytes"
            if r.status_code == 200 and len(r.content) > 100:
                return r.content
        except Exception as exc:
            self.status[url] = type(exc).__name__
        return None


def yf_hist(ticker: str, period: str = "2y") -> Optional[pd.DataFrame]:
    if yf is None:
        return None
    try:
        df = yf.download(ticker, period=period, auto_adjust=True, progress=False, threads=False)
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna(subset=["Close"])
    except Exception:
        return None


def default_core_state() -> Dict[str, Any]:
    return {
        "valid_raw_history": [],
        "prev_band": None,
        "prev_exposure": None,
        "shock_days_remaining": 0,
        "caps": {
            "trend_on": False, "trend_above_streak": 0,
            "breadth_on": False, "breadth_ge6_streak": 0,
            "crash_on": False, "vix_lt22_streak": 0,
        },
    }


def load_state(today_iso: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Returns (working_state, pre_day_snapshot) so same-day re-runs are 100% idempotent."""
    raw = {}
    if STATE_PATH.exists():
        try:
            raw = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            raw = {}

    if raw.get("last_run_date") == today_iso and isinstance(raw.get("pre_day_state"), dict):
        # Same-day re-run: restore pre-day snapshot so streaks/smoothing never double-count
        base = copy.deepcopy(raw["pre_day_state"])
    else:
        base = {
            "valid_raw_history": raw.get("valid_raw_history", []),
            "prev_band": raw.get("prev_band"),
            "prev_exposure": raw.get("prev_exposure"),
            "shock_days_remaining": int(raw.get("shock_days_remaining", 0)),
            "caps": copy.deepcopy(raw.get("caps", default_core_state()["caps"])),
        }
    pre_day_snapshot = copy.deepcopy(base)
    base["prev_report_md"] = raw.get("prev_report_md")
    return base, pre_day_snapshot


def sort_by_date(df: pd.DataFrame, label: str) -> pd.DataFrame:
    """Sort NSE history oldest -> newest, so iloc[-1] really is the latest session."""
    if "EOD_TIMESTAMP" not in df.columns:
        warn(f"{label}: no EOD_TIMESTAMP column, row order is unverified")
        return df
    parsed = pd.to_datetime(df["EOD_TIMESTAMP"], format="%d-%b-%Y", errors="coerce")
    if parsed.isna().all():
        warn(f"{label}: EOD_TIMESTAMP could not be parsed, row order is unverified")
        return df
    return df.assign(_d=parsed).sort_values("_d", kind="stable").drop(columns="_d").reset_index(drop=True)


def upsert_csv_log(trade_date: str, row_dict: Dict[str, Any]) -> None:
    """Schema-locked CSV writer: archives legacy broken CSV and replaces same-day row on re-run."""
    existing_rows: List[Dict[str, Any]] = []
    if CSV_LOG_PATH.exists():
        try:
            with CSV_LOG_PATH.open("r", encoding="utf-8", newline="") as f:
                reader = csv.reader(f)
                header = next(reader, None)
            if header != CSV_COLUMNS:
                # Schema mismatch (broken legacy log) -> archive cleanly
                CSV_LOG_PATH.replace(CSV_LEGACY_PATH)
            else:
                with CSV_LOG_PATH.open("r", encoding="utf-8", newline="") as f:
                    for r in csv.DictReader(f):
                        if r.get("trade_date") != trade_date:
                            existing_rows.append(r)
        except Exception:
            CSV_LOG_PATH.replace(CSV_LEGACY_PATH)

    existing_rows.append(row_dict)
    with CSV_LOG_PATH.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        w.writeheader()
        for r in existing_rows:
            w.writerow({k: r.get(k, "") for k in CSV_COLUMNS})


def run_daily():
    now_ist = dt.datetime.now(IST)
    today = now_ist.date()
    t_iso = today.isoformat()
    nse = NSEClient()
    state, pre_day_snapshot = load_state(t_iso)

    # 1. Trading calendar check
    market_open = today.weekday() < 5
    try:
        hol = nse.get_json("/api/holiday-master?type=trading")
        if hol and isinstance(hol, dict):
            t_str = today.strftime("%d-%b-%Y").lower()
            for item in hol.get("CM", []):
                if str(item.get("tradingDate", "")).strip().lower() == t_str:
                    market_open = False
    except Exception:
        pass

    if not market_open:
        prev_md = state.get("prev_report_md") or "No previous report available."
        closed_md = (
            f"# NIRMAN 360 Market Index ({RULE_VERSION}) — Market Closed\n\n"
            f"- **As of:** {now_ist.strftime('%d-%b-%Y %H:%M IST')} | **Market:** Closed (Weekend/Holiday)\n\n"
            f"{prev_md}"
        )
        REPORT_MD_PATH.write_text(closed_md, encoding="utf-8")
        print("Market Closed — previous report carried forward.")
        return

    results: Dict[str, PillarResult] = {}
    warnings: List[str] = []

    # P1: Market Trend
    df50 = yf_hist("^NSEI", "2y")
    df500 = yf_hist("^CRSLDX", "2y")
    nse_n50 = None
    try:
        nse_all = nse.get_json("/api/allIndices")
        if nse_all and isinstance(nse_all, dict):
            for r in nse_all.get("data", []):
                if r.get("index") == "NIFTY 50":
                    nse_n50 = float(r.get("last", 0) or 0)
    except Exception:
        pass

    div_fail = False
    n50_c = n50_s200 = n500_c = n500_s200 = n50_1d_pct = n500_1d_pct = None
    try:
        if df50 is not None and len(df50) >= 205 and df500 is not None and len(df500) >= 205:
            c50, c500 = df50["Close"].astype(float), df500["Close"].astype(float)
            n50_c, n500_c = float(c50.iloc[-1]), float(c500.iloc[-1])
            n50_s20, n50_s50, n50_s200 = float(c50.tail(20).mean()), float(c50.tail(50).mean()), float(c50.tail(200).mean())
            n500_s20, n500_s50, n500_s200 = float(c500.tail(20).mean()), float(c500.tail(50).mean()), float(c500.tail(200).mean())
            n50_1d_pct = (n50_c / float(c50.iloc[-2]) - 1.0) * 100.0
            n500_1d_pct = (n500_c / float(c500.iloc[-2]) - 1.0) * 100.0
            if nse_n50 and abs(nse_n50 - n50_c) / nse_n50 > 0.005:
                div_fail = True
            p1_s, p1_r = score_p1_trend(n50_c, n50_s20, n50_s50, n50_s200, n500_c, n500_s20, n500_s50, n500_s200, c50.tail(21).tolist())
            results["P1"] = PillarResult("P1", p1_s, 15, f"N50={n50_c:.2f} (SMA200 {n50_s200:.1f}), N500={n500_c:.2f}", p1_r)
        else:
            results["P1"] = PillarResult("P1", None, 15, "Nifty 50/500 200d series unavailable", "DATA MISSING (Yahoo history < 205 bars)")
    except Exception as e:
        results["P1"] = PillarResult("P1", None, 15, f"P1 error: {e}", "DATA MISSING")

    # P2: Market Breadth
    raw_list = None
    try:
        raw_list = nse.get_bytes("https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv")
        if raw_list:
            syms = pd.read_csv(io.StringIO(raw_list.decode("utf-8", errors="ignore")))["Symbol"].dropna().astype(str).tolist()
            frames = []
            for i in range(0, len(syms), 100):
                chunk = [f"{s}.NS" for s in syms[i:i+100]]
                try:
                    raw = yf.download(chunk, period="15mo", auto_adjust=True, progress=False, threads=True)
                    if raw is not None and not raw.empty:
                        frames.append(raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]])
                except Exception:
                    continue
            if frames:
                closes = pd.concat(frames, axis=1)
                closes = closes.loc[:, ~closes.columns.duplicated()].dropna(axis=1, how="all")
                valid, excl = [], 0
                idx_m = abs(n500_1d_pct or 0.0) / 100.0
                for col in closes.columns:
                    s = closes[col].dropna()
                    if len(s) < 252 or (s <= 0).any():
                        excl += 1
                        continue
                    last_m = abs(float(s.iloc[-1]) / float(s.iloc[-2]) - 1.0)
                    if last_m > 0.20 and idx_m < 0.05:
                        excl += 1
                        continue
                    if len(s) >= 3 and s.iloc[-1] == s.iloc[-2] == s.iloc[-3]:
                        excl += 1
                        continue
                    valid.append(col)
                if len(valid) >= 0.90 * len(syms):
                    sub = closes[valid]
                    pct50_val = sum(1 for c in valid if sub[c].dropna().iloc[-1] > sub[c].dropna().tail(50).mean()) / len(valid) * 100.0
                    pct200_val = sum(1 for c in valid if sub[c].dropna().iloc[-1] > sub[c].dropna().tail(200).mean()) / len(valid) * 100.0
                    h5 = sum(int((sub[c].dropna().iloc[-5:] > sub[c].dropna().iloc[-257:-5].max()).sum()) for c in valid)
                    l5 = sum(int((sub[c].dropna().iloc[-5:] < sub[c].dropna().iloc[-257:-5].min()).sum()) for c in valid)
                    diffs = sub.diff().iloc[-5:]
                    adv5, dec5 = int((diffs > 0).sum().sum()), int((diffs < 0).sum().sum())
                    p2_s, p2_r = score_p2_breadth(pct50_val, pct200_val, h5, l5, adv5, dec5)
                    if results["P1"].score is not None and results["P1"].score >= 10 and pct50_val < 40:
                        warnings.append("Narrow rally")
                    results["P2"] = PillarResult("P2", p2_s, 15, f"Valid={len(valid)}/{len(syms)} (excl {excl}), H5/L5={h5}/{l5}, Adv5/Dec5={adv5}/{dec5}", p2_r)
                else:
                    results["P2"] = PillarResult("P2", None, 15, f"Valid {len(valid)} < 90% of {len(syms)}", "DATA MISSING (valid universe < 90%)")
            else:
                results["P2"] = PillarResult("P2", None, 15, "Constituent download failed", "DATA MISSING")
        else:
            results["P2"] = PillarResult("P2", None, 15, "Nifty 500 list unavailable from NSE", "DATA MISSING")
    except Exception as e:
        results["P2"] = PillarResult("P2", None, 15, f"P2 error: {e}", "DATA MISSING")

    # P3: Sector Strength (uses actual ok_off denominator)
    try:
        off_tickers = {
            "Bank": "^NSEBANK", "Auto": "^CNXAUTO", "Energy": "^CNXENERGY",
            "Power": "NIFTY_POWER.NS", "Metal": "^CNXMETAL", "Realty": "^CNXREALTY",
            "Infra": "^CNXINFRA", "PSE": "^CNXPSE", "Commodities": "^CNXCMDT", "ConsDur": "NIFTY_CONSR_DURBL.NS",
        }
        r63_n500 = (float(df500["Close"].iloc[-1]) / float(df500["Close"].iloc[-64]) - 1.0) * 100.0
        n_off = ok_off = 0
        for _, tk in off_tickers.items():
            d = yf_hist(tk, "6mo")
            if d is not None and len(d) >= 64:
                ok_off += 1
                r63 = (float(d["Close"].iloc[-1]) / float(d["Close"].iloc[-64]) - 1.0) * 100.0
                if (r63 - r63_n500) > 0:
                    n_off += 1
        d_fmcg, d_pharma, d_it = yf_hist("^CNXFMCG", "6mo"), yf_hist("^CNXPHARMA", "6mo"), yf_hist("^CNXIT", "6mo")
        if ok_off >= 7 and d_fmcg is not None and len(d_fmcg) >= 64 and d_pharma is not None and len(d_pharma) >= 64 and d_it is not None and len(d_it) >= 64:
            rs_fmcg = (float(d_fmcg["Close"].iloc[-1]) / float(d_fmcg["Close"].iloc[-64]) - 1.0) * 100.0 - r63_n500
            rs_pharma = (float(d_pharma["Close"].iloc[-1]) / float(d_pharma["Close"].iloc[-64]) - 1.0) * 100.0 - r63_n500
            rs_it = (float(d_it["Close"].iloc[-1]) / float(d_it["Close"].iloc[-64]) - 1.0) * 100.0 - r63_n500
            p3_s, def_led, p3_r = score_p3_sectors(n_off, ok_off, rs_fmcg, rs_pharma, rs_it)
            if def_led:
                warnings.append("Defensive-led")
            results["P3"] = PillarResult("P3", p3_s, 12, f"Off={n_off}/{ok_off}, FMCG RS={rs_fmcg:+.1f}, Pharma RS={rs_pharma:+.1f}, IT RS={rs_it:+.1f}", p3_r)
        else:
            results["P3"] = PillarResult("P3", None, 12, f"Only {ok_off}/10 offensive sectors returned 63d data", "DATA MISSING")
    except Exception as e:
        results["P3"] = PillarResult("P3", None, 12, f"P3 error: {e}", "DATA MISSING")

    # P4: Volatility & Risk
    vix_lvl = vix_1d_pct = None
    try:
        dfvix = yf_hist("^INDIAVIX", "3mo")
        if dfvix is not None and len(dfvix) >= 6 and df50 is not None and len(df50) >= 11:
            vc = dfvix["Close"].astype(float)
            vix_lvl = float(vc.iloc[-1])
            vix_1d_pct = (vix_lvl / float(vc.iloc[-2]) - 1.0) * 100.0
            vix_5d = (vix_lvl / float(vc.iloc[-6]) - 1.0) * 100.0
            c50 = df50["Close"].astype(float)
            gaps = sum(1 for i in range(-10, 0) if abs(float(df50["Open"].iloc[i]) / float(c50.iloc[i - 1]) - 1.0) > 0.01)
            falls = sum(1 for i in range(-10, 0) if (float(c50.iloc[i]) / float(c50.iloc[i - 1]) - 1.0) <= -0.015)
            p4_s, p4_r = score_p4_volatility(vix_lvl, vix_5d, gaps, falls)
            results["P4"] = PillarResult("P4", p4_s, 10, f"VIX={vix_lvl:.2f} (5d {vix_5d:+.1f}%), Gaps={gaps}, Falls={falls}", p4_r)
        else:
            results["P4"] = PillarResult("P4", None, 10, "VIX/Nifty 10d data unavailable", "DATA MISSING")
    except Exception as e:
        results["P4"] = PillarResult("P4", None, 10, f"P4 error: {e}", "DATA MISSING")

    # P5: FII & DII Flow
    try:
        fii_json = nse.get_json("/api/fiidiiTradeReact")
        fii_today = dii_today = None
        if fii_json and isinstance(fii_json, list):
            for row in fii_json:
                cat = str(row.get("category", "")).upper()
                raw_val = str(row.get("netValue", "")).replace(",", "").strip()
                if not raw_val or raw_val == "-":
                    continue
                val = float(raw_val)
                if "FII" in cat or "FPI" in cat:
                    fii_today = val
                elif "DII" in cat:
                    dii_today = val
        hist_df = pd.read_csv(FLOW_HISTORY_PATH) if FLOW_HISTORY_PATH.exists() else pd.DataFrame(columns=["date", "fii", "dii"])
        if fii_today is not None and dii_today is not None and t_iso not in hist_df["date"].astype(str).values:
            hist_df = pd.concat([hist_df, pd.DataFrame([{"date": t_iso, "fii": fii_today, "dii": dii_today}])], ignore_index=True)
            hist_df.to_csv(FLOW_HISTORY_PATH, index=False)

        fii_long_pct = None
        dmy = today.strftime("%d%m%Y")
        oi_bytes = nse.get_bytes(f"https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_{dmy}.csv")
        if oi_bytes:
            lines = oi_bytes.decode("utf-8", errors="ignore").splitlines()
            hdr_idx = next((i for i, l in enumerate(lines) if "Client Type" in l), None)
            if hdr_idx is not None:
                oi_df = pd.read_csv(io.StringIO("\n".join(lines[hdr_idx:])))
                oi_df.columns = [c.strip() for c in oi_df.columns]
                if "Client Type" in oi_df.columns and "Future Index Long" in oi_df.columns:
                    f_row = oi_df[oi_df["Client Type"].astype(str).str.strip().str.upper() == "FII"]
                    if not f_row.empty:
                        lng = float(f_row["Future Index Long"].iloc[0])
                        sht = float(f_row["Future Index Short"].iloc[0])
                        if (lng + sht) > 0:
                            fii_long_pct = lng / (lng + sht) * 100.0

        if len(hist_df) >= 20 and fii_long_pct is not None:
            f5, f20 = float(hist_df["fii"].tail(5).sum()), float(hist_df["fii"].tail(20).sum())
            d5, d20 = float(hist_df["dii"].tail(5).sum()), float(hist_df["dii"].tail(20).sum())
            p5_s, p5_r = score_p5_flows(f5, f20, d5, d20, fii_long_pct)
            results["P5"] = PillarResult("P5", p5_s, 10, f"FII 5d/20d={f5:+.0f}/{f20:+.0f}, DII={d5:+.0f}/{d20:+.0f}, Long%={fii_long_pct:.1f}%", p5_r)
        else:
            why = f"Accumulating 20d cash history ({len(hist_df)}/20d); FII Fut Long%={f'{fii_long_pct:.1f}%' if fii_long_pct is not None else 'NSE CSV unavailable'}"
            results["P5"] = PillarResult("P5", None, 10, why, "DATA MISSING (need 20d cash + OI)")
    except Exception as e:
        results["P5"] = PillarResult("P5", None, 10, f"P5 error: {e}", "DATA MISSING")

    # P6: Valuation (weekly Friday / 10-day cache)
    try:
        val_cache = json.loads(VALUATION_CACHE_PATH.read_text(encoding="utf-8")) if VALUATION_CACHE_PATH.exists() else {}
        if today.weekday() == 4 or not val_cache:
            frm = (today - dt.timedelta(days=365*5 + 10)).strftime("%d-%m-%Y")
            to = today.strftime("%d-%m-%Y")
            p_paths = {
                "NIFTY 50": f"/api/historical/indicesHistory?indexType=NIFTY%2050&from={frm}&to={to}",
                "MIDCAP 150": f"/api/historical/indicesHistory?indexType=NIFTY%20MIDCAP%20150&from={frm}&to={to}",
                "SMALLCAP 250": f"/api/historical/indicesHistory?indexType=NIFTY%20SMALLCAP%20250&from={frm}&to={to}",
            }
            j50 = nse.get_json(p_paths["NIFTY 50"])
            jm = nse.get_json(p_paths["MIDCAP 150"])
            js = nse.get_json(p_paths["SMALLCAP 250"])
            if j50 and jm and js:
                r50 = pd.DataFrame(j50.get("data", {}).get("indexCloseOnlineRecords", []))
                rm = pd.DataFrame(jm.get("data", {}).get("indexCloseOnlineRecords", []))
                rs = pd.DataFrame(js.get("data", {}).get("indexCloseOnlineRecords", []))
                if not r50.empty and not rm.empty and not rs.empty and "EOD_PE" in r50.columns:
                    # Oldest -> newest first, so the "latest" value below is really the latest session
                    r50, rm, rs = (sort_by_date(r50, "P6 NIFTY50"), sort_by_date(rm, "P6 MIDCAP"),
                                   sort_by_date(rs, "P6 SMALLCAP"))
                    pe50 = pd.to_numeric(r50["EOD_PE"], errors="coerce").dropna()
                    pb50 = pd.to_numeric(r50["EOD_PB"], errors="coerce").dropna()
                    pem = pd.to_numeric(rm["EOD_PE"], errors="coerce").dropna()
                    pes = pd.to_numeric(rs["EOD_PE"], errors="coerce").dropna()
                    if len(pe50) > 500 and len(pb50) > 500 and len(pem) > 500 and len(pes) > 500:
                        val_cache = {
                            "as_of": t_iso,
                            "pe_pct": float((pe50 <= pe50.iloc[-1]).mean() * 100.0),
                            "pb_pct": float((pb50 <= pb50.iloc[-1]).mean() * 100.0),
                            "mid_r": float(pem.iloc[-1] / pem.median()),
                            "small_r": float(pes.iloc[-1] / pes.median()),
                        }
                        VALUATION_CACHE_PATH.write_text(json.dumps(val_cache), encoding="utf-8")
                    else:
                        warn(f"P6: too few valid P/E rows (NIFTY50={len(pe50)}, need >500)")
                else:
                    warn(f"P6: response has no usable EOD_PE rows (columns: {list(r50.columns)[:6]})")
            else:
                got = {"NIFTY 50": j50, "MIDCAP 150": jm, "SMALLCAP 250": js}
                why = "; ".join(f"{k}: {nse.reason(p)}" for k, p in p_paths.items() if not got[k])
                warn(f"P6: NSE history fetch failed ({why})")
        if val_cache and (today - dt.date.fromisoformat(val_cache["as_of"])).days <= 10:
            p6_s, p6_r = score_p6_valuation(val_cache["pe_pct"], val_cache["pb_pct"], val_cache["mid_r"], val_cache["small_r"])
            results["P6"] = PillarResult("P6", p6_s, 10, f"PE%={val_cache['pe_pct']:.1f}, PB%={val_cache['pb_pct']:.1f} (as of {val_cache['as_of']})", p6_r)
        else:
            results["P6"] = PillarResult("P6", None, 10, "5Y NSE P/E & P/B history unavailable or stale (see log for HTTP status)", "DATA MISSING")
    except Exception as e:
        results["P6"] = PillarResult("P6", None, 10, f"P6 error: {e}", "DATA MISSING")

    # P7: Liquidity & Volume (Bhavcopy TOTTRDVAL)
    try:
        ymd = today.strftime("%Y%m%d")
        bhav = nse.get_bytes(f"https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{ymd}_F_0000.csv.zip")
        t_df = pd.read_csv(TURNOVER_HISTORY_PATH) if TURNOVER_HISTORY_PATH.exists() else pd.DataFrame(columns=["date", "turnover", "n50_ret"])
        if bhav and raw_list and n50_1d_pct is not None:
            with zipfile.ZipFile(io.BytesIO(bhav)) as zf:
                bdf = pd.read_csv(zf.open(zf.namelist()[0]))
            n500_set = set(pd.read_csv(io.StringIO(raw_list.decode("utf-8", errors="ignore")))["Symbol"].astype(str))
            sym_col = "TckrSymb" if "TckrSymb" in bdf.columns else "SYMBOL"
            val_col = "TtlTrfVal" if "TtlTrfVal" in bdf.columns else "TOTTRDVAL"
            if sym_col in bdf.columns and val_col in bdf.columns:
                tot_val = float(bdf[bdf[sym_col].isin(n500_set)][val_col].sum())
                if t_iso not in t_df["date"].astype(str).values:
                    t_df = pd.concat([t_df, pd.DataFrame([{"date": t_iso, "turnover": tot_val, "n50_ret": n50_1d_pct}])], ignore_index=True)
                    t_df.to_csv(TURNOVER_HISTORY_PATH, index=False)
        if len(t_df) >= 26:
            t5_t20 = float(t_df["turnover"].tail(5).mean()) / float(t_df["turnover"].tail(20).mean())
            sub_t = t_df.tail(26).reset_index(drop=True)
            d25 = sum(1 for i in range(1, len(sub_t)) if sub_t.loc[i, "n50_ret"] <= -0.25 and sub_t.loc[i, "turnover"] > sub_t.loc[i-1, "turnover"])
            p7_s, p7_r = score_p7_liquidity(t5_t20, d25)
            results["P7"] = PillarResult("P7", p7_s, 8, f"T5/T20={t5_t20:.2f}x, D25={d25}", p7_r)
        else:
            results["P7"] = PillarResult("P7", None, 8, f"Accumulating Bhavcopy turnover ({len(t_df)}/26d)", "DATA MISSING (need 26d history)")
    except Exception as e:
        results["P7"] = PillarResult("P7", None, 8, f"P7 error: {e}", "DATA MISSING")

    # P8: Global & Macro
    brent_1d_pct = None
    try:
        sp, tnx, fx, br = yf_hist("^GSPC", "1mo"), yf_hist("^TNX", "1mo"), yf_hist("INR=X", "1mo"), yf_hist("BZ=F", "1mo")
        if sp is not None and tnx is not None and fx is not None and br is not None and min(len(sp), len(tnx), len(fx), len(br)) >= 6:
            sp5 = (float(sp["Close"].iloc[-1]) / float(sp["Close"].iloc[-6]) - 1.0) * 100.0
            t5 = (float(tnx["Close"].iloc[-1]) - float(tnx["Close"].iloc[-6])) * 100.0
            fx5 = (float(fx["Close"].iloc[-1]) / float(fx["Close"].iloc[-6]) - 1.0) * 100.0
            br5 = (float(br["Close"].iloc[-1]) / float(br["Close"].iloc[-6]) - 1.0) * 100.0
            brent_1d_pct = (float(br["Close"].iloc[-1]) / float(br["Close"].iloc[-2]) - 1.0) * 100.0
            p8_s, p8_r = score_p8_global(sp5, t5, fx5, br5)
            results["P8"] = PillarResult("P8", p8_s, 8, f"SPX {sp5:+.1f}%, US10Y {t5:+.0f}bps, INR {fx5:+.2f}%, Brent {br5:+.1f}%", p8_r)
        else:
            results["P8"] = PillarResult("P8", None, 8, "Global macro Yahoo series unavailable", "DATA MISSING")
    except Exception as e:
        results["P8"] = PillarResult("P8", None, 8, f"P8 error: {e}", "DATA MISSING")

    # P9: Derivatives & Sentiment
    try:
        oc = nse.get_json("/api/option-chain-indices?symbol=NIFTY")
        if oc and isinstance(oc, dict) and n50_c:
            recs = oc.get("records", {})
            exps = recs.get("expiryDates", [])
            t_exp = exps[1] if (exps and exps[0] == today.strftime("%d-%b-%Y") and len(exps) > 1) else (exps[0] if exps else None)
            rows = [x for x in recs.get("data", []) if x.get("expiryDate") == t_exp]
            ce_oi = sum((x.get("CE") or {}).get("openInterest", 0) or 0 for x in rows)
            pe_oi = sum((x.get("PE") or {}).get("openInterest", 0) or 0 for x in rows)
            if ce_oi > 0 and rows:
                pcr = pe_oi / ce_oi
                strikes = sorted({x["strikePrice"] for x in rows if "strikePrice" in x})
                atm = min(strikes, key=lambda s: abs(s - n50_c))
                idx = strikes.index(atm)
                win = set(strikes[max(0, idx-5):idx+6])
                pw = sum((x.get("PE") or {}).get("changeinOpenInterest", 0) or 0 for x in rows if x.get("strikePrice") in win)
                cw = sum((x.get("CE") or {}).get("changeinOpenInterest", 0) or 0 for x in rows if x.get("strikePrice") in win)
                p9_s, p9_w, p9_r = score_p9_derivatives(pcr, pw, cw)
                warnings.extend(p9_w)
                results["P9"] = PillarResult("P9", p9_s, 7, f"PCR={pcr:.2f} ({t_exp}), ATM={atm}, PW={pw:+,.0f}, CW={cw:+,.0f}", p9_r)
            else:
                results["P9"] = PillarResult("P9", None, 7, "NSE Option Chain OI empty", "DATA MISSING")
        else:
            oc_reason = nse.reason("/api/option-chain-indices?symbol=NIFTY")
            warn(f"P9: NSE option chain unavailable ({oc_reason})")
            results["P9"] = PillarResult("P9", None, 7, f"NSE Option Chain unavailable ({oc_reason})", "DATA MISSING")
    except Exception as e:
        results["P9"] = PillarResult("P9", None, 7, f"P9 error: {e}", "DATA MISSING")

    # P10: Events & Shock
    try:
        shock_rem = int(state.get("shock_days_remaining", 0))
        if (brent_1d_pct is not None and abs(brent_1d_pct) >= 5.0) or (vix_1d_pct is not None and vix_1d_pct >= 15.0):
            shock_rem = 3
        if shock_rem > 0:
            results["P10"] = PillarResult("P10", 0, 5, f"Shock window active (Brent 1d={brent_1d_pct}, VIX 1d={vix_1d_pct})", "Shock window active -> 0")
            state["shock_days_remaining"] = shock_rem - 1
        elif EVENTS_PATH.exists():
            ev = json.loads(EVENTS_PATH.read_text(encoding="utf-8"))
            upd_str = ev.get("last_updated") or ev.get("updated") or "2000-01-01"
            upd = dt.date.fromisoformat(str(upd_str)[:10])
            if (today - upd).days > 90:
                results["P10"] = PillarResult("P10", None, 5, f"events_calendar.json >90d old ({upd})", "DATA MISSING")
            else:
                ev_dates = [dt.date.fromisoformat(str(x["date"])[:10]) for x in ev.get("events", []) if isinstance(x, dict) and x.get("date")]
                in_win = any(1 <= (d - today).days <= EVENT_WINDOW_DAYS for d in ev_dates)
                results["P10"] = PillarResult("P10", 2 if in_win else 5, 5, f"Event window={in_win}",
                                              f"Major event within {EVENT_WINDOW_DAYS} calendar days" if in_win else "No shock or major event")
        else:
            results["P10"] = PillarResult("P10", None, 5, "events_calendar.json missing", "DATA MISSING")
    except Exception as e:
        results["P10"] = PillarResult("P10", None, 5, f"P10 error: {e}", "DATA MISSING")

    # Section 8 Status & Aggregation
    safety_miss = any(results[k].score is None for k in SAFETY_PILLARS) or div_fail
    miss_non_safety = sum(PILLAR_MAX[k] for k in PILLAR_MAX if k not in SAFETY_PILLARS and results[k].score is None)
    avail = [r for r in results.values() if r.score is not None]
    avail_max = sum(r.max_score for r in avail)
    raw_score = math.floor(sum(r.score for r in avail) / avail_max * 100) if avail else 0

    if safety_miss or miss_non_safety > 20:
        status = "INCOMPLETE"
    elif miss_non_safety >= 11:
        status = "LOW CONFIDENCE"
    elif miss_non_safety > 0:
        status = "PARTIAL"
    else:
        status = "FULL"

    # Section 5 Caps
    caps_state = state["caps"]
    caps_on = []
    if n50_c and n50_s200 and n500_c and n500_s200:
        if n50_c <= n50_s200 or n500_c <= n500_s200:
            caps_state["trend_on"], caps_state["trend_above_streak"] = True, 0
        else:
            caps_state["trend_above_streak"] += 1
            if caps_state["trend_above_streak"] >= 3:
                caps_state["trend_on"] = False
        if caps_state["trend_on"]:
            caps_on.append(("Trend Cap", 49))
    if results["P2"].score is not None:
        if results["P2"].score <= 4:
            caps_state["breadth_on"], caps_state["breadth_ge6_streak"] = True, 0
        elif results["P2"].score >= 6:
            caps_state["breadth_ge6_streak"] += 1
            if caps_state["breadth_ge6_streak"] >= 2:
                caps_state["breadth_on"] = False
        if caps_state["breadth_on"]:
            caps_on.append(("Breadth Cap", 64))
    if vix_lvl is not None and n50_1d_pct is not None:
        if vix_lvl > 24.0 or n50_1d_pct <= -3.0:
            caps_state["crash_on"], caps_state["vix_lt22_streak"] = True, 0
        elif vix_lvl < 22.0:
            caps_state["vix_lt22_streak"] += 1
            if caps_state["vix_lt22_streak"] >= 3:
                caps_state["crash_on"] = False
        if caps_state["crash_on"]:
            caps_on.append(("Crash Cap", 34))

    smoothed = final_score = band = exposure = None
    prev_band = state.get("prev_band")
    if status != "INCOMPLETE":
        hist_raw = (state.get("valid_raw_history") or [])[-2:] + [raw_score]
        state["valid_raw_history"] = hist_raw
        smoothed = math.floor(sum(hist_raw) / len(hist_raw))
        cap_lim = min([c[1] for c in caps_on], default=100)
        final_score = min(smoothed, cap_lim)
        band = apply_hysteresis(final_score, prev_band, bool(caps_on))
        exposure = compute_exposure(final_score, band, state.get("prev_exposure"), any(c[0] == "Crash Cap" for c in caps_on))
        state["prev_band"], state["prev_exposure"] = band, exposure

    # Section 9 Markdown Report
    caps_str = ", ".join(f"{n} ({v})" for n, v in caps_on) if caps_on else "None"
    warn_str = ", ".join(warnings) if warnings else "None"
    miss_list = [f"{k} ({PILLAR_NAMES[k]})" for k in PILLAR_MAX if results[k].score is None]
    lines = [
        f"# NIRMAN 360 Market Index Report ({RULE_VERSION})",
        f"- **As of:** {now_ist.strftime('%d-%b-%Y %H:%M IST')} | **Market:** Open | **Rule:** {RULE_VERSION}",
        f"- **Raw:** {raw_score}/100 (based on {avail_max}/100 pillar points){' (provisional)' if status == 'INCOMPLETE' else ''} |**Smoothed (3-day):** {smoothed if smoothed is not None else 'suppressed'} | **Final:** {final_score if final_score is not None else 'suppressed'} | **Band:** {band or 'suppressed'} | **Previous band:** {prev_band or 'None'} | **Exposure target:** {f'{exposure}%' if exposure is not None else 'suppressed'}",
        f"- **Caps ON:** {caps_str} | **Warnings:** {warn_str} | **Data status:** {status}",
        f"- **Missing:** {', '.join(miss_list) if miss_list else 'None'}",
        "",
        "| Pillar | Score | Exact data | 1-line reason |",
        "|---|---|---|---|",
    ]
    for k in [f"P{i}" for i in range(1, 11)]:
        r = results[k]
        sc_txt = f"{r.score}/{r.max_score}" if r.score is not None else "DATA MISSING"
        lines.append(f"| {k}. {PILLAR_NAMES[k]} | {sc_txt} | {r.exact_data} | {r.reason} |")
    lines.append("\n*Disclaimer: Yeh ek personal analytical framework hai, SEBI-registered investment advice nahi.*")
    md_text = "\n".join(lines)

    REPORT_MD_PATH.write_text(md_text, encoding="utf-8")

    # Save idempotent state
    state["last_run_date"] = t_iso
    state["pre_day_state"] = pre_day_snapshot
    state["prev_report_md"] = md_text
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")

    # Schema-locked CSV upsert
    row_dict = {
        "date_ist": now_ist.strftime("%d-%b-%Y %H:%M IST"),
        "trade_date": t_iso,
        "rule_version": RULE_VERSION,
        "status": status,
        "raw": raw_score,
        "smoothed": smoothed if smoothed is not None else "",
        "final": final_score if final_score is not None else "",
        "band": band or "",
        "exposure": exposure if exposure is not None else "",
        "caps": caps_str,
        "warnings": warn_str,
    }
    for i in range(1, 11):
        k = f"P{i}"
        row_dict[k] = results[k].score if results[k].score is not None else ""
    upsert_csv_log(t_iso, row_dict)

    print(f"Completed: status={status}, raw={raw_score}, final={final_score}, band={band}")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        run_selftest()
    else:
        run_daily()
