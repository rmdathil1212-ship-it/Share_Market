"""Screens for the analysis features. app.py supplies the shared data loaders through `App`."""
from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import insights
import market
import portfolio
import sentiment
import tracker
import ui
from core import holding_view


@dataclass
class App:
    user: str
    get_all: Callable      # () -> table of all stocks
    lookup: Callable       # (table, ticker) -> best row for one stock
    live: Callable         # (tickers tuple) -> live quotes
    open_stock: Callable   # (ticker) -> go to the stock page


# ------------------------------------------------------------------ cached loaders
@st.cache_data(show_spinner=False, ttl=600)
def cached_measures(ticker):
    return insights.stock_measures(ticker)


@st.cache_data(show_spinner=False, ttl=3600)
def cached_fundamentals(ticker):
    return insights.fundamentals(ticker)


@st.cache_data(show_spinner=False, ttl=900)
def cached_news(ticker, name):
    return sentiment.news(ticker, name)


@st.cache_data(show_spinner=False, ttl=900)
def cached_influences(ticker):
    return insights.influences(ticker)


def sector_month(allv, sector):
    """Average 1-month change of the other stocks in a sector (unknown sector -> nan)."""
    if sector == "-":
        return np.nan
    return float(allv.loc[allv["Sector"] == sector, "Month change"].mean())


def health_for(allv, row):
    m = cached_measures(row["Ticker"])
    return insights.health_score(m, cached_fundamentals(row["Ticker"]), row["Sector"],
                                 sector_month(allv, row["Sector"]))


def explain_for(allv, row):
    ex = insights.explain(cached_measures(row["Ticker"]), row, sector_month(allv, row["Sector"]))
    try:
        ex["influences"] = cached_influences(row["Ticker"])
    except Exception:
        ex["influences"] = None
    return ex


def chat_tools(allv):
    """Extra lookups the chat assistant uses to answer detailed questions."""
    def news_for(row):
        stories = cached_news(row["Ticker"], row["Stock"])
        return sentiment.summary(stories)[0], stories

    return {"explain": lambda r: explain_for(allv, r), "health": lambda r: health_for(allv, r), "news": news_for,
            "measures": cached_measures, "unusual": lambda: unusual_table(allv)}


def _labels(allv):
    return {t: f"{n}  ({t.replace('.NS', '')})" for t, n in zip(allv["Ticker"], allv["Stock"])}


@st.cache_data(show_spinner=False, ttl=600)
def cached_target_history(ticker, up, down):
    return insights.target_history(insights.price_data(ticker), up, down)


# ------------------------------------------------------------------ stock page sections
def plan_extras(app, row):
    """Below the price plan: how it is calculated, your own position, and how often such a plan worked before."""
    price, atr = row["Price"], row["ATR"]
    up, down = row["Sell target"] / price - 1, row["Stop-loss"] / price - 1
    with st.expander("How are these prices worked out?"):
        st.markdown(
            f"This stock normally moves about **{ui.inr(atr)} a day** (called ATR, the 14-day average range).\n"
            f"- **Sell for profit** = today's price + 3 × that move = {ui.inr(price)} + {ui.inr(3 * atr)} = "
            f"**{ui.inr(row['Sell target'])}** ({up:+.1%})\n"
            f"- **Stop-loss** = today's price − 2 × that move = {ui.inr(price)} − {ui.inr(2 * atr)} = "
            f"**{ui.inr(row['Stop-loss'])}** ({down:+.1%})\n\n"
            "It is a fixed rule that sizes the possible gain at 1.5 times the possible loss. It is **not** a "
            "prediction that the price will rise. You are in **profit** when the price is above what you paid, and "
            "in **loss** when it is below.")

    mine = portfolio.listing(app.user)
    mine = mine[mine["ticker"] == row["Ticker"]]
    if len(mine):
        qty = float(mine["qty"].sum())
        paid = float((mine["qty"] * mine["buy_price"]).sum() / qty)
        hv = holding_view(row, paid)
        gain = (price - paid) * qty
        ui.section("Your position", "From the stocks you added in My buys.")
        a, b, c = st.columns(3)
        a.metric("Your average buy price", ui.inr(paid), f"{qty:g} shares", delta_color="off")
        b.metric("In profit" if gain > 0 else "In loss" if gain < 0 else "Break-even",
                 f"{'+' if gain >= 0 else '−'}{ui.inr(abs(gain))}", f"{hv['pl_pct']:+.1%}")
        c.metric("Plan says", hv["verdict"])
        st.markdown(f"{hv['msg']} Because you paid {ui.inr(paid)}, **your** sell-for-profit price is "
                    f"**{ui.inr(hv['target'])}** and **your** stop-loss is **{ui.inr(hv['stop'])}**.")

    ui.section("How often was a plan like this reached?",
               f"Past cases of a {up:.1%} rise compared with a {-down:.1%} fall.")
    try:
        history = cached_target_history(row["Ticker"], round(float(up), 4), round(float(down), 4))
    except Exception:
        history = None
    if history is None:
        st.info("This stock doesn't have enough price history to measure this.")
        return
    for col, h in zip(st.columns(len(history["rows"])), history["rows"]):
        with col:
            st.metric(f"Within {h['period']}", f"{h['target']:.0%}", "reached sell price first", delta_color="off")
            st.caption(f"Stop-loss first: **{h['stop']:.0%}** · Neither yet: **{h['neither']:.0%}**")
    last = history["rows"][-1]
    typical = ""
    if last["typical_days"] is not None:
        typical = (f" When the sell price was reached within {last['period']}, half of those cases took "
                   f"<b>{last['typical_days']:.0f} trading days or fewer</b>.")
    which = ("the stop-loss was hit <b>more often</b> than the sell price" if last["stop"] > last["target"]
             else "the sell price was reached <b>more often</b> than the stop-loss")
    ui.simple(f"Looking back over {last['period']}, {which}.{typical}")
    st.caption(f"Measured on daily prices since {history['since']:%b %Y}, treating every day as a possible purchase "
               "regardless of the signal then. Trading costs are not included. This is history, not a forecast, and "
               "it cannot say when or whether the price will reach your level.")


