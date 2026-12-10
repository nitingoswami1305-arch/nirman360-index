
#!/usr/bin/env python3
"""
NIRMAN 360 — 5-Year Historical A/B Backtest & Block-Bootstrap Stress Test (v1.2)
Compares side-by-side on identical 5-year NSE Nifty 500 data:
  - v1.1 Baseline (current live rules)
  - v1.2 Upgraded (Quant Vol-Adjusted Momentum + VCP/Candle Quality + 10d Cool-off + Regime Filter)

Execution: Signal at T close -> Trade at T+1 Open (zero lookahead).
Outputs: reports/backtest_report.md , data/backtest_trades.csv
"""

import logging
import math
import os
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
COST_PER_SIDE = 0.0025      # 0.20% brokerage/taxes + 0.05% slippage
MIN_TURNOVER_CR = 10.0
MIN_STAGE1_SCORE = 60
MIN_STRUCT_PTS = 7          # Breakout (10) or Range HH+HL (7)
MONTE_CARLO_RUNS = 10_000
BLOCK_SIZE_DAYS = 5         # 5-session blocks preserve crash correlation

# v1.2 Upgrade parameters
MAX_EXT_SMA20_PCT = 10.0    # Skip over-extended entries (>10% above SMA20)
MIN_CLOSE_POS = 0.60        # Candle must close in top 40% of day's range
MAX_ATR_RATIO = 1.15        # VCP tightness: ATR14 / ATR50 <= 1.15
COOLOFF_SESSIONS = 10       # Trading sessions to wait after stop-out before re-entering same stock

RS_BENCH = "^CRSLDX"
CRASH_INDEX = "^NSEI"

log = logging.getLogger("backtest")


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


def download_all(ysyms):
    got = {}
    for i in range(0, len(ysyms), BATCH_SIZE):
        chunk = ysyms[i:i + BATCH_SIZE]
        try:
            raw = yf.download(chunk, period=PERIOD, interval="1d", group_by="ticker",
                              auto_adjust=True, progress=False, threads=True)
        except Exception as exc:
            log.warning("Batch fail: %s", exc)
            raw = None
        if raw is None or getattr(raw, "empty", True):
            continue
        for s in chunk:
            try:
                frame = raw[s] if isinstance(raw.columns, pd.MultiIndex) else raw
                df = frame[["Open", "High", "Low", "Close", "Volume"]].astype(float).dropna(subset=["Close"])
                if len(df) >= 300:
                    df["Open"] = df["Open"].fillna(df["Close"])
                    df["High"] = df["High"].fillna(df["Close"])
                    df["Low"] = df["Low"].fillna(df["Close"])
                    df["Volume"] = df["Volume"].fillna(0.0)
                    got[s] = df
            except Exception:
                continue
        time.sleep(1.0)
    return got


