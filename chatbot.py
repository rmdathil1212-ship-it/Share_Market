"""MarketLens assistant.

It works out what is being asked (which company, and which fact about it, or which market-wide question) and
answers exactly that from the live tables the app already computed. If a Claude API key is provided, Claude writes
the answer from the same facts instead.
"""
import difflib
import os
import re

import pandas as pd

MODEL = "claude-sonnet-5-5"
NOTE = "_Estimate, not advice. Next-day AI predictions are right only about 50% of the time._"

GLOSSARY = {
    "stop loss": "A **stop-loss** is a price below your buying price where you sell to stop a loss growing. "
                 "Example: bought at ₹100, stop-loss ₹92 means you exit if it falls to ₹92.",
    "target": "A **sell target** (take-profit) is the price where you sell to lock in your gain.",
    "buy range": "The **buy range** is a price zone near recent lows. Buying there avoids paying a sudden spike.",
    "share": "A **share** is a small piece of a company. If the company does well its price usually rises; "
             "you profit by selling higher than you bought. You can also lose money if the price falls.",
    "stock": "A **stock** (share) is a small ownership piece of a company, traded on exchanges like NSE.",
    "nse": "**NSE** (National Stock Exchange) is where Indian company shares are bought and sold.",
    "nifty": "The **Nifty 50** is a score of India's 50 biggest companies. If it rises, the market is generally doing well.",
    "sensex": "The **Sensex** is like the Nifty but tracks 30 big companies on the BSE exchange.",
    "rsi": "**RSI** is a 0-100 gauge of how fast a price has risen. Above 70 = maybe overheated (pullback risk), "
           "below 30 = maybe oversold.",
    "macd": "**MACD** compares a short and a long price average to show whether a trend is strengthening or weakening.",
    "atr": "**ATR** (Average True Range) is how much a stock normally moves in a day. We use it to set sensible "
           "profit targets and stop-losses.",
    "beta": "**Beta** shows how much a stock usually moves when the market moves. Beta 1.5 = about 1.5% for each 1%.",
    "volatility": "**Volatility** is how wildly a price swings. Higher volatility means bigger gains and bigger losses.",
    "backtest": "A **backtest** replays the AI on past days it had not seen, to check whether it would have worked.",
    "diversification": "**Diversification** means spreading money over different companies and sectors so one bad "
                       "stock hurts less.",
    "dividend": "A **dividend** is a share of profit a company pays to its shareholders, usually yearly or quarterly.",
    "sip": "A **SIP** invests a fixed amount every month (usually in mutual funds), so you buy gradually instead of "
           "timing the market.",
    "mutual fund": "A **mutual fund** pools many people's money and a manager invests it in many stocks or bonds. "
                   "Index funds that copy the Nifty 50 are a simple, low-cost start for beginners.",
    "bullish": "**Bullish** means prices are trending up. **Bearish** means trending down.",
    "bearish": "**Bearish** means prices are trending down. **Bullish** means trending up.",
    "volume": "**Volume** is how many shares were traded. High volume means many people are actively trading it.",
    "market cap": "**Market cap** is a company's total value: share price × number of shares.",
    "pe ratio": "**P/E ratio** is price divided by yearly profit per share. High P/E = investors expect big growth "
                "(or it's expensive).",
    "signal": "Our **signal** is Buy / Wait / Sell. Buy = trend and AI lean up and price isn't overheated; "
              "Sell = AI leans down or price is overheated / in a downtrend; Wait = no clear signal.",
    "health score": "The **Health Score** is MarketLens's own score out of 100, built from company financials, "
                    "technical indicators, market trend, trading volume and risk.",
    "demat": "A **demat account** holds your shares electronically. You need one, with a trading account from a "
             "registered broker, to buy shares in India.",
    "ipo": "An **IPO** is the first time a company sells its shares to the public.",
}

# everyday names people type -> NSE symbol
ALIASES = {
    "sbi": "SBIN", "state bank": "SBIN", "state bank of india": "SBIN", "hdfc": "HDFCBANK", "icici": "ICICIBANK",
    "axis": "AXISBANK", "kotak": "KOTAKBANK", "indusind": "INDUSINDBK", "ril": "RELIANCE", "reliance": "RELIANCE",
    "infy": "INFY", "infosys": "INFY", "tcs": "TCS", "tata consultancy": "TCS", "wipro": "WIPRO", "hcl": "HCLTECH",
    "tech mahindra": "TECHM", "airtel": "BHARTIARTL", "bharti": "BHARTIARTL", "zomato": "ETERNAL",
    "eternal": "ETERNAL", "hul": "HINDUNILVR", "hindustan unilever": "HINDUNILVR", "maruti": "MARUTI",
    "mahindra": "M&M", "m&m": "M&M", "l&t": "LT", "larsen": "LT", "larsen and toubro": "LT", "itc": "ITC",
    "asian paints": "ASIANPAINT", "dr reddy": "DRREDDY", "sun pharma": "SUNPHARMA", "bajaj finance": "BAJFINANCE",
    "bajaj finserv": "BAJAJFINSV", "bajaj auto": "BAJAJ-AUTO", "hero": "HEROMOTOCO", "eicher": "EICHERMOT",
    "royal enfield": "EICHERMOT", "ultratech": "ULTRACEMCO", "adani ports": "ADANIPORTS",
    "adani enterprises": "ADANIENT", "tata steel": "TATASTEEL", "jsw steel": "JSWSTEEL", "titan": "TITAN",
    "nestle": "NESTLEIND", "ongc": "ONGC", "ntpc": "NTPC", "power grid": "POWERGRID", "coal india": "COALINDIA",
    "apollo hospital": "APOLLOHOSP", "apollo hospitals": "APOLLOHOSP", "paytm": "PAYTM", "dmart": "DMART",
    "irctc": "IRCTC", "yes bank": "YESBANK", "vodafone": "IDEA", "vodafone idea": "IDEA", "tata motors": "TMPV",
}
GROUPS = ("tata", "adani", "bajaj", "reliance", "hdfc", "icici", "mahindra", "jsw", "godrej", "birla", "sbi", "kotak")