# ------------------------------------------------------------------ stock page sections (tabs)
def brain(app, allv, row):
    name = row["Stock"]
    try:
        with st.spinner("Reading the price patterns..."):
            ex = explain_for(allv, row)
    except Exception:
        st.warning("There isn't enough price history to explain this stock.")
        return
    ui.section("🧠 AI Market Brain", f"What is working for and against {name} right now.")
    st.markdown(f"<div class='verdict'><h3>In simple words</h3><p>{ui.esc(ex['simple'])}</p></div>",
                unsafe_allow_html=True)
    a, b = st.columns(2, gap="large")
    with a:
        ui.reasons(f"Why {name} might move up", ex["up"], "good", "No supporting signs right now.")
    with b:
        ui.reasons(f"Why {name} might move down", ex["down"], "bad", "No warning signs right now.")
    ui.reasons("Possible risks", ex["risks"], "warn", "")
    ui.section("Which indicators influence the AI's prediction?",
               "From the Logistic Regression model, the simplest of the three. Bars to the right push towards "
               "'rise', bars to the left towards 'fall'.")
    s = ex["influences"]
    if s is None:
        st.info("Not enough history to measure this for this stock.")
    else:
        d = pd.DataFrame({"Indicator": s.index, "Influence": s.values,
                          "Direction": np.where(s.values > 0, "Towards rise", "Towards fall")}).iloc[::-1]
        fig = px.bar(d, x="Influence", y="Indicator", color="Direction", orientation="h",
                     color_discrete_map={"Towards rise": "#4ade80", "Towards fall": "#f87171"})
        fig.update_layout(height=320, yaxis_title="", xaxis_title="")
        ui.chart(fig)
    st.caption("These explanations come from fixed rules applied to price and volume data. They describe patterns, "
               "not proven causes. Ask the chat assistant, for example: \"Why is TCS falling?\" or "
               "\"What are the risks of Infosys?\"")