def precompute_signals(df, bench_close):
    c, o, h, l, v = df["Close"], df["Open"], df["High"], df["Low"], df["Volume"]
    b = bench_close.reindex(c.index).ffill().bfill()

    s20 = c.rolling(20).mean()
    s50 = c.rolling(50).mean()
    s200 = c.rolling(200).mean()
    t_cr = (c * v).rolling(20).mean() / 1e7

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
    atr50 = tr.ewm(alpha=1 / 50, adjust=False, min_periods=50).mean()
    atr_pct = atr / c * 100.0
    p5a = np.where(atr_pct <= 2.5, 6, np.where(atr_pct <= 4.0, 4, 1))
    falls = (c.pct_change() <= -0.05).rolling(10).sum()
    p5b = np.where(falls == 0, 4, np.where(falls == 1, 2, 0))
    p5 = p5a + p5b

    stage1 = p1 + p2 + p3 + p5
    eligible_v1 = (
        (c > s200)
        & (t_cr >= MIN_TURNOVER_CR)
        & (stage1 >= MIN_STAGE1_SCORE)
        & (struct_pts >= MIN_STRUCT_PTS)
    )

    # --- v1.2 Quant + VCP + Chart Quality Upgrades ---
    # 1. Volatility-Adjusted Momentum (NSE Momentum style, skipping last 21 trading days)
    log_ret = np.log(c / c.shift(1))
    ann_vol = (log_ret.rolling(252).std() * math.sqrt(252)).replace(0, np.nan)
    ret_6m_skip1m = c.shift(21) / c.shift(147) - 1.0
    ret_12m_skip1m = c.shift(21) / c.shift(252) - 1.0
    vol_adj_mom = (0.5 * ret_6m_skip1m + 0.5 * ret_12m_skip1m) / ann_vol

    # 2. No Over-extension above SMA20
    ext_sma20_pct = (c / s20 - 1.0) * 100.0
    not_extended = ext_sma20_pct <= MAX_EXT_SMA20_PCT

    # 3. Strong Candle Close (close in top 40% of day's range)
    bar_rng = (h - l)
    close_pos = np.where(bar_rng > 0, (c - l) / bar_rng, 0.5)
    strong_close = close_pos >= MIN_CLOSE_POS

    # 4. VCP Tightness (short-term ATR not wildly expanding vs 50d ATR) + Stage-2 alignment
    atr_ratio = atr / atr50.replace(0, np.nan)
    vcp_tight = (atr_ratio <= MAX_ATR_RATIO) & (s50 > s200)

    eligible_v2 = eligible_v1 & not_extended & strong_close & vcp_tight

    return pd.DataFrame({
        "Open": o,
        "Close": c,
        "ATR14": atr,
        "RS63": rs63,
        "VolAdjMom": vol_adj_mom.fillna(-999.0),
        "Stage1": stage1,
        "Eligible_v1": eligible_v1,
        "Eligible_v2": eligible_v2,
    }, index=df.index)


def run_simulation(signals, all_dates, crash_series, mode="v1"):
    """
    Runs zero-lookahead T-close signal -> T+1 open execution backtest.
    mode='v1': Baseline v1.1 rules
    mode='v2': Upgraded v1.2 rules (VolAdjMom ranking + VCP/Candle + 10d cool-off + Nifty500>SMA200 regime)
    """
    cash = START_CAPITAL
    positions = {}
    pending_buys = []
    pending_sells = set()
    cooloff_until = {}  # sym -> earliest bar index allowed for re-entry
    trades = []
    equity_curve = []

    elig_col = "Eligible_v2" if mode == "v2" else "Eligible_v1"

    for i, dt in enumerate(all_dates):
        # 1. Execute pending sells at T+1 Open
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
                if mode == "v2":
                    cooloff_until[sym] = i + COOLOFF_SESSIONS
                pending_sells.discard(sym)

        # 2. Execute pending buys at T+1 Open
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
            stop = px - 2.0 * atr
            risk_ps = 2.0 * atr
            qty_risk = int((cur_eq * RISK_PCT) // risk_ps)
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

        # 3. EOD mark-to-market & trailing stop check
        eod_eq = cash
        for sym, pos in positions.items():
            if dt in signals[sym].index:
                c_px = float(signals[sym].loc[dt, "Close"])
                atr = float(signals[sym].loc[dt, "ATR14"])
                eod_eq += pos["qty"] * c_px
                if c_px > pos["high_close"]:
                    pos["high_close"] = c_px
                if not math.isnan(atr) and atr > 0:
                    new_stop = pos["high_close"] - 2.0 * atr
                    if new_stop > pos["stop"]:
                        pos["stop"] = new_stop
                if c_px < pos["stop"]:
                    pending_sells.add(sym)
            else:
                eod_eq += pos["qty"] * pos["high_close"]

        equity_curve.append((dt, eod_eq))

        # 4. Generate next-session buy signals at EOD
        is_blocked = bool(crash_series.get(dt, False))
        open_slots = MAX_POSITIONS - (len(positions) - len(pending_sells))
        if not is_blocked and open_slots > 0 and i < len(all_dates) - 1:
            cands = []
            for sym, sdf in signals.items():
                if sym in positions or dt not in sdf.index:
                    continue
                if mode == "v2" and i < cooloff_until.get(sym, -1):
                    continue
                r = sdf.loc[dt]
                if bool(r[elig_col]):
                    if mode == "v2":
                        cands.append((float(r["VolAdjMom"]), float(r["Stage1"]), sym))
                    else:
                        cands.append((float(r["Stage1"]), float(r["RS63"]), sym))
            cands.sort(key=lambda x: (-x[0], -x[1], x[2]))
            pending_buys = [x[2] for x in cands[:open_slots]]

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
        "eq_s": eq_s, "daily_r": daily_r, "tdf": tdf, "years": years,
        "end_val": float(eq_s.iloc[-1]), "tot_ret": tot_ret, "cagr": cagr,
        "max_dd": max_dd, "calmar": calmar, "sharpe": sharpe,
        "n_trades": n_trades, "win_rate": win_rate, "avg_win": avg_win,
        "avg_loss": avg_loss, "pf": pf, "avg_hold": avg_hold,
    }