SECTOR_WORDS = {
    "IT": r"\b(it (stocks?|sector|compan\w+)|software|tech stocks?|technology)\b",
    "Banking": r"\b(banks?|banking)\b", "Finance": r"\b(finance|nbfc|financial)\b",
    "Pharma": r"\b(pharma\w*|medicines?|drugs?)\b", "Healthcare": r"\b(hospitals?|healthcare)\b",
    "Auto": r"\b(auto\w*|cars?|vehicles?|bikes?)\b", "FMCG": r"\b(fmcg|consumer goods)\b",
    "Energy": r"\b(energy|oil|gas)\b", "Power": r"\b(power|electricity)\b", "Metals": r"\b(metals?|steel)\b",
    "Cement": r"\bcement\b", "Telecom": r"\btelecom\b", "Insurance": r"\binsurance\b",
    "Infrastructure": r"\binfra\w*\b", "Defence": r"\bdefen[cs]e\b", "Mining": r"\b(mining|coal)\b",
    "Consumer": r"\b(consumer|retail)\b",
}

# ordinary words that must never be mistaken for a company symbol or name
STOP = set("""a about above accuracy accurate activity advice after again all also am an and any are as at average avoid
back bad bank banks be been before below beginner best better between big both bought budget but buy buying by can cap
change cheap chance close companies company compare could crash current daily data day days decline details did do does
doing done down drop each easy end enough entry even exit expensive explain fall fallen falling falls fast fell few find
first for from future gain gainer gainers gains get gets give global go going gold good great grow growth happen
happened has have health hello help her here high higher highest hike him his hold holding holdings how i idea if in
india indian indicators industries info information into invest investing investment is it its just know last latest
least less let like limit limited list long look loser losers losing loss low lower lowest made make many market markets
may me mean meaning money month monthly moment more most move moved moving much must my need new news next nifty no not
now of off ok on one only open or other our out outlook over own performance performing pick picks please point portfolio
predict prediction present price prices profit quality quarter range rate ratio really reason reasons recent recommend
return returns right rise risen rises rising risk risks risky rose rupee rupees safe same say score sector sectors see
sell selling sensex share shares short should show signal since so some soon start status stay stock stocks stop strong
suggest sure take target technical tell term than thank thanks that the their them then there these they thing think
this those time to today tomorrow too top trade trading trend try two under unusual up update us value versus very view
volume vs wait want was way we weak weather week well went were what when where which while who why will wise with
within without worth would year yearly yes yet you your""".split())


def inr(x):
    return f"₹{x:,.2f}"


def _pct(x):
    return f"{x:+.1%}"


def outlook(p):
    if pd.isna(p):
        return "no AI view for this stock (price rules only)"
    if p >= 0.58:
        return f"**likely to rise** ({p:.0%} chance)"
    if p >= 0.52:
        return f"**slightly leaning up** ({p:.0%} chance of rising)"
    if p <= 0.42:
        return f"**likely to fall** ({p:.0%} chance of rising)"
    if p <= 0.48:
        return f"**slightly leaning down** ({p:.0%} chance of rising)"
    return f"**uncertain, roughly 50/50** ({p:.0%} chance of rising)"


# ------------------------------------------------------------------ understanding the question
def clean(text):
    text = text.lower().replace("p/e", "pe")
    text = re.sub(r"[^a-z0-9&]+", " ", text)
    return f" {text.strip()} "


