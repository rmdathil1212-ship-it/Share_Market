"""Learn tab content: how the market works, how to buy shares, and what it costs.

Charge and tax rates change. Update the tables below (and RATES_NOTE) when they do.
"""
import streamlit as st

import ui

RATES_NOTE = ("Rates shown are approximate, as understood in mid-2026. Governments, exchanges and brokers change "
              "them, so check your broker's charges page and the current tax rules before you trade.")


def steps(items):
    for number, (title, text) in enumerate(items, 1):
        st.markdown(f"<div class='step'><div class='n'>{number}</div><div><h4>{title}</h4><p>{text}</p></div></div>",
                    unsafe_allow_html=True)


def market_works():
    ui.section("Who is involved?")
    st.markdown("""
| Who | What they do |
|---|---|
| **Company** | Sells shares to raise money, first through an IPO |
| **Stock exchange** (NSE, BSE) | The marketplace that matches buyers with sellers |
| **Broker** | Sends your buy and sell orders to the exchange |
| **Depository** (NSDL, CDSL) | Keeps your shares safely in electronic form, in your demat account |
| **SEBI** | The regulator that makes and enforces the rules |
""")
    ui.section("How one trade happens")
    steps([("You place an order", "For example: buy 10 shares of a company at ₹100 or lower."),
           ("Your broker sends it to the exchange", "It joins all the other buy and sell orders."),
           ("The exchange finds a match", "When a seller accepts your price, the trade happens. If nobody does, "
                                          "your order is not filled."),
           ("Money and shares are exchanged", "This is settlement. It usually completes on the next trading day "
                                              "(called T+1)."),
           ("Shares appear in your demat account", "You now own them until you sell.")])
    ui.section("When is the market open?", "Monday to Friday, except exchange holidays.")
    st.markdown("""
| Time (India) | What happens |
|---|---|
| 9:00 – 9:15 AM | **Pre-open:** orders are collected to decide opening prices |
| 9:15 AM – 3:30 PM | **Normal trading:** buying and selling happens |
| After 3:30 PM | **Closed:** closing prices are finalised. Some brokers accept orders for the next day |
""")
    ui.section("Why do prices move?")
    st.markdown("""
- **Demand and supply:** more buyers than sellers pushes the price up; more sellers pushes it down.
- **Company results:** profits, sales, debt and new business.
- **News and events:** government decisions, interest rates, global markets.
- **Mood:** fear and excitement can move prices more than facts.

An **index** such as the **Nifty 50** or **Sensex** tracks a group of large companies to show how the market is doing.
Nobody can know for sure where a price will go next.
""")


def how_to_buy():
    ui.section("How to buy your first share", "You choose and place the order; a SEBI-registered broker carries it out.")
    steps([("Choose a broker", "App-based examples include Zerodha, Groww, Upstox and Angel One; bank-linked "
                               "examples include ICICI Direct, HDFC Securities, Kotak Securities and SBI Securities. "
                               "These are examples, not recommendations. Compare charges and check SEBI registration."),
           ("Open a demat and trading account", "The demat account holds shares; the trading account places orders."),
           ("Complete verification (KYC)", "Usually PAN, Aadhaar, bank details, a photo and a signature. You "
                                           "generally need to be 18 or older to open your own account."),
           ("Add money", "Transfer it from your own bank account."),
           ("Search for the company and tap Buy", "Enter how many shares you want."),
           ("Choose Delivery or Intraday", "Choose <b>Delivery</b> (also called CNC) to keep shares beyond today. "
                                           "Intraday must be closed the same day."),
           ("Choose the order type", "<b>Market</b> buys at the best available price, which may differ from what "
                                     "you saw. <b>Limit</b> buys only at your price or lower, so it may not be filled."),
           ("Check the total and confirm", "Look at the charges before you confirm."),
           ("Track it", "Add the purchase under <b>My buys</b> here. MarketLens cannot buy or sell, and its "
                        "stop-loss sells nothing: set that up with your broker.")])
    ui.section("Can you buy without a broker?")
    st.markdown("""
Not for normal buying on NSE or BSE. Other routes:
- **IPO:** apply through your bank or UPI. You need a demat account, and getting shares is not guaranteed.
- **Employee share plans, gifts or inheritance:** you can receive shares, normally into a demat account.
- **Direct mutual funds:** bought from the fund company. You own fund units, not the shares themselves.
""")
    ui.section("Stay safe")
    st.warning("Never share your password, PIN or OTP. Avoid anyone who promises guaranteed profit or asks you to "
               "send money to a personal account. Practise on the **Practice** page first.")


def charges():
    ui.section("Delivery or intraday?", "The charges depend on which one you choose.")
    st.markdown("""
| | Delivery | Intraday |
|---|---|---|
| How long you hold | Days to years | Same day only |
| At market close | Shares stay yours | Position must be closed |
| Charged for holding overnight | No daily brokerage | Not applicable |
""")
    ui.simple("<b>Brokerage is a fee for buying or selling.</b> The market closing does not create it. An extra fee "
              "can apply only if you leave an <b>intraday</b> position open and your broker closes it for you "
              "(<b>auto square-off</b>, usually around 3:10–3:20 PM, often about ₹20–50 plus GST). Charges may be "
              "listed in your statement at the end of the day.")
    ui.section("What each charge is")
    st.markdown("""
| Charge | Delivery | Intraday |
|---|---|---|
| **Brokerage** (broker's fee) | Zero at some brokers | Usually charged on buy and sell |
| **Securities Transaction Tax** | 0.1% on buy and on sell | 0.025% on sell only |
| **Stamp duty** (on buying) | 0.015% | 0.003% |
| **Exchange and SEBI fees** | Very small, buy and sell | Very small, buy and sell |
| **GST** | 18% on brokerage and exchange/SEBI fees | Same |
| **Demat (DP) charge** | Flat fee when you sell, often about ₹13–25 | None |
| **Auto square-off fee** | None | Only if the broker closes it |
| **Account maintenance** | Yearly fee at some brokers | Same account |
""")
    ui.section("Worked example", "10 shares bought at ₹163.94 and sold at ₹180.75, not counting brokerage.")
    st.markdown("""
| | Delivery | Intraday |
|---|---|---|
| Buy value | ₹1,639.40 | ₹1,639.40 |
| Sell value | ₹1,807.50 | ₹1,807.50 |
| Profit before charges | ₹168.10 | ₹168.10 |
| Transaction tax | ₹3.45 | ₹0.45 |
| Stamp duty, exchange fees and GST | about ₹0.40 | about ₹0.20 |
| Demat charge (example) | about ₹16 | ₹0 |
| **Left before brokerage and income tax** | **about ₹148** | **about ₹167** |
""")
    st.caption("Intraday looks cheaper here, but brokerage and any square-off fee come on top, and you must close "
               "the same day whether the price is up or down. Small trades feel flat fees the most.")
    ui.section("Income tax on profit")
    st.markdown("""
| How long you held | How profit has been taxed |
|---|---|
| Same day (intraday) | As business income, at your income-tax slab rate |
| Delivery, 12 months or less | Short-term capital gain: 20% |
| Delivery, more than 12 months | Long-term capital gain: 12.5% on gains above ₹1.25 lakh a year |

Surcharge and cess may be added, and losses have their own rules. A tax adviser can help.
""")
    st.info(RATES_NOTE)