def run_block_bootstrap_mc(daily_returns: np.ndarray, runs: int = MONTE_CARLO_RUNS, block: int = BLOCK_SIZE_DAYS):
    """5-day block bootstrap on actual daily portfolio returns (preserves crash correlation)."""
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
        "p95_end": float(np.percentile(end_vals, 95)),
        "median_dd": float(np.median(max_dds)),
        "p95_worst_dd": float(np.percentile(max_dds, 5)),
        "pct_above_start": float((end_vals > START_CAPITAL).mean() * 100.0),
    }


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    now = datetime.now(IST)

    universe = load_universe()
    log.info("Universe loaded: %d symbols", len(universe))

    bench_data = download_all([RS_BENCH, CRASH_INDEX])
    if RS_BENCH not in bench_data or CRASH_INDEX not in bench_data:
        raise SystemExit("Benchmark download failed.")
    rs_df = bench_data[RS_BENCH]
    idx_df = bench_data[CRASH_INDEX]

    # v1.1 Crash Cap: Nifty 50 < SMA200 & DD <= -10%
    n50_c = idx_df["Close"]
    n50_s200 = n50_c.rolling(200).mean()
    n50_dd = n50_c / n50_c.rolling(252).max() - 1.0
    crash_v1 = (n50_c < n50_s200) & (n50_dd <= -0.10)

    # v1.2 Regime Filter: Pause new entries whenever Nifty 500 < SMA200 OR v1.1 Crash Cap
    n500_c = rs_df["Close"]
    n500_s200 = n500_c.rolling(200).mean()
    crash_v2 = crash_v1.reindex(n500_c.index).fillna(False) | (n500_c < n500_s200)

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

    res_v1 = run_simulation(signals, all_dates, crash_v1, mode="v1")
    res_v2 = run_simulation(signals, all_dates, crash_v2, mode="v2")

    eq_s = res_v2["eq_s"]
    years = res_v2["years"]
    b_s = n500_c.reindex(eq_s.index).ffill()
    b_tot = (b_s.iloc[-1] / b_s.iloc[0] - 1.0) * 100.0
    b_cagr = ((b_s.iloc[-1] / b_s.iloc[0]) ** (1.0 / years) - 1.0) * 100.0
    b_dd = float(((b_s / b_s.cummax() - 1.0) * 100.0).min())
    b_calmar = b_cagr / abs(b_dd) if b_dd < 0 else 0.0

    os.makedirs(os.path.dirname(TRADES_CSV), exist_ok=True)
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    res_v2["tdf"].to_csv(TRADES_CSV, index=False)

    mc_v2 = run_block_bootstrap_mc(res_v2["daily_r"].values)

    better_calmar = res_v2["calmar"] > res_v1["calmar"]
    better_dd = res_v2["max_dd"] > res_v1["max_dd"]  # less negative = better
    better_pf = res_v2["pf"] > res_v1["pf"]
    verdict = (
        "**v1.2 UPGRADE WINS** — Risk-adjusted return (Calmar/Sharpe) aur/ya Drawdown behtar hua. "
        "Isko `scanner.py` aur `paper_trader.py` mein lagana worth hai."
        if (better_calmar or (better_dd and better_pf))
        else "**v1.1 BASELINE STRONGER** — Naye filters zyada strict ho gaye. Purane v1.1 rules par hi tike raho."
    )

    lines = [
        "# NIRMAN 360 — 5-Year A/B Backtest Report (v1.1 vs v1.2 Upgraded)",
        f"**Run:** {now:%d %b %Y, %H:%M IST} · **Test Period:** {eq_s.index[0].date()} to {eq_s.index[-1].date()} ({years:.1f} years)  ",
        f"**v1.2 Upgrades Tested:** Vol-Adjusted Momentum Rank (Skip-1M) · No >{MAX_EXT_SMA20_PCT:.0f}% Extension above SMA20 · "
        f"Candle Close ≥ {MIN_CLOSE_POS:.2f} · VCP Tightness (ATR14/ATR50 ≤ {MAX_ATR_RATIO:.2f} & SMA50 > SMA200) · "
        f"{COOLOFF_SESSIONS}-Day Stop Cool-off · Nifty 500 > SMA200 Regime Filter",
        "",
        "## 1. Side-by-Side Comparison (₹1,00,000 Start)",
        "| Metric | v1.1 Baseline | v1.2 Upgraded (Quant+VCP) | Nifty 500 Buy & Hold |",
        "|---|---|---|---|",
        f"| Ending Value | ₹{res_v1['end_val']:,.0f} | **₹{res_v2['end_val']:,.0f}** | ₹{START_CAPITAL * (1 + b_tot/100):,.0f} |",
        f"| Total Return | {res_v1['tot_ret']:+.1f}% | **{res_v2['tot_ret']:+.1f}%** | {b_tot:+.1f}% |",
        f"| CAGR (Yearly) | {res_v1['cagr']:+.2f}% | **{res_v2['cagr']:+.2f}%** | {b_cagr:+.2f}% |",
        f"| Max Drawdown | {res_v1['max_dd']:.2f}% | **{res_v2['max_dd']:.2f}%** | {b_dd:.2f}% |",
        f"| Calmar Ratio | {res_v1['calmar']:.2f} | **{res_v2['calmar']:.2f}** | {b_calmar:.2f} |",
        f"| Sharpe Ratio | {res_v1['sharpe']:.2f} | **{res_v2['sharpe']:.2f}** | — |",
        f"| Closed Trades | {res_v1['n_trades']} | **{res_v2['n_trades']}** | — |",
        f"| Win Rate | {res_v1['win_rate']:.1f}% | **{res_v2['win_rate']:.1f}%** | — |",
        f"| Avg Win / Avg Loss | {res_v1['avg_win']:+.2f}% / {res_v1['avg_loss']:+.2f}% | **{res_v2['avg_win']:+.2f}% / {res_v2['avg_loss']:+.2f}%** | — |",
        f"| Profit Factor | {res_v1['pf']:.2f} | **{res_v2['pf']:.2f}** | — |",
        f"| Avg Hold Days | {res_v1['avg_hold']:.1f} | **{res_v2['avg_hold']:.1f}** | — |",
        "",
        f"### A/B Verdict",
        verdict,
        "",
        f"## 2. v1.2 Block-Bootstrap Stress Test ({MONTE_CARLO_RUNS:,} Runs, {BLOCK_SIZE_DAYS}-Day Blocks)",
        "_Note: Resamples observed historical 5-day portfolio return blocks (preserves crash correlation). Historical stress range only, NOT a future profit guarantee._",
    ]
    if mc_v2:
        lines += [
            f"- **Resampled Paths Above Start:** {mc_v2['pct_above_start']:.1f}%",
            f"- **Median Ending Value:** ₹{mc_v2['median_end']:,.0f}",
            f"- **Worst-Case (5th Percentile) Ending Value:** ₹{mc_v2['p05_end']:,.0f}",
            f"- **Median Max Drawdown:** {mc_v2['m               continue
            stop = px - 2.0 * atr
            risk_ps = 2.0 * atr
            qty_risk = int((cur_eq * RISK_PCT) // risk_ps)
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
                c_px = float(signals[sym].loc[dt, "Close"])
                atr = float(signals[sym].loc[dt, "ATR14"])
                eod_eq += pos["qty"] * c_px
                if c_px > pos["high_close"]:
                    pos["high_close"] = c_px
                if not math.isnan(atr) and atr > 0:
                    new_stop = pos["high_close"] - 2.0 * atr
                    if new_stop > pos["stop"]:
                        pos["stop"] = new_stop
                if c_px < pos["stop"]:
                    pending_sells.add(sym)
            else:
                eod_eq += pos["qty"] * pos["high_close"]

        equity_curve.append((dt, eod_eq))

        is_crash = bool(crash_series.get(dt, False))
        open_slots = MAX_POSITIONS - (len(positions) - len(pending_sells))
        if not is_crash and open_slots > 0 and i < len(all_dates) - 1:
            cands = []
            for sym, sdf in signals.items():
                if sym in positions or dt not in sdf.index:
                    continue
                r = sdf.loc[dt]
                if bool(r["Eligible"]):
                    cands.append((float(r["Stage1"]), float(r["RS63"]), sym))
            cands.sort(key=lambda x: (-x[0], -x[1], x[2]))
            pending_buys = [x[2] for x in cands[:open_slots]]

    eq_s = pd.Series({d: v for d, v in equity_curve})
    years = max((eq_s.index[-1] - eq_s.index[0]).days / 365.25, 0.5)
    cagr = ((eq_s.iloc[-1] / START_CAPITAL) ** (1.0 / years) - 1.0) * 100.0
    tot_ret = (eq_s.iloc[-1] / START_CAPITAL - 1.0) * 100.0
    dd_s = (eq_s / eq_s.cummax() - 1.0) * 100.0
    max_dd = float(dd_s.min())
    calmar = cagr / abs(max_dd) if max_dd < 0 else 0.0
    daily_r = eq_s.pct_change().dropna()
    sharpe = float(daily_r.mean() / daily_r.std() * math.sqrt(252)) if daily_r.std() > 0 else 0.0

    b_s = rs_df["Close"].reindex(eq_s.index).ffill()
    b_tot = (b_s.iloc[-1] / b_s.iloc[0] - 1.0) * 100.0
    b_cagr = ((b_s.iloc[-1] / b_s.iloc[0]) ** (1.0 / years) - 1.0) * 100.0
    b_dd = float(((b_s / b_s.cummax() - 1.0) * 100.0).min())
    b_calmar = b_cagr / abs(b_dd) if b_dd < 0 else 0.0

    tdf = pd.DataFrame(trades)
    os.makedirs(os.path.dirname(TRADES_CSV), exist_ok=True)
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    tdf.to_csv(TRADES_CSV, index=False)

    n_trades = len(tdf)
    win_rate = float((tdf["Return_pct"] > 0).mean() * 100.0) if n_trades else 0.0
    avg_win = float(tdf[tdf["Return_pct"] > 0]["Return_pct"].mean()) if (n_trades and (tdf["Return_pct"] > 0).any()) else 0.0
    avg_loss = float(tdf[tdf["Return_pct"] <= 0]["Return_pct"].mean()) if (n_trades and (tdf["Return_pct"] <= 0).any()) else 0.0
    gross_win = float(tdf[tdf["PnL_INR"] > 0]["PnL_INR"].sum()) if n_trades else 0.0
    gross_loss = abs(float(tdf[tdf["PnL_INR"] <= 0]["PnL_INR"].sum())) if n_trades else 1.0
    pf = gross_win / gross_loss if gross_loss > 0 else 0.0
    avg_hold = float(tdf["HoldDays"].mean()) if n_trades else 0.0

    mc = run_block_bootstrap_mc(daily_r.values)

    lines = [
        "# NIRMAN 360 — 5-Year Backtest & Block-Bootstrap Stress Test (v1.1)",
        f"**Run:** {now:%d %b %Y, %H:%M IST} · **Test Period:** {eq_s.index[0].date()} to {eq_s.index[-1].date()} ({years:.1f} years)  ",
        f"**Rules Tested:** Stage-1 ≥ {MIN_STAGE1_SCORE}/75 · Structure ≥ {MIN_STRUCT_PTS} (Breakout or Range HH+HL) · "
        f"Close > SMA200 · 20d Turnover ≥ ₹{MIN_TURNOVER_CR:.0f} Cr · Market Crash Cap · "
        f"2×ATR(14) Trailing Stop · 1% Risk & 10% Cap (max {MAX_POSITIONS} positions) · 0.25% Cost/Slippage per side",
        "",
        "## 1. Strategy vs Nifty 500 Buy & Hold (₹1,00,000 Start)",
        "| Metric | NIRMAN 360 Scanner | Nifty 500 Buy & Hold |",
        "|---|---|---|",
        f"| Ending Value | **₹{eq_s.iloc[-1]:,.0f}** | ₹{START_CAPITAL * (1 + b_tot/100):,.0f} |",
        f"| Total Return | **{tot_ret:+.1f}%** | {b_tot:+.1f}% |",
        f"| CAGR (Yearly) | **{cagr:+.2f}%** | {b_cagr:+.2f}% |",
        f"| Max Drawdown | **{max_dd:.2f}%** | {b_dd:.2f}% |",
        f"| Calmar Ratio | **{calmar:.2f}** | {b_calmar:.2f} |",
        f"| Sharpe Ratio | **{sharpe:.2f}** | — |",
        "",
        "## 2. Trade Statistics",
        f"- **Total Closed Trades:** {n_trades}",
        f"- **Win Rate:** {win_rate:.1f}%",
        f"- **Average Win:** {avg_win:+.2f}% · **Average Loss:** {avg_loss:+.2f}%",
        f"- **Profit Factor:** {pf:.2f}",
        f"- **Average Holding Period:** {avg_hold:.1f} days",
        "",
        f"## 3. Block-Bootstrap Stress Test ({MONTE_CARLO_RUNS:,} Runs, {BLOCK_SIZE_DAYS}-Day Portfolio Blocks)",
        "_Note: Resamples observed historical 5-day portfolio return blocks (preserves crash correlation). This is a historical stress range, NOT a true future profit probability._",
    ]
    if mc:
        lines += [
            f"- **Resampled Paths Above Start:** {mc['pct_above_start']:.1f}%",
            f"- **Median Ending Value:** ₹{mc['median_end']:,.0f}",
            f"- **Worst-Case (5th Percentile) Ending Value:** ₹{mc['p05_end']:,.0f}",
            f"- **Median Max Drawdown:** {mc['median_dd']:.2f}%",
            f"- **Worst-Case (95% Confidence) Max Drawdown:** {mc['p95_worst_dd']:.2f}%",
        ]
    else:
        lines.append("_Insufficient daily returns for block-bootstrap stress test._")

    lines += [
        "",
        "## 4. Critical Limitations & Biases (Read Before Trading)",
        "- **Significant Survivorship Bias:** Current Nifty 500 constituents are used across the 5-year window because free Yahoo Finance data excludes historically delisted or demoted Nifty 500 stocks. Real-world CAGR would be meaningfully lower than shown above.",
        "- **Technical-Only Backtest:** Point-in-time historical P4 fundamentals are not available via free APIs; live `scanner.py` additionally enforces P4 fundamentals and a 2-stock/sector cap.",
        "- **Binary Crash Cap Only:** This backtest uses only the binary Crash Cap, not the full NIRMAN 360 v4.0 Market Index exposure scaling (0%–100%).",
        "",
        "_Disclaimer: Yeh ek personal analytical backtest hai, SEBI-registered investment advice nahi. Past performance future returns ki guarantee nahi hai._",
    ]
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    log.info("Backtest complete! CAGR=%.2f%%, MaxDD=%.2f%%, Trades=%d -> %s", cagr, max_dd, n_trades, REPORT_FILE)


if __name__ == "__main__":
    main()








































































