def find_stocks(q, allv, limit=3):
    """Companies mentioned in the question, in the order they appear."""
    text = re.sub(r"(?<=\d),(?=\d)", "", clean(q))
    by_symbol = {t.replace(".NS", ""): i for i, t in zip(allv.index, allv["Ticker"])}
    phrases = {}
    for sym, i in by_symbol.items():
        s = clean(sym).strip()
        if len(s) >= 2 and s not in STOP:
            phrases[s] = i
    for i, name in zip(allv.index, allv["Stock"]):
        n = re.sub(r" (limited|ltd) $", " ", clean(name)).strip()
        if len(n) >= 3 and n not in STOP:
            phrases[n] = i
    for alias, sym in ALIASES.items():
        if sym in by_symbol:
            phrases[clean(alias).strip()] = by_symbol[sym]
    found, rest = {}, text
    for p in sorted(phrases, key=len, reverse=True):      # longest first, so "hdfc life" beats "hdfc"
        pos = rest.find(f" {p} ")
        if pos >= 0:
            found.setdefault(phrases[p], pos)
            rest = rest[:pos + 1] + "#" * len(p) + rest[pos + 1 + len(p):]
    if not found:                                         # a word that belongs to exactly one company name
        names = allv["Stock"].str.lower()
        for w in text.split():
            if len(w) >= 4 and w not in STOP and w not in GROUPS:
                hit = names[names.str.contains(rf"\b{re.escape(w)}\b", regex=True)]
                if len(hit) == 1:
                    found.setdefault(hit.index[0], text.find(w))
    if not found:                                         # a small spelling mistake in a big company's name
        known = [p for p, i in phrases.items() if " " not in p and len(p) >= 5
                 and allv.loc[i, "Basis"] == "AI + price rules"]
        for w in text.split():
            if len(w) >= 5 and w not in STOP:
                near = difflib.get_close_matches(w, known, n=1, cutoff=0.8)
                if near:
                    found.setdefault(phrases[near[0]], text.find(w))
    return [allv.loc[i] for i in sorted(found, key=found.get)[:limit]]


def find_sector(q, allv):
    text = clean(q)
    for sector, pattern in SECTOR_WORDS.items():
        if re.search(pattern, text) and (allv["Sector"] == sector).any():
            return sector
    return None


# what is being asked about a company
TOPICS = [
    ("news", r"\b(news|headlines?|sentiment)\b"),
    ("health", r"\b(health|score|rating|fundamentals?|financials?)\b"),
    ("indicators", r"\b(indicators?|influenc\w*|factors?)\b"),
    ("risk", r"\b(risks?|risky|safe|safety|volatil\w*|danger\w*)\b"),
    ("beginner", r"\b(beginner|simple words|simply|easy words|explain like|new to)\b"),
    ("why", r"\b(why|reasons?)\b"),
    ("returns", r"\b(returns?|perform\w*|history|historical|this (week|month|year)|last (week|month|year|\w+ months?)"
                r"|past (week|month|year|\w+ months?)|1 (week|month|year)|so far)\b"),
    ("highlow", r"\b(52|high|low|highest|lowest)\b"),
    ("rsi", r"\b(rsi|overbought|oversold)\b"),
    ("stoploss", r"\b(stop ?loss|stop)\b"),
    ("target", r"\b(target|sell (price|at)|book profit)\b"),
    ("buyrange", r"\b(buy (price|range|zone|at)|entry|good price|what price)\b"),
    ("decision", r"\b(should|buy|sell|hold|invest\w*|purchase|exit|good|better|worth|recommend)\b"),
    ("forecast", r"\b(tomorrow|predict\w*|forecast|outlook|will|rise|fall|go (up|down)|hike|future|chance|increase|"
                 r"decrease)\b"),
    ("signal", r"\bsignal\b"),
    ("price", r"\b(price|rate|quote|trading at|how much|cost|value|ltp|cmp)\b"),
]


def topics(q):
    text = clean(q)
    return [name for name, pattern in TOPICS if re.search(pattern, text)]


# ------------------------------------------------------------------ answers about one company
def head(r):
    return f"**{r['Stock']}** ({r['Ticker'].replace('.NS', '')})"


def overview_reply(r):
    return "\n".join([f"{head(r)} is at **{inr(r['Price'])}** ({_pct(r['Day change'])} today).",
                      f"- **Signal:** {r['Signal'].upper()}. {r['Why']}",
                      f"- **Tomorrow:** {outlook(r['P(up) next day'])}.",
                      f"- **Buy range:** {inr(r['Buy from'])} to {inr(r['Buy up to'])}",
                      f"- **Sell for profit:** {inr(r['Sell target'])} · **Stop-loss:** {inr(r['Stop-loss'])}"])


def decision_reply(r, q, holding=None):
    text, sig = clean(q), r["Signal"]
    selling = bool(re.search(r"\b(sell|exit|hold)\b", text))
    buying = bool(re.search(r"\b(buy|invest\w*|purchase)\b", text))
    if selling and buying:
        verdict = {"Buy": "**Lean towards buying / holding.**", "Sell": "**Lean towards selling or avoiding it.**",
                   "Wait": "**Neither clearly. Wait.**"}[sig]
    elif selling:
        verdict = {"Sell": "**The signals lean towards selling.**",
                   "Buy": "**No sell signal now.** Holding is reasonable.",
                   "Wait": "**No clear sell signal.** Hold, but respect your stop-loss."}[sig]
    else:
        verdict = {"Buy": "**The signal is BUY**, ideally inside the buy range.",
                   "Wait": "**Better to wait.** There is no clear signal yet.",
                   "Sell": "**Not now.** The signals lean negative."}[sig]
    lines = [f"{head(r)}: {verdict}", f"- {r['Why']}", f"- Tomorrow: {outlook(r['P(up) next day'])}."]
    if holding:
        hv = holding["hv"]
        lines.append(f"- **You own it** ({holding['qty']:g} shares at {inr(holding['buy'])}): {_pct(hv['pl_pct'])}. "
                     f"Your plan says **{hv['verdict']}**: {hv['msg']}")
        lines.append(f"- Your sell-for-profit price: {inr(hv['target'])} · your stop-loss: {inr(hv['stop'])}")
    else:
        lines.append(f"- Price {inr(r['Price'])} · buy range {inr(r['Buy from'])} to {inr(r['Buy up to'])}")
        lines.append(f"- Sell for profit {inr(r['Sell target'])} · stop-loss {inr(r['Stop-loss'])}")
    return "\n".join(lines)


