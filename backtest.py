#!/usr/bin/env python3
"""
NIRMAN 360 — Strategy Tournament Round 3 (v2.2)
Reigning Champion (S7) vs 5 Brand-New Elite Quant & Hedge-Fund Strategies
on identical 5-year NSE Nifty 500 data (zero lookahead, 0.25% cost/side):

  S7 : Classic Turtle (50D High Entry / 20D Low Exit) [Reigning Champion]
  S11: Turtle + Supertrend Hybrid (50D High Entry / 20D Low OR Supertrend Exit)
  S12: Dual-EMA Trend Rider (EMA20>EMA50>SMA200 + 20D High Entry / Close<EMA50 Exit)
  S13: Dual Momentum + Cash Shield (Weekly Top-10 Rank-25 Buf + Nifty500>SMA200 Cash)
  S14: Concentrated Top-5 Turtle (50D High / 20D Low, Max 5 Stocks x 20%)
  S15: Pure 52-Week High Breakout (252D High Entry / 20D Low Exit)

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
COST_PER_SIDE = 0.0025
MIN_TURNOVER_CR = 10.0
MONTE_CARLO_RUNS = 10_000
BLOCK_SIZE_DAYS = 5

RS_BENCH = "^CRSLDX"
CRASH_INDEX = "^NSEI"

log = logging.getLogger("tournament_r3")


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

    e20 = c.ewm(span=20, adjust=False).mean()
    e50 = c.ewm(span=50, adjust=False).mean()
    s200 = c.rolling(200).mean()
    t_cr = (c * v).rolling(20).mean() / 1e7
    liquid = t_cr >= MIN_TURNOVER_CR

    rs63 = (c / c.shift(63) - b / b.shift(63)) * 100.0
    log_ret = np.log(c / c.shift(1))
    ann_vol = (log_ret.rolling(252).std() * math.sqrt(252)).replace(0, np.nan)
    ret_6m = c / c.shift(126) - 1.0
    ret_12m = c / c.shift(252) - 1.0
    mom_score = (0.5 * ret_6m + 0.5 * ret_12m) / ann_vol

    h20_prev = h.shift(1).rolling(20).max()
    h50_prev = h.shift(1).rolling(50).max()
    h252_prev = h.shift(1).rolling(252).max()
    l20_prev = l.shift(1).rolling(20).min()
    st_bull = compute_supertrend(h, l, c, period=10, mult=3.0)

    # S7 & S14: Classic Turtle (50D High / 20D Low)
    elig_s7 = (c > s200) & liquid & (c > h50_prev)
    exit_s7 = c < l20_prev

    # S11: Turtle + Supertrend Hybrid
    elig_s11 = elig_s7 & st_bull
    exit_s11 = (c < l20_prev) | (~st_bull)

    # S12: Dual-EMA Trend Rider (EMA20 > EMA50 > SMA200 + 20D High / Close < EMA50 Exit)
    elig_s12 = (c > s200) & (e20 > e50) & (e50 > s200) & liquid & (c > h20_prev)
    exit_s12 = c < e50

    # S13: Dual Momentum + Cash Shield (Weekly Top-10 Rank-25 Buffer)
    elig_s13 = (c > s200) & liquid & (mom_score > 0)

    # S15: Pure 52-Week High Breakout (252D High / 20D Low)
    elig_s15 = (c > s200) & liquid & (c > h252_prev)
    exit_s15 = c < l20_prev

    return pd.DataFrame({
        "Open": o, "Close": c,
        "RS63": rs63.fillna(-999.0),
        "MomScore": mom_score.fillna(-999.0),
        "Elig_S7": elig_s7, "Exit_S7": exit_s7,
        "Elig_S11": elig_s11, "Exit_S11": exit_s11,
        "Elig_S12": elig_s12, "Exit_S12": exit_s12,
        "Elig_S13": elig_s13,
        "Elig_S15": elig_s15, "Exit_S15": exit_s15,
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


def run_breakout_strategy(name, signals, all_dates, crash_series, elig_col, exit_col, max_pos=10):
    cash = START_CAPITAL
    positions = {}
    pending_buys = []
    pending_sells = set()
    trades = []
    equity_curve = []
    weight = 1.0 / max_pos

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
            if len(positions) >= max_pos:
                break
            if sym in positions or sym not in signals or dt not in signals[sym].index:
                continue
            px = float(signals[sym].loc[dt, "Open"]) * (1.0 + COST_PER_SIDE)
            if math.isnan(px) or px <= 0:
                continue
            qty = min(int((cur_eq * weight) // px), int(cash // px))
            if qty > 0:
                cash -= qty * px
                positions[sym] = {"qty": qty, "entry_px": px, "entry_dt": dt, "last_px": px}
        pending_buys = []

        eod_eq = cash
        for sym, pos in positions.items():
            if dt in signals[sym].index:
                r = signals[sym].loc[dt]
                c_px = float(r["Close"])
                pos["last_px"] = c_px
                eod_eq += pos["qty"] * c_px
                if bool(r[exit_col]):
                    pending_sells.add(sym)
            else:
                eod_eq += pos["qty"] * pos["last_px"]
        equity_curve.append((dt, eod_eq))

        is_blocked = bool(crash_series.get(dt, False))
        open_slots = max_pos - (len(positions) - len(pending_sells))
        if not is_blocked and open_slots > 0 and i < len(all_dates) - 1:
            cands = []
            for sym, sdf in signals.items():
                if sym in positions or dt not in sdf.index:
                    continue
                r = sdf.loc[dt]
                if bool(r[elig_col]):
                    cands.append((float(r["MomScore"]), float(r["RS63"]), sym))
            cands.sort(key=lambda x: (-x[0], -x[1], x[2]))
            pending_buys = [x[2] for x in cands[:open_slots]]

    return compute_stats(name, equity_curve, trades)


def run_dual_momentum_cash_shield(name, signals, all_dates, bear_series, max_pos=10, buffer_rank=25):
    """S13: Weekly Momentum Top-10 (Rank-25 Buffer) + Full Cash Shield when Nifty 500 < SMA200."""
    cash = START_CAPITAL
    positions = {}
    pending_sells = set()
    pending_buys = []
    trades = []
    equity_curve = []
    weight = 1.0 / max_pos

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
            if len(positions) >= max_pos:
                break
            if sym in positions or sym not in signals or dt not in signals[sym].index:
                continue
            px = float(signals[sym].loc[dt, "Open"]) * (1.0 + COST_PER_SIDE)
            if math.isnan(px) or px <= 0:
                continue
            qty = min(int((cur_eq * weight) // px), int(cash // px))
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
            if bool(bear_series.get(dt, False)):
                # Full Cash Shield: exit all equity positions when Nifty 500 < SMA200
                for sym in list(positions.keys()):
                    pending_sells.add(sym)
            else:
                ranked = []
                for sym, sdf in signals.items():
                    if dt not in sdf.index:
                        continue
                    r = sdf.loc[dt]
                    if bool(r["Elig_S13"]):
                        ranked.append((float(r["MomScore"]), float(r["RS63"]), sym))
                ranked.sort(key=lambda x: (-x[0], -x[1], x[2]))
                top_buffer = {x[2] for x in ranked[:buffer_rank]}
                for sym in list(positions.keys()):
                    if sym not in top_buffer:
                        pending_sells.add(sym)
                slots = max_pos - (len(positions) - len(pending_sells))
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
    log.info("NIRMAN 360 Strategy Tournament Round 3 (v2.2) starting...")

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
    n500_s200 = n500_c.rolling(200).mean()
    bear_n500 = n500_c < n500_s200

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
        run_breakout_strategy("S7: Classic Turtle (50H/20L)", signals, all_dates, crash_v1, "Elig_S7", "Exit_S7", max_pos=10),
        run_breakout_strategy("S11: Turtle + Supertrend Hybrid", signals, all_dates, crash_v1, "Elig_S11", "Exit_S11", max_pos=10),
        run_breakout_strategy("S12: Dual-EMA Rider (Exit<EMA50)", signals, all_dates, crash_v1, "Elig_S12", "Exit_S12", max_pos=10),
        run_dual_momentum_cash_shield("S13: Dual Momentum + Cash Shield", signals, all_dates, bear_n500, max_pos=10, buffer_rank=25),
        run_breakout_strategy("S14: Focused Top-5 Turtle (20%)", signals, all_dates, crash_v1, "Elig_S7", "Exit_S7", max_pos=5),
        run_breakout_strategy("S15: Pure 52W-High (252H/20L)", signals, all_dates, crash_v1, "Elig_S15", "Exit_S15", max_pos=10),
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
        "# NIRMAN 360 — Strategy Tournament Round 3 (v2.2)",
        f"**Run:** {now:%d %b %Y, %H:%M IST} · **Test Period:** {eq_ref.index[0].date()} to {eq_ref.index[-1].date()} ({years:.1f} years)  ",
        "**Fair Rules:** ₹1,00,000 Start · 0.25% Cost/Slippage per side · Zero Lookahead (T close -> T+1 Open)",
        "",
        "## 1. Round 3 Leaderboard (Sorted by Calmar Ratio)",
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
    log.info("Round 3 complete! Winner: %s (CAGR=%.2f%%, MaxDD=%.2f%%, Calmar=%.2f)",
             winner["name"], winner["cagr"], winner["max_dd"], winner["calmar"])


if __name__ == "__main__":
    main()
