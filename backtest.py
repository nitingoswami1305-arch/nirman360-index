#!/usr/bin/env python3
"""
NIRMAN 360 — 20 Distinct Historical Strategies x 20-Year Mega Tournament (v3.1)
Tests 20 genuinely different trading & investing schools (1957-2026) on 20 years
of NSE Nifty 500 data (2006 warmup -> 2007-2026 evaluation):

  S01: Classic Turtle (Donchian 50H/20L)       [Donchian 1960s / Dennis 1983]
  S02: Bollinger Band Squeeze Breakout         [John Bollinger, 1983]
  S03: Keltner Channel Trend (EMA20+2xATR)     [Chester Keltner 1960 / Raschke 1980s]
  S04: Supertrend(10,3) Trend Follower         [Olivier Seban, 2009]
  S05: ADX + DI Strong-Trend (>25)             [J. Welles Wilder Jr., 1978]
  S06: MACD(12,26,9) Zero-Line Crossover       [Gerald Appel, 1979]
  S07: Ichimoku Cloud Breakout                 [Goichi Hosoda, 1969]
  S08: Parabolic SAR Trend Rider               [J. Welles Wilder Jr., 1978]
  S09: Dual-EMA Crossover (20/50)              [Donchian / Haurlan, 1960s]
  S10: 12-1M Institutional Momentum (Monthly)  [Jegadeesh & Titman, 1993]
  S11: Dual Momentum + Cash Shield (Monthly)   [Gary Antonacci, 2012/2014]
  S12: Low-Volatility Anomaly (Monthly)        [Haugen & Heins, 1972/1975]
  S13: RSI(2) Panic Dip-Buyer                  [Larry Connors, 2008]
  S14: Bollinger Lower-Band Mean-Reversion     [John Bollinger, 1983]
  S15: Stochastic Oversold Bounce              [George C. Lane, ~1957]
  S16: OBV + 2x Volume Spike Breakout          [Joseph Granville, 1963]
  S17: NR7 Volatility Contraction Breakout     [Toby Crabel, 1990]
  S18: 52-Week High Proximity (Monthly)        [George & Hwang, 2004]
  S19: Contrarian Beaten-Down Reversal         [De Bondt & Thaler, 1985]
  S20: NIRMAN 360 v1.1 Multi-Factor (2xATR)    [Custom NSE Framework, 2026]

Fair Rules: ₹1,00,000 Start · Max 10 Positions (10% each) · 0.25% Cost/Side · Zero Lookahead
Completely separate from scanner.py, paper_trader.py, turtle_scanner.py, turtle_paper_trader.py.
Outputs: reports/backtest_report.md , data/backtest_trades.csv , data/backtest_yearly_returns.csv
"""

import logging
import math
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import requests

try:
    import yfinance as yf
except ImportError:
    yf = None

# ============================== CONFIG ==============================
UNIVERSE_FILE = "universe/nifty500.csv"
NSE_N500_URL = "https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv"
REPORT_FILE = "reports/backtest_report.md"
TRADES_CSV = "data/backtest_trades.csv"
YEARLY_CSV = "data/backtest_yearly_returns.csv"

IST = timezone(timedelta(hours=5, minutes=30))
START_DATE = "2005-06-01"
EVAL_START = "2007-01-01"          # 20 calendar years: 2007..2026
BATCH_SIZE = 75
START_CAPITAL = 100_000.0
MAX_POSITIONS = 10
COST_PER_SIDE = 0.0025             # 0.25% per side
MIN_TURNOVER_CR = 5.0              # ₹5 Cr avg daily turnover
MONTE_CARLO_RUNS = 10_000
BLOCK_SIZE_DAYS = 5

BENCH_PRIMARY = "^NSEI"            # Nifty 50
BENCH_FALLBACK = "^BSESN"          # BSE Sensex (covers 2005-2007 pre-NSEI history)

log = logging.getLogger("mega_tournament_v31")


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


def _clean_ohlcv(frame, min_rows=260):
    if frame is None or getattr(frame, "empty", True):
        return None
    req = ["Open", "High", "Low", "Close", "Volume"]
    if not all(col in frame.columns for col in req):
        return None
    df = frame[req].astype(float).dropna(subset=["Close"])
    df = df[df["Close"] > 0]
    if len(df) < min_rows:
        return None
    df["Open"] = df["Open"].where(df["Open"] > 0, df["Close"]).fillna(df["Close"])
    df["High"] = df["High"].where(df["High"] > 0, df["Close"]).fillna(df["Close"])
    df["Low"] = df["Low"].where(df["Low"] > 0, df["Close"]).fillna(df["Close"])
    df["Volume"] = df["Volume"].fillna(0.0).clip(lower=0.0)
    if getattr(df.index, "tz", None) is not None:
        df.index = df.index.tz_localize(None)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df


def download_single(sym):
    for attempt in range(4):
        try:
            frame = yf.Ticker(sym).history(start=START_DATE, interval="1d", auto_adjust=True)
            cleaned = _clean_ohlcv(frame, min_rows=260)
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
                    chunk, start=START_DATE, interval="1d", group_by="ticker",
                    auto_adjust=True, progress=False, threads=False,
                )
                if raw is not None and not getattr(raw, "empty", True):
                    break
            except Exception as exc:
                log.warning("Batch %d attempt %d fail: %s", i, attempt + 1, exc)
            time.sleep(2.0 * (attempt + 1))
        if raw is None or getattr(raw, "empty", True):
            continue
        for s in chunk:
            try:
                frame = raw[s] if isinstance(raw.columns, pd.MultiIndex) else raw
                cleaned = _clean_ohlcv(frame, min_rows=260)
                if cleaned is not None:
                    got[s] = cleaned
            except Exception:
                continue
        time.sleep(0.8)
    return got