def health(app, allv, row):
    try:
        with st.spinner("Scoring the company..."):
            h = health_for(allv, row)
    except Exception:
        st.warning("There isn't enough price history to score this stock.")
        return
    ui.section("❤️ Stock Health Score", "MarketLens's own analytical score out of 100.")
    left, right = st.columns([1, 2], gap="large")
    with left:
        ui.score_ring(h["score"], h["label"])
    with right:
        for p in h["parts"]:
            ui.score_bar(p["Category"], p["Points"], p["Weight"], p["Share"])
    if h["coverage"] < 100:
        st.info(f"Company financial figures were not available, so this score uses the other {h['coverage']} of 100 "
                "weight points, scaled to 100.")
    st.warning("This is our platform's analytical score. It is not a rating from any authority and does not "
               "guarantee future performance.")
    with st.expander("How the score is calculated"):
        st.markdown(
            "- **Financial performance (25):** return on equity, profit margin, revenue and earnings growth, and debt "
            "(debt is not judged for banks, finance and insurance).\n"
            "- **Technical indicators (25):** 50 and 200-day averages, MACD and RSI.\n"
            "- **Market trends (20):** Nifty 50 trend, 3-month return against the Nifty, and sector trend.\n"
            "- **Trading volume (15):** how easily it trades, and whether more volume comes on rising days.\n"
            "- **Risk assessment (15):** price swings and biggest fall in the past year (calmer scores higher).\n\n"
            "**Labels:** 75+ Excellent · 60–74 Good · 45–59 Moderate · below 45 High Risk.")


def news(app, allv, row):
    ui.section("📰 News sentiment", "Headlines from the last 30 days, sorted by their wording.")
    try:
        with st.spinner("Fetching news..."):
            stories = cached_news(row["Ticker"], row["Stock"])
    except Exception:
        st.warning("Couldn't load news right now. Please try again later.")
        return
    overall, counts = sentiment.summary(stories)
    a, b, c, d = st.columns(4)
    a.metric("Overall", overall)
    b.metric("🟢 Positive", counts["Positive"])
    c.metric("🔴 Negative", counts["Negative"])
    d.metric("🟡 Neutral", counts["Neutral"])
    if not stories:
        st.info("Yahoo has no recent news that clearly mentions this company.")
    for s in stories:
        ui.news_card(s)
    st.caption("Sentiment is judged only by positive and negative words in each headline and summary. It can be "
               "wrong, for example with sarcasm or mixed news, so read the story before relying on it.")


# ------------------------------------------------------------------ compare
def page_compare(app):
    st.title("Compare stocks")
    ui.terms("pe ratio", "market cap", "volatility", "beta", "rsi", "health score")
    st.caption("Put two or three companies side by side.")
    allv = app.get_all()
    label = _labels(allv)
    default = [t for t in ("TCS.NS", "INFY.NS", "WIPRO.NS") if t in label]
    picks = st.multiselect("Choose 2 or 3 companies", list(label), default=default, max_selections=3,
                           format_func=lambda t: label[t])
    if len(picks) < 2:
        st.info("Choose at least two companies.")
        return
    data = []
    with st.spinner("Comparing..."):
        for t in picks:
            try:
                row = app.lookup(allv, t)
                m, fin, h = cached_measures(t), cached_fundamentals(t), health_for(allv, row)
            except Exception:
                st.warning(f"Couldn't analyse {t.replace('.NS', '')}.")
                continue
            try:
                mood = sentiment.summary(cached_news(t, row["Stock"]))[0]
            except Exception:
                mood = "Unavailable"
            data.append((row, m, fin, h, mood))
    if len(data) < 2:
        return
    for col, (row, _, _, h, _) in zip(st.columns(len(data)), data):
        with col:
            ui.score_ring(h["score"], h["label"], row["Stock"])
    pct = lambda x: "n/a" if pd.isna(x) else f"{x:+.1%}"
    share = lambda x: "n/a" if x is None else f"{x:.1%}"
    num = lambda x, f: "n/a" if x is None or pd.isna(x) else f.format(x)

    def table(title, rows):
        ui.section(title)
        st.dataframe(pd.DataFrame({r["Stock"]: [fn(r, m, f, h, s) for _, fn in rows] for r, m, f, h, s in data},
                                  index=pd.Index([n for n, _ in rows], name="Measure")), width="stretch")

    table("Financial performance", [
        ("Market value (₹ crore)", lambda r, m, f, h, s: num(f.get("marketCap") and f["marketCap"] / 1e7, "{:,.0f}")),
        ("Price / earnings", lambda r, m, f, h, s: num(f.get("trailingPE"), "{:.1f}")),
        ("Return on equity", lambda r, m, f, h, s: share(f.get("returnOnEquity"))),
        ("Profit margin", lambda r, m, f, h, s: share(f.get("profitMargins"))),
        ("Revenue growth", lambda r, m, f, h, s: share(f.get("revenueGrowth")))])
    table("Historical returns", [
        (n, lambda r, m, f, h, s, k=k: pct(m[k]))
        for n, k in (("1 week", "week"), ("1 month", "month"), ("3 months", "quarter"), ("6 months", "half"),
                     ("1 year", "year"))])
    table("Risk and indicators", [
        ("Price", lambda r, m, f, h, s: ui.inr(r["Price"])),
        ("Yearly volatility", lambda r, m, f, h, s: share(m["volatility"])),
        ("Biggest fall in 1 year", lambda r, m, f, h, s: pct(m["drawdown"])),
        ("Beta (vs market)", lambda r, m, f, h, s: num(m["beta"], "{:.2f}")),
        ("RSI", lambda r, m, f, h, s: f"{m['rsi']:.0f}"),
        ("Above 50-day average", lambda r, m, f, h, s: "Yes" if m["price"] > m["sma50"] else "No"),
        ("Signal", lambda r, m, f, h, s: r["Signal"]),
        ("AI chance of rising", lambda r, m, f, h, s: num(r["P(up) next day"], "{:.0%}")),
        ("News sentiment", lambda r, m, f, h, s: s),
        ("Health score", lambda r, m, f, h, s: f"{h['score']} / 100")])
    ui.section("Growth of ₹100 over the past year")
    prices = pd.DataFrame({r["Stock"]: insights.price_data(r["Ticker"])["Close"] for r, *_ in data})
    prices = prices.iloc[-insights.TRADING_DAYS:].dropna()
    fig = px.line(prices / prices.iloc[0] * 100, labels={"value": "Value of ₹100", "index": "", "variable": ""})
    ui.chart(fig)
    st.caption("Past returns do not predict future returns. Health score is our own analytical score.")


