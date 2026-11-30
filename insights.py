"""Analysis behind the AI Market Brain, Health Score, Simulator, Activity Detector and Compare pages.

Everything here is calculated from real price, volume and company data. Nothing is made up: if a number
cannot be measured it is left out and the app says so.
"""
import json
import time

import numpy as np
import pandas as pd
import ta
import yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from core import CACHE, MARKET, build_dataset, feature_cols, price_data, save_atomic, time_split

TRADING_DAYS = 252
WEIGHTS = {"Financial performance": 25, "Technical indicators": 25, "Market trends": 20,
           "Trading volume": 15, "Risk assessment": 15}


# ------------------------------------------------------------------ basic measures
def _scale(x, bad, good):
    """0 at `bad` or worse, 1 at `good` or better, straight line in between."""
    return float(np.clip((x - bad) / (good - bad), 0, 1))


def _ret(c, days):
    return float(c.iloc[-1] / c.iloc[-days - 1] - 1) if len(c) > days else np.nan


def measures(df, nifty):
    """Price and volume facts for one stock. df needs at least ~60 daily rows."""
    c, v = df["Close"], df["Volume"]
    year = c.iloc[-TRADING_DAYS:]
    r = year.pct_change().dropna()
    mr = nifty["Close"].pct_change()
    both = pd.concat([r, mr], axis=1, join="inner").dropna()
    beta = corr = resid = np.nan
    if len(both) >= 60:
        x, y = both.iloc[:, 1], both.iloc[:, 0]
        beta = float(np.cov(y, x)[0, 1] / x.var())
        corr = float(y.corr(x))
        resid = float((y - y.mean() - beta * (x - x.mean())).std())
    recent = df.iloc[-20:]
    up_volume = recent["Volume"][recent["Close"].diff() > 0].sum()
    base_volume = float(v.iloc[-21:-1].mean())
    return {
        "price": float(c.iloc[-1]), "day": _ret(c, 1), "week": _ret(c, 5), "month": _ret(c, 21),
        "quarter": _ret(c, 63), "half": _ret(c, 126), "year": _ret(c, min(TRADING_DAYS, len(c) - 1)),
        "sma50": float(c.rolling(50).mean().iloc[-1]),
        "sma200": float(c.rolling(200).mean().iloc[-1]) if len(c) >= 200 else np.nan,
        "rsi": float(ta.momentum.RSIIndicator(c).rsi().iloc[-1]),
        "macd": float(ta.trend.MACD(c).macd_diff().iloc[-1]),
        "volume_ratio": float(v.iloc[-1] / base_volume) if base_volume else np.nan,
        "up_volume_share": float(up_volume / recent["Volume"].sum()) if recent["Volume"].sum() else np.nan,
        "value_traded_cr": float((c * v).iloc[-20:].mean() / 1e7),
        "volatility": float(r.std() * np.sqrt(TRADING_DAYS)),
        "drawdown": float((year / year.cummax() - 1).min()),
        "high52": float(year.max()), "low52": float(year.min()),
        "beta": beta, "corr": corr, "resid_daily": resid,
        "nifty_quarter": _ret(nifty["Close"], 63),
        "nifty_up": bool(nifty["Close"].iloc[-1] > nifty["Close"].rolling(50).mean().iloc[-1]),
        "as_of": df.index[-1],
    }


def stock_measures(ticker):
    return measures(price_data(ticker), price_data(MARKET))


# ------------------------------------------------------------------ company financials
FIELDS = ("returnOnEquity", "profitMargins", "revenueGrowth", "earningsGrowth", "debtToEquity", "trailingPE",
          "marketCap")


def fundamentals(ticker):
    """Company figures from Yahoo, saved for a day. Returns {} when Yahoo gives nothing."""
    f = CACHE / f"info_{ticker.replace('&', '_')}.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    if f.exists() and time.time() - f.stat().st_mtime < 86400:
        return old
    try:
        info = yf.Ticker(ticker).info
        out = {k: float(info[k]) for k in FIELDS if isinstance(info.get(k), (int, float))}
    except Exception:
        return old
    if not out:
        return old
    save_atomic(f, lambda p: p.write_text(json.dumps(out)))
    return out