def _plain(title):
    return re.sub(r"[\[\]\*_`$<>]", "", title)


def fact_reply(topic, r, data, q):
    """One focused answer about one company."""
    price, name = r["Price"], head(r)
    bullets = lambda items: "\n".join(f"- {x}" for x in items) or "- No clear signs of this in the price data."
    if topic == "price":
        return (f"{name} is at **{inr(price)}**, {_pct(r['Day change'])} today "
                f"(price data for {r['As of']:%d %b %Y}).")
    if topic == "target":
        return (f"{name}: sell for profit at **{inr(r['Sell target'])}** ({_pct(r['Sell target'] / price - 1)} from "
                f"{inr(price)}). This is a rule based on how much the stock usually moves, not a forecast.")
    if topic == "stoploss":
        return (f"{name}: stop-loss at **{inr(r['Stop-loss'])}** ({_pct(r['Stop-loss'] / price - 1)} from "
                f"{inr(price)}). Sell if it falls to this, to keep the loss small.")
    if topic == "buyrange":
        return (f"{name}: buy range **{inr(r['Buy from'])} to {inr(r['Buy up to'])}**. "
                f"Signal today: {r['Signal'].upper()}.")
    if topic == "highlow":
        return (f"{name} in the past year: highest **{inr(r['52w high'])}**, lowest **{inr(r['52w low'])}**. "
                f"Now {inr(price)}, {1 - price / r['52w high']:.0%} below the high.")
    if topic == "rsi":
        v = r["RSI"]
        meaning = "overbought: a pullback is possible" if v >= 70 else \
            "oversold: a bounce is possible" if v <= 30 else "in the normal range (not overbought or oversold)"
        return f"{name}: RSI is **{v:.0f}**, {meaning}."
    if topic == "signal":
        return f"{name}: signal is **{r['Signal'].upper()}**. {r['Why']}"
    if topic == "forecast":
        acc = r.get("Backtest accuracy", float("nan"))
        track = "" if pd.isna(acc) else f" In past tests the AI was right {acc:.0%} of days on this stock."
        return (f"{name} for the next trading day: {outlook(r['P(up) next day'])}. Signal: **{r['Signal'].upper()}**. "
                f"{r['Why']}{track} Nobody can know this for certain.")
    if topic == "decision":
        held = next((h for h in data.get("holdings", []) if h["row"]["Ticker"] == r["Ticker"]), None)
        return decision_reply(r, q, held)
    if topic == "returns" and data.get("measures"):
        m = data["measures"](r["Ticker"])
        show = lambda x: "n/a" if pd.isna(x) else _pct(x)
        return (f"{name} price change:\n- 1 day: {show(r['Day change'])}\n- 1 week: {show(m['week'])}\n"
                f"- 1 month: {show(m['month'])}\n- 3 months: {show(m['quarter'])}\n- 6 months: {show(m['half'])}\n"
                f"- 1 year: {show(m['year'])}")
    if topic == "health" and data.get("health"):
        h = data["health"](r)
        parts = "\n".join(f"- {p['Category']}: " + ("not available" if p["Points"] is None
                                                    else f"{p['Points']:g} / {p['Weight']}") for p in h["parts"])
        return (f"{name} Health Score: **{h['score']} / 100 ({h['label']})**\n{parts}\n\n"
                "This is MarketLens's own score, not a guarantee.")
    if topic == "news" and data.get("news"):
        mood, stories = data["news"](r)
        if not stories:
            return f"I found no recent news that clearly mentions {name}."
        items = "\n".join(f"- {s['mood']}: " + (f"[{_plain(s['title'])}]({s['url']})" if s["url"]
                                                else _plain(s["title"])) for s in stories[:4])
        return f"{name} recent news: **{mood.lower()}** (judged by keywords).\n{items}"
    if topic in ("risk", "why", "indicators", "beginner") and data.get("explain"):
        ex = data["explain"](r)
        if topic == "risk":
            return f"**Main risks for {r['Stock']}:**\n{bullets(ex['risks'])}"
        if topic == "indicators":
            s = ex.get("influences")
            if s is None or len(s) == 0:
                return f"There isn't enough history to break down the AI for {name}.\n{bullets(ex['up'] + ex['down'])}"
            items = [f"{k}: pushes the prediction **{'up' if v > 0 else 'down'}**" for k, v in s.items()]
            return f"**What moves the AI's view of {r['Stock']}** (Logistic Regression model):\n{bullets(items)}"
        if topic == "beginner":
            return (f"**{r['Stock']}, in simple words:** {ex['simple']}\n\nSignal today: **{r['Signal'].upper()}**. "
                    f"{r['Why']}")
        text = clean(q)
        if re.search(r"\b(fall\w*|fell|down|drop\w*|declin\w*|losing|loss|weak|crash\w*)\b", text):
            return (f"**Signs of weakness in {r['Stock']}** ({_pct(r['Day change'])} today):\n{bullets(ex['down'])}"
                    "\n\nThese are price patterns, not proven causes.")
        if re.search(r"\b(ris\w*|rose|up|upward\w*|grow\w*|gain\w*|hike|increas\w*)\b", text):
            return (f"**Signs supporting a rise in {r['Stock']}:**\n{bullets(ex['up'])}"
                    "\n\nThese are price patterns, not proven causes.")
        return (f"**{r['Stock']}: for a rise**\n{bullets(ex['up'])}\n\n**Against**\n{bullets(ex['down'])}"
                "\n\nThese are price patterns, not proven causes.")
    return overview_reply(r)