# ------------------------------------------------------------------ unusual activity
def unusual_table(allv):
    return insights.unusual(allv[allv["Value traded (Cr/day)"].fillna(0) >= 2])


def notify(app):
    """One pop-up per session if a stock the user holds (real or practice) is behaving unusually."""
    if st.session_state.get("notified") or not market.scan_exists():
        return
    held = set(portfolio.listing(app.user)["ticker"]) | set(portfolio.paper_listing(app.user)["ticker"])
    if not held:
        return
    found = insights.unusual(market.scan_all())
    if found is None:
        return
    st.session_state.notified = True
    for _, r in found[found["Ticker"].isin(held)].head(3).iterrows():
        st.toast(f"**{r['Stock']}**: {r['What is unusual']}", icon="🔔")


def page_activity(app):
    st.title("Unusual activity")
    ui.terms("volume", "volatility")
    st.caption("Stocks behaving very differently from their own recent history.")
    allv = app.get_all()
    found = unusual_table(allv)
    if found is None:
        st.info("The saved market scan is from before this feature was added. Refresh it once to see results.")
        if st.button("Refresh the market scan now", type="primary"):
            market.refresh_in_background(force=True)
            st.rerun()
        return
    held = set(portfolio.listing(app.user)["ticker"]) | set(portfolio.paper_listing(app.user)["ticker"])
    mine = found[found["Ticker"].isin(held)]
    if len(mine):
        ui.reasons("🔔 Stocks you hold", [f"{r['Stock']}: {r['What is unusual']}" for _, r in mine.iterrows()],
                   "warn", "")
    a, b, c, d = st.columns(4)
    has = lambda word: int(found["What is unusual"].str.contains(word, regex=False).sum())
    a.metric("Heavy volume", has("Volume"))
    b.metric("Very large moves", has("Very large"))
    c.metric("Wilder swings", has("Price swings"))
    d.metric("New 1-year high / low", has("new 1-year"))
    f1, f2 = st.columns([3, 2])
    kind = f1.segmented_control("Show", ["All", "Volume", "Large move", "Volatility", "1-year high/low"],
                                default="All", label_visibility="collapsed")
    active = f2.toggle("Only heavily traded (₹10 crore+ a day)", value=True)
    word = {"Volume": "Volume", "Large move": "Very large", "Volatility": "Price swings",
            "1-year high/low": "new 1-year"}.get(kind)
    view = found if word is None else found[found["What is unusual"].str.contains(word, regex=False)]
    if active:
        view = view[view["Value traded (Cr/day)"] >= 10]
    view = view.reset_index(drop=True)
    if view.empty:
        st.info("Nothing unusual matches these filters.")
        return
    shown = view.assign(**{"Day change": view["Day change"] * 100})
    ev = st.dataframe(shown[["Stock", "Price", "Day change", "What is unusual"]], hide_index=True, width="stretch",
                      height=480, on_select="rerun", selection_mode="single-row",
                      column_order=ui.columns_for_phone("Stock", "Day change", "What is unusual"),
                      column_config={"Stock": st.column_config.TextColumn(width=120 if ui.is_phone() else None),
                                     "Price": st.column_config.NumberColumn("Price (₹)", format="%.2f"),
                                     "Day change": st.column_config.NumberColumn("Today", format="%+.2f%%"),
                                     "What is unusual": st.column_config.TextColumn(width="large")})
    if ev.selection.rows:
        r = view.iloc[ev.selection.rows[0]]
        st.button(f"Open {r['Stock']} →", type="primary", on_click=app.open_stock, args=(r["Ticker"],))
    ui.simple("Unusual does not mean good or bad. It means <b>something changed</b>; check the news before acting. "
              "During market hours the day's volume is still building, so heavy volume can show up late.")


