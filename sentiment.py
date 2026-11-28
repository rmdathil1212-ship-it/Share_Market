"""News sentiment: recent Yahoo headlines about a company, sorted into positive / negative / neutral.

The method is deliberately simple (counting positive and negative words), so the app calls it a rough guide
and always shows the headlines so the user can judge for themselves.
"""
import re
from datetime import datetime, timedelta, timezone

import yfinance as yf

POSITIVE = r"""surge[sd]? | jump(s|ed)? | rall(y|ies|ied) | gain(s|ed)? | soar(s|ed)? | climb(s|ed)? | rise[sn]? | rose |
beat(s|en)? | upgrade[sd]? | outperform(s|ed)? | record\s(high|profit|revenue) | profit\s(up|rises|jumps|grows) |
grow(s|th|n)? | strong | bullish | wins? | won | bags? | secures? | expand(s|ed)? | expansion | partnership |
approval | approved | dividend | buyback | boost(s|ed)? | optimis(m|tic)"""
NEGATIVE = r"""fall(s|en)? | fell | drop(s|ped)? | slump(s|ed)? | plunge[sd]? | sink(s)? | sank | declin(e|es|ed|ing) |
slid(es)? | tumble[sd]? | crash(es|ed)? | miss(es|ed)? | downgrade[sd]? | underperform(s|ed)? | loss(es)? | weak(ness)? |
bearish | probe[sd]? | fraud | penalt(y|ies) | fine[sd] | lawsuit | investigation | raid(s|ed)? | resign(s|ed|ation)? |
layoffs? | cuts? | warn(s|ed|ing)? | concerns? | default(s|ed)? | ban(s|ned)? | recall(s|ed)? | pressure"""
_POS = re.compile(rf"\b({POSITIVE})\b", re.I | re.X)
_NEG = re.compile(rf"\b({NEGATIVE})\b", re.I | re.X)
_GENERIC = {"the", "india", "indian", "limited", "ltd", "bank", "power", "industries", "company", "national",
            "state", "new", "life", "general"}


def classify(text):
    score = len(_POS.findall(text)) - len(_NEG.findall(text))
    return "Positive" if score > 0 else "Negative" if score < 0 else "Neutral"


def mentions(text, name, symbol):
    """True when the headline is really about this company (Yahoo often mixes in unrelated stories)."""
    words = [w for w in re.findall(r"[a-z0-9&']+", name.lower()) if w not in ("limited", "ltd", "the")]
    keys = {symbol.lower(), " ".join(words[:2])}
    if words and len(words[0]) >= 4 and words[0] not in _GENERIC:
        keys.add(words[0])
    return any(re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", text.lower()) for k in keys if k)


def news(ticker, name, days=30):
    """Recent relevant stories, newest first. Raises if Yahoo cannot be reached."""
    symbol = ticker.replace(".NS", "")
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    out = []
    for item in yf.Ticker(ticker).news or []:
        c = item.get("content") or {}
        title, summary = c.get("title") or "", c.get("summary") or ""
        try:
            when = datetime.fromisoformat((c.get("pubDate") or "").replace("Z", "+00:00"))
        except ValueError:
            continue
        # judge relevance and mood from the headline and the opening of the summary
        text = f"{title}. {summary[:200]}"
        if not title or when < cutoff or not mentions(text, name, symbol):
            continue
        url = (c.get("canonicalUrl") or {}).get("url") or ""
        out.append({"title": title, "url": url if url.startswith(("https://", "http://")) else "",
                    "source": (c.get("provider") or {}).get("displayName") or "Yahoo Finance",
                    "when": when, "mood": classify(text)})
    return sorted(out, key=lambda x: x["when"], reverse=True)


def summary(stories):
    counts = {m: sum(s["mood"] == m for s in stories) for m in ("Positive", "Negative", "Neutral")}
    if not stories:
        overall = "No recent news"
    elif counts["Positive"] > counts["Negative"]:
        overall = "Mostly positive"
    elif counts["Negative"] > counts["Positive"]:
        overall = "Mostly negative"
    else:
        overall = "Neutral / mixed"
    return overall, counts