def company_reply(r, q, data):
    asked = topics(q)
    explain = {"risk", "why", "indicators", "beginner"}
    # keep the specific question: "target price" is about the target, not the price
    if {"target", "stoploss", "buyrange", "highlow", "rsi", "returns", "health", "news"} & set(asked):
        asked = [t for t in asked if t not in ("price", "decision", "forecast", "signal")]
    if explain & set(asked):
        asked = [t for t in asked if t in explain | {"news", "health"}]
        if "why" in asked and len(asked) > 1:
            asked.remove("why")
    if "decision" in asked:
        asked = [t for t in asked if t not in ("forecast", "price", "signal")]
    elif "forecast" in asked:
        asked = [t for t in asked if t not in ("price", "signal")]
    if not asked:
        return overview_reply(r)
    out = []
    for t in asked[:2]:
        try:
            out.append(fact_reply(t, r, data, q))
        except Exception:
            out.append(f"I couldn't get the {t} details for {head(r)} right now.")
    return "\n\n".join(out)


def compare_reply(rows, data):
    out = []
    for r in rows:
        score = ""
        if data.get("health"):
            try:
                score = f" · health {data['health'](r)['score']}/100"
            except Exception:
                pass
        p = r["P(up) next day"]
        ai = "" if pd.isna(p) else f" · {p:.0%} chance of rising"
        month = r.get("Month change", float("nan"))
        month = "" if pd.isna(month) else f" · {_pct(month)} this month"
        out.append(f"- {head(r)}: {inr(r['Price'])}{month} · signal **{r['Signal'].upper()}**{ai}{score}")
    rank = {"Buy": 2, "Wait": 1, "Sell": 0}
    key = lambda r: (rank[r["Signal"]], 0 if pd.isna(r["P(up) next day"]) else r["P(up) next day"])
    ordered = sorted(rows, key=key, reverse=True)
    if key(ordered[0])[0] == key(ordered[1])[0] and abs(key(ordered[0])[1] - key(ordered[1])[1]) < 0.02:
        verdict = "There is **no clear winner** on today's signals."
    else:
        verdict = f"On today's signals **{ordered[0]['Stock']}** looks strongest."
    return "\n".join(out) + f"\n\n{verdict} See the **Compare** page for financials and risk."


# ------------------------------------------------------------------ market-wide answers
def top_list(df, n=5):
    out = []
    for _, r in df.head(n).iterrows():
        pu = "" if pd.isna(r["P(up) next day"]) else f", {r['P(up) next day']:.0%} chance of rising"
        out.append(f"- **{r['Stock']}** {inr(r['Price'])} ({_pct(r['Day change'])} today){pu}")
    return "\n".join(out)


def picks(d, signal, n=5):
    """Stocks with a signal: AI-scored first (by chance), then the most traded others."""
    d = d[d["Signal"] == signal]
    ai = d[d["Basis"] == "AI + price rules"].sort_values("P(up) next day", ascending=signal == "Sell")
    other = d[d["Basis"] != "AI + price rules"].sort_values("Value traded (Cr/day)", ascending=False)
    return pd.concat([ai, other]).head(n)