# ------------------------------------------------------------------ scenario simulator
def page_simulator(app):
    st.title("Market simulator")
    ui.terms("nifty", "beta", "volatility")
    st.caption("Ask \"what if?\" and see how stocks have tended to react in similar conditions.")
    allv = app.get_all()
    label = _labels(allv)
    held = list(dict.fromkeys(list(portfolio.listing(app.user)["ticker"])
                              + list(portfolio.paper_listing(app.user)["ticker"])))
    default = [t for t in held if t in label] or [t for t in ("TCS.NS", "RELIANCE.NS", "HDFCBANK.NS") if t in label]
    picks = st.multiselect("Stocks to test", list(label), default=default[:10], max_selections=10,
                           format_func=lambda t: label[t])
    c1, c2, c3 = st.columns([1.4, 1.2, 1.4])
    move = c1.slider("What if the market (Nifty 50) moves by…", -15, 15, -5, format="%d%%") / 100
    sectors = sorted(x for x in allv["Sector"].unique() if x != "-")
    sector = c2.selectbox("…and one sector has its own shock", ["No sector shock"] + sectors)
    extra = c3.slider("Extra move for that sector (your assumption)", -20, 20, -5, format="%d%%",
                      disabled=sector == "No sector shock") / 100
    rows = []
    with st.spinner("Calculating..."):
        for t in picks:
            try:
                m = cached_measures(t)
            except Exception:
                continue
            row = allv[allv["Ticker"] == t].iloc[0]
            hit = sector != "No sector shock" and row["Sector"] == sector
            r = insights.scenario(m, move, extra if hit else 0.0)
            if r:
                rows.append({"Stock": row["Stock"], "Price now": m["price"], "Estimated price": r["price"],
                             "Estimated move": r["move"] * 100, "Usual 1-month noise (±)": r["spread"] * 100,
                             "Beta": r["beta"], "Explained by market": r["explained"] * 100})
    if not rows:
        st.info("Choose at least one stock with enough price history.")
        return
    d = pd.DataFrame(rows)
    fig = px.bar(d, x="Stock", y="Estimated move", color="Estimated move", error_y="Usual 1-month noise (±)",
                 color_continuous_scale=["#f87171", "#475569", "#4ade80"], color_continuous_midpoint=0,
                 labels={"Estimated move": "Estimated move (%)"})
    fig.update_layout(coloraxis_showscale=False, height=360)
    ui.chart(fig)
    st.dataframe(d, hide_index=True, width="stretch",
                 column_order=ui.columns_for_phone("Stock", "Estimated price", "Estimated move"), column_config={
        "Price now": st.column_config.NumberColumn("Price now (₹)", format="%.2f"),
        "Estimated price": st.column_config.NumberColumn("Estimated price (₹)", format="%.2f"),
        "Estimated move": st.column_config.NumberColumn(format="%+.1f%%"),
        "Usual 1-month noise (±)": st.column_config.NumberColumn(format="±%.1f%%"),
        "Beta": st.column_config.NumberColumn(format="%.2f"),
        "Explained by market": st.column_config.NumberColumn(format="%.0f%%")})
    ui.simple("<b>Beta</b> shows how much a stock usually moves when the market moves 1%. Estimated move = beta × "
              "market move, plus your sector assumption. The thin lines show how far stocks often stray from "
              "that estimate. A low <b>Explained by market</b> means the estimate is weak for that stock.")
    st.info("Interest-rate and trading-volume scenarios are not included: this app has no data that measures their "
            "effect reliably, and showing a number would be guesswork. This is a what-if estimate, not a forecast.")


