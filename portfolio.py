"""Per-user holdings ("Your buys"), stored in SQLite next to the user accounts."""
import sqlite3
from datetime import date

import pandas as pd

from auth import DB


def _conn():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS holdings (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, ticker TEXT, qty REAL,
        buy_price REAL, buy_date TEXT)""")
    return c


def _paper():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS paper_trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, ticker TEXT, amount REAL, price REAL,
        trade_date TEXT)""")
    return c


def paper_add(username, ticker, amount, price):
    """Virtual (practice) investment: no real money is involved."""
    if amount <= 0 or price <= 0:
        raise ValueError("amount and price must be positive")
    with _paper() as c:
        c.execute("INSERT INTO paper_trades (username, ticker, amount, price, trade_date) VALUES (?,?,?,?,?)",
                  (username, ticker, float(amount), float(price), str(date.today())))


def paper_remove(username, trade_id):
    with _paper() as c:
        c.execute("DELETE FROM paper_trades WHERE id=? AND username=?", (int(trade_id), username))


def paper_listing(username):
    with _paper() as c:
        return pd.read_sql_query("SELECT id, ticker, amount, price, trade_date FROM paper_trades "
                                 "WHERE username=? ORDER BY id DESC", c, params=(username,))


def add(username, ticker, qty, buy_price, buy_date=None):
    with _conn() as c:
        c.execute("INSERT INTO holdings (username, ticker, qty, buy_price, buy_date) VALUES (?,?,?,?,?)",
                  (username, ticker, float(qty), float(buy_price), str(buy_date or date.today())))


def remove(username, holding_id):
    with _conn() as c:
        c.execute("DELETE FROM holdings WHERE id=? AND username=?", (int(holding_id), username))


def listing(username):
    with _conn() as c:
        return pd.read_sql_query("SELECT id, ticker, qty, buy_price, buy_date FROM holdings "
                                 "WHERE username=? ORDER BY id DESC", c, params=(username,))
