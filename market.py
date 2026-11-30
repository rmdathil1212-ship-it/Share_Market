"""Whole-NSE scan (all ~2,400 listed equities) + live quotes.

Tier 1 (every stock): price, change, trend, RSI, ATR levels -> rule-based signal. Fast.
Tier 2 (Nifty 50 + any stock you open): the ML models from core.py -> chance of rising tomorrow.
"""
import io
import logging
import os
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import ta
import yfinance as yf

import tracker
from auth import DB

from core import (CACHE, IST, NAMES, REFRESH_SECONDS, SECTORS, keep_only, last_close, latest, market_open,
                  rank_all, save_atomic)

log = logging.getLogger(__name__)

EQUITY_URL = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
CHUNK = 150
QUICK_COUNT = 300                    # most traded stocks, refreshed every cycle
FULL_MARK = CACHE / "full_scan.txt"  # touched whenever the whole market has been scanned
SEED = Path(__file__).parent / "seed_data"   # starter results uploaded with the code


def load_seed():
    """A new server (such as Streamlit Cloud) has no saved results, and scanning ~2,400 stocks from there can
    stall. Start from the copy uploaded with the code, so pages open at once; it is updated in the background."""
    for prefix in ("scan", "rank"):
        seed = SEED / f"{prefix}.csv"
        if latest(prefix) is not None or not seed.exists():
            continue
        table = pd.read_csv(seed, parse_dates=["As of"])
        day = table["As of"].max().date()
        f = CACHE / f"{prefix}_{day}.pkl"
        save_atomic(f, table.to_pickle)
        # date the file by its prices, not by today, so a refresh is started
        made = datetime(day.year, day.month, day.day, 15, 50, tzinfo=IST).timestamp()
        made = min(made, time.time() - REFRESH_SECONDS)
        os.utime(f, (made, made))