# ------------------------------------------------------------------ practice portfolio
def page_practice(app):
    st.title("Practice portfolio")
    ui.terms("nifty", "diversification", "volatility")
    st.caption("Paper trading: invest virtual money and watch what happens. No real money is used.")
    allv = app.get_all()
    label = _labels(allv)
    trades = portfolio.paper_listing(app.user)
    with st.expander("➕ Make a virtual investment", expanded=trades.empty):
        with st.form("paper", border=False, clear_on_submit=True):
            c1, c2, c3 = st.columns([2.4, 1.4, 1])
            tk = c1.selectbox("Company (type to search)", list(label), format_func=lambda t: label[t])
            amount = c2.number_input("Virtual amount (₹)", min_value=100, value=10000, step=1000)
            c3.write("")
            c3.write("")
            if c3.form_submit_button("Invest", type="primary", use_container_width=True):
                row = allv[allv["Ticker"] == tk].iloc[0]
                quote = app.live((tk,)).get(tk)
                portfolio.paper_add(app.user, tk, amount, quote[0] if quote else float(row["Price"]))
                st.rerun()
    if trades.empty:
        st.info("Your practice portfolio is empty. Make a virtual investment to start.")
        return

    quotes = app.live(tuple(trades["ticker"].unique()))
    nifty = insights.price_data("^NSEI")["Close"]
    rows = []
    for _, t in trades.iterrows():
        try:
            row = app.lookup(allv, t["ticker"])
        except Exception:
            st.warning(f"No price for {t['ticker']} right now; it is left out of the totals.")
            continue
        price = quotes[t["ticker"]][0] if t["ticker"] in quotes else float(row["Price"])
        value = t["amount"] / t["price"] * price
        before = nifty[nifty.index <= pd.Timestamp(t["trade_date"])]
        bench = float(nifty.iloc[-1] / before.iloc[-1] - 1) if len(before) else 0.0
        rows.append({"id": t["id"], "Ticker": t["ticker"], "Stock": row["Stock"], "Sector": row["Sector"],
                     "Added": t["trade_date"], "Invested": t["amount"], "Buy price": t["price"], "Price": price,
                     "Value": value, "P/L": value - t["amount"], "Return": value / t["amount"] - 1, "Nifty": bench})
    if not rows:
        return
    d = pd.DataFrame(rows)
    invested, value = d["Invested"].sum(), d["Value"].sum()
    bench = float((d["Invested"] * d["Nifty"]).sum() / invested)
    a, b, c, e = st.columns(4)
    a.metric("Virtual money invested", f"₹{invested:,.0f}")
    b.metric("Worth now", f"₹{value:,.0f}", f"{value - invested:+,.0f} ₹")
    c.metric("Your return", f"{value / invested - 1:+.2%}")
    e.metric("Same money in Nifty 50", f"{bench:+.2%}", f"{value / invested - 1 - bench:+.2%} your lead")

    ui.section("Your virtual holdings")
    st.dataframe(d.assign(Return=d["Return"] * 100, Nifty=d["Nifty"] * 100)[
        ["Stock", "Added", "Invested", "Buy price", "Price", "Value", "P/L", "Return", "Nifty"]],
        hide_index=True, width="stretch", column_order=ui.columns_for_phone("Stock", "Value", "P/L", "Return"),
        column_config={
            "Invested": st.column_config.NumberColumn("Invested (₹)", format="%.0f"),
            "Buy price": st.column_config.NumberColumn("Buy price (₹)", format="%.2f"),
            "Price": st.column_config.NumberColumn("Price now (₹)", format="%.2f"),
            "Value": st.column_config.NumberColumn("Value (₹)", format="%.0f"),
            "P/L": st.column_config.NumberColumn("Profit / loss (₹)", format="%+.0f"),
            "Return": st.column_config.NumberColumn(format="%+.2f%%"),
            "Nifty": st.column_config.NumberColumn("Nifty since then", format="%+.2f%%")})
    names = {r["id"]: f"{r['Stock']} · ₹{r['Invested']:,.0f} · {r['Added']}" for r in rows}
    r1, r2 = st.columns([3, 1])
    gone = r1.selectbox("Remove an investment", list(names), format_func=lambda i: names[i],
                        label_visibility="collapsed")
    if r2.button("Remove", use_container_width=True):
        portfolio.paper_remove(app.user, gone)
        st.rerun()

    ui.section("Portfolio risk", "Based on how this mix of stocks moved over the past year.")
    try:
        risk = insights.portfolio_risk(d.groupby("Ticker")["Value"].sum().to_dict(),
                                       dict(zip(d["Ticker"], d["Sector"])))
    except Exception:
        risk = None
    if risk is None:
        st.info("Not enough shared price history to measure risk for this mix.")
        return
    a, b, c = st.columns(3)
    a.metric("Risk level", risk["level"])
    b.metric("A bad day (1 in 20)", f"{risk['bad_day']:.1%}", f"about ₹{risk['bad_day'] * value:,.0f}",
             delta_color="off")
    c.metric("Largest single stock", f"{risk['biggest']:.0%}",
             d.loc[d["Ticker"] == risk["biggest_name"], "Stock"].iloc[0], delta_color="off")
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.caption("If you had held today's mix for the past year (hypothetical), against the Nifty 50.")
        fig = px.line(risk["history"], labels={"value": "Growth of ₹1", "index": "", "variable": ""})
        ui.chart(fig)
    with right:
        st.caption("Money by sector")
        fig = go.Figure(go.Pie(labels=risk["sectors"].index, values=risk["sectors"].values, hole=.6))
        fig.update_layout(height=320)
        ui.chart(fig)


