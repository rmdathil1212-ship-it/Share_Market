"""The Market page charts, drawn so a first-time visitor can read them at a glance."""
import plotly.graph_objects as go
import streamlit as st

import ui

GREEN, RED, GOLD = "#4ade80", "#f87171", "#e9c77b"
PERIODS = {"1 month": 21, "3 months": 63, "6 months": 126, "1 year": 250}


def _draw(fig, height, **layout):
    ui.style_fig(fig)
    fig.update_layout(height=height, dragmode=False, **layout)
    fig.update_xaxes(fixedrange=True)     # a finger or mouse drag never zooms by accident
    fig.update_yaxes(fixedrange=True)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def nifty_chart(close):
    """`close` is the Nifty's daily closing level, with enough history for the 50-day average."""
    ui.section("📈 How has the market moved?", "The Nifty 50 shows the overall direction of India's biggest companies.")
    period = st.segmented_control("Period", list(PERIODS), default="1 year", key="nifty_period",
                                  label_visibility="collapsed") or "1 year"
    average = close.rolling(50).mean()
    shown = close.iloc[-PERIODS[period] - 1:]
    average = average.loc[shown.index]
    start, now = float(shown.iloc[0]), float(shown.iloc[-1])
    change = now / start - 1
    up = change >= 0
    colour = GREEN if up else RED

    st.markdown(f"<div class='headline {'up' if up else 'down'}'>{'▲ UP' if up else '▼ DOWN'} {abs(change):.1%} "
                f"<span>in the past {period}: from {start:,.0f} to {now:,.0f}</span></div>", unsafe_allow_html=True)
    a, b, c = st.columns(3)
    a.metric("Today's level", f"{now:,.0f}")
    b.metric(f"Highest in {period}", f"{shown.max():,.0f}", f"{shown.idxmax():%d %b %Y}", delta_color="off",
             delta_arrow="off")
    c.metric(f"Lowest in {period}", f"{shown.min():,.0f}", f"{shown.idxmin():%d %b %Y}", delta_color="off",
             delta_arrow="off")

    floor = float(min(shown.min(), average.min())) * 0.955
    ceiling = float(max(shown.max(), average.max())) * 1.025
    fig = go.Figure()
    # an invisible baseline, so the shading starts at the bottom of the chart instead of at zero
    fig.add_scatter(x=shown.index, y=[floor] * len(shown), line=dict(width=0), hoverinfo="skip", showlegend=False)
    fig.add_scatter(x=shown.index, y=shown.values, name="Nifty 50", line=dict(color=colour, width=3), fill="tonexty",
                    fillcolor="rgba(74,222,128,.10)" if up else "rgba(248,113,113,.10)",
                    hovertemplate="Nifty 50: <b>%{y:,.0f}</b><extra></extra>")
    fig.add_scatter(x=average.index, y=average.values, name="Average of the last 50 days",
                    line=dict(color=GOLD, width=2, dash="dash"),
                    hovertemplate="50-day average: %{y:,.0f}<extra></extra>")
    marks = [(shown.idxmax(), float(shown.max()), "Highest", GREEN, -30),
             (shown.idxmin(), float(shown.min()), "Lowest", RED, 30)]
    for day, value, label, mark_colour, offset in marks:
        position = shown.index.get_loc(day) / max(len(shown) - 1, 1)
        if position > 0.93:               # the "Today" label already marks this point
            continue
        fig.add_scatter(x=[day], y=[value], mode="markers", marker=dict(size=11, color=mark_colour,
                        line=dict(color="#fff", width=2)), hoverinfo="skip", showlegend=False)
        fig.add_annotation(x=day, y=value, text=f"{label} {value:,.0f}", ay=offset, ax=45 if position < 0.12 else 0,
                           arrowcolor=mark_colour, font=dict(color="#fff", size=12), bgcolor="#17132c",
                           bordercolor=mark_colour, borderpad=3)
    fig.add_scatter(x=[shown.index[-1]], y=[now], mode="markers", marker=dict(size=13, color="#fff",
                    line=dict(color=colour, width=3)), hoverinfo="skip", showlegend=False)
    fig.add_annotation(x=shown.index[-1], y=now, text=f"<b>Today {now:,.0f}</b>", ax=-55,
                       ay=-42 if now < ceiling * 0.96 else 42, arrowcolor="#fff", font=dict(color="#0b0a17", size=12),
                       bgcolor="#fff", borderpad=4)
    fig.update_yaxes(range=[floor, ceiling], title=None if ui.is_phone() else "Index level (points)", tickformat=",")
    fig.update_xaxes(tickformat="%d %b" if PERIODS[period] <= 63 else "%b %Y", nticks=5 if ui.is_phone() else 8)
    _draw(fig, 340 if ui.is_phone() else 430, hovermode="x unified", margin=dict(l=0, r=8, t=40, b=0),
          legend=dict(orientation="h", y=1.14, x=0, title=None))
    side = "above" if now >= float(average.iloc[-1]) else "below"
    ui.simple(f"The solid line is the market's level each day. The dashed gold line is its recent average. Today the "
              f"market is <b>{side}</b> that average, which usually means the recent trend is "
              f"<b>{'strong' if side == 'above' else 'weak'}</b>. It does not tell what happens tomorrow.")


