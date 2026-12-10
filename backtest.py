#!/usr/bin/env python3
"""
NIRMAN 360 — Strategy Tournament Round 2 (v2.1)
Reigning Champion (S1) vs 5 Brand-New Famous Institutional & Quant Strategies
on identical 5-year NSE Nifty 500 data (zero lookahead, 0.25% cost/side):

  S1 : NIRMAN 360 v1.1 (Reigning Champion — 2xATR Trail)
  S6 : NIRMAN 360 v1.1 + Loose 3xATR Trail (Let Winners Run)
  S7 : Classic Turtle System (50-Day High Entry / 20-Day Low Exit)
  S8 : Weekly Momentum Top-10 with Rank-25 Buffer (Smallcase / Weekend-Investing Style)
  S9 : Low-Volatility + Momentum Hybrid (Smooth Institutional Trend)
  S10: Supertrend(10, 3) + Top Relative Strength Leader

Outputs: reports/backtest_report.md , data/backtest_trades.csv (winning strategy trades)
"""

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
REPORT_FILE = "reports/backtest_report.md"
TRADES_CSV = "data/backtest_trades.csv"

IST = timezone(timedelta(hours=5, minutes=30))
PERIOD = "6y"
BATCH_SIZE = 80
START_CAPITAL = 100_000.0
RISK_PCT = 0.01
MAX_STOCK_PCT = 0.10
MAX_POSITIONS = 10
COST_PER_SIDE = 0.0025
MIN_TURNOVER_CR = 10.0
MIN_STAGE1_SCORE = 60
MIN_STRUCT_PTS = 7
MONTE_CARLO_RUNS = 10_000
BLOCK_SIZE_DAYS = 5

RS_BENCH = "^CRSLDX"
CRASH_INDEX = "^NSEI"

log = logging.getLogger("tournament_r2")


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
    if len(df) < 300:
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