# ------------------------------------------------------------------ health score
def health_score(m, fin, sector="-", sector_month=np.nan):
    """Score out of 100. Each part is 0..1; a part without data is dropped and the rest re-weighted."""
    parts = {}

    f = []
    for key, bad, good in (("returnOnEquity", 0.0, 0.20), ("profitMargins", 0.0, 0.20),
                           ("revenueGrowth", -0.05, 0.15), ("earningsGrowth", -0.10, 0.20)):
        if key in fin:
            f.append(_scale(fin[key], bad, good))
    # borrowing is normal for lenders, so debt is not judged for them
    if "debtToEquity" in fin and sector not in ("Banking", "Finance", "Insurance"):
        f.append(_scale(fin["debtToEquity"], 200, 20))
    parts["Financial performance"] = float(np.mean(f)) if len(f) >= 2 else None

    t = [m["price"] > m["sma50"], m["macd"] > 0, _scale(m["rsi"], 25, 50) if m["rsi"] <= 65
         else _scale(m["rsi"], 85, 65)]
    if not np.isnan(m["sma200"]):
        t.append(m["price"] > m["sma200"])
    parts["Technical indicators"] = float(np.mean(t))

    mt = [float(m["nifty_up"])]
    if not np.isnan(m["quarter"]):
        mt.append(_scale(m["quarter"] - m["nifty_quarter"], -0.15, 0.15))
    if not np.isnan(sector_month):
        mt.append(_scale(sector_month, -0.08, 0.08))
    parts["Market trends"] = float(np.mean(mt))

    liquidity = _scale(np.log10(max(m["value_traded_cr"], 1e-3)), np.log10(0.5), np.log10(200))
    buying = 0.5 if np.isnan(m["up_volume_share"]) else _scale(m["up_volume_share"], 0.3, 0.7)
    parts["Trading volume"] = 0.7 * liquidity + 0.3 * buying

    parts["Risk assessment"] = float(np.mean([_scale(m["volatility"], 0.60, 0.18),
                                              _scale(m["drawdown"], -0.50, -0.10)]))

    used = sum(WEIGHTS[k] for k, v in parts.items() if v is not None)
    total = round(100 * sum(WEIGHTS[k] * v for k, v in parts.items() if v is not None) / used)
    label = "Excellent" if total >= 75 else "Good" if total >= 60 else "Moderate" if total >= 45 else "High Risk"
    rows = [{"Category": k, "Weight": WEIGHTS[k], "Points": None if v is None else round(WEIGHTS[k] * v, 1),
             "Share": v} for k, v in parts.items()]
    return {"score": total, "label": label, "parts": rows, "coverage": used}