# ------------------------------------------------------------------ accuracy tracker
def page_accuracy(app):
    st.title("Prediction accuracy")
    st.caption("How the AI has actually done, measured only on predictions saved before the outcome was known.")
    app.get_all()
    try:
        tracker.record()
        tracker.resolve()
        df = tracker.history()
    except Exception as e:
        st.error(f"Couldn't read the prediction history ({type(e).__name__}).")
        return
    ui.section("Live track record")
    for col, days in zip(st.columns(3), (7, 30, 90)):
        a = tracker.accuracy(df, days)
        with col:
            enough = a["n"] >= 30 and a["days"] >= 5
            st.metric(f"Last {days} days", f"{a['accuracy']:.1%}" if enough else "Collecting…",
                      f"{a['n']} checked predictions · {a['days']} trading days", delta_color="off")
            if enough:
                st.caption(f"Always guessing 'up' would have scored {a['always_up']:.1%}.")
    done = df[df["went_up"].notna()]
    st.caption(f"{len(df):,} predictions saved · {len(done):,} checked against what happened · "
               f"{len(df) - len(done):,} waiting. A figure appears after at least 30 results over 5 trading days.")
    ui.simple("A prediction is saved when the app is open <b>after the market closes (3:50 PM) and before the next "
              "opening</b>. It is checked after the next trading day. Predictions are never edited or backfilled.")
    if len(df):
        with st.expander("See saved predictions"):
            names = app.get_all().set_index("Ticker")["Stock"].to_dict()
            st.dataframe(pd.DataFrame({
                "Stock": df["ticker"].map(names).fillna(df["ticker"]), "Data from": df["as_of"],
                "Saved at": df["made_at"].str.replace("T", " ").str[:16],
                "Predicted": np.where(df["p_up"] > 0.5, "Up", "Down"), "Chance of rising": df["p_up"] * 100,
                "Actual": df["went_up"].map({1: "Up", 0: "Down"}).fillna("Waiting"),
                "Result": np.where(df["went_up"].isna(), "—",
                                   np.where((df["p_up"] > 0.5) == (df["went_up"] == 1), "✅ Right", "❌ Wrong"))}),
                hide_index=True, width="stretch",
                column_order=ui.columns_for_phone("Stock", "Data from", "Predicted", "Result"),
                column_config={"Chance of rising": st.column_config.NumberColumn(format="%.0f%%")})
    ui.section("Backtest (past test, not the live record)",
               "Each model was trained on data before 2023 and tested on 2023 onward.")
    allv = app.get_all()
    scored = allv[allv["Backtest accuracy"].notna()]
    if len(scored):
        a, b = st.columns(2)
        a.metric("Average backtest accuracy", f"{scored['Backtest accuracy'].mean():.1%}")
        b.metric("Compared with always guessing 'up'", f"{scored['Edge vs always-UP'].mean():+.1%}")
    st.warning("Next-day price direction is very hard to predict. Results near 50% are no better than a coin flip.")