def compute_supertrend(h, l, c, period=10, mult=3.0):
    """Returns boolean Series: True when Supertrend(10,3) is bullish."""
    prev_c = c.shift(1)
    tr = pd.concat([(h - l), (h - prev_c).abs(), (l - prev_c).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    hl2 = (h + l) / 2.0
    upper_b = (hl2 + mult * atr).values
    lower_b = (hl2 - mult * atr).values
    cv = c.values
    n = len(cv)
    f_up = np.copy(upper_b)
    f_lo = np.copy(lower_b)
    bull = np.ones(n, dtype=bool)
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


def precompute_signals(df, bench_close):
    c, o, h, l, v = df["Close"], df["Open"], df["High"], df["Low"], df["Volume"]
    b = bench_close.reindex(c.index).ffill().bfill()

    s20 = c.rolling(20).mean()
    s50 = c.rolling(50).mean()
    s200 = c.rolling(200).mean()
    t_cr = (c * v).rolling(20).mean() / 1e7
    liquid = t_cr >= MIN_TURNOVER_CR

    # --- S1 / S6: NIRMAN 360 Stage-1 ---
    ma_pts = (c > s200).astype(int) * 4 + (c > s50).astype(int) * 4 + (c > s20).astype(int) * 2
    h20_prev = h.shift(1).rolling(20).max()
    is_bo = c > h20_prev
    hh = h.rolling(10).max() > h.shift(10).rolling(10).max()
    hl = l.rolling(10).min() > l.shift(10).rolling(10).min()
    struct_pts = np.where(is_bo, 10, np.where(hh & hl, 7, np.where(hh | hl, 4, 0)))

    hi52 = h.rolling(252).max()
    dist52 = (hi52 - c) / hi52 * 100.0
    prox_pts = np.where(dist52 <= 10, 5, np.where(dist52 <= 20, 3, 1))
    p1 = ma_pts + struct_pts + prox_pts

    rs21 = (c / c.shift(21) - b / b.shift(21)) * 100.0
    rs63 = (c / c.shift(63) - b / b.shift(63)) * 100.0
    rs126 = (c / c.shift(126) - b / b.shift(126)) * 100.0
    p2 = (
        np.where(rs63 >= 15, 12, np.where(rs63 >= 5, 8, np.where(rs63 >= 0, 4, 0)))
        + np.where(rs21 >= 5, 8, np.where(rs21 >= 0, 5, np.where(rs21 >= -3, 2, 0)))
        + np.where(rs126 > 0, 5, 0)
    )

    chg = c.diff()
    up_v = v.where(chg > 0, 0.0).rolling(20).sum()
    dn_v = v.where(chg < 0, 0.0).rolling(20).sum()
    ud = up_v / dn_v.replace(0, np.nan)
    p3a = np.where(ud >= 1.5, 10, np.where(ud >= 1.15, 6, np.where(ud >= 0.9, 3, 0)))
    vol_int = v.rolling(5).mean() / v.rolling(20).mean().replace(0, np.nan)
    r5 = c / c.shift(5) - 1.0
    p3b = np.where((vol_int >= 1.2) & (r5 > 0), 5, np.where(vol_int >= 1.0, 3, 1))
    p3 = p3a + p3b

    prev_c = c.shift(1)
    tr = pd.concat([(h - l), (h - prev_c).abs(), (l - prev_c).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    atr_pct = atr / c * 100.0
    p5a = np.where(atr_pct <= 2.5, 6, np.where(atr_pct <= 4.0, 4, 1))
    falls = (c.pct_change() <= -0.05).rolling(10).sum()
    p5b = np.where(falls == 0, 4, np.where(falls == 1, 2, 0))
    p5 = p5a + p5b

    stage1 = p1 + p2 + p3 + p5
    elig_s1 = (c > s200) & liquid & (stage1 >= MIN_STAGE1_SCORE) & (struct_pts >= MIN_STRUCT_PTS)

    # --- S7: Classic Turtle (50D High Entry / 20D Low Exit) ---
    h50_prev = h.shift(1).rolling(50).max()
    l20_prev = l.shift(1).rolling(20).min()
    elig_s7 = (c > s200) & liquid & (c > h50_prev)
    exit_s7 = c < l20_prev

    # --- S8 & S9: Momentum & Low-Vol Momentum Scores ---
    log_ret = np.log(c / c.shift(1))
    ann_vol = (log_ret.rolling(252).std() * math.sqrt(252)).replace(0, np.nan)
    ret_6m = c / c.shift(126) - 1.0
    ret_12m = c / c.shift(252) - 1.0
    mom_score = (0.5 * ret_6m + 0.5 * ret_12m) / ann_vol
    elig_s8 = (c > s200) & liquid & (mom_score > 0)
    # S9 Low-Vol + Momentum: penalize high volatility (ann_vol <= 35%, ATR% <= 2.8%)
    smooth_score = mom_score / (ann_vol.clip(lower=0.15))
    elig_s9 = (c > s200) & liquid & (mom_score > 0) & (ann_vol <= 0.35) & (atr_pct <= 2.8)

    # --- S10: Supertrend(10, 3) + RS Leader ---
    st_bull = compute_supertrend(h, l, c, period=10, mult=3.0)
    elig_s10 = (c > s200) & liquid & st_bull & (rs63 >= 5.0)
    exit_s10 = ~st_bull

    return pd.DataFrame({
        "Open": o, "Close": c, "ATR14": atr,
        "RS63": rs63.fillna(-999.0),
        "Stage1": stage1,
        "MomScore": mom_score.fillna(-999.0),
        "SmoothScore": smooth_score.fillna(-999.0),
        "Elig_S1": elig_s1,
        "Elig_S7": elig_s7, "Exit_S7": exit_s7,
        "Elig_S8": elig_s8,
        "Elig_S9": elig_s9,
        "Elig_S10": elig_s10, "Exit_S10": exit_s10,
    }, index=df.index)


def compute_stats(name, equity_curve, trades):
    eq_s = pd.Series({d: v for d, v in equity_curve})
    years = max((eq_s.index[-1] - eq_s.index[0]).days / 365.25, 0.5)
    cagr = ((eq_s.iloc[-1] / START_CAPITAL) ** (1.0 / years) - 1.0) * 100.0
    tot_ret = (eq_s.iloc[-1] / START_CAPITAL - 1.0) * 100.0
    dd_s = (eq_s / eq_s.cummax() - 1.0) * 100.0
    max_dd = float(dd_s.min())
    calmar = cagr / abs(max_dd) if max_dd < 0 else 0.0
    daily_r = eq_s.pct_change().dropna()
    sharpe = float(daily_r.mean() / daily_r.std() * math.sqrt(252)) if daily_r.std() > 0 else 0.0

    tdf = pd.DataFrame(trades)
    n_trades = len(tdf)
    win_rate = float((tdf["Return_pct"] > 0).mean() * 100.0) if n_trades else 0.0
    avg_win = float(tdf[tdf["Return_pct"] > 0]["Return_pct"].mean()) if (n_trades and (tdf["Return_pct"] > 0).any()) else 0.0
    avg_loss = float(tdf[tdf["Return_pct"] <= 0]["Return_pct"].mean()) if (n_trades and (tdf["Return_pct"] <= 0).any()) else 0.0
    gross_win = float(tdf[tdf["PnL_INR"] > 0]["PnL_INR"].sum()) if n_trades else 0.0
    gross_loss = abs(float(tdf[tdf["PnL_INR"] <= 0]["PnL_INR"].sum())) if n_trades else 1.0
    pf = gross_win / gross_loss if gross_loss > 0 else 0.0
    avg_hold = float(tdf["HoldDays"].mean()) if n_trades else 0.0

    return {
        "name": name, "eq_s": eq_s, "daily_r": daily_r, "tdf": tdf, "years": years,
        "end_val": float(eq_s.iloc[-1]), "tot_ret": tot_ret, "cagr": cagr,
        "max_dd": max_dd, "calmar": calmar, "sharpe": sharpe,
        "n_trades": n_trades, "win_rate": win_rate, "avg_win": avg_win,
        "avg_loss": avg_loss, "pf": pf, "avg_hold": avg_hold,
    }


def run_signal_strategy(name, signals, all_dates, crash_series, elig_col, rank_cols, atr_mult=2.0, exit_col=None, use_atr_stop=True):
    cash = START_CAPITAL
    positions = {}
    pending_buys = []
    pending_sells = set()
    trades = []
    equity_curve = []

    for i, dt in enumerate(all_dates):
        for sym in list(pending_sells):
            if sym in positions and sym in signals and dt in signals[sym].index:
                px = float(signals[sym].loc[dt, "Open"]) * (1.0 - COST_PER_SIDE)
                pos = positions.pop(sym)
                cash += pos["qty"] * px
                ret_pct = (px / pos["entry_px"] - 1.0) * 100.0
                trades.append({
                    "Symbol": sym, "EntryDate": str(pos["entry_dt"].date()),
                    "ExitDate": str(dt.date()), "EntryPx": round(pos["entry_px"], 2),
                    "ExitPx": round(px, 2), "Qty": pos["qty"],
                    "Return_pct": round(ret_pct, 2),
                    "PnL_INR": round((px - pos["entry_px"]) * pos["qty"], 2),
                    "HoldDays": (dt - pos["entry_dt"]).days,
                })
                pending_sells.discard(sym)

        cur_eq = cash + sum(
            pos["qty"] * float(signals[s].loc[dt, "Open"])
            for s, pos in positions.items() if dt in signals[s].index
        )
        for sym in pending_buys:
            if len(positions) >= MAX_POSITIONS:
                break
            if sym in positions or sym not in signals or dt not in signals[sym].index:
                continue
            row = signals[sym].loc[dt]
            px = float(row["Open"]) * (1.0 + COST_PER_SIDE)
            atr = float(row["ATR14"])
            if math.isnan(px) or math.isnan(atr) or px <= 0 or atr <= 0:
                continue
            stop = px - atr_mult * atr
            risk_ps = atr_mult * atr
            qty_risk = int((cur_eq * RISK_PCT) // risk_ps) if use_atr_stop else int((cur_eq * MAX_STOCK_PCT) // px)
            qty_cap = int((cur_eq * MAX_STOCK_PCT) // px)
            qty_cash = int(cash // px)
            qty = min(qty_risk, qty_cap, qty_cash)
            if qty > 0:
                cash -= qty * px
                positions[sym] = {
                    "qty": qty, "entry_px": px, "entry_dt": dt,
                    "high_close": px, "stop": stop,
                }
        pending_buys = []

        eod_eq = cash
        for sym, pos in positions.items():
            if dt in signals[sym].index:
                r = signals[sym].loc[dt]
                c_px = float(r["Close"])
                atr = float(r["ATR14"])
                eod_eq += pos["qty"] * c_px
                if c_px > pos["high_close"]:
                    pos["high_close"] = c_px
                if use_atr_stop and not math.isnan(atr) and atr > 0:
                    new_stop = pos["high_close"] - atr_mult * atr
                    if new_stop > pos["stop"]:
                        pos["stop"] = new_stop
                hit_stop = (c_px < pos["stop"]) if use_atr_stop else False
                hit_exit = bool(r[exit_col]) if exit_col else False
                if hit_stop or hit_exit:
                    pending_sells.add(sym)
            else:
                eod_eq += pos["qty"] * pos["high_close"]

        equity_curve.append((dt, eod_eq))

        is_blocked = bool(crash_series.get(dt, False))
        open_slots = MAX_POSITIONS - (len(positions) - len(pending_sells))
        if not is_blocked and open_slots > 0 and i < len(all_dates) - 1:
            cands = []
            for sym, sdf in signals.items():
                if sym in positions or dt not in sdf.index:
                    continue
                r = sdf.loc[dt]
                if bool(r[elig_col]):
                    cands.append((float(r[rank_cols[0]]), float(r[rank_cols[1]]), sym))
            cands.sort(key=lambda x: (-x[0], -x[1], x[2]))
            pending_buys = [x[2] for x in cands[:open_slots]]

    return compute_stats(name, equity_curve, trades)


def run_weekly_buffer_rotation(name, signals, all_dates, crash_series, elig_col, score_col, buffer_rank=25):
    """Weekly rebalance (every Friday/week-end): hold Top 10, exit only if stock drops out of Top `buffer_rank`."""
    cash = START_CAPITAL
    positions = {}
    pending_sells = set()
    pending_buys = []
    trades = []
    equity_curve = []

    for i, dt in enumerate(all_dates):
        for sym in list(pending_sells):
            if sym in positions and dt in signals[sym].index:
                px = float(signals[sym].loc[dt, "Open"]) * (1.0 - COST_PER_SIDE)
                pos = positions.pop(sym)
                cash += pos["qty"] * px
                ret_pct = (px / pos["entry_px"] - 1.0) * 100.0
                trades.append({
                    "Symbol": sym, "EntryDate": str(pos["entry_dt"].date()),
                    "ExitDate": str(dt.date()), "EntryPx": round(pos["entry_px"], 2),
                    "ExitPx": round(px, 2), "Qty": pos["qty"],
                    "Return_pct": round(ret_pct, 2),
                    "PnL_INR": round((px - pos["entry_px"]) * pos["qty"], 2),
                    "HoldDays": (dt - pos["entry_dt"]).days,
                })
                pending_sells.discard(sym)

        cur_eq = cash + sum(
            pos["qty"] * float(signals[s].loc[dt, "Open"])
            for s, pos in positions.items() if dt in signals[s].index
        )
        for sym in pending_buys:
            if len(positions) >= MAX_POSITIONS:
                break
            if sym in positions or sym not in signals or dt not in signals[sym].index:
                continue
            px = float(signals[sym].loc[dt, "Open"]) * (1.0 + COST_PER_SIDE)
            if math.isnan(px) or px <= 0:
                continue
            qty = min(int((cur_eq * MAX_STOCK_PCT) // px), int(cash // px))
            if qty > 0:
                cash -= qty * px
                positions[sym] = {"qty": qty, "entry_px": px, "entry_dt": dt, "last_px": px}
        pending_buys = []

        eod_eq = cash
        for sym, pos in positions.items():
            if dt in signals[sym].index:
                c_px = float(signals[sym].loc[dt, "Close"])
                pos["last_px"] = c_px
                eod_eq += pos["qty"] * c_px
            else:
                eod_eq += pos["qty"] * pos["last_px"]
        equity_curve.append((dt, eod_eq))

        is_week_end = (i < len(all_dates) - 1) and (all_dates[i + 1].isocalendar().week != dt.isocalendar().week)
        if is_week_end:
            ranked = []
            for sym, sdf in signals.items():
                if dt not in sdf.index:
                    continue
                r = sdf.loc[dt]
                if bool(r[elig_col]):
                    ranked.append((float(r[score_col]), float(r["RS63"]), sym))
            ranked.sort(key=lambda x: (-x[0], -x[1], x[2]))
            top_buffer = {x[2] for x in ranked[:buffer_rank]}

            for sym in list(positions.keys()):
                if sym not in top_buffer:
                    pending_sells.add(sym)

            if not bool(crash_series.get(dt, False)):
                slots = MAX_POSITIONS - (len(positions) - len(pending_sells))
                if slots > 0:
                    pending_buys = [x[2] for x in ranked if x[2] not in positions][:slots]

    return compute_stats(name, equity_curve, trades)


def run_block_bootstrap_mc(daily_returns: np.ndarray, runs: int = MONTE_CARLO_RUNS, block: int = BLOCK_SIZE_DAYS):
    n = len(daily_returns)
    if n < 60:
        return None
    rng = np.random.default_rng(42)
    n_blocks = math.ceil(n / block)
    max_start = n - block
    starts = rng.integers(0, max_start + 1, size=(runs, n_blocks))
    offsets = np.arange(block)
    idx = (starts[:, :, None] + offsets[None, None, :]).reshape(runs, -1)[:, :n]
    sampled = daily_returns[idx]
    curves = START_CAPITAL * np.cumprod(1.0 + sampled, axis=1)
    peaks = np.maximum.accumulate(curves, axis=1)
    dds = (curves / peaks - 1.0) * 100.0
    max_dds = dds.min(axis=1)
    end_vals = curves[:, -1]
    return {
        "median_end": float(np.median(end_vals)),
        "p05_end": float(np.percentile(end_vals, 5)),
        "median_dd": float(np.median(max_dds)),
        "p95_worst_dd": float(np.percentile(max_dds, 5)),
        "pct_above_start": float((end_vals > START_CAPITAL).mean() * 100.0),
    }


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    now = datetime.now(IST)
    try:
        yf.set_tz_cache_location(tempfile.mkdtemp(prefix="yf_tz_"))
    except Exception:
        pass
    log.info("NIRMAN 360 Strategy Tournament Round 2 (v2.1) starting...")

    universe = load_universe()
    log.info("Universe loaded: %d symbols", len(universe))

    bench_data = download_all([RS_BENCH, CRASH_INDEX])
    if RS_BENCH not in bench_data or CRASH_INDEX not in bench_data:
        raise SystemExit("Benchmark download failed.")
    rs_df = bench_data[RS_BENCH]
    idx_df = bench_data[CRASH_INDEX]

    n50_c = idx_df["Close"]
    n50_s200 = n50_c.rolling(200).mean()
    n50_dd = n50_c / n50_c.rolling(252).max() - 1.0
    crash_v1 = (n50_c < n50_s200) & (n50_dd <= -0.10)

    n500_c = rs_df["Close"]

    ysyms = [s + ".NS" for s in universe]
    raw_stocks = download_all(ysyms)
    log.info("Downloaded %d / %d stocks with >=300 bars", len(raw_stocks), len(universe))

    signals = {}
    for sym in universe:
        df = raw_stocks.get(sym + ".NS")
        if df is not None:
            signals[sym] = precompute_signals(df, n500_c)

    all_dates = rs_df.index[260:]
    if len(all_dates) < 200:
        raise SystemExit("Insufficient benchmark history for 5-year backtest.")

    results = [
        run_signal_strategy(
            "S1: NIRMAN 360 v1.1 (2xATR)", signals, all_dates, crash_v1,
            elig_col="Elig_S1", rank_cols=("Stage1", "RS63"), atr_mult=2.0, use_atr_stop=True,
        ),
        run_signal_strategy(
            "S6: NIRMAN 360 Loose (3xATR)", signals, all_dates, crash_v1,
            elig_col="Elig_S1", rank_cols=("Stage1", "RS63"), atr_mult=3.0, use_atr_stop=True,
        ),
        run_signal_strategy(
            "S7: Classic Turtle (50H/20L)", signals, all_dates, crash_v1,
            elig_col="Elig_S7", rank_cols=("MomScore", "RS63"), exit_col="Exit_S7", use_atr_stop=False,
        ),
        run_weekly_buffer_rotation(
            "S8: Weekly Momentum (Rank-25 Buf)", signals, all_dates, crash_v1,
            elig_col="Elig_S8", score_col="MomScore", buffer_rank=25,
        ),
        run_weekly_buffer_rotation(
            "S9: Low-Vol + Momentum Smooth", signals, all_dates, crash_v1,
            elig_col="Elig_S9", score_col="SmoothScore", buffer_rank=25,
        ),
        run_signal_strategy(
            "S10: Supertrend(10,3) + RS Leader", signals, all_dates, crash_v1,
            elig_col="Elig_S10", rank_cols=("RS63", "MomScore"), exit_col="Exit_S10", use_atr_stop=False,
        ),
    ]

    winner = max(results, key=lambda r: (r["calmar"], r["cagr"]))

    eq_ref = winner["eq_s"]
    years = winner["years"]
    b_s = n500_c.reindex(eq_ref.index).ffill()
    b_tot = (b_s.iloc[-1] / b_s.iloc[0] - 1.0) * 100.0
    b_cagr = ((b_s.iloc[-1] / b_s.iloc[0]) ** (1.0 / years) - 1.0) * 100.0
    b_dd = float(((b_s / b_s.cummax() - 1.0) * 100.0).min())
    b_calmar = b_cagr / abs(b_dd) if b_dd < 0 else 0.0

    os.makedirs(os.path.dirname(TRADES_CSV), exist_ok=True)
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    winner["tdf"].to_csv(TRADES_CSV, index=False)

    mc_win = run_block_bootstrap_mc(winner["daily_r"].values)

    lines = [
        "# NIRMAN 360 — Strategy Tournament Round 2 (v2.1)",
        f"**Run:** {now:%d %b %Y, %H:%M IST} · **Test Period:** {eq_ref.index[0].date()} to {eq_ref.index[-1].date()} ({years:.1f} years)  ",
        "**Fair Rules:** ₹1,00,000 Start · Max 10 Positions · 10% Cap/Stock · 0.25% Cost/Slippage per side · Zero Lookahead (T close -> T+1 Open)",
        "",
        "## 1. Round 2 Leaderboard (Sorted by Calmar Ratio)",
        "| Strategy | End Value | CAGR | Max DD | Calmar | Sharpe | Trades | Win% | PF | Avg Hold |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in sorted(results, key=lambda x: (-x["calmar"], -x["cagr"])):
        tag = " 🏆" if r["name"] == winner["name"] else ""
        lines.append(
            f"| {r['name']}{tag} | ₹{r['end_val']:,.0f} | **{r['cagr']:+.2f}%** | {r['max_dd']:.2f}% | "
            f"**{r['calmar']:.2f}** | {r['sharpe']:.2f} | {r['n_trades']} | {r['win_rate']:.1f}% | "
            f"{r['pf']:.2f} | {r['avg_hold']:.1f}d |"
        )
    lines.append(
        f"| Nifty 500 Buy & Hold | ₹{START_CAPITAL * (1 + b_tot/100):,.0f} | {b_cagr:+.2f}% | {b_dd:.2f}% | "
        f"{b_calmar:.2f} | — | — | — | — | — |"
    )

    lines += [
        "",
        f"## 2. Winner Stress Test: {winner['name']} ({MONTE_CARLO_RUNS:,} Runs, {BLOCK_SIZE_DAYS}-Day Blocks)",
    ]
    if mc_win:
        lines += [
            f"- **Resampled Paths Above Start:** {mc_win['pct_above_start']:.1f}%",
            f"- **Median Ending Value:** ₹{mc_win['median_end']:,.0f}",
            f"- **Worst-Case (5th Percentile) Ending Value:** ₹{mc_win['p05_end']:,.0f}",
            f"- **Median Max Drawdown:** {mc_win['median_dd']:.2f}%",
            f"- **Worst-Case (95% Confidence) Max Drawdown:** {mc_win['p95_worst_dd']:.2f}%",
        ]

    lines += [
        "",
        "## 3. Critical Limitations",
        "- **Survivorship Bias:** Current Nifty 500 constituents used across 5 years (real-world CAGR would be lower).",
        "- **Technical-Only:** Free APIs lack historical point-in-time P4 fundamentals.",
        "",
        "_Disclaimer: Yeh ek personal analytical backtest hai, SEBI-registered investment advice nahi._",
    ]
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    log.info("Round 2 complete! Winner: %s (CAGR=%.2f%%, MaxDD=%.2f%%, Calmar=%.2f)",
             winner["name"], winner["cagr"], winner["max_dd"], winner["calmar"])


if __name__ == "__main__":
    main()