# ------------------------------------------------------------------ AI market brain
def explain(m, row=None, sector_month=np.nan):
    """Plain-language reasons for and against a rise, plus the main risks."""
    up, down, risks = [], [], []
    add = lambda good, yes, no: (up if good else down).append(yes if good else no)

    add(m["month"] > 0, f"Positive momentum: up {m['month']:+.1%} over the past month.",
        f"Weak momentum: {m['month']:+.1%} over the past month.")
    add(m["price"] > m["sma50"], "Price is above its 50-day average (medium-term uptrend).",
        "Price is below its 50-day average (medium-term downtrend).")
    if not np.isnan(m["sma200"]):
        add(m["price"] > m["sma200"], "Price is above its 200-day average (long-term uptrend).",
            "Price is below its 200-day average (long-term downtrend).")
    add(m["macd"] > 0, "MACD, a trend-strength measure, is bullish.", "MACD, a trend-strength measure, is bearish.")
    if m["volume_ratio"] >= 1.3:
        add(m["day"] > 0, f"Trading volume is {m['volume_ratio']:.1f}x normal while the price rose.",
            f"Trading volume is {m['volume_ratio']:.1f}x normal while the price fell.")
    if not np.isnan(sector_month):
        add(sector_month > 0, f"Its sector is doing well ({sector_month:+.1%} this month on average).",
            f"Its sector is weak ({sector_month:+.1%} this month on average).")
    add(m["nifty_up"], "The overall market (Nifty 50) is above its 50-day average.",
        "The overall market (Nifty 50) is below its 50-day average.")
    if m["rsi"] < 30:
        up.append(f"RSI is {m['rsi']:.0f}: heavily sold, so a bounce is possible.")
    elif m["rsi"] > 70:
        down.append(f"RSI is {m['rsi']:.0f}: it rose very fast, so a pullback is possible.")

    if m["volatility"] > 0.35:
        risks.append(f"Large price swings: about {m['volatility']:.0%} yearly volatility.")
    if m["drawdown"] < -0.25:
        risks.append(f"It fell as much as {-m['drawdown']:.0%} from a peak within the past year.")
    if m["rsi"] > 70:
        risks.append("Buying after a very fast rise carries a higher chance of a short-term fall.")
    if m["price"] >= 0.97 * m["high52"]:
        risks.append("It is close to its 1-year high and may meet selling pressure.")
    if m["price"] <= 1.05 * m["low52"]:
        risks.append("It is close to its 1-year low; a falling price can keep falling.")
    if m["value_traded_cr"] < 5:
        risks.append("It is traded little, so it may be hard to sell at a fair price.")
    if not np.isnan(m["beta"]) and m["beta"] > 1.2:
        risks.append(f"It tends to move more than the market (beta {m['beta']:.1f}).")
    if row is not None and row.get("Confidence") in ("None", "Weak"):
        risks.append("Our AI has shown little or no skill on this stock, so do not rely on its probability.")
    risks.append("News, results or global events can move the price in ways price history cannot predict.")

    lean = "more signs point up than down" if len(up) > len(down) else \
        "more signs point down than up" if len(down) > len(up) else "the signs are evenly split"
    swing = m["volatility"] / np.sqrt(TRADING_DAYS)
    simple = (f"Right now {lean} ({len(up)} for, {len(down)} against). Over the past month the price moved "
              f"{m['month']:+.1%}, and on a normal day it moves about {swing:.1%} up or down. These signs describe "
              "what has already happened; they cannot tell you for sure what happens next.")
    return {"up": up, "down": down, "risks": risks, "simple": simple}


def influences(ticker, top=6):
    """Which indicators push today's Logistic Regression prediction up or down."""
    d = build_dataset(ticker)
    train, _ = time_split(d)
    if len(train) < 300:
        raise ValueError("not enough history")
    cols = feature_cols(d)
    scaler = StandardScaler().fit(train[cols])
    model = LogisticRegression(max_iter=1000).fit(scaler.transform(train[cols]), train["target"])
    push = model.coef_[0] * scaler.transform(d.iloc[[-1]][cols])[0]
    names = {"ret_1": "Last day's move", "ret_5": "Last week's move", "ret_20": "Last month's move",
             "sma20_gap": "Distance from 20-day average", "sma50_gap": "Distance from 50-day average",
             "rsi14": "RSI (speed of rise)", "macd_diff": "MACD (trend strength)",
             "bb_pos": "Position in Bollinger band", "vol_chg": "Change in volume",
             "vol_20d": "Recent price swings", "nifty_ret_1": "Market's last day move"}
    s = pd.Series(push, index=[names.get(c, c) for c in cols])
    return s.reindex(s.abs().sort_values(ascending=False).index).head(top)


# ------------------------------------------------------------------ scenario simulator
def scenario(m, market_move, extra_move=0.0):
    """Estimated move if the Nifty moves by `market_move` (fraction), using the stock's past sensitivity (beta).
    `extra_move` is the user's own assumption added on top (for example a sector slowdown).
    `spread` is the usual one-month noise that the market does not explain."""
    if np.isnan(m["beta"]):
        return None
    est = max(m["beta"] * market_move + extra_move, -1.0)
    return {"move": est, "price": m["price"] * (1 + est), "spread": m["resid_daily"] * np.sqrt(21),
            "beta": m["beta"], "explained": m["corr"] ** 2}


