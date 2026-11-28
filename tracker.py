"""Prediction Accuracy Tracker: save each AI prediction before its outcome is known, check it afterwards.

A prediction is saved only if it was made with final closing prices of day D and before the market opened again,
so the recorded accuracy cannot be influenced by hindsight. Saved predictions are never edited.
"""
import sqlite3
from datetime import datetime, timedelta

import pandas as pd

from auth import DB
from core import IST, _csv, latest


def _conn():
    c = sqlite3.connect(DB, timeout=30)
    c.execute("""CREATE TABLE IF NOT EXISTS predictions (
        ticker TEXT, as_of TEXT, made_at TEXT, p_up REAL, close REAL, next_date TEXT, went_up INTEGER,
        PRIMARY KEY (ticker, as_of))""")
    return c


def _close_time(day):
    return datetime(day.year, day.month, day.day, 15, 50, tzinfo=IST)


def _next_open(day):
    d = day + timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return datetime(d.year, d.month, d.day, 9, 15, tzinfo=IST)


def valid_time(as_of, made):
    """Was a prediction for data of `as_of` made after that day's close and before the next session?"""
    return _close_time(as_of) <= made < _next_open(as_of)


def record(rank=None, made=None):
    """Save today's ranking if it qualifies. Safe to call often. Returns the number of new predictions."""
    saved_file = rank is None
    if saved_file:
        f = latest("rank")
        if f is None:
            return 0
        rank, made = pd.read_pickle(f), datetime.fromtimestamp(f.stat().st_mtime, IST)
    rows = []
    for _, r in rank.iterrows():
        day = r["As of"].date()
        prices = _csv(r["Ticker"])
        # the price file behind the prediction must have been saved after that day's close
        if saved_file and not (prices.exists() and prices.stat().st_mtime >= _close_time(day).timestamp()):
            continue
        if valid_time(day, made):
            rows.append((r["Ticker"], str(day), made.isoformat(timespec="seconds"),
                         float(r["P(up) next day"]), float(r["Price"])))
    if not rows:
        return 0
    with _conn() as c:
        before = c.total_changes
        c.executemany("INSERT OR IGNORE INTO predictions (ticker, as_of, made_at, p_up, close) VALUES (?,?,?,?,?)",
                      rows)
        return c.total_changes - before


def resolve(now=None):
    """Fill in what actually happened for predictions whose next trading day has closed."""
    now = now or datetime.now(IST)
    with _conn() as c:
        open_rows = c.execute("SELECT ticker, as_of FROM predictions WHERE went_up IS NULL").fetchall()
        cache = {}
        for ticker, as_of in open_rows:
            f = _csv(ticker)
            if not f.exists():
                continue
            if ticker not in cache:
                cache[ticker] = (pd.read_csv(f, index_col=0, parse_dates=True)["Close"].dropna(),
                                 datetime.fromtimestamp(f.stat().st_mtime, IST))
            close, saved = cache[ticker]
            day = pd.Timestamp(as_of)
            later = close[close.index > day]
            if day not in close.index or later.empty:
                continue
            nxt = later.index[0]
            end = _close_time(nxt.date())
            if now < end or saved < end:  # the price saved for that day is not final yet
                continue
            c.execute("UPDATE predictions SET next_date=?, went_up=? WHERE ticker=? AND as_of=?",
                      (str(nxt.date()), int(later.iloc[0] > close[day]), ticker, as_of))


def history():
    with _conn() as c:
        return pd.read_sql_query("SELECT * FROM predictions ORDER BY as_of DESC, ticker", c)


def accuracy(df, days, now=None):
    """Measured accuracy over predictions made for the last `days` calendar days."""
    now = now or datetime.now(IST)
    d = df[df["went_up"].notna() & (df["as_of"] >= str((now - timedelta(days=days)).date()))]
    if d.empty:
        return {"n": 0, "days": 0, "accuracy": None, "always_up": None}
    said_up = d["p_up"] > 0.5
    return {"n": len(d), "days": d["as_of"].nunique(),
            "accuracy": float((said_up == d["went_up"].astype(bool)).mean()),
            "always_up": float(d["went_up"].mean())}