def build_benchmark(bench_data):
    n50 = bench_data.get(BENCH_PRIMARY)
    bsx = bench_data.get(BENCH_FALLBACK)
    if n50 is None and bsx is None:
        raise SystemExit("Both Nifty 50 and Sensex benchmark downloads failed.")
    if n50 is None:
        return bsx["Close"].copy(), "BSE Sensex"
    if bsx is None:
        return n50["Close"].copy(), "Nifty 50"

    n_c = n50["Close"]
    b_c = bsx["Close"]
    first_n = n_c.index[0]
    pre = b_c[b_c.index < first_n]
    if len(pre) > 0:
        b_ref = float(b_c.reindex([first_n], method="nearest").iloc[0])
        scale = float(n_c.iloc[0]) / b_ref if b_ref > 0 else 1.0
        stitched = pd.concat([pre * scale, n_c]).sort_index()
        stitched = stitched[~stitched.index.duplicated(keep="last")]
        return stitched, "Nifty 50 (2007+ stitched)"
    return n_c.copy(), "Nifty 50"


# ==================== TECHNICAL INDICATOR HELPERS ====================
def compute_supertrend(h, l, c, period=10, mult=3.0):
    prev_c = c.shift(1)
    tr = pd.concat([(h - l), (h - prev_c).abs(), (l - prev_c).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    hl2 = (h + l) / 2.0
    upper_b = (hl2 + mult * atr).values
    lower_b = (hl2 - mult * atr).values
    cv = c.values
    n = len(cv)
    f_up = np.copy(upper_b)
    f_lo = np.copy(lower_b)
    bull = np.zeros(n, dtype=bool)
    for k in range(1, n):
        if np.isnan(f_up[k]) or np.isnan(f_lo[k]):
            bull[k] = False
            continue
        if not np.isnan(f_up[k - 1]):
            f_up[k] = upper_b[k] if (upper_b[k] < f_up[k - 1] or cv[k - 1] > f_up[k - 1]) else f_up[k - 1]
        if not np.isnan(f_lo[k - 1]):
            f_lo[k] = lower_b[k] if (lower_b[k] > f_lo[k - 1] or cv[k - 1] < f_lo[k - 1]) else f_lo[k - 1]
        if bull[k - 1]:
            bull[k] = False if cv[k] < f_lo[k] else True
        else:
            bull[k] = True if cv[k] > f_up[k] else False
    return pd.Series(bull, index=c.index)


def compute_parabolic_sar_bull(h, l, step=0.02, max_af=0.20):
    hv, lv = h.values, l.values
    n = len(hv)
    bull = np.zeros(n, dtype=bool)
    if n < 3:
        return pd.Series(bull, index=h.index)
    is_up = True
    sar = lv[0]
    ep = hv[0]
    af = step
    for k in range(1, n):
        prev_sar = sar
        sar = prev_sar + af * (ep - prev_sar)
        if is_up:
            if k >= 2:
                sar = min(sar, lv[k - 1], lv[k - 2])
            else:
                sar = min(sar, lv[k - 1])
            if lv[k] < sar:
                is_up = False
                sar = ep
                ep = lv[k]
                af = step
            else:
                if hv[k] > ep:
                    ep = hv[k]
                    af = min(af + step, max_af)
        else:
            if k >= 2:
                sar = max(sar, hv[k - 1], hv[k - 2])
            else:
                sar = max(sar, hv[k - 1])
            if hv[k] > sar:
                is_up = True
                sar = ep
                ep = hv[k]
                af = step
            else:
                if lv[k] < ep:
                    ep = lv[k]
                    af = min(af + step, max_af)
        bull[k] = is_up
    return pd.Series(bull, index=h.index)


def compute_adx_di(h, l, c, period=14):
    up_move = h.diff()
    down_move = -l.diff()
    plus_dm = up_move.where((up_move > down_move) & (up_move > 0), 0.0)
    minus_dm = down_move.where((down_move > up_move) & (down_move > 0), 0.0)
    prev_c = c.shift(1)
    tr = pd.concat([(h - l), (h - prev_c).abs(), (l - prev_c).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean().replace(0, np.nan)
    plus_di = 100.0 * plus_dm.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean() / atr
    minus_di = 100.0 * minus_dm.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean() / atr
    dx = 100.0 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    adx = dx.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    return adx, plus_di, minus_di


def compute_rsi(c, period=2):
    delta = c.diff()
    gain = delta.clip(lower=0.0).ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    loss = (-delta.clip(upper=0.0)).ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100.0 - (100.0 / (1.0 + rs))


# ==================== FEATURE MATRIX BUILDER ====================
def build_feature_matrices(raw_stocks, bench_close):
    all_dates = bench_close.index[bench_close.index >= pd.Timestamp(EVAL_START)]
    if len(all_dates) < 250:
        raise SystemExit(f"Insufficient benchmark dates after {EVAL_START}: {len(all_dates)}")

    syms = sorted(raw_stocks.keys())
    n_days, n_syms = len(all_dates), len(syms)
    log.info("Building 2D NumPy feature matrices: %d days x %d stocks...", n_days, n_syms)

    M = {
        "Open": np.full((n_days, n_syms), np.nan, dtype=np.float32),
        "Close": np.full((n_days, n_syms), np.nan, dtype=np.float32),
        "ATR14": np.full((n_days, n_syms), np.nan, dtype=np.float32),
        "Mom12_1": np.full((n_days, n_syms), -999.0, dtype=np.float32),
        "VolAdjMom": np.full((n_days, n_syms), -999.0, dtype=np.float32),
        "RS63": np.full((n_days, n_syms), -999.0, dtype=np.float32),
        "NegVol": np.full((n_days, n_syms), -999.0, dtype=np.float32),
        "Near52W": np.full((n_days, n_syms), -999.0, dtype=np.float32),
        "NegRSI2": np.full((n_days, n_syms), -999.0, dtype=np.float32),
        "NegStoch": np.full((n_days, n_syms), -999.0, dtype=np.float32),
        "DepthDD": np.full((n_days, n_syms), -999.0, dtype=np.float32),
    }

    # Exact entry & exit boolean matrices for all 20 distinct strategies
    sig_keys = [
        "E01", "X01", "E02", "X02", "E03", "X03", "E04", "X04", "E05", "X05",
        "E06", "X06", "E07", "X07", "E08", "X08", "E09", "X09",
        "E10", "E11", "E12",
        "E13", "X13", "E14", "X14", "E15", "X15",
        "E16", "X16", "E17", "X17", "E18",
        "E19", "X19", "E20",
    ]
    B = {k: np.zeros((n_days, n_syms), dtype=bool) for k in sig_keys}

    bench_ret63 = bench_close / bench_close.shift(63) - 1.0

    for j, sym in enumerate(syms):
        df = raw_stocks[sym]
        c, o, h, l, v = df["Close"], df["Open"], df["High"], df["Low"], df["Volume"]
        b63 = bench_ret63.reindex(c.index).ffill().bfill()

        # Core moving averages & liquidity
        s20 = c.rolling(20).mean()
        s50 = c.rolling(50).mean()
        s200 = c.rolling(200).mean()
        e20 = c.ewm(span=20, adjust=False).mean()
        e50 = c.ewm(span=50, adjust=False).mean()
        t_cr = (c * v).rolling(20).mean() / 1e7
        v_avg20 = v.rolling(20).mean()
        liquid = t_cr >= MIN_TURNOVER_CR
        above200 = c > s200
        base = liquid & above200

        # Volatility & ATR
        prev_c = c.shift(1)
        tr = pd.concat([(h - l), (h - prev_c).abs(), (l - prev_c).abs()], axis=1).max(axis=1)
        atr14 = tr.ewm(alpha=1.0 / 14.0, adjust=False, min_periods=14).mean()
        log_ret = np.log(c / prev_c)
        ann_vol = (log_ret.rolling(252).std() * math.sqrt(252)).replace(0, np.nan)

        # Returns & Ranking Factors
        ret_3m = c / c.shift(63) - 1.0
        ret_6m = c / c.shift(126) - 1.0
        ret_12m = c / c.shift(252) - 1.0
        mom12_1 = c.shift(21) / c.shift(252) - 1.0          # Jegadeesh-Titman 12-1M
        vol_adj_mom = (0.5 * ret_6m + 0.5 * ret_12m) / ann_vol
        rs63 = (ret_3m - b63) * 100.0

        # Channels & Highs/Lows
        h20_p = h.shift(1).rolling(20).max()
        h50_p = h.shift(1).rolling(50).max()
        h252_p = h.shift(1).rolling(252).max()
        l20_p = l.shift(1).rolling(20).min()
        near52w = c / h252_p.replace(0, np.nan)

        # Bollinger Bands (20, 2)
        std20 = c.rolling(20).std()
        bb_up = s20 + 2.0 * std20
        bb_lo = s20 - 2.0 * std20
        bb_width = (bb_up - bb_lo) / s20.replace(0, np.nan)
        bb_squeeze = bb_width.shift(1) <= bb_width.shift(1).rolling(126).quantile(0.20)

        # Keltner Channel (EMA20 +/- 2xATR14)
        kc_up = e20 + 2.0 * atr14

        # Supertrend (10, 3)
        st_bull = compute_supertrend(h, l, c, period=10, mult=3.0)

        # ADX + DI (14)
        adx, pdi, mdi = compute_adx_di(h, l, c, period=14)

        # MACD (12, 26, 9)
        macd_line = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
        macd_sig = macd_line.ewm(span=9, adjust=False).mean()

        # Ichimoku Cloud (zero lookahead: Span A & B shifted forward 26 bars)
        tenkan = (h.rolling(9).max() + l.rolling(9).min()) / 2.0
        kijun = (h.rolling(26).max() + l.rolling(26).min()) / 2.0
        span_a = ((tenkan + kijun) / 2.0).shift(26)
        span_b = ((h.rolling(52).max() + l.rolling(52).min()) / 2.0).shift(26)
        cloud_top = pd.concat([span_a, span_b], axis=1).max(axis=1)

        # Parabolic SAR
        psar_bull = compute_parabolic_sar_bull(h, l, step=0.02, max_af=0.20)

        # RSI(2)
        rsi2 = compute_rsi(c, period=2)

        # Slow Stochastic (14, 3, 3)
        l14 = l.rolling(14).min()
        h14 = h.rolling(14).max()
        fast_k = 100.0 * (c - l14) / (h14 - l14).replace(0, np.nan)
        slow_k = fast_k.rolling(3).mean()
        slow_d = slow_k.rolling(3).mean()

        # OBV (On-Balance Volume)
        obv = (np.sign(c.diff().fillna(0.0)) * v).cumsum()
        obv_h50_p = obv.shift(1).rolling(50).max()

        # NR7 (Narrowest Range of 7 days)
        day_range = h - l
        nr7_prev = day_range.shift(1) <= day_range.shift(1).rolling(7).min()

        # Store numeric matrices
        M["Open"][:, j] = o.reindex(all_dates).values
        M["Close"][:, j] = c.reindex(all_dates).values
        M["ATR14"][:, j] = atr14.reindex(all_dates).values
        M["Mom12_1"][:, j] = mom12_1.reindex(all_dates).fillna(-999.0).values
        M["VolAdjMom"][:, j] = vol_adj_mom.reindex(all_dates).fillna(-999.0).values
        M["RS63"][:, j] = rs63.reindex(all_dates).fillna(-999.0).values
        M["NegVol"][:, j] = (-ann_vol).reindex(all_dates).fillna(-999.0).values
        M["Near52W"][:, j] = near52w.reindex(all_dates).fillna(-999.0).values
        M["NegRSI2"][:, j] = (-rsi2).reindex(all_dates).fillna(-999.0).values
        M["NegStoch"][:, j] = (-slow_k).reindex(all_dates).fillna(-999.0).values
        M["DepthDD"][:, j] = (1.0 - near52w).reindex(all_dates).fillna(-999.0).values

        def put(key, series):
            B[key][:, j] = series.reindex(all_dates).fillna(False).values

        # S01: Classic Turtle (50H/20L)
        put("E01", base & (c > h50_p))
        put("X01", c < l20_p)

        # S02: Bollinger Band Squeeze Breakout
        put("E02", base & bb_squeeze & (c > bb_up))
        put("X02", c < s20)

        # S03: Keltner Channel Trend
        put("E03", base & (c > kc_up))
        put("X03", c < e20)

        # S04: Supertrend(10,3)
        put("E04", base & st_bull & (rs63 > 0))
        put("X04", ~st_bull)

        # S05: ADX + DI Strong Trend
        put("E05", base & (adx > 25.0) & (pdi > mdi))
        put("X05", (mdi > pdi) | (adx < 20.0))

        # S06: MACD Zero-Line Cross
        put("E06", base & (macd_line > 0) & (macd_line > macd_sig) & (macd_line.shift(1) <= macd_sig.shift(1)))
        put("X06", macd_line < macd_sig)

        # S07: Ichimoku Cloud Breakout
        put("E07", base & (c > cloud_top) & (tenkan > kijun))
        put("X07", c < kijun)

        # S08: Parabolic SAR Trend Rider
        put("E08", base & psar_bull & (~psar_bull.shift(1).fillna(False)))
        put("X08", ~psar_bull)

        # S09: Dual-EMA Crossover (20/50)
        put("E09", base & (e20 > e50) & (e50 > s200) & (c > h20_p))
        put("X09", c < e50)

        # S10: 12-1M Institutional Momentum (Monthly)
        put("E10", base & (mom12_1 > 0))

        # S11: Dual Momentum + Cash Shield (Monthly)
        put("E11", base & (vol_adj_mom > 0))

        # S12: Low-Volatility Anomaly (Monthly)
        put("E12", base & (ret_6m > 0))

        # S13: RSI(2) Panic Dip-Buyer
        put("E13", base & (rsi2 < 10.0))
        put("X13", rsi2 > 70.0)

        # S14: Bollinger Lower-Band Mean-Reversion
        put("E14", base & (c < bb_lo))
        put("X14", c > s20)

        # S15: Stochastic Oversold Bounce
        put("E15", base & (slow_k < 25.0) & (slow_k > slow_d) & (slow_k.shift(1) <= slow_d.shift(1)))
        put("X15", slow_k > 80.0)

        # S16: OBV + 2x Volume Spike Breakout
        put("E16", base & (v > 2.0 * v_avg20) & (obv > obv_h50_p) & (c > prev_c))
        put("X16", c < l20_p)

        # S17: NR7 Volatility Contraction Breakout
        put("E17", base & nr7_prev & (c > h.shift(1)))
        put("X17", c < l20_p)

        # S18: 52-Week High Proximity (Monthly)
        put("E18", base & (near52w >= 0.85))

        # S19: Contrarian Beaten-Down Reversal (down >=30% from 52W High, reclaims SMA50)
        put("E19", liquid & (near52w <= 0.70) & (c > s50) & (prev_c <= s50.shift(1)) & (v > 1.2 * v_avg20))
        put("X19", (c < s50) | (c < l20_p))

        # S20: NIRMAN 360 v1.1 Multi-Factor (2xATR trailing stop)
        put("E20", base & (c > e20) & (e20 > e50) & (rs63 > 0) & (near52w >= 0.90))

    b_s200 = bench_close.rolling(200).mean()
    b_dd = bench_close / bench_close.rolling(252).max() - 1.0
    crash_arr = ((bench_close < b_s200) & (b_dd <= -0.10)).reindex(all_dates).fillna(False).values
    bear_arr = (bench_close < b_s200).reindex(all_dates).fillna(False).values

    return all_dates, syms, M, B, crash_arr, bear_arr


# ==================== SIMULATION ENGINES ====================
def simulate_event_strategy(name, all_dates, syms, M, elig_mat, exit_mat, rank_mat, crash_arr,
                            max_pos=MAX_POSITIONS, atr_mult=None, max_hold_days=None,
                            skip_gap_up=0.02, use_crash_cap=True):
    n_days = len(all_dates)
    open_m, close_m, atr_m = M["Open"], M["Close"], M["ATR14"]
    cash = START_CAPITAL
    positions = {}
    pending_buys = []
    pending_sells = set()
    trades = []
    eq_vals = np.empty(n_days, dtype=np.float64)
    weight = 1.0 / max_pos

    for i in range(n_days):
        # 1. Pending sells at T Open
        for idx in list(pending_sells):
            if idx in positions:
                op = open_m[i, idx]
                if not np.isnan(op) and op > 0:
                    px = float(op) * (1.0 - COST_PER_SIDE)
                    pos = positions.pop(idx)
                    cash += pos["qty"] * px
                    ret_pct = (px / pos["entry_px"] - 1.0) * 100.0
                    trades.append({
                        "Symbol": syms[idx].replace(".NS", ""),
                        "EntryDate": str(all_dates[pos["entry_i"]].date()),
                        "ExitDate": str(all_dates[i].date()),
                        "HoldDays": (all_dates[i] - all_dates[pos["entry_i"]]).days,
                        "Return_pct": round(ret_pct, 2),
                        "PnL_INR": round(pos["qty"] * (px - pos["entry_px"]), 2),
                    })
        pending_sells.clear()

        port_val = cash + sum(
            pos["qty"] * (float(open_m[i, idx]) if not np.isnan(open_m[i, idx]) else pos["last_px"])
            for idx, pos in positions.items()
        )

        # 2. Pending buys at T Open
        if pending_buys and len(positions) < max_pos:
            for idx, sig_c in pending_buys:
                if len(positions) >= max_pos:
                    break
                if idx in positions:
                    continue
                op = open_m[i, idx]
                if np.isnan(op) or op <= 0:
                    continue
                if skip_gap_up and sig_c > 0 and (float(op) / sig_c - 1.0) > skip_gap_up:
                    continue
                alloc = min(port_val * weight, cash)
                px = float(op) * (1.0 + COST_PER_SIDE)
                qty = int(alloc // px)
                if qty <= 0:
                    continue
                cash -= qty * px
                t_stop = -1.0
                if atr_mult is not None and i > 0 and not np.isnan(atr_m[i - 1, idx]):
                    t_stop = px - atr_mult * float(atr_m[i - 1, idx])
                positions[idx] = {
                    "qty": qty, "entry_px": px, "entry_i": i,
                    "trail_stop": t_stop, "last_px": float(op),
                }
        pending_buys.clear()

        # 3. Mark-to-market & exit check at T Close
        eq = cash
        for idx, pos in positions.items():
            cl = close_m[i, idx]
            if not np.isnan(cl) and cl > 0:
                pos["last_px"] = float(cl)
                eq += pos["qty"] * float(cl)
                should_exit = False
                if exit_mat is not None and exit_mat[i, idx]:
                    should_exit = True
                if atr_mult is not None and not np.isnan(atr_m[i, idx]):
                    new_stop = float(cl) - atr_mult * float(atr_m[i, idx])
                    if new_stop > pos["trail_stop"]:
                        pos["trail_stop"] = new_stop
                    if float(cl) < pos["trail_stop"]:
                        should_exit = True
                if max_hold_days is not None and (i - pos["entry_i"]) >= max_hold_days:
                    should_exit = True
                if should_exit:
                    pending_sells.add(idx)
            else:
                eq += pos["qty"] * pos["last_px"]
        eq_vals[i] = eq

        # 4. Queue new entries for T+1 Open
        if (not use_crash_cap) or (not crash_arr[i]):
            free_slots = max_pos - (len(positions) - len(pending_sells))
            if free_slots > 0:
                cands = np.where(elig_mat[i])[0]
                if len(cands) > 0:
                    scores = rank_mat[i, cands]
                    order = np.argsort(-scores)
                    for k in order:
                        idx = int(cands[k])
                        if idx not in positions and scores[k] > -900:
                            cl = float(close_m[i, idx]) if not np.isnan(close_m[i, idx]) else 0.0
                            pending_buys.append((idx, cl))
                            if len(pending_buys) >= free_slots + 5:
                                break

    return compute_stats(name, all_dates, eq_vals, trades)


def simulate_monthly_factor(name, all_dates, syms, M, elig_mat, rank_mat,
                            max_pos=MAX_POSITIONS, buffer_rank=20,
                            cash_shield=False, bear_arr=None):
    n_days = len(all_dates)
    open_m, close_m = M["Open"], M["Close"]
    cash = START_CAPITAL
    positions = {}
    pending_buys = []
    pending_sells = set()
    trades = []
    eq_vals = np.empty(n_days, dtype=np.float64)
    weight = 1.0 / max_pos

    rebal = np.zeros(n_days, dtype=bool)
    for i in range(n_days):
        if i == 0 or all_dates[i].month != all_dates[i - 1].month:
            rebal[i] = True

    for i in range(n_days):
        for idx in list(pending_sells):
            if idx in positions:
                op = open_m[i, idx]
                if not np.isnan(op) and op > 0:
                    px = float(op) * (1.0 - COST_PER_SIDE)
                    pos = positions.pop(idx)
                    cash += pos["qty"] * px
                    ret_pct = (px / pos["entry_px"] - 1.0) * 100.0
                    trades.append({
                        "Symbol": syms[idx].replace(".NS", ""),
                        "EntryDate": str(all_dates[pos["entry_i"]].date()),
                        "ExitDate": str(all_dates[i].date()),
                        "HoldDays": (all_dates[i] - all_dates[pos["entry_i"]]).days,
                        "Return_pct": round(ret_pct, 2),
                        "PnL_INR": round(pos["qty"] * (px - pos["entry_px"]), 2),
                    })
        pending_sells.clear()

        port_val = cash + sum(
            pos["qty"] * (float(open_m[i, idx]) if not np.isnan(open_m[i, idx]) else pos["last_px"])
            for idx, pos in positions.items()
        )

        if pending_buys and len(positions) < max_pos:
            for idx in pending_buys:
                if len(positions) >= max_pos:
                    break
                if idx in positions:
                    continue
                op = open_m[i, idx]
                if np.isnan(op) or op <= 0:
                    continue
                alloc = min(port_val * weight, cash)
                px = float(op) * (1.0 + COST_PER_SIDE)
                qty = int(alloc // px)
                if qty <= 0:
                    continue
                cash -= qty * px
                positions[idx] = {"qty": qty, "entry_px": px, "entry_i": i, "last_px": float(op)}
        pending_buys.clear()

        eq = cash
        for idx, pos in positions.items():
            cl = close_m[i, idx]
            if not np.isnan(cl) and cl > 0:
                pos["last_px"] = float(cl)
                eq += pos["qty"] * float(cl)
            else:
                eq += pos["qty"] * pos["last_px"]
        eq_vals[i] = eq

        if rebal[i]:
            if cash_shield and bear_arr is not None and bear_arr[i]:
                for idx in positions:
                    pending_sells.add(idx)
                continue
            cands = np.where(elig_mat[i])[0]
            if len(cands) == 0:
                continue
            scores = rank_mat[i, cands]
            order = np.argsort(-scores)
            ranked = [int(cands[k]) for k in order if scores[k] > -900]
            keep_set = set(ranked[:buffer_rank])
            for idx in positions:
                if idx not in keep_set:
                    pending_sells.add(idx)
            free_slots = max_pos - (len(positions) - len(pending_sells))
            if free_slots > 0:
                for idx in ranked:
                    if idx not in positions:
                        pending_buys.append(idx)
                        if len(pending_buys) >= free_slots + 3:
                            break

    return compute_stats(name, all_dates, eq_vals, trades)


# ==================== STATS, BOOTSTRAP & REPORT ====================
def compute_yearly_returns(eq_s):
    yearly = {}
    years = sorted(eq_s.index.year.unique())
    prev_end = float(eq_s.iloc[0])
    for yr in years:
        sub = eq_s[eq_s.index.year == yr]
        if len(sub) == 0:
            continue
        end_v = float(sub.iloc[-1])
        ret = (end_v / prev_end - 1.0) * 100.0 if prev_end > 0 else 0.0
        yearly[yr] = round(ret, 1)
        prev_end = end_v
    return yearly


def compute_stats(name, all_dates, eq_vals, trades):
    eq_s = pd.Series(eq_vals, index=all_dates)
    years = max((eq_s.index[-1] - eq_s.index[0]).days / 365.25, 0.5)
    cagr = ((eq_s.iloc[-1] / START_CAPITAL) ** (1.0 / years) - 1.0) * 100.0
    dd_s = (eq_s / eq_s.cummax() - 1.0) * 100.0
    max_dd = float(dd_s.min())
    calmar = cagr / abs(max_dd) if max_dd < 0 else 0.0
    daily_r = eq_s.pct_change().dropna()
    sharpe = float(daily_r.mean() / daily_r.std() * math.sqrt(252)) if daily_r.std() > 0 else 0.0

    tdf = pd.DataFrame(trades)
    n_trades = len(tdf)
    win_rate = float((tdf["Return_pct"] > 0).mean() * 100.0) if n_trades else 0.0
    gross_win = float(tdf[tdf["PnL_INR"] > 0]["PnL_INR"].sum()) if n_trades else 0.0
    gross_loss = abs(float(tdf[tdf["PnL_INR"] <= 0]["PnL_INR"].sum())) if n_trades else 1.0
    pf = gross_win / gross_loss if gross_loss > 0 else 0.0
    avg_hold = float(tdf["HoldDays"].mean()) if n_trades else 0.0

    yearly = compute_yearly_returns(eq_s)
    y_vals = list(yearly.values())
    return {
        "name": name, "eq_s": eq_s, "daily_r": daily_r, "tdf": tdf, "years": years,
        "end_val": float(eq_s.iloc[-1]), "cagr": cagr, "max_dd": max_dd,
        "calmar": calmar, "sharpe": sharpe, "n_trades": n_trades,
        "win_rate": win_rate, "pf": pf, "avg_hold": avg_hold,
        "yearly": yearly, "pos_yrs": sum(1 for v in y_vals if v > 0),
        "total_yrs": len(y_vals),
        "worst_yr": min(y_vals) if y_vals else 0.0,
        "best_yr": max(y_vals) if y_vals else 0.0,
    }


def block_bootstrap(daily_r, n_runs=MONTE_CARLO_RUNS, block=BLOCK_SIZE_DAYS):
    arr = daily_r.values
    n = len(arr)
    if n < block * 4:
        return None
    rng = np.random.default_rng(42)
    n_blocks = int(math.ceil(n / block))
    starts = rng.integers(0, n - block + 1, size=(n_runs, n_blocks))
    end_vals = np.empty(n_runs)
    max_dds = np.empty(n_runs)
    for k in range(n_runs):
        idx = np.concatenate([np.arange(s, s + block) for s in starts[k]])[:n]
        path = START_CAPITAL * np.cumprod(1.0 + arr[idx])
        end_vals[k] = path[-1]
        peak = np.maximum.accumulate(path)
        max_dds[k] = ((path / peak) - 1.0).min() * 100.0
    return {
        "pct_profitable": float((end_vals > START_CAPITAL).mean() * 100.0),
        "med_end": float(np.median(end_vals)),
        "p05_end": float(np.percentile(end_vals, 5)),
        "med_dd": float(np.median(max_dds)),
        "p95_dd": float(np.percentile(max_dds, 5)),
    }


def run_all_20_distinct(all_dates, syms, M, B, crash_arr, bear_arr):
    return [
        simulate_event_strategy("S01: Classic Turtle (50H/20L)", all_dates, syms, M, B["E01"], B["X01"], M["VolAdjMom"], crash_arr),
        simulate_event_strategy("S02: Bollinger Squeeze", all_dates, syms, M, B["E02"], B["X02"], M["VolAdjMom"], crash_arr),
        simulate_event_strategy("S03: Keltner Channel", all_dates, syms, M, B["E03"], B["X03"], M["VolAdjMom"], crash_arr),
        simulate_event_strategy("S04: Supertrend(10,3)", all_dates, syms, M, B["E04"], B["X04"], M["RS63"], crash_arr),
        simulate_event_strategy("S05: ADX+DI Trend (>25)", all_dates, syms, M, B["E05"], B["X05"], M["RS63"], crash_arr),
        simulate_event_strategy("S06: MACD Zero-Cross", all_dates, syms, M, B["E06"], B["X06"], M["RS63"], crash_arr),
        simulate_event_strategy("S07: Ichimoku Cloud", all_dates, syms, M, B["E07"], B["X07"], M["RS63"], crash_arr),
        simulate_event_strategy("S08: Parabolic SAR", all_dates, syms, M, B["E08"], B["X08"], M["RS63"], crash_arr),
        simulate_event_strategy("S09: Dual-EMA (20/50)", all_dates, syms, M, B["E09"], B["X09"], M["VolAdjMom"], crash_arr),
        simulate_monthly_factor("S10: 12-1M Momentum", all_dates, syms, M, B["E10"], M["Mom12_1"], buffer_rank=20),
        simulate_monthly_factor("S11: Dual-Mom Cash Shield", all_dates, syms, M, B["E11"], M["VolAdjMom"], buffer_rank=20, cash_shield=True, bear_arr=bear_arr),
        simulate_monthly_factor("S12: Low-Vol Anomaly", all_dates, syms, M, B["E12"], M["NegVol"], buffer_rank=25),
        simulate_event_strategy("S13: RSI(2) Dip-Buyer", all_dates, syms, M, B["E13"], B["X13"], M["NegRSI2"], crash_arr, max_hold_days=10, skip_gap_up=0.05),
        simulate_event_strategy("S14: BB Lower-Band Rev", all_dates, syms, M, B["E14"], B["X14"], M["NegRSI2"], crash_arr, max_hold_days=15, skip_gap_up=0.05),
        simulate_event_strategy("S15: Stochastic Bounce", all_dates, syms, M, B["E15"], B["X15"], M["NegStoch"], crash_arr, max_hold_days=15, skip_gap_up=0.05),
        simulate_event_strategy("S16: OBV + 2xVol Spike", all_dates, syms, M, B["E16"], B["X16"], M["RS63"], crash_arr),
        simulate_event_strategy("S17: NR7 Coil Breakout", all_dates, syms, M, B["E17"], B["X17"], M["RS63"], crash_arr, atr_mult=2.0),
        simulate_monthly_factor("S18: 52W-High Proximity", all_dates, syms, M, B["E18"], M["Near52W"], buffer_rank=25),
        simulate_event_strategy("S19: Contrarian Reversal", all_dates, syms, M, B["E19"], B["X19"], M["DepthDD"], crash_arr, use_crash_cap=False),
        simulate_event_strategy("S20: NIRMAN 360 v1.1", all_dates, syms, M, B["E20"], None, M["RS63"], crash_arr, atr_mult=2.0),
    ]


def _fmt_yr(val):
    if val is None:
        return "—"
    return f"+{val:.0f}%" if val >= 0 else f"{val:.0f}%"


def write_report(results, bench_stats, bench_label, all_dates, n_stocks, mc):
    now = datetime.now(IST)
    results_sorted = sorted(results, key=lambda r: r["calmar"], reverse=True)
    winner = results_sorted[0]
    years = sorted(bench_stats["yearly"].keys())

    os.makedirs(os.path.dirname(YEARLY_CSV), exist_ok=True)
    yr_rows = []
    for r in results_sorted + [bench_stats]:
        row = {"Strategy": r["name"], "CAGR_%": round(r["cagr"], 2), "MaxDD_%": round(r["max_dd"], 2), "Calmar": round(r["calmar"], 2)}
        for y in years:
            row[str(y)] = r["yearly"].get(y, "")
        yr_rows.append(row)
    pd.DataFrame(yr_rows).to_csv(YEARLY_CSV, index=False)

    if len(winner["tdf"]) > 0:
        winner["tdf"].to_csv(TRADES_CSV, index=False)

    lines = [
        "# NIRMAN 360 — 20 Distinct Strategies x 20-Year Mega Tournament (v3.1)",
        f"**Run:** {now:%d %b %Y, %H:%M IST} · **Period:** {all_dates[0].date()} to {all_dates[-1].date()} ({winner['years']:.1f} yrs) · **Stocks:** {n_stocks}",
        f"**Fair Rules:** ₹1,00,000 Start · Max 10 Positions (10% each) · 0.25% Cost/Side · Turnover ≥ ₹{MIN_TURNOVER_CR:.0f} Cr · Zero Lookahead",
        "",
        "## 1. 20-Year Grand Leaderboard (Sorted by Calmar Ratio)",
        "| # | Strategy | End Value | CAGR | Max DD | Calmar | Sharpe | Win% | PF | Avg Hold | +Yrs | Worst Yr |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for rank, r in enumerate(results_sorted, 1):
        badge = " 🏆" if rank == 1 else (" 🥈" if rank == 2 else (" 🥉" if rank == 3 else ""))
        lines.append(
            f"| {rank} | {r['name']}{badge} | ₹{r['end_val']:,.0f} | {r['cagr']:+.2f}% | {r['max_dd']:.2f}% | "
            f"{r['calmar']:.2f} | {r['sharpe']:.2f} | {r['win_rate']:.1f}% | {r['pf']:.2f} | "
            f"{r['avg_hold']:.0f}d | {r['pos_yrs']}/{r['total_yrs']} | {r['worst_yr']:+.0f}% |"
        )
    lines.append(
        f"| — | **{bench_label} Buy & Hold** | ₹{bench_stats['end_val']:,.0f} | {bench_stats['cagr']:+.2f}% | "
        f"{bench_stats['max_dd']:.2f}% | {bench_stats['calmar']:.2f} | {bench_stats['sharpe']:.2f} | — | — | — | "
        f"{bench_stats['pos_yrs']}/{bench_stats['total_yrs']} | {bench_stats['worst_yr']:+.0f}% |"
    )

    crash_yrs = [y for y in [2008, 2011, 2018, 2019, 2020, 2022] if y in years]
    if crash_yrs:
        lines.extend([
            "",
            "## 2. Bear & Crash Year Stress Scorecard (Top 10 vs Benchmark)",
            "| Strategy | " + " | ".join(str(y) for y in crash_yrs) + " |",
            "|---|" + "|".join(["---:"] * len(crash_yrs)) + "|",
        ])
        for r in results_sorted[:10] + [bench_stats]:
            vals = " | ".join(_fmt_yr(r["yearly"].get(y)) for y in crash_yrs)
            lines.append(f"| {r['name']} | {vals} |")

    def add_yearly_table(title, subset):
        lines.extend([
            "",
            f"## {title}",
            "| Year | " + " | ".join(r["name"].split(":")[0] for r in subset) + " | Bench |",
            "|---:|" + "|".join(["---:"] * (len(subset) + 1)) + "|",
        ])
        for y in years:
            row_vals = " | ".join(_fmt_yr(r["yearly"].get(y)) for r in subset)
            b_val = _fmt_yr(bench_stats["yearly"].get(y))
            lines.append(f"| **{y}** | {row_vals} | {b_val} |")

    add_yearly_table("3. Year-by-Year Annual Returns (Ranks 1–10)", results_sorted[:10])
    add_yearly_table("4. Year-by-Year Annual Returns (Ranks 11–20)", results_sorted[10:])

    if mc:
        lines.extend([
            "",
            f"## 5. Winner Stress Test: {winner['name']} ({MONTE_CARLO_RUNS:,} Runs, {BLOCK_SIZE_DAYS}-Day Blocks)",
            f"- **Resampled Paths Above Start:** {mc['pct_profitable']:.1f}%",
            f"- **Median Ending Value:** ₹{mc['med_end']:,.0f}",
            f"- **Worst-Case (5th Percentile) Ending Value:** ₹{mc['p05_end']:,.0f}",
            f"- **Median Max Drawdown:** {mc['med_dd']:.2f}%",
            f"- **Worst-Case (95% Confidence) Max Drawdown:** {mc['p95_dd']:.2f}%",
        ])

    lines.extend([
        "",
        "## 6. Critical Limitations (Honest Audit)",
        "- **Survivorship Bias (HIGH over 20 yrs):** Current Nifty 500 constituents are tested backward to 2007; delisted/failed stocks from 2008–2020 are absent, so real-world CAGR will be lower.",
        "- **Early-Year Universe Size:** Fewer of today's Nifty 500 companies were listed in 2007–2012; judge strategies by relative performance vs Benchmark and crash survival, not raw CAGR alone.",
        "- **Taxes & Circuit Limits:** 20% STCG tax and real-world upper/lower circuit locks are not modeled.",
        "- **Disclaimer:** Yeh ek personal analytical backtest hai, SEBI-registered investment advice nahi.",
    ])

    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    log.info("Report written -> %s (Winner: %s)", REPORT_FILE, winner["name"])


def run_selftest():
    rng = np.random.default_rng(11)
    dates = pd.bdate_range("2005-06-01", "2026-12-10")
    n = len(dates)
    bench_c = pd.Series(1000.0 * np.cumprod(1.0 + rng.normal(0.0004, 0.011, n)), index=dates)
    raw = {}
    for k in range(25):
        c = 100.0 * np.cumprod(1.0 + rng.normal(0.0004, 0.022, n))
        o = c * rng.uniform(0.99, 1.01, n)
        h = np.maximum(o, c) * rng.uniform(1.00, 1.02, n)
        l = np.minimum(o, c) * rng.uniform(0.98, 1.00, n)
        v = rng.uniform(1_000_000.0, 5_000_000.0, n)
        raw[f"TEST{k:02d}.NS"] = pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c, "Volume": v}, index=dates)

    all_dates, syms, M, B, crash_arr, bear_arr = build_feature_matrices(raw, bench_c)
    results = run_all_20_distinct(all_dates, syms, M, B, crash_arr, bear_arr)
    assert len(results) == 20, f"Expected 20, got {len(results)}"
    for r in results:
        assert r["total_yrs"] == 20, f"{r['name']} expected 20 yrs, got {r['total_yrs']}"
        assert not math.isnan(r["cagr"]), f"{r['name']} NaN CAGR"
    print(f"backtest v3.1 selftest PASSED ({len(results)} distinct strategies x 20 years)")


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if "--selftest" in sys.argv:
        run_selftest()
        return
    if yf is None:
        raise SystemExit("yfinance not installed.")

    try:
        yf.set_tz_cache_location(tempfile.mkdtemp(prefix="yf_bt20_"))
    except Exception:
        pass

    log.info("NIRMAN 360 — 20 Distinct Strategies x 20-Year Mega Tournament (v3.1) starting...")
    universe = load_universe()
    bench_data = download_all([BENCH_PRIMARY, BENCH_FALLBACK])
    bench_close, bench_label = build_benchmark(bench_data)

    ysyms = [s + ".NS" for s in universe]
    raw_stocks = download_all(ysyms)
    log.info("Downloaded %d / %d stocks", len(raw_stocks), len(universe))
    if len(raw_stocks) < 50:
        raise SystemExit(f"Too few stocks downloaded ({len(raw_stocks)}).")

    all_dates, syms, M, B, crash_arr, bear_arr = build_feature_matrices(raw_stocks, bench_close)
    b_eval = bench_close.reindex(all_dates).ffill().bfill()
    b_eq = START_CAPITAL * (b_eval.values / b_eval.values[0])
    bench_stats = compute_stats(bench_label, all_dates, b_eq, [])

    t0 = time.time()
    results = run_all_20_distinct(all_dates, syms, M, B, crash_arr, bear_arr)
    log.info("Simulated all 20 distinct strategies across %.1f years in %.1fs", bench_stats["years"], time.time() - t0)

    winner = max(results, key=lambda r: r["calmar"])
    mc = block_bootstrap(winner["daily_r"])
    write_report(results, bench_stats, bench_label, all_dates, len(raw_stocks), mc)


if __name__ == "__main__":
    main()