def universe():
    """All NSE-listed equities (EQ series). Cached for a week; falls back to the Nifty 50 list."""
    f = CACHE / "equity_list.csv"
    if not f.exists() or time.time() - f.stat().st_mtime > 7 * 86400:
        try:
            r = requests.get(EQUITY_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
            r.raise_for_status()
            df = pd.read_csv(io.StringIO(r.text))
            df.columns = [c.strip() for c in df.columns]
            df = df[df["SERIES"].str.strip() == "EQ"][["SYMBOL", "NAME OF COMPANY"]]
            df.to_csv(f, index=False)
        except Exception:
            if not f.exists():
                return pd.DataFrame({"SYMBOL": [t.replace(".NS", "") for t in NAMES],
                                     "NAME OF COMPANY": list(NAMES.values())})
    return pd.read_csv(f)


def _one(sym, df, names):
    df = df.dropna(subset=["Close"])
    if len(df) < 120:
        return None
    c, h, l, v = df["Close"], df["High"], df["Low"], df["Volume"]
    price = float(c.iloc[-1])
    if price < 5 or float((c * v).iloc[-20:].mean()) < 2e6:  # skip penny / illiquid names
        return None
    atr = float(ta.volatility.AverageTrueRange(h, l, c).average_true_range().iloc[-1])
    rsi = float(ta.momentum.RSIIndicator(c).rsi().iloc[-1])
    sma50 = float(c.rolling(50).mean().iloc[-1])
    m1 = float(price / c.iloc[-22] - 1)
    low10 = float(l.iloc[-10:].min())
    t = f"{sym}.NS"
    returns = c.pct_change()
    # how different is the latest day from this stock's own recent behaviour?
    base_volume = float(v.iloc[-21:-1].mean())
    usual_move = float(returns.iloc[-61:-1].std())
    usual_swing = float(returns.iloc[-70:-10].std())
    volume_ratio = float(v.iloc[-1] / base_volume) if base_volume > 0 else 0.0
    move_size = float(returns.iloc[-1] / usual_move) if usual_move > 0 else 0.0
    volatility_ratio = float(returns.iloc[-10:].std() / usual_swing) if usual_swing > 0 else 0.0
    if rsi >= 75 or (price < sma50 and m1 < -0.08):
        sig, why = "Sell", ("Price rose very fast (overbought); a pullback is common." if rsi >= 75
                            else "Price is in a downtrend (below its 50-day average).")
    elif price > sma50 and 45 <= rsi < 68 and m1 > 0:
        sig, why = "Buy", "Price is trending up, not overheated."
    else:
        sig, why = "Wait", "No clear trend signal."
    return {"Stock": names.get(sym, sym), "Ticker": t, "Sector": SECTORS.get(t, "-"), "Price": price,
            "Day change": float(price / c.iloc[-2] - 1), "Week change": float(price / c.iloc[-6] - 1),
            "Month change": m1, "RSI": rsi, "ATR": atr, "Buy from": max(low10, price - atr), "Buy up to": price,
            "Sell target": price + 3 * atr, "Stop-loss": price - 2 * atr,
            "52w low": float(c.iloc[-252:].min()), "52w high": float(c.iloc[-252:].max()),
            "Signal": sig, "Why": why, "As of": df.index[-1],
            "Volume ratio": volume_ratio, "Move size": move_size, "Volatility ratio": volatility_ratio, "Value traded (Cr/day)": float((c * v).iloc[-20:].mean() / 1e7)}


def _chunk(syms, names):
    try:
        data = yf.download([f"{s}.NS" for s in syms], period="1y", auto_adjust=True, progress=False,
                           group_by="ticker", threads=True)
    except Exception:
        return []
    if not isinstance(data.columns, pd.MultiIndex):
        return []
    top, out = set(data.columns.get_level_values(0)), []
    for s in syms:
        t = f"{s}.NS"
        if t in top:
            try:
                r = _one(s, data[t], names)
                if r:
                    out.append(r)
            except Exception:
                pass
    return out


def scan_all(force=False, progress=None, workers=3, only=None):
    """Return the last saved scan straight away. Scan every NSE equity only if forced or none exists."""
    saved = latest("scan")
    if saved and not force:
        return pd.read_pickle(saved)
    f = CACHE / f"scan_{date.today()}.pkl"
    u = universe()
    names = dict(zip(u["SYMBOL"], u["NAME OF COMPANY"].str.title()))
    names.update({t.replace(".NS", ""): n for t, n in NAMES.items()})
    syms = list(u["SYMBOL"])
    old = pd.read_pickle(saved) if saved else None
    if only is not None and old is not None:     # quick refresh: these symbols only, the rest stay as saved
        syms = [s for s in syms if s in only]
    else:
        only = None
    chunks = [syms[i:i + CHUNK] for i in range(0, len(syms), CHUNK)]
    rows, done = [], 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(lambda c: _chunk(c, names), chunks):
            rows += res
            done += 1
            if progress:
                progress(done / len(chunks))
    # a scan with many stocks missing (offline, or Yahoo blocking us) must not replace a good one
    expected = 0 if old is None else len(old) if only is None else int(old["Ticker"].isin(
        [f"{s}.NS" for s in syms]).sum())
    if not rows or len(rows) < 0.8 * expected:
        raise RuntimeError("Market scan incomplete: could not download enough stocks.")
    df = pd.DataFrame(rows)
    if only is not None:
        df = pd.concat([df, old[~old["Ticker"].isin(df["Ticker"])]], ignore_index=True)
    df = df.sort_values("Value traded (Cr/day)", ascending=False).reset_index(drop=True)
    save_atomic(f, df.to_pickle)
    keep_only(f, "scan")
    if only is None:
        FULL_MARK.touch()
    return df


def main_symbols():
    """Stocks worth refreshing often: the most traded, the Nifty 50 and anything a user holds."""
    saved = latest("scan")
    if saved is None:
        return None
    top = pd.read_pickle(saved).nlargest(QUICK_COUNT, "Value traded (Cr/day)")["Ticker"]
    wanted = set(top) | set(NAMES)
    try:
        with sqlite3.connect(DB) as c:
            for table in ("holdings", "paper_trades"):
                if c.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone():
                    wanted |= {t for (t,) in c.execute(f"SELECT ticker FROM {table}")}
    except sqlite3.Error:
        log.exception("Could not read holdings; refreshing without them")
    return {t.replace(".NS", "") for t in wanted}


def _full_scan_due():
    """Once a day, and once more after the close so every stock has its closing price."""
    if not FULL_MARK.exists():
        return True
    done = FULL_MARK.stat().st_mtime
    if market_open():
        return datetime.fromtimestamp(done, IST).date() != datetime.now(IST).date()
    return done < last_close()


def live_quotes(tickers):
    """Latest 1-minute prices (Yahoo, delayed up to ~15 min). Returns {ticker: (price, prev_close)}."""
    tickers = list(dict.fromkeys(tickers))
    if not tickers:
        return {}
    out = {}
    try:
        d = yf.download(tickers, period="5d", interval="1m", auto_adjust=False, progress=False,
                        group_by="ticker", threads=True, prepost=False)
    except Exception:
        return out
    multi = isinstance(d.columns, pd.MultiIndex)
    for t in tickers:
        try:
            x = (d[t] if multi else d)["Close"].dropna()
            days = x.index.normalize()
            last_day = days[-1]
            prev = x[days < last_day]
            out[t] = (float(x.iloc[-1]), float(prev.iloc[-1]) if len(prev) else float(x.iloc[0]), x.index[-1])
        except Exception:
            continue
    return out


def scan_exists():
    """True if any saved scan (today's or older) can be shown."""
    return latest("scan") is not None


_job, _started = None, 0.0
_lock = threading.Lock()


def _due():
    """Is it time for another refresh?"""
    now = time.time()
    saved = [f.stat().st_mtime for f in (latest("scan"), latest("rank")) if f]
    if not saved or now - _started < REFRESH_SECONDS:
        return False
    if market_open():  # every 10 minutes, counted from the start of the previous refresh
        return bool(_started) or now - min(saved) >= REFRESH_SECONDS
    return min(saved) < last_close() or _full_scan_due()  # closed: only until closing prices are saved


def _refresh():
    """Fastest first, so the pages people look at are updated within seconds."""
    jobs = [("main stocks", lambda: scan_all(force=True, workers=2, only=main_symbols())),
            ("AI ranking", lambda: rank_all(force=True))]
    if _full_scan_due():  # one batch at a time: the app stays responsive while this runs
        jobs.append(("whole market", lambda: scan_all(force=True, workers=1)))
    for name, job in jobs:
        try:
            job()
        except Exception:
            log.exception("Background refresh of %s failed; keeping the old data", name)
    try:
        tracker.record()
        tracker.resolve()
    except Exception:
        log.exception("Could not update the prediction history")


def is_open_now(now=None):
    """Is the market trading right now? Weekday hours, and on those days Nifty prices must actually be
    arriving, which catches exchange holidays. If Yahoo can't be reached, the clock alone decides."""
    now = now or datetime.now(IST)
    if not market_open(now):
        return False
    if (now.hour, now.minute) < (9, 45):   # prices are delayed, so too early to judge a holiday
        return True
    tick = live_quotes(["^NSEI"]).get("^NSEI")
    return tick is None or tick[2].date() == now.date()


def refresh_in_background(force=False):
    """Start a refresh if one is due (or forced), without blocking the app. Returns True while one is running."""
    global _job, _started
    with _lock:
        running = _job is not None and _job.is_alive()
        if not running and (force or _due()):
            _job, _started = threading.Thread(target=_refresh, daemon=True), time.time()
            _job.start()
            running = True
        return running


def data_version():
    """Changes whenever new results are saved (used as the app's cache key)."""
    return tuple((f.name, f.stat().st_mtime) for f in (latest("scan"), latest("rank")) if f)


def updated_at():
    """When the saved market scan was made (India time), or None."""
    f = latest("scan")
    return datetime.fromtimestamp(f.stat().st_mtime, IST) if f else None


load_seed()