def ideas_reply(allv, q, sector=None):
    text = clean(re.sub(r"(?<=\d),(?=\d)", "", q))
    avoid = bool(re.search(r"\b(avoid|sell|fall\w*|risky|worst|drop|crash)\b", text))
    d = allv if sector is None else allv[allv["Sector"] == sector]
    title = f" in **{sector}**" if sector else ""
    under = re.search(r"\b(?:under|below|less than|within|upto|up to|max)\s*(?:rs|inr)?\s*(\d+)", text)
    over = re.search(r"\b(?:above|over|more than)\s*(?:rs|inr)?\s*(\d+)", text)
    if under:
        limit = float(under.group(1))
        d, title = d[d["Price"] <= limit], title + f" priced under ₹{limit:,.0f}"
    elif over:
        limit = float(over.group(1))
        d, title = d[d["Price"] >= limit], title + f" priced above ₹{limit:,.0f}"
    elif re.search(r"\b(cheap|low priced?|penny)\b", text):
        d, title = d[d["Price"] <= 200], title + " priced under ₹200"
    chosen = picks(d, "Sell" if avoid else "Buy")
    if len(chosen):
        intro = f"Stocks{title} with a **{'Sell' if avoid else 'Buy'}** signal today:"
        tail = "\n\nAsk about any of them for its full plan."
        if under or "cheap" in text:
            tail += " A low share price does not mean a stock is good value."
        return f"{intro}\n{top_list(chosen)}{tail}"
    message = f"No stocks{title} have a **{'Sell' if avoid else 'Buy'}** signal today."
    waiting = picks(d, "Wait")
    if not avoid and len(waiting):
        message += f" Waiting is a valid choice. These are marked **Wait**:\n{top_list(waiting)}"
    return message