def sector_chart(sectors):
    """`sectors` has a Sector name and its average change (as a fraction) in the latest session."""
    ui.section("🏭 Which areas rose and fell today?",
               "Average change of the Nifty 50 companies in each type of business.")
    d = sectors.sort_values("Today")              # plotly draws bottom-up, so the best ends on top
    percent = d["Today"] * 100
    rose, fell = int((percent > 0).sum()), int((percent < 0).sum())
    best, worst = d.iloc[-1], d.iloc[0]
    tone = lambda x: "up" if x >= 0 else "down"
    st.markdown(
        f"<div class='tally'><div class='g'><b>▲ {rose}</b><span>sectors rose</span></div>"
        f"<div class='r'><b>▼ {fell}</b><span>sectors fell</span></div>"
        f"<div><b class='{tone(best['Today'])}'>{best['Today']:+.2%}</b><span>Best: {ui.esc(best['Sector'])}</span></div>"
        f"<div><b class='{tone(worst['Today'])}'>{worst['Today']:+.2%}</b>"
        f"<span>Weakest: {ui.esc(worst['Sector'])}</span></div></div>", unsafe_allow_html=True)

    labels = [f"▲ +{v:.2f}%" if v > 0 else f"▼ {v:.2f}%" if v < 0 else "0.00%" for v in percent]
    fig = go.Figure(go.Bar(x=percent, y=d["Sector"], orientation="h", text=labels, textposition="outside",
                           cliponaxis=False, textfont=dict(color="#f1eefb", size=12),
                           marker=dict(color=[GREEN if v > 0 else RED if v < 0 else "#94a3b8" for v in percent]),
                           hovertemplate="%{y}: <b>%{x:+.2f}%</b><extra></extra>"))
    low, high = min(float(percent.min()), 0.0), max(float(percent.max()), 0.0)
    room = max(high - low, 1.0) * (0.34 if ui.is_phone() else 0.14)     # space for the labels
    fig.update_xaxes(range=[low - room, high + room], showticklabels=False, showgrid=False, zeroline=True,
                     zerolinecolor="#d9d3ee", zerolinewidth=2)
    fig.update_yaxes(showgrid=False, tickfont=dict(size=11 if ui.is_phone() else 13))
    _draw(fig, 31 * len(d) + 50, showlegend=False, bargap=0.28, margin=dict(l=0, r=0, t=6, b=0))
    ui.simple("<b>Green bars to the right</b> are business areas that rose. <b>Red bars to the left</b> fell. "
              "The longer the bar, the bigger the move.")
