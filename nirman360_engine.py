#!/usr/bin/env python3
"""
NIRMAN 360 Market Index — v4.0 Automated Live Engine
Personal analytical framework (NOT SEBI-registered investment advice).
Strictly enforces v4.0 rules: zero fabrication, NSE-first hierarchy,
adjusted prices, data validation, caps, 3-day smoothing, hysteresis,
exposure interpolation, Section 9 report, and Rule 10 CSV log.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import math
import os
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
STATE_PATH = DATA_DIR / "state.json"
FLOW_HISTORY_PATH = DATA_DIR / "fii_dii_history.csv"
TURNOVER_HISTORY_PATH = DATA_DIR / "turnover_history.csv"
OI_SNAPSHOT_PATH = DATA_DIR / "prev_oi_snapshot.json"
VALUATION_CACHE_PATH = DATA_DIR / "valuation_cache.json"
EVENTS_PATH = ROOT_DIR / "events_calendar.json"

PILLAR_MAX = {
    "P1": 15,
    "P2": 15,
    "P3": 12,
    "P4": 10,
    "P5": 10,
    "P6": 10,
    "P7": 8,
    "P8": 8,
    "P9": 7,
    "P10": 5,
}
SAFETY_PILLARS = {"P1", "P2", "P4"}
PILLAR_NAMES = {
    "P1": "Market Trend",
    "P2": "Market Breadth",
    "P3": "Sector Strength",
    "P4": "Volatility & Risk",
    "P5": "FII & DII Flow",
    "P6": "Valuation (weekly)",
    "P7": "Liquidity & Volume",
    "P8": "Global & Macro",
    "P9": "Derivatives & Sentiment",
    "P10": "Events & Shock",
}
TIE_BREAK_ORDER = ["P1", "P2", "P4", "P7", "P3", "P5", "P6", "P8", "P9", "P10"]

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
    score: Optional[int]  # None means DATA MISSING
    max_score: int
    exact_data: str
    reason: str
    raw_fields: Dict[str, Any] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)


# =============================================================================
# Pure Scoring Functions (Unit-tested at all v4.0 boundaries)
# =============================================================================


def score_p1_trend(
    n50_close: float,
    n50_sma20: float,
    n50_sma50: float,
    n50_sma200: float,
    n500_close: float,
    n500_sma20: float,
    n500_sma50: float,
    n500_sma200: float,
    n50_closes_last_21: List[float],
) -> Tuple[int, str]:
    """P1: Market Trend (0-15). Strict '>' for MAs."""
    a = (2 if n50_close > n50_sma200 else 0) + (2 if n50_close > n50_sma50 else 0) + (1 if n50_close > n50_sma20 else 0)
    b = (2 if n500_close > n500_sma200 else 0) + (2 if n500_close > n500_sma50 else 0) + (1 if n500_close > n500_sma20 else 0)

    # C: Price structure (last 21 closes: index -21..-2 is t-20..t-1, index -1 is t)
    prev_20 = n50_closes_last_21[-21:-1]
    h20 = max(prev_20)
    l20 = min(prev_20)
    c_today = n50_closes_last_21[-1]

    if c_today < l20:
        c_score, struct_lbl = 0, "Breakdown (<L20)"
    elif c_today > h20:
        c_score, struct_lbl = 5, "Breakout (>H20)"
    else:
        recent_10 = n50_closes_last_21[-10:]       # t-9..t
        prior_10 = n50_closes_last_21[-20:-10]     # t-19..t-10
        hh = max(recent_10) > max(prior_10)
        hl = min(recent_10) > min(prior_10)
        if hh and hl:
            c_score, struct_lbl = 4, "Range HH+HL"
        elif hh or hl:
            c_score, struct_lbl = 2, f"Range {'HH' if hh else 'HL'} only"
        else:
            c_score, struct_lbl = 0, "Range LH+LL"
    return a + b + c_score, f"N50={a}/5, N500={b}/5, Struct={c_score}/5 ({struct_lbl})"


def score_p2_breadth(
    pct50: float,
    pct200: float,
    h5: int,
    l5: int,
    adv5: int,
    dec5: int,
) -> Tuple[int, str]:
    """P2: Market Breadth (0-15)."""
    a = 5 if pct50 >= 60 else (4 if pct50 >= 50 else (2 if pct50 >= 35 else 0))
    b = 4 if pct200 >= 60 else (3 if pct200 >= 50 else (1 if pct200 >= 35 else 0))

    if (h5 + l5) < 25:
        c = 1
    elif l5 == 0:
        c = 3
    else:
        r_hl = h5 / l5
        c = 3 if r_hl >= 2.0 else (2 if r_hl >= 1.0 else (1 if r_hl >= 0.5 else 0))

    if dec5 == 0 and adv5 > 0:
        d = 3
    elif adv5 == 0 and dec5 == 0:
        d = 1
    else:
        r_ad = adv5 / dec5
        d = 3 if r_ad >= 1.5 else (2 if r_ad >= 1.0 else (1 if r_ad >= 0.67 else 0))

    return a + b + c + d, f">SMA50={a}/5, >SMA200={b}/4, 52W={c}/3, A/D={d}/3"


def score_p3_sectors(
    n_off_outperform: int,
    fmcg_rs: float,
    pharma_rs: float,
    it_rs: float,
) -> Tuple[int, bool, str]:
    """P3: Sector Strength (0-12), with Defensive-led override (max 4)."""
    off_score = math.floor(6 * n_off_outperform / 10)
    def_out = (1 if fmcg_rs > 0 else 0) + (1 if pharma_rs > 0 else 0)
    def_score = 0 if def_out == 2 else (2 if def_out == 1 else 3)
    it_score = 3 if it_rs > 0 else 1

    total = off_score + def_score + it_score
    defensive_led = (fmcg_rs > 0 and pharma_rs > 0 and n_off_outperform <= 3)
    if defensive_led:
        total = min(total, 4)
    return total, defensive_led, f"Off={off_score}/6 ({n_off_outperform}/10), Def={def_score}/3, IT={it_score}/3"


def score_p4_volatility(
    vix_level: float,
    vix_5d_chg_pct: float,
    gaps_10d: int,
    falls_10d: int,
) -> Tuple[int, str]:
    """P4: Volatility & Risk (0-10). Boundaries: 14, 18, 22."""
    s_lvl = 4 if vix_level < 14 else (2 if vix_level < 18 else (1 if vix_level <= 22 else 0))
    s_chg = 2 if vix_5d_chg_pct <= -5.0 else (1 if vix_5d_chg_pct < 10.0 else 0)
    s_gap = 2 if gaps_10d == 0 else (1 if gaps_10d == 1 else 0)
    s_fal = 2 if falls_10d == 0 else (1 if falls_10d == 1 else 0)
    return s_lvl + s_chg + s_gap + s_fal, f"VIX={s_lvl}/4, VIX5d={s_chg}/2, Gaps={s_gap}/2, Falls={s_fal}/2"


def score_p5_flows(
    fii_5d: float,
    fii_20d: float,
    dii_5d: float,
    dii_20d: float,
    fii_long_pct: float,
) -> Tuple[int, str]:
    """P5: FII & DII Flow (0-10)."""
    a = 2 if fii_5d >= 5000 else (0 if fii_5d <= -5000 else 1)
    b = 2 if fii_20d >= 15000 else (0 if fii_20d <= -15000 else 1)
    c = 1 if dii_5d > 0 else 0
    d = 1 if dii_20d > 0 else 0
    e = 4 if fii_long_pct >= 60 else (3 if fii_long_pct >= 50 else (1 if fii_long_pct >= 40 else 0))
    return a + b + c + d + e, f"FII5d={a}/2, FII20d={b}/2, DII={c+d}/2, Long%={e}/4"


def score_p6_valuation(
    pe_pct: float,
    pb_pct: float,
    mid_ratio: float,
    small_ratio: float,
) -> Tuple[int, str]:
    """P6: Valuation (0-10, weekly)."""
    a = 5 if pe_pct <= 40 else (3 if pe_pct < 70 else (1 if pe_pct < 90 else 0))
    b = 2 if pb_pct <= 50 else (1 if pb_pct < 80 else 0)
    avg_r = (mid_ratio + small_ratio) / 2.0
    c = 3 if avg_r <= 1.00 else (1 if avg_r < 1.20 else 0)
    return a + b + c, f"PE%={a}/5, PB%={b}/2, Mid/Small={c}/3 (avg {avg_r:.2f}x)"


def score_p7_liquidity(t5_t20_ratio: float, d25_count: int) -> Tuple[int, str]:
    """P7: Liquidity & Volume (0-8)."""
    a = 4 if t5_t20_ratio >= 1.05 else (2 if t5_t20_ratio >= 0.90 else 1)
    b = 4 if d25_count <= 2 else (2 if d25_count <= 4 else 0)
    return a + b, f"T5/T20={a}/4, D25={b}/4"


def score_p8_global(
    sp500_5d_pct: float,
    us10y_5d_bps: float,
    usdinr_5d_pct: float,
    brent_5d_pct: float,
) -> Tuple[int, str]:
    """P8: Global & Macro (0-8)."""
    a = 2 if sp500_5d_pct >= 1.0 else (0 if sp500_5d_pct <= -1.0 else 1)
    b = 2 if us10y_5d_bps <= -10.0 else (0 if us10y_5d_bps >= 10.0 else 1)
    c = 2 if usdinr_5d_pct <= -0.3 else (0 if usdinr_5d_pct >= 0.3 else 1)
    d = 2 if brent_5d_pct <= -3.0 else (0 if brent_5d_pct >= 3.0 else 1)
    return a + b + c + d, f"SPX={a}/2, US10Y={b}/2, INR={c}/2, Brent={d}/2"


def score_p9_derivatives(pcr: float, pw: float, cw: float) -> Tuple[int, List[str], str]:
    """P9: Derivatives & Sentiment (0-7)."""
    warnings = []
    if 0.90 <= pcr <= 1.20:
        a = 4
    elif (0.80 <= pcr < 0.90) or (1.20 < pcr <= 1.30):
        a = 2
    elif pcr > 1.30:
        a = 2
        warnings.append("FEAR: contrarian watch")
    else:
        a = 0
        warnings.append("COMPLACENCY: caution")

    if pw > 0 and pw >= 1.2 * cw:
        b, oi_lbl = 3, "Put writing support"
    elif cw > 0 and cw >= 1.2 * pw:
        b, oi_lbl = 0, "Call writing resistance"
    elif pw <= 0 and cw <= 0:
        b, oi_lbl = 1, "Unwinding"
    else:
        b, oi_lbl = 2, "Balanced"
    return a + b, warnings, f"PCR={a}/4, OI={b}/3 ({oi_lbl})"


def band_for_score(score: int) -> Tuple[int, int, str, float, float]:
    for lo, hi, name, e_lo, e_hi in BANDS:
        if lo <= score <= hi:
            return lo, hi, name, e_lo, e_hi
    return 0, 34, "High-Risk / Defensive", 0.0, 20.0


def apply_hysteresis(final_score: int, prev_band: Optional[str], any_cap_on: bool) -> str:
    """Section 6 Hysteresis: +/-3 buffer on boundaries (35, 50, 65, 80); skipped downward if Cap ON."""
    _, _, direct_band, _, _ = band_for_score(final_score)
    if not prev_band:
        return direct_band

    order = [b[2] for b in reversed(BANDS)]  # Defensive(0) -> Strong Bull(4)
    if prev_band not in order:
        return direct_band

    prev_idx = order.index(prev_band)
    direct_idx = order.index(direct_band)
    if direct_idx == prev_idx:
        return prev_band

    boundaries = [35, 50, 65, 80]
    if direct_idx > prev_idx:
        # Moving UP: need final >= boundary + 3 for each step
        curr = prev_idx
        while curr < direct_idx and final_score >= boundaries[curr] + 3:
            curr += 1
        return order[curr]
    else:
        # Moving DOWN: Cap ON skips buffer immediately
        if any_cap_on:
            return direct_band
        curr = prev_idx
        while curr > direct_idx and final_score <= boundaries[curr - 1] - 3:
            curr -= 1
        return order[curr]


def compute_exposure(
    final_score: int,
    band_name: str,
    prev_exposure: Optional[float],
    crash_cap_on: bool,
) -> float:
    """Section 7 linear interpolation within band + max 15pp daily move (unless Crash Cap ON)."""
    for lo, hi, name, e_lo, e_hi in BANDS:
        if name == band_name:
            clamped = max(lo, min(hi, final_score))
            raw_exp = e_lo + (clamped - lo) / (hi - lo) * (e_hi - e_lo)
            if prev_exposure is not None and not crash_cap_on:
                delta = raw_exp - prev_exposure
                if abs(delta) > 15.0:
                    raw_exp = prev_exposure + (15.0 if delta > 0 else -15.0)
            return round(raw_exp, 1)
    return 0.0


# =============================================================================
# NSE & Yahoo Finance Live Data Client
# =============================================================================


class NSEClient:
    BASE = "https://www.nseindia.com"
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.nseindia.com/",
    }

    def __init__(self) -> None:
        self.s = requests.Session()
        self.s.headers.update(self.HEADERS)
        self._warmed = False

    def warm(self) -> None:
        if self._warmed:
            return
        try:
            self.s.get(self.BASE, timeout=15)
            time.sleep(0.6)
            self._warmed = True
        except Exception:
            pass

    def get_json(self, path: str) -> Optional[Any]:
        self.warm()
        url = f"{self.BASE}{path}" if path.startswith("/") else path
        for _ in range(2):
            try:
                r = self.s.get(url, timeout=20)
                if r.status_code == 200:
                    return r.json()
                self._warmed = False
                self.warm()
            except Exception:
                time.sleep(1.0)
        return None

    def get_bytes(self, url: str) -> Optional[bytes]:
        self.warm()
        try:
            r = self.s.get(url, timeout=25)
            if r.status_code == 200 and len(r.content) > 100:
                return r.content
        except Exception:
            pass
        return None


def load_state() -> Dict[str, Any]:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "valid_raw_history": [],
        "prev_band": None,
        "prev_exposure": None,
        "prev_report_summary": None,
        "caps": {
            "trend_on": False,
            "trend_above_streak": 0,
            "breadth_on": False,
            "breadth_ge6_streak": 0,
            "crash_on": False,
            "vix_lt22_streak": 0,
        },
        "shock_days_remaining": 0,
    }


def save_state(state: Dict[str, Any]) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def yf_history(ticker: str, period: str = "2y") -> Optional[pd.DataFrame]:
    try:
        df = yf.download(ticker, period=period, auto_adjust=True, progress=False, threads=False)
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna(subset=["Close"])
    except Exception:
        return None


def fetch_nifty500_symbols(nse: NSEClient) -> Optional[List[str]]:
    raw = nse.get_bytes("https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv")
    if not raw:
        raw = nse.get_bytes("https://archives.nseindia.com/content/indices/ind_nifty500list.csv")
    if not raw:
        return None
    df = pd.read_csv(io.BytesIO(raw))
    col = "Symbol" if "Symbol" in df.columns else df.columns[2]
    syms = [str(x).strip() for x in df[col].dropna().tolist() if str(x).strip()]
    return syms if len(syms) >= 450 else None


def is_nse_trading_day(nse: NSEClient, today: dt.date) -> Tuple[bool, str]:
    if today.weekday() >= 5:
        return False, "Weekend"
    hol = nse.get_json("/api/holiday-master?type=trading")
    if hol and isinstance(hol, dict):
        cm_list = hol.get("CM", [])
        today_str = today.strftime("%d-%b-%Y")
        for item in cm_list:
            if str(item.get("tradingDate", "")).strip().lower() == today_str.lower():
                return False, f"NSE Holiday ({item.get('description', 'Holiday')})"
    return True, "Open"


# =============================================================================
# Pillar Collectors
# =============================================================================


def collect_p1_and_cap_indices(nse: NSEClient) -> Tuple[PillarResult, Dict[str, Any], bool]:
    """Fetch Nifty 50 & Nifty 500 adjusted series; cross-check NSE vs Yahoo (>0.5% => INCOMPLETE)."""
    cap_info: Dict[str, Any] = {}
    divergence_fail = False

    df50 = yf_history("^NSEI", period="2y")
    df500 = yf_history("^CRSLDX", period="2y")

    nse_all = nse.get_json("/api/allIndices")
    nse_n50_close = None
    nse_n500_close = None
    nse_vix = None
    nse_date = None
    if nse_all and isinstance(nse_all, dict):
        nse_date = nse_all.get("timestamp")
        for row in nse_all.get("data", []):
            idx = row.get("index", "")
            if idx == "NIFTY 50":
                nse_n50_close = float(row.get("last", 0) or 0)
            elif idx == "NIFTY 500":
                nse_n500_close = float(row.get("last", 0) or 0)
            elif idx == "INDIA VIX":
                nse_vix = float(row.get("last", 0) or 0)
    cap_info["nse_vix"] = nse_vix
    cap_info["nse_timestamp"] = nse_date

    if df50 is None or len(df50) < 205 or df500 is None or len(df500) < 205:
        return (
            PillarResult("P1", None, 15, "Nifty 50/500 200-day series unavailable", "Safety pillar data missing"),
            cap_info,
            False,
        )

    c50 = df50["Close"].astype(float)
    c500 = df500["Close"].astype(float)
    n50_last = float(c50.iloc[-1])
    n500_last = float(c500.iloc[-1])
    last_dt = c50.index[-1].strftime("%d-%b-%Y")

    # Rule 4: NSE vs fallback divergence > 0.5% => INCOMPLETE
    if nse_n50_close and nse_n50_close > 0:
        div = abs(nse_n50_close - n50_last) / nse_n50_close
        cap_info["nse_yf_divergence_pct"] = round(div * 100, 3)
        if div > 0.005:
            divergence_fail = True

    n50_sma20 = float(c50.rolling(20).mean().iloc[-1])
    n50_sma50 = float(c50.rolling(50).mean().iloc[-1])
    n50_sma200 = float(c50.rolling(200).mean().iloc[-1])
    n500_sma20 = float(c500.rolling(20).mean().iloc[-1])
    n500_sma50 = float(c500.rolling(50).mean().iloc[-1])
    n500_sma200 = float(c500.rolling(200).mean().iloc[-1])
    n50_1d_pct = (n50_last / float(c50.iloc[-2]) - 1.0) * 100.0

    cap_info.update(
        {
            "n50_close": n50_last,
            "n50_sma20": n50_sma20,
            "n50_sma200": n50_sma200,
            "n500_close": n500_last,
            "n500_sma200": n500_sma200,
            "n50_1d_pct": n50_1d_pct,
            "df50": df50,
            "df500": df500,
        }
    )

    sc, detail = score_p1_trend(
        n50_last,
        n50_sma20,
        n50_sma50,
        n50_sma200,
        n500_last,
        n500_sma20,
        n500_sma50,
        n500_sma200,
        c50.iloc[-21:].tolist(),
    )
    exact = (
        f"N50={n50_last:.2f} (SMA20/50/200: {n50_sma20:.1f}/{n50_sma50:.1f}/{n50_sma200:.1f}); "
        f"N500={n500_last:.2f} (SMA200: {n500_sma200:.1f}) [{last_dt}, NSE/Yahoo Adjusted]"
    )
    return (
        PillarResult(
            "P1",
            sc,
            15,
            exact,
            detail,
            raw_fields={"n50_close": n50_last, "n500_close": n500_last, "n50_1d_pct": round(n50_1d_pct, 2)},
        ),
        cap_info,
        divergence_fail,
    )


def collect_p2_breadth(nse: NSEClient, n500_1d_pct: Optional[float]) -> PillarResult:
    """P2: Nifty 500 constituent-level breadth with Rule 6 validation & >=90% valid check."""
    syms = fetch_nifty500_symbols(nse)
    if not syms:
        return PillarResult("P2", None, 15, "Nifty 500 constituent list unavailable from NSE", "DATA MISSING")

    tickers = [f"{s}.NS" for s in syms]
    # Batch download in chunks of 100 for reliability
    close_frames = []
    for i in range(0, len(tickers), 100):
        chunk = tickers[i : i + 100]
        try:
            raw = yf.download(chunk, period="15mo", auto_adjust=True, progress=False, threads=True)
            if raw is not None and not raw.empty:
                c = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]]
                close_frames.append(c)
        except Exception:
            continue

    if not close_frames:
        return PillarResult("P2", None, 15, "Constituent adjusted price download failed", "DATA MISSING")

    closes = pd.concat(close_frames, axis=1)
    closes = closes.loc[:, ~closes.columns.duplicated()]

    # Rule 6 data validation
    valid_cols = []
    excluded = 0
    idx_move = abs(n500_1d_pct or 0.0) / 100.0
    for col in closes.columns:
        s = closes[col].dropna()
        if len(s) < 5:
            excluded += 1
            continue
        if (s <= 0).any():
            excluded += 1
            continue
        # Last session >20% move not matching index