# ------------------------------------------------------------------ unusual activity
def unusual(scan):
    """Stocks whose latest day looks very different from their own recent history."""
    need = {"Volume ratio", "Move size", "Volatility ratio"}
    if not need <= set(scan.columns):
        return None
    out = []
    for _, r in scan.iterrows():
        flags, score = [], 0.0
        if r["Volume ratio"] >= 3:
            flags.append(f"Volume {r['Volume ratio']:.1f}x normal")
            score += min(r["Volume ratio"] / 3, 4)
        if abs(r["Move size"]) >= 3:
            flags.append(f"Very large {'rise' if r['Move size'] > 0 else 'fall'} ({abs(r['Move size']):.1f}x a "
                         "typical day)")
            score += min(abs(r["Move size"]) / 3, 4)
        if r["Volatility ratio"] >= 2:
            flags.append(f"Price swings {r['Volatility ratio']:.1f}x higher than usual")
            score += min(r["Volatility ratio"] / 2, 3)
        if r["Price"] >= r["52w high"] * 0.999 and r["Day change"] > 0:
            flags.append("At a new 1-year high")
            score += 1
        if r["Price"] <= r["52w low"] * 1.001 and r["Day change"] < 0:
            flags.append("At a new 1-year low")
            score += 1
        if flags:
            out.append({"Stock": r["Stock"], "Ticker": r["Ticker"], "Price": r["Price"],
                        "Day change": r["Day change"], "What is unusual": " · ".join(flags),
                        "Signals": len(flags), "Strength": score,
                        "Value traded (Cr/day)": r["Value traded (Cr/day)"]})
    cols = ["Stock", "Ticker", "Price", "Day change", "What is unusual", "Signals", "Strength",
            "Value traded (Cr/day)"]
    return pd.DataFrame(out, columns=cols).sort_values("Strength", ascending=False).reset_index(drop=True)


# ------------------------------------------------------------------ how often was a plan like this reached?
HORIZONS = (("2 weeks", 10), ("1 month", 21), ("3 months", 63))


def target_history(df, up, down, min_cases=250):
    """Treat every past day as a purchase at its close. Did the price rise by `up` (e.g. 0.10) before it fell by
    `down` (e.g. -0.07)? If both happen on the same day it counts as the stop-loss, the cautious choice."""
    df = df.dropna(subset=["Close", "High", "Low"])
    close, high, low = df["Close"].to_numpy(), df["High"].to_numpy(), df["Low"].to_numpy()
    longest = HORIZONS[-1][1]
    n = len(close)
    never = longest + 1
    hit_target, hit_stop = np.full(n, never), np.full(n, never)
    for k in range(longest, 0, -1):          # walking backwards leaves the first day each level was touched
        entry = close[:-k]
        hit_target[:-k][high[k:] >= entry * (1 + up)] = k
        hit_stop[:-k][low[k:] <= entry * (1 + down)] = k
    rows = []
    for label, days in HORIZONS:
        cases = n - days                     # only purchases with the whole period already behind them
        if cases < min_cases:
            continue
        t, s = hit_target[:cases], hit_stop[:cases]
        won = (t <= days) & (t < s)
        lost = (s <= days) & (s <= t)
        rows.append({"period": label, "days": days, "target": float(won.mean()), "stop": float(lost.mean()),
                     "neither": float(1 - won.mean() - lost.mean()),
                     "typical_days": float(np.median(t[won])) if won.any() else None})
    return {"rows": rows, "since": df.index[0]} if rows else None


# ------------------------------------------------------------------ portfolio risk
def portfolio_risk(values, sectors):
    """values: {ticker: current value}. Uses the last year of daily prices of the same mix."""
    total = sum(values.values())
    weights = pd.Series(values) / total
    prices = pd.DataFrame({t: price_data(t)["Close"] for t in values}).iloc[-TRADING_DAYS:]
    returns = prices.pct_change().dropna()
    if len(returns) < 60:
        return None
    mix = returns[weights.index] @ weights
    nifty = price_data(MARKET)["Close"].pct_change().reindex(mix.index).fillna(0)
    by_sector = weights.groupby(pd.Series(sectors).replace("-", "Other")).sum().sort_values(ascending=False)
    vol = float(mix.std() * np.sqrt(TRADING_DAYS))
    biggest = float(weights.max())
    level = "High" if vol > 0.30 or biggest > 0.6 else "Medium" if vol > 0.18 or biggest > 0.35 else "Low"
    return {"level": level, "volatility": vol, "bad_day": float(mix.quantile(0.05)), "biggest": biggest,
            "biggest_name": weights.idxmax(), "sectors": by_sector,
            "history": pd.DataFrame({"Your mix": (1 + mix).cumprod(), "Nifty 50": (1 + nifty).cumprod()})}