def budget_reply(allv, amount):
    d = allv[(allv["Value traded (Cr/day)"].fillna(0) >= 10) & (allv["Price"] <= amount)]
    chosen = picks(d, "Buy", 3)
    lines = [f"With **₹{amount:,.0f}**, a careful beginner approach:",
             "- Keep an emergency fund first; invest only money you can afford to lose.",
             "- Spread it over several companies, or start with a low-cost Nifty 50 index fund."]
    if len(chosen):
        share = amount / len(chosen)
        lines.append("\nStocks with a Buy signal today, splitting the money equally:")
        for _, r in chosen.iterrows():
            n = int(share // r["Price"])
            lines.append(f"- **{r['Stock']}** at {inr(r['Price'])}: " +
                         (f"{n} share(s) ≈ ₹{n * r['Price']:,.0f}" if n else "one share costs more than its part"))
    lines.append("\nTry it first with virtual money on the **Practice** page.")
    return "\n".join(lines)


def movers_reply(mo, rising):
    d = mo["gainers" if rising else "losers"]
    items = "\n".join(f"- **{x['Stock']}** {inr(x['Price'])} ({_pct(x['Day change'])})" for _, x in d.iterrows())
    return f"Top {'gainers' if rising else 'losers'} in the latest session:\n{items}"


def sectors_reply(mo, sector=None):
    s = mo["sectors"]
    if sector:
        row = s[s["Sector"] == sector]
        if len(row):
            x = row.iloc[0]
            return (f"**{sector}** (Nifty 50 companies): {_pct(x['Today'])} today, {_pct(x['Week'])} this week; "
                    f"{x['Buy']} of {x['Stocks']} have a Buy signal.")
    line = lambda d: "\n".join(f"- {x['Sector']}: {_pct(x['Today'])} today, {_pct(x['Week'])} this week"
                               for _, x in d.iterrows())
    s = s.sort_values("Today", ascending=False)
    return f"**Strongest sectors today:**\n{line(s.head(3))}\n\n**Weakest:**\n{line(s.tail(3).iloc[::-1])}"


def market_reply(mo):
    ch = mo["change"]
    ai = f"\n- AI view for the next session: {mo['index_p_up']:.0%} chance of rising" if mo["index_p_up"] else ""
    return (f"**Market mood: {mo['mood']}.**\n- Nifty 50: {mo['price']:,.0f} ({_pct(ch['1 day'])} today, "
            f"{_pct(ch['1 week'])} this week, {_pct(ch['1 month'])} this month)\n"
            f"- {mo['advancers']:,} of {mo['n_stocks']:,} stocks rose{ai}")


def portfolio_reply(hold):
    if not hold:
        return "You haven't added any stocks yet. Open **My buys** and add what you bought, then ask me again."
    out, tot_i, tot_v = [], 0, 0
    for h in hold:
        r, hv = h["row"], h["hv"]
        tot_i += h["buy"] * h["qty"]
        tot_v += r["Price"] * h["qty"]
        out.append(f"- **{r['Stock']}**: {_pct(hv['pl_pct'])} ({(r['Price'] - h['buy']) * h['qty']:+,.0f} ₹). "
                   f"**{hv['verdict']}**. Target {inr(hv['target'])}, stop-loss {inr(hv['stop'])}.")
    gain = tot_v - tot_i
    top = (f"You are in **{'profit' if gain >= 0 else 'loss'}**: invested ₹{tot_i:,.0f}, now ₹{tot_v:,.0f} "
           f"({gain:+,.0f} ₹, {tot_v / tot_i - 1:+.1%}).\n")
    act = [h["row"]["Stock"] for h in hold if h["hv"]["verdict"] != "HOLD"]
    tail = f"\n\n⚠️ Needs attention: {', '.join(act)}." if act else "\n\nNo stock needs action now."
    return top + "\n".join(out) + tail


def group_reply(allv, word):
    d = allv[allv["Stock"].str.lower().str.contains(rf"\b{word}\b", regex=True)]
    d = d.sort_values("Value traded (Cr/day)", ascending=False)
    if d.empty:
        return None
    items = "\n".join(f"- **{r['Stock']}** {inr(r['Price'])} ({_pct(r['Day change'])}) · {r['Signal']}"
                      for _, r in d.head(8).iterrows())
    return f"**{word.title()}** companies I track:\n{items}\n\nWhich one would you like to know about?"


HELP = ("I can answer questions like:\n"
        "- **A company:** *TCS price*, *Should I buy Infosys?*, *Stop-loss for SBI*, *Why is Reliance falling?*\n"
        "- **More detail:** *Risks of ITC*, *Health score of Wipro*, *News about HDFC Bank*, *TCS returns*\n"
        "- **Compare:** *TCS vs Infosys vs Wipro*\n"
        "- **Ideas:** *Stocks under ₹500 to buy*, *Bank stocks to avoid*, *I have ₹10,000*\n"
        "- **Market:** *How is the market?*, *Top losers*, *Which sector is strong?*, *Unusual activity*\n"
        "- **Yours:** *How are my stocks doing?*\n"
        "- **Words:** *What is RSI?*")


def define(q):
    text = clean(q).replace(" stoploss ", " stop loss ").replace(" diversify ", " diversification ")
    if " pe " in text:
        return GLOSSARY["pe ratio"]
    for term in sorted(GLOSSARY, key=len, reverse=True):
        if re.search(rf" {term}s? ", text):
            return GLOSSARY[term]
    return None


def previous_stocks(history, allv):
    for m in reversed(history or []):
        if m["role"] == "user":
            found = find_stocks(m["content"], allv)
            if found:
                return found
    return []


# ------------------------------------------------------------------ router
def rule_answer(q, data, history=None):
    allv, mo, hold = data["all"], data.get("overview"), data.get("holdings", [])
    text = clean(re.sub(r"(?<=\d),(?=\d)", "", q))
    has = lambda pattern: re.search(pattern, text)

    if re.fullmatch(r" (hi|hii+|hello|hey|namaste|good (morning|afternoon|evening))( there)? ", text):
        return "Hello! Ask me about any NSE stock, the market today, or your own stocks."
    if re.fullmatch(r" (thanks?( you)?|thank u|ok(ay)?|great|nice|cool|bye) ", text):
        return "You're welcome! Ask me anything else about stocks."
    if text.strip() in ("help", "help me") or has(r"\b(what can you do|who are you|how to use)\b"):
        return HELP

    stocks = find_stocks(q, allv)
    asked = topics(q)

    # "tata", "adani stocks": a business group, not one company
    group = next((g for g in GROUPS if has(rf"\b{g} (group|stocks|shares|companies)\b") or text.strip() == g), None)
    if group and (group in ("tata", "adani", "godrej", "birla") or has(r"\b(group|stocks|companies)\b")):
        reply = group_reply(allv, group)
        if reply:
            return reply

    if not stocks:
        if has(r"\b(my (stocks?|portfolio|holdings?|buys|shares|investments?)|i (own|bought|hold|have bought)|"
               r"am i (in )?(a )?(profit|loss))\b"):
            return portfolio_reply(hold)
        # follow-up about the company discussed before: "and its risks?", "what about the target?"
        refers = has(r"\b(it|its|that (one|stock|company)|this one)\b") and not has(r"\bit (stocks?|sector|compan)")
        # an unknown word ("price of xyzabc") means a different company was meant, not the last one
        only_known = all(w in STOP for w in text.split())
        short = only_known and (has(r"^ (and|what about|how about|then) ") or len(text.split()) <= 3)
        general = has(r"\b(market|nifty|sensex|stocks|sector)\b") or find_sector(q, allv) \
            or (has(r"^ (what is|what s|define|meaning of) (?!the )") and define(q) and not refers)
        if (refers or short) and asked and not general:
            stocks = previous_stocks(history, allv)[:1]

    if stocks:
        if len(stocks) >= 2 and (has(r"\b(vs|versus|compare|or|better|between|best)\b") or not asked):
            return compare_reply([data["analyze"](r) for r in stocks], data) + f"\n\n{NOTE}"
        replies = [company_reply(data["analyze"](r), q, data) for r in stocks[:3]]
        advice = {"decision", "forecast", "target", "stoploss", "buyrange", "signal"} & set(asked) or not asked
        return "\n\n".join(replies) + (f"\n\n{NOTE}" if advice else "")

    definition = has(r"^ (what (is|are|does)|what s|meaning of|define|explain|tell me about) ") \
        or has(r"\b(meaning|means)\b") or len(text.split()) <= 2
    if definition and not has(r"\b(today|top|best|doing)\b"):
        meaning = define(q)
        if meaning:
            return meaning

    sector = find_sector(q, allv)
    if has(r"\b(unusual|abnormal|spike\w*|alerts?|breakouts?)\b"):
        found = data["unusual"]() if data.get("unusual") else None
        if found is None or found.empty:
            return "I have no unusual-activity results yet. Open the **Alerts** page and refresh the market scan."
        items = "\n".join(f"- **{r['Stock']}** ({_pct(r['Day change'])}): {r['What is unusual']}"
                          for _, r in found[found["Value traded (Cr/day)"] >= 10].head(5).iterrows())
        return f"Most unusual among heavily traded stocks:\n{items}\n\nSee the **Alerts** page for the full list."
    amount = re.search(r"\b(?:i have|invest|budget(?: of| is)?|with)\s*(?:rs|inr)?\s*(\d{3,})", text)
    if amount:
        return budget_reply(allv, float(amount.group(1))) + f"\n\n{NOTE}"
    if has(r"\b(start\w* (to )?invest\w*|how (do|can|to) (i )?(start|invest|begin)|beginner|new to)\b"):
        return ("**Starting out:**\n1. Open a demat and trading account with a SEBI-registered broker.\n"
                "2. Keep an emergency fund first; invest only spare money.\n"
                "3. Start small and spread across companies, or use a Nifty 50 index fund.\n"
                "4. Practise with virtual money on the **Practice** page.\n5. Read the **Learn** page.")
    if has(r"\b(accura\w*|reliab\w*|trust|guarantee\w*|correct|how sure)\b"):
        acc = allv["Backtest accuracy"].dropna()
        measured = f"**{acc.mean():.0%}** of days on average in past tests" if len(acc) else "about **50%** of days"
        return (f"The AI called the next day's direction correctly on {measured}, close to a coin flip, so nothing "
                "here is certain. See the **Accuracy** page for the live record.")
    if has(r"\b(gainers?|rose (the )?most|risen (the )?most|biggest (rise|gain)\w*|up the most)\b"):
        return movers_reply(mo, True)
    if has(r"\b(losers?|fell (the )?most|fallen (the )?most|biggest (fall|drop|loss)\w*|down the most|crashed)\b"):
        return movers_reply(mo, False)
    if has(r"\bsectors?\b") or (sector and has(r"\b(doing|perform\w*|today|how is|how are)\b")
                                 and not has(r"\b(buy|best|stocks to|avoid|sell)\b")):
        return sectors_reply(mo, sector)
    if has(r"\b(market|nifty|sensex|index)\b") and not sector and not has(r"\bstocks?\b"):
        return market_reply(mo)
    if sector or has(r"\b(stocks?|shares?) .*\b(buy|avoid|sell|under|below|above|rise|fall)\w*") \
            or has(r"\b(buy|invest\w*|best|good|top|pick\w*|recommend\w*|suggest\w*|avoid|sell|cheap|rise|rising|hike|"
                   r"fall|falling)\b.*\b(stocks?|shares?|today|now|tomorrow)\b") \
            or has(r"\b(what|which)\b.*\b(buy|sell|avoid|invest)\b") or has(r"\b(top picks|cheap stocks)\b"):
        return ideas_reply(allv, q, sector) + f"\n\n{NOTE}"
    meaning = define(q)
    if meaning:
        return meaning
    named = re.search(r"\b(?:price|news|target|about|buy|sell) (?:of |for )?([a-z0-9&]{3,})\b", text)
    if named and named.group(1) not in STOP:
        return (f"I couldn't find an NSE company called **{named.group(1)}** in my list. Check the spelling or use "
                "its NSE symbol, or search on the **Stocks** page. Very small or rarely traded companies are left out.")
    return "I can only help with the Indian stock market using this app's data, so I can't answer that.\n\n" + HELP


# ------------------------------------------------------------------ Claude path
SYSTEM = (
    "You are the assistant inside MarketLens, an educational Indian stock-market app. Answer exactly the question the "
    "user asked, using ONLY the DATA below for prices and facts. If DATA does not contain the answer, say so plainly; "
    "never invent prices, news or figures. Lead with the direct answer, explain simply for a beginner, and when giving "
    "a view on buying, selling or the future add one short caution that predictions are about 50% accurate and are "
    "not advice. Under 160 words.")


def context(q, data, history=None):
    parts = ["APP'S FACT-BASED ANSWER:\n" + rule_answer(q, data, history)]
    allv = data["all"]
    for r in (find_stocks(q, allv) or previous_stocks(history, allv)[:1]):
        parts.append("COMPANY:\n" + overview_reply(data["analyze"](r)))
    if data.get("overview"):
        parts.append("MARKET:\n" + market_reply(data["overview"]))
    if data.get("holdings"):
        parts.append("USER HOLDINGS:\n" + portfolio_reply(data["holdings"]))
    return "\n\n".join(parts)


def answer(question, data, history=None, api_key=None):
    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    note = ""
    if key:
        try:
            import anthropic
            msgs = [{"role": m["role"], "content": m["content"]} for m in (history or [])][-8:]
            while msgs and msgs[0]["role"] != "user":
                msgs.pop(0)
            msgs.append({"role": "user", "content": question})
            r = anthropic.Anthropic(api_key=key).messages.create(
                model=MODEL, max_tokens=600, system=SYSTEM + "\n\nDATA:\n" + context(question, data, history),
                messages=msgs)
            return "".join(b.text for b in r.content if b.type == "text")
        except Exception as e:
            note = f"_(Claude unavailable: {type(e).__name__}; using built-in answers.)_\n\n"
    try:
        return note + rule_answer(question, data, history)
    except Exception:
        return note + "Sorry, I couldn't work that out. Try asking about a specific stock, e.g. *Will TCS rise?*"
