"""Look & feel: logo, global CSS, small HTML components."""
from html import escape as esc
from urllib.parse import quote

import pandas as pd
import streamlit as st

from chatbot import GLOSSARY

LOGO_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>"
    "<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
    "<stop offset='0' stop-color='#e9c77b'/><stop offset='1' stop-color='#7c4ddb'/></linearGradient></defs>"
    "<rect width='64' height='64' rx='16' fill='url(#g)'/>"
    "<polyline points='12,44 24,32 33,38 50,18' fill='none' stroke='white' stroke-width='5' "
    "stroke-linecap='round' stroke-linejoin='round'/>"
    "<polyline points='40,18 50,18 50,28' fill='none' stroke='white' stroke-width='5' "
    "stroke-linecap='round' stroke-linejoin='round'/></svg>"
)
LOGO_URI = "data:image/svg+xml;utf8," + quote(LOGO_SVG)

CSS = f"""
<style>
#MainMenu, footer, [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {{display:none !important;}}
header[data-testid="stHeader"] {{background:transparent;}}
.block-container {{padding-top:1rem; max-width:1180px;}}
html {{scroll-behavior:smooth;}}
[data-testid="stAppViewContainer"] {{
  background: radial-gradient(1100px 560px at 88% -8%, #1b2a4a 0%, transparent 60%),
              radial-gradient(900px 500px at -8% 105%, #0f3b3b 0%, transparent 55%), #0b1220;
}}
h1 {{font-weight:750 !important; letter-spacing:-.5px;}}
h2, h3 {{letter-spacing:-.2px;}}

/* ---------- header ---------- */
.brand {{display:flex; align-items:center; gap:.7rem;}}
.brand img {{width:40px; height:40px;}}
.brand b {{font-size:1.25rem; letter-spacing:.2px;}}
.brand span {{display:block; font-size:.72rem; color:#8aa0c2; margin-top:-2px;}}
.st-key-topbar {{border-bottom:1px solid #1f2b44; padding-bottom:.4rem; margin-bottom:.4rem;}}
.user-chip {{text-align:right; color:#9db0cf; font-size:.85rem; padding-top:.55rem;}}

/* ---------- hero ---------- */
.hero {{padding:1.2rem 0 .5rem;}}
.hero h1 {{font-size:3rem; line-height:1.08; margin:.5rem 0 .9rem;}}
.hero h1 em, .grad {{font-style:normal; background:linear-gradient(90deg,#2dd4bf,#818cf8);
  -webkit-background-clip:text; background-clip:text; color:transparent;}}
.hero p {{color:#9db0cf; font-size:1.08rem; max-width:38rem; line-height:1.6;}}
.pill {{display:inline-block; background:#13203a; border:1px solid #243556; color:#9fe8dc;
  border-radius:999px; padding:.2rem .8rem; font-size:.78rem; margin-bottom:.4rem;}}
.feat {{display:flex; gap:.8rem; align-items:flex-start; margin:.9rem 0; color:#c9d6ee;}}
.feat i {{font-style:normal; background:#16233b; border:1px solid #243556; border-radius:12px;
  padding:.4rem .55rem; font-size:1.1rem;}}
.section-title {{margin:1.6rem 0 .2rem; font-size:1.35rem; font-weight:700;}}
.section-sub {{color:#8aa0c2; margin-bottom:.8rem;}}

/* ---------- cards ---------- */
.card {{background:linear-gradient(180deg,#15203a,#111a2f); border:1px solid #23325a;
  border-radius:16px; padding:1.1rem 1.2rem; height:100%; transition:transform .15s, border-color .15s;}}
.card:hover {{transform:translateY(-2px); border-color:#2f4a86;}}
.card h4 {{margin:0; font-size:1.05rem;}}
.card .tick {{color:#8aa0c2; font-size:.76rem;}}
.card .price {{font-size:1.75rem; font-weight:750; margin:.55rem 0 .1rem;}}
.card .sub {{color:#8aa0c2; font-size:.8rem;}}
.card .row {{display:flex; justify-content:space-between; font-size:.84rem; margin-top:.45rem;
  color:#b6c5e0;}}
.card .row b {{color:#e6edf7;}}
.chip {{float:right; border-radius:999px; padding:.15rem .7rem; font-size:.75rem; font-weight:700;}}
.s-buy {{background:#0f3d36; color:#5eead4; border:1px solid #14675c;}}
.s-wait {{background:#3d3410; color:#fde047; border:1px solid #6b5a14;}}
.s-sell {{background:#3a1a22; color:#fda4af; border:1px solid #6b2a37;}}
.badge {{display:inline-block; border-radius:999px; padding:.12rem .6rem; font-size:.72rem;
  font-weight:600; margin-top:.55rem;}}
.b-good {{background:#0f3d36; color:#5eead4; border:1px solid #14675c;}}
.b-weak {{background:#3d3410; color:#fde047; border:1px solid #6b5a14;}}
.b-none {{background:#26324f; color:#b8c6e4; border:1px solid #3a4a73;}}
.up {{color:#4ade80;}} .down {{color:#f87171;}}

.verdict {{border-radius:16px; padding:1.1rem 1.4rem; border:1px solid #23325a;
  background:linear-gradient(90deg,#15203a,#111a2f); margin:.5rem 0 1rem;}}
.verdict h3 {{margin:0 0 .25rem;}} .verdict p {{margin:0; color:#a9bad6; line-height:1.55;}}
.simple {{background:#0f2433; border:1px solid #1d4257; border-left:4px solid #2dd4bf;
  border-radius:10px; padding:.7rem 1rem; color:#cfe6ef; font-size:.93rem; margin:.4rem 0 1rem;}}
.simple b {{color:#5eead4;}}

/* ---------- price plan ---------- */
.plan {{display:grid; grid-template-columns:repeat(3,1fr); gap:.8rem; margin:.4rem 0 1rem;}}
.plan div {{border-radius:14px; padding:.9rem 1rem; border:1px solid #23325a; background:#111a2f;}}
.plan small {{display:block; color:#8aa0c2; font-size:.76rem;}}
.plan strong {{display:block; font-size:1.35rem; margin:.15rem 0;}}
.plan em {{font-style:normal; color:#8aa0c2; font-size:.78rem;}}
.plan .g {{border-color:#14675c;}} .plan .t {{border-color:#2f4a86;}} .plan .r {{border-color:#6b2a37;}}
.gauge {{position:relative; height:10px; border-radius:99px; margin:1.6rem 0 .3rem;
  background:linear-gradient(90deg,#f87171,#fbbf24 40%,#4ade80);}}
.gauge i {{position:absolute; top:-6px; width:4px; height:22px; background:#fff; border-radius:3px;}}
.gauge-l {{display:flex; justify-content:space-between; color:#8aa0c2; font-size:.76rem;}}

/* ---------- steps ---------- */
.step {{display:flex; gap:1rem; align-items:flex-start; margin:.9rem 0;}}
.step .n {{min-width:40px; height:40px; border-radius:50%; display:flex; align-items:center;
  justify-content:center; font-weight:750; background:linear-gradient(135deg,#2dd4bf,#6366f1); color:#06101f;}}
.step h4 {{margin:0;}} .step p {{margin:.15rem 0 0; color:#9db0cf; line-height:1.55;}}

/* ---------- footer ---------- */
.footer {{margin-top:3rem; padding:1.4rem 0 5rem; border-top:1px solid #1f2b44; color:#7f93b5;
  font-size:.8rem; line-height:1.6;}}
.disclaimer {{color:#7f93b5; font-size:.78rem;}}

/* ---------- floating chatbot (bottom-right) ---------- */
.st-key-chatfab {{position:fixed; bottom:24px; right:24px; z-index:9999; width:64px !important;}}
.st-key-chatfab button {{width:64px; height:64px; border-radius:50%; padding:0; border:none;
  background:#0b1220 url("{LOGO_URI}") center/44px no-repeat;
  box-shadow:0 8px 24px rgba(45,212,191,.35), 0 0 0 2px #2dd4bf55; transition:transform .15s;}}
.st-key-chatfab button:hover {{transform:scale(1.07);}}
.st-key-chatfab button > div {{display:none;}}
div[data-testid="stPopoverBody"] {{width:390px; max-width:92vw; border:1px solid #23325a;
  border-radius:16px; background:#0f182b;}}
.chat-head {{display:flex; align-items:center; gap:.6rem; padding-bottom:.4rem;
  border-bottom:1px solid #1f2b44; margin-bottom:.4rem;}}
.chat-head img {{width:30px; height:30px;}}
.chat-head b {{display:block; line-height:1.1;}}
.chat-head span {{font-size:.72rem; color:#8aa0c2;}}

/* ---------- polish ---------- */
.block-container {{padding-bottom:2rem;}}
h1 {{font-size:2.2rem !important;}}
[data-testid="stMetric"] {{background:linear-gradient(180deg,#15203a,#111a2f); border:1px solid #23325a;
  border-radius:14px; padding:.85rem 1rem; height:100%;}}
[data-testid="stMetricLabel"] {{color:#8aa0c2;}}
[data-testid="stMetricValue"] {{font-size:1.55rem; font-weight:700;}}
[data-testid="stExpander"] details {{border:1px solid #23325a; border-radius:12px; background:#0f182b;}}
[data-testid="stDataFrame"] {{border:1px solid #23325a; border-radius:12px; overflow:hidden;}}
.stButton button, .stFormSubmitButton button {{border-radius:10px; font-weight:600;}}

.panel {{border:1px solid #23325a; border-radius:14px; background:#111a2f; padding:.9rem 1.1rem;
  margin-bottom:.8rem;}}
.panel h4 {{margin:0 0 .4rem; font-size:1rem; padding:0;}}
.panel ul {{margin:0; padding-left:1.1rem; color:#b6c5e0; line-height:1.65; font-size:.9rem;}}
.panel.good {{border-left:4px solid #4ade80;}} .panel.bad {{border-left:4px solid #f87171;}}
.panel.warn {{border-left:4px solid #fbbf24;}}

.ring-wrap {{text-align:center; margin:.4rem 0 .8rem;}}
.ring {{width:150px; height:150px; border-radius:50%; margin:0 auto .6rem; display:flex; align-items:center;
  justify-content:center;}}
.ring div {{width:118px; height:118px; border-radius:50%; background:#0d1629; display:flex; flex-direction:column;
  align-items:center; justify-content:center;}}
.ring b {{font-size:2.3rem; line-height:1;}} .ring small {{color:#8aa0c2;}}
.ring-wrap strong {{display:block; font-size:1.15rem;}} .ring-wrap span {{color:#8aa0c2; font-size:.85rem;}}
.bar {{margin:.55rem 0;}}
.bar .top {{display:flex; justify-content:space-between; font-size:.87rem; color:#c9d6ee; margin-bottom:.25rem;}}
.bar .track {{height:9px; border-radius:99px; background:#1b2740; overflow:hidden;}}
.bar .track i {{display:block; height:100%; border-radius:99px;}}

.news {{display:flex; gap:.9rem; align-items:flex-start; border:1px solid #23325a; border-radius:12px;
  background:#111a2f; padding:.75rem 1rem; margin-bottom:.55rem;}}
.news .chip {{float:none; white-space:nowrap; min-width:84px; text-align:center;}}
.news a {{color:#e6edf7; text-decoration:none; font-weight:600;}} .news a:hover {{color:#5eead4;}}
.news small {{display:block; color:#8aa0c2; margin-top:.15rem;}}

/* ========== premium aurora theme ========== */
/* palette: midnight #07060f · champagne gold #e9c77b · amethyst #8b5cf6 · sapphire #4f7cff */
.stApp, [data-testid="stAppViewContainer"] {{background:#07060f;}}
[data-testid="stAppViewContainer"]::before, [data-testid="stAppViewContainer"]::after {{
  content:""; position:fixed; inset:-25%; pointer-events:none; z-index:0; will-change:transform;}}
[data-testid="stAppViewContainer"]::before {{
  background:radial-gradient(38% 32% at 22% 24%, rgba(79,124,255,.34), transparent 70%),
             radial-gradient(34% 36% at 78% 20%, rgba(139,92,246,.42), transparent 70%),
             radial-gradient(30% 30% at 55% 82%, rgba(233,199,123,.14), transparent 70%);
  animation:aurora-a 22s ease-in-out infinite alternate;}}
[data-testid="stAppViewContainer"]::after {{
  background:radial-gradient(28% 24% at 70% 66%, rgba(192,86,190,.20), transparent 70%),
             radial-gradient(40% 18% at 40% 38%, rgba(233,199,123,.13), transparent 70%);
  animation:aurora-b 28s ease-in-out infinite alternate;}}
@keyframes aurora-a {{ from {{transform:translate3d(-4%,-2%,0) rotate(-4deg) scale(1);}}
  to {{transform:translate3d(5%,4%,0) rotate(6deg) scale(1.12);}} }}
@keyframes aurora-b {{ from {{transform:translate3d(6%,3%,0) scale(1.08);}}
  to {{transform:translate3d(-6%,-5%,0) scale(.95);}} }}
[data-testid="stMain"] {{position:relative; z-index:1; scroll-behavior:smooth;}}
header[data-testid="stHeader"] {{display:none;}}
.block-container {{padding-top:1.1rem;}}

/* glass surfaces */
.card, .panel, .news, .verdict, .plan div, [data-testid="stMetric"], [data-testid="stExpander"] details,
[data-testid="stForm"], [class*="st-key-glass"] {{
  background:linear-gradient(160deg,rgba(32,27,58,.62),rgba(14,14,32,.58)) !important;
  border-color:rgba(233,199,123,.17) !important;
  backdrop-filter:blur(14px); -webkit-backdrop-filter:blur(14px);}}
.st-key-chatform [data-testid="stForm"], div[data-testid="stPopoverBody"] [data-testid="stForm"] {{
  background:transparent !important; backdrop-filter:none;}}
.card, .panel, .news, .verdict, .plan div, [data-testid="stMetric"] {{
  box-shadow:0 10px 30px rgba(3,2,12,.45), inset 0 1px 0 rgba(255,255,255,.05);}}
.panel.good {{border-left:4px solid #4ade80 !important;}} .panel.bad {{border-left:4px solid #f87171 !important;}}
.panel.warn {{border-left:4px solid #fbbf24 !important;}}

/* gold accents */
.simple {{background:linear-gradient(90deg,rgba(233,199,123,.12),rgba(139,92,246,.11));
  border-color:rgba(233,199,123,.28); border-left-color:#e9c77b; color:#eee8f8;}}
.simple b {{color:#f3d99b;}}
.pill {{background:rgba(233,199,123,.10); border-color:rgba(233,199,123,.42); color:#f3d99b;}}
.hero h1 em, .grad {{background:linear-gradient(90deg,#f7e3ac,#e9c77b 30%,#c4a1ff 70%,#8fb0ff,#f7e3ac);
  background-size:200% auto; -webkit-background-clip:text; background-clip:text;
  animation:shine 9s linear infinite;}}
@keyframes shine {{ to {{background-position:200% center;}} }}
.section-title {{display:flex; align-items:center; gap:.6rem;}}
.section-title::before {{content:""; width:5px; height:1.25rem; border-radius:99px;
  background:linear-gradient(180deg,#f3d99b,#8b5cf6); box-shadow:0 0 12px rgba(233,199,123,.55);}}
.step .n {{background:linear-gradient(135deg,#f3d99b,#c9a14e); color:#1a1330;}}
.news a:hover {{color:#f3d99b;}}
div[data-testid="stPopoverBody"] {{background:rgba(17,14,34,.97); border-color:rgba(233,199,123,.28);}}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{
  position:relative; overflow:hidden; border:none !important; color:#1b1230 !important;
  background:linear-gradient(100deg,#f7e3ac,#e9c77b 45%,#c9a14e) !important;
  box-shadow:0 6px 20px rgba(233,199,123,.28); transition:box-shadow .2s, transform .2s;}}
[data-testid="stBaseButton-primary"] p, [data-testid="stBaseButton-primaryFormSubmit"] p {{font-weight:700;}}
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] {{
  background:rgba(26,22,48,.7); border-color:rgba(233,199,123,.25);
  transition:box-shadow .2s, border-color .2s, transform .2s;}}

/* ---------- header and glass navigation ---------- */
.st-key-glass_top {{border:1px solid; border-radius:18px; padding:.65rem 1.1rem;}}
.brand b {{background:linear-gradient(90deg,#fff6dc,#e9c77b); -webkit-background-clip:text;
  background-clip:text; color:transparent;}}
.user-chip {{padding-top:.45rem;}}
.st-key-glass_nav {{border:1px solid; border-radius:18px; padding:.45rem .6rem; margin-bottom:.4rem;
  position:sticky; top:.5rem; z-index:50; box-shadow:0 10px 34px rgba(3,2,12,.5);}}
.st-key-glass_nav a {{border-radius:12px; padding:.4rem .7rem;
  transition:background .2s, transform .2s, box-shadow .2s;}}
.st-key-glass_nav a:hover {{background:rgba(233,199,123,.13) !important; transform:translateY(-2px);
  box-shadow:0 0 18px rgba(233,199,123,.25);}}
.st-key-glass_nav a p {{font-size:.9rem; font-weight:600; color:#d9d3ee; white-space:nowrap;}}

/* ---------- effect: animated gradient border ---------- */
@property --angle {{syntax:"<angle>"; initial-value:0deg; inherits:false;}}
.verdict, .st-key-glass_top {{position:relative;}}
.verdict::before, .st-key-glass_top::before {{content:""; position:absolute; inset:-1px; border-radius:inherit;
  padding:1.5px; pointer-events:none;
  background:conic-gradient(from var(--angle),#e9c77b,rgba(139,92,246,.15) 25%,#8b5cf6,
    rgba(79,124,255,.15) 65%,#4f7cff,rgba(233,199,123,.2) 90%,#e9c77b);
  -webkit-mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite:xor; mask-composite:exclude; animation:spin 8s linear infinite;}}
@keyframes spin {{ to {{--angle:360deg;}} }}

/* ---------- effects: hover, 3D cards and glow (mouse only) ---------- */
.card, .plan div, .panel, .news, [data-testid="stMetric"] {{
  transition:transform .25s ease, box-shadow .25s ease, border-color .25s ease;}}
@media (hover:hover) {{
  .card:hover, .plan div:hover {{transform:perspective(900px) rotateX(5deg) rotateY(-4deg) translateY(-6px);
    border-color:rgba(233,199,123,.7) !important;
    box-shadow:0 22px 40px rgba(3,2,12,.6), 0 0 28px rgba(233,199,123,.22);}}
  [data-testid="stMetric"]:hover, .panel:hover {{transform:translateY(-4px);
    box-shadow:0 14px 34px rgba(3,2,12,.55), 0 0 24px rgba(139,92,246,.30);}}
  .news:hover {{transform:translateX(5px); border-color:rgba(233,199,123,.55) !important;
    box-shadow:0 0 22px rgba(233,199,123,.16);}}
  [data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {{
    transform:translateY(-2px); box-shadow:0 10px 30px rgba(233,199,123,.5);}}
  [data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseButton-secondaryFormSubmit"]:hover {{
    transform:translateY(-2px); box-shadow:0 0 20px rgba(233,199,123,.28);}}
}}
/* a light sweep across the main buttons */
[data-testid="stBaseButton-primary"]::after, [data-testid="stBaseButton-primaryFormSubmit"]::after {{
  content:""; position:absolute; top:0; bottom:0; left:-60%; width:40%; transform:skewX(-20deg);
  background:linear-gradient(90deg,transparent,rgba(255,255,255,.6),transparent); transition:left .5s;}}
[data-testid="stBaseButton-primary"]:hover::after, [data-testid="stBaseButton-primaryFormSubmit"]:hover::after {{
  left:130%;}}

/* ---------- effect: floating ---------- */
.st-key-chatfab button {{box-shadow:0 8px 26px rgba(233,199,123,.4), 0 0 0 2px #e9c77b66;
  background-color:#120f24; animation:float 3.6s ease-in-out infinite;}}
.feat i {{animation:float 4s ease-in-out infinite; border-color:rgba(233,199,123,.3);
  background:rgba(32,27,58,.8);}}
.feat:nth-of-type(2) i {{animation-delay:.5s;}} .feat:nth-of-type(3) i {{animation-delay:1s;}}
@keyframes float {{ 0%,100% {{translate:0 0;}} 50% {{translate:0 -7px;}} }}

/* ---------- effect: skeleton loading ---------- */
[data-testid="stSkeleton"] {{border-radius:12px;
  background:linear-gradient(100deg,rgba(139,92,246,.10) 30%,rgba(233,199,123,.24) 50%,
    rgba(139,92,246,.10) 70%) !important; background-size:220% 100% !important;
  animation:shimmer 1.4s linear infinite !important;}}
@keyframes shimmer {{ from {{background-position:120% 0;}} to {{background-position:-120% 0;}} }}

/* ---------- effect: animated score counter ---------- */
@property --p {{syntax:"<integer>"; initial-value:0; inherits:true;}}
.ring {{--p:var(--target); animation:count 1.4s ease-out;
  background:conic-gradient(var(--colour) calc(var(--p) * 3.6deg),#231d40 0);
  box-shadow:0 0 30px rgba(139,92,246,.25);}}
.ring div {{background:#100d22;}}
.ring b::after {{counter-reset:score var(--p); content:counter(score);}}
@keyframes count {{ from {{--p:0;}} to {{--p:var(--target);}} }}
.bar .track {{background:#231d40;}}
.bar .track i {{animation:grow 1.1s ease-out;}}
@keyframes grow {{ from {{width:0;}} }}

/* ---------- effect: scroll reveal (browsers without support simply show everything) ---------- */
@supports (animation-timeline:view()) {{
  .card, .panel, .news, .plan, .step, [data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {{
    animation:reveal linear both; animation-timeline:view(); animation-range:entry 0% entry 45%;}}
}}
@keyframes reveal {{ from {{opacity:0; translate:0 28px;}} to {{opacity:1; translate:0 0;}} }}

/* ---------- top gainers and losers ---------- */
.movers {{--c:#34d399; --rgb:52,211,153; border:1px solid rgba(var(--rgb),.45); border-radius:18px;
  overflow:hidden; background:linear-gradient(180deg,rgba(var(--rgb),.13),rgba(14,14,32,.72) 55%);
  box-shadow:0 12px 34px rgba(3,2,12,.45), 0 0 26px rgba(var(--rgb),.12); margin:1.2rem 0 .6rem;}}
.movers.loss {{--c:#fb7185; --rgb:251,113,133;}}
.movers .head {{display:flex; align-items:center; gap:.8rem; padding:.9rem 1.1rem;
  background:linear-gradient(90deg,rgba(var(--rgb),.30),rgba(var(--rgb),.06));
  border-bottom:1px solid rgba(var(--rgb),.35);}}
.movers .arrow {{width:44px; height:44px; flex:none; border-radius:12px; display:flex; align-items:center;
  justify-content:center; font-size:1.6rem; font-weight:800; background:var(--c); color:#0b0a17;}}
.movers .head b {{display:block; font-size:1.2rem; color:#fff;}}
.movers .head span {{font-size:.82rem; color:#d9d3ee;}}
.mover {{display:grid; grid-template-columns:30px 1fr auto; gap:.75rem; align-items:center;
  padding:.7rem 1.1rem; border-bottom:1px solid rgba(255,255,255,.06); transition:background .2s;}}
.mover:last-child {{border-bottom:none;}} .mover:hover {{background:rgba(var(--rgb),.10);}}
.mover .rank {{width:28px; height:28px; border-radius:50%; display:flex; align-items:center;
  justify-content:center; font-size:.8rem; font-weight:700; color:var(--c);
  border:1px solid rgba(var(--rgb),.55);}}
.mover .name {{min-width:0;}}
.mover .name b {{display:block; font-size:.93rem; color:#f1eefb; white-space:nowrap; overflow:hidden;
  text-overflow:ellipsis;}}
.mover .name small {{color:#a9a2c8; font-size:.78rem;}}
.mover .tag {{display:inline-block; border-radius:99px; padding:0 .5rem; margin-left:.35rem; font-size:.68rem;
  font-weight:700;}}
.mover .meter {{height:5px; border-radius:99px; background:rgba(255,255,255,.08); margin-top:.4rem;}}
.mover .meter i {{display:block; height:100%; border-radius:99px; background:var(--c);}}
.mover .move {{text-align:right;}}
.mover .move strong {{display:block; font-size:1.12rem; color:var(--c);}}
.mover .move small {{color:#a9a2c8; font-size:.75rem;}}

/* ---------- the signal boxes: whole box is the button ---------- */
.st-key-sig_Buy {{--rgb:74,222,128;}} .st-key-sig_Wait {{--rgb:250,204,21;}} .st-key-sig_Sell {{--rgb:248,113,113;}}
.st-key-sig_Buy button, .st-key-sig_Wait button, .st-key-sig_Sell button {{
  min-height:8.2rem; justify-content:flex-start; padding:1rem 1.2rem; border-radius:16px !important;
  border:1px solid rgba(var(--rgb),.45) !important; border-left:5px solid rgb(var(--rgb)) !important;
  background:linear-gradient(135deg,rgba(var(--rgb),.17),rgba(14,14,32,.72) 70%) !important;}}
.st-key-sig_Buy button p, .st-key-sig_Wait button p, .st-key-sig_Sell button p {{
  text-align:left; line-height:1.5; font-size:.95rem; color:#d9d3ee;}}
.st-key-sig_Buy button strong, .st-key-sig_Wait button strong, .st-key-sig_Sell button strong {{
  display:inline-block; font-size:2rem; line-height:1.25; color:#fff;}}
.st-key-sig_Buy button:hover, .st-key-sig_Wait button:hover, .st-key-sig_Sell button:hover {{
  transform:translateY(-4px); box-shadow:0 14px 32px rgba(3,2,12,.55), 0 0 26px rgba(var(--rgb),.35) !important;
  border-color:rgb(var(--rgb)) !important;}}

/* ---------- chart headlines ---------- */
.headline {{font-size:1.7rem; font-weight:800; margin:.5rem 0 .7rem;}}
.headline span {{font-size:1rem; font-weight:500; color:#d9d3ee; margin-left:.5rem;}}
.tally {{display:grid; grid-template-columns:repeat(4,1fr); gap:.7rem; margin:.4rem 0 .8rem;}}
.tally div {{border:1px solid rgba(233,199,123,.17); border-radius:14px; padding:.7rem 1rem;
  background:rgba(17,14,34,.6);}}
.tally .g {{border-color:rgba(74,222,128,.55); background:rgba(74,222,128,.12);}} .tally .g b {{color:#4ade80;}}
.tally .r {{border-color:rgba(248,113,113,.55); background:rgba(248,113,113,.12);}} .tally .r b {{color:#f87171;}}
.tally b {{display:block; font-size:1.45rem;}} .tally span {{color:#d9d3ee; font-size:.85rem;}}
@media (max-width:760px) {{ .tally {{grid-template-columns:1fr 1fr;}} .headline {{font-size:1.35rem;}}
  .headline span {{display:block; margin:0; font-size:.85rem;}} }}

/* ---------- second menu row and the starter guide ---------- */
.st-key-sub_nav {{justify-content:center; flex-wrap:wrap; margin:-.2rem 0 .3rem;}}
.st-key-sub_nav a {{border:1px solid rgba(233,199,123,.2); border-radius:99px; padding:.25rem .85rem;
  background:rgba(26,22,48,.65);}}
.st-key-sub_nav a:hover {{border-color:#e9c77b;}}
.st-key-sub_nav a p {{font-size:.84rem; font-weight:600; color:#d9d3ee; white-space:nowrap;}}
.guide {{min-height:4.4rem;}} .guide b {{display:block; color:#f3d99b;}}
.guide span {{color:#c9c3e0; font-size:.87rem;}}
@media (max-width:760px) {{ .guide {{min-height:0;}} .st-key-sub_nav a {{padding:.2rem .65rem;}}
  .st-key-sub_nav a p {{font-size:.76rem;}} }}

/* ---------- tables and tabs in text pages ---------- */
[data-testid="stMarkdownContainer"] table {{width:100%; border-collapse:collapse; font-size:.9rem;}}
[data-testid="stMarkdownContainer"] th {{background:rgba(233,199,123,.12); color:#f3d99b; text-align:left;}}
[data-testid="stMarkdownContainer"] td, [data-testid="stMarkdownContainer"] th {{
  border:1px solid rgba(233,199,123,.17); padding:.5rem .7rem;}}
@media (max-width:760px) {{
  [data-testid="stMarkdownContainer"]:has(table) {{overflow-x:auto;}}
  [data-testid="stMarkdownContainer"] table {{font-size:.76rem;}}
  [data-testid="stMarkdownContainer"] td, [data-testid="stMarkdownContainer"] th {{padding:.35rem .4rem;}}
}}

/* people who ask their computer for less motion get a still page */
@media (prefers-reduced-motion:reduce) {{
  *, *::before, *::after {{animation:none !important; transition:none !important; scroll-behavior:auto !important;}} }}

/* ========== phones and small tablets ========== */
@media (max-width:760px) {{
  .block-container {{padding:.6rem .7rem 1rem !important;}}
  h1 {{font-size:1.6rem !important;}}
  .hero {{padding:.4rem 0 .2rem;}} .hero h1 {{font-size:1.75rem; margin:.4rem 0 .6rem;}}
  .hero p {{font-size:.95rem;}}
  .section-title {{font-size:1.12rem; margin-top:1rem;}} .section-sub {{font-size:.85rem;}}
  .verdict {{padding:.85rem 1rem;}} .verdict h3 {{font-size:1.2rem;}} .verdict p {{font-size:.9rem;}}
  .simple {{font-size:.85rem; padding:.6rem .75rem;}}
  .plan {{grid-template-columns:1fr; gap:.55rem;}}
  .card:hover, .plan div:hover {{transform:none;}}

  /* header on one line */
  .st-key-glass_top {{padding:.5rem .7rem;}}
  .st-key-glass_top [data-testid="stHorizontalBlock"] {{flex-wrap:nowrap !important; align-items:center; gap:.4rem;}}
  .st-key-glass_top [data-testid="stColumn"] {{min-width:0 !important; width:auto !important; flex:0 0 auto !important;}}
  .st-key-glass_top [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {{flex:1 1 0 !important;}}
  .brand {{gap:.5rem;}} .brand img {{width:32px; height:32px;}} .brand b {{font-size:1.05rem;}}
  .brand span, .user-chip {{display:none;}}
  .st-key-glass_top button {{padding:.25rem .7rem; min-height:2rem;}}
  .st-key-glass_top button p {{font-size:.8rem; white-space:nowrap;}}

  /* navigation: a tidy grid, five per row, icon above the name */
  .st-key-glass_nav {{display:grid !important; grid-template-columns:repeat(5,minmax(0,1fr)); gap:.15rem !important;
    padding:.35rem; position:static;}}
  .st-key-glass_nav [data-testid="stElementContainer"] {{width:100% !important; min-width:0;}}
  .st-key-glass_nav [data-testid="stPageLink"], .st-key-glass_nav [data-testid="stPageLink"] > div {{width:100%;}}
  .st-key-glass_nav a {{flex-direction:column !important; justify-content:center; align-items:center;
    width:100%; min-height:3.2rem; padding:.3rem 0 !important; gap:.1rem !important; margin:0;}}
  .st-key-glass_nav a span {{margin:0 !important;}}
  .st-key-glass_nav a p {{font-size:.66rem; text-align:center;}}
  .st-key-glass_nav a:hover {{transform:none;}}

  /* keep the logo centred, and give every menu item the same fixed height */
  .st-key-glass_top [data-testid="stMarkdownContainer"] {{margin-bottom:0 !important;}}
  .st-key-glass_nav [data-testid="stElementContainer"], .st-key-glass_nav [data-testid="stPageLink"],
  .st-key-glass_nav [data-testid="stPageLink"] > div, .st-key-glass_nav a {{height:3.3rem !important;}}
  .st-key-glass_nav [data-testid="stElementContainer"] {{margin:0 !important;}}
  [data-testid="stMetricDelta"], [data-testid="stMetricDelta"] * {{white-space:normal !important;
    overflow:visible !important; text-overflow:clip !important; max-width:100%;}}
  [data-testid="stMetricDelta"], [data-testid="stMetricDelta"] div {{height:auto !important;}}
  .feat {{display:none;}}   /* so the log-in box is reachable without a long scroll */
  div[data-testid="stPopoverBody"] {{background:#110e22 !important;}}

  /* number cards two per row */
  [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) {{flex-wrap:wrap !important; gap:.5rem !important;}}
  [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="stColumn"] {{
    min-width:calc(50% - .3rem) !important; flex:1 1 calc(50% - .3rem) !important; width:auto !important;}}
  [data-testid="stMetric"] {{padding:.6rem .7rem;}} [data-testid="stMetricValue"] {{font-size:1.2rem;}}
  [data-testid="stMetricLabel"] p {{font-size:.76rem; white-space:normal;}}
  [data-testid="stMetricDelta"] {{font-size:.72rem;}}

  .ring {{width:128px; height:128px;}} .ring div {{width:100px; height:100px;}} .ring b {{font-size:1.9rem;}}
  .news {{flex-direction:column; gap:.4rem;}} .news .chip {{align-self:flex-start;}}
  .movers .head {{padding:.65rem .8rem;}} .mover {{padding:.6rem .7rem; gap:.5rem; grid-template-columns:26px 1fr auto;}}
  .mover .name b {{white-space:normal; font-size:.86rem;}} .mover .move strong {{font-size:.98rem;}}
  [data-testid="stButtonGroup"] {{flex-wrap:wrap;}}

  /* chat: smaller button, window that fits the screen */
  .st-key-chatfab {{bottom:14px; right:14px; width:50px !important;}}
  .st-key-chatfab button {{width:50px; height:50px; background-size:32px; animation:none;}}
  div[data-testid="stPopoverBody"] {{width:calc(100vw - 20px) !important; max-width:calc(100vw - 20px) !important;
    max-height:82vh; overflow-y:auto;}}
  div[data-testid="stPopoverBody"] [data-testid="stHorizontalBlock"] {{flex-wrap:nowrap !important; gap:.35rem;}}
  div[data-testid="stPopoverBody"] [data-testid="stColumn"] {{min-width:0 !important;}}
  div[data-testid="stPopoverBody"] button p {{font-size:.78rem; white-space:nowrap;}}
  .footer {{margin-top:1.5rem; padding-bottom:4.5rem; font-size:.75rem;}}

  /* lighter effects so phones scroll smoothly */
  [data-testid="stAppViewContainer"]::before, [data-testid="stAppViewContainer"]::after {{animation:none;}}
  .card, .panel, .news, .verdict, .plan div, [data-testid="stMetric"], [class*="st-key-glass"] {{
    backdrop-filter:none !important; -webkit-backdrop-filter:none !important;}}
  .card, .panel, .news, .plan, .step, [data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {{
    animation:none !important;}}
}}
</style>
"""


def is_phone():
    """True when the page is opened from a phone (judged by the browser's own description)."""
    try:
        return "Mobi" in (st.context.headers.get("User-Agent") or "")
    except Exception:
        return False


def columns_for_phone(*names):
    """On phones show only these table columns, so tables fit without sideways scrolling."""
    return list(names) if is_phone() else None


def chart(fig):
    """Draw a chart that suits the screen. On phones it is shorter and finger-scrolling never zooms it."""
    style_fig(fig)
    if is_phone():
        fig.update_layout(height=min(fig.layout.height or 300, 320), dragmode=False, font=dict(size=10),
                          legend=dict(y=1.2, font=dict(size=10)))
        fig.update_xaxes(fixedrange=True, nticks=5)
        fig.update_yaxes(fixedrange=True)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    else:
        st.plotly_chart(fig, width="stretch")


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


def brand(sub="Understand the stock market with AI"):
    st.markdown(f"<div class='brand'><img src=\"{LOGO_URI}\"><div><b>MarketLens</b>"
                f"<span>{sub}</span></div></div>", unsafe_allow_html=True)


def inr(x):
    return f"₹{x:,.2f}"


def badge(conf):
    cls = {"Some skill": "b-good", "Weak": "b-weak"}.get(conf, "b-none")
    label = {"Some skill": "AI has some skill", "Weak": "AI: weak track record",
             "None": "AI: no proven track record"}.get(conf, "Price rules only")
    return f"<span class='badge {cls}'>{label}</span>"


def chip(signal):
    cls = {"Buy": "s-buy", "Sell": "s-sell"}.get(signal, "s-wait")
    return f"<span class='chip {cls}'>{signal.upper()}</span>"


def stock_card(row):
    p = row["P(up) next day"]
    p_txt = "n/a" if pd.isna(p) else f"{p:.0%}"
    return (f"<div class='card'>{chip(row['Signal'])}<h4>{row['Stock']}</h4>"
            f"<div class='tick'>NSE: {row['Ticker'].replace('.NS', '')}</div>"
            f"<div class='price'>{inr(row['Price'])}</div>"
            f"<div class='sub'>Price on {row['As of']:%d %b %Y}</div>"
            f"<div class='row'><span>Good price to buy</span><b>{inr(row['Buy from'])} – {inr(row['Buy up to'])}</b></div>"
            f"<div class='row'><span>Sell for profit at</span><b class='up'>{inr(row['Sell target'])}</b></div>"
            f"<div class='row'><span>Sell to limit loss at</span><b class='down'>{inr(row['Stop-loss'])}</b></div>"
            f"<div class='row'><span>Chance of rising tomorrow</span><b>{p_txt}</b></div>"
            f"{badge(row['Confidence'])}</div>")


def price_plan(row):
    st.markdown(
        f"<div class='plan'>"
        f"<div class='g'><small>🟢 BUY ZONE</small><strong>{inr(row['Buy from'])} – {inr(row['Buy up to'])}</strong>"
        f"<em>A sensible range to buy in. Avoid paying much more than this.</em></div>"
        f"<div class='t'><small>🎯 SELL FOR PROFIT AT</small><strong class='up'>{inr(row['Sell target'])}</strong>"
        f"<em>+{row['Sell target']/row['Price']-1:.1%} from today. Book your gain here.</em></div>"
        f"<div class='r'><small>🛑 SELL TO LIMIT LOSS AT</small><strong class='down'>{inr(row['Stop-loss'])}</strong>"
        f"<em>{row['Stop-loss']/row['Price']-1:.1%} from today. Exit if price falls to this.</em></div></div>",
        unsafe_allow_html=True)


def gauge(value, low, high, left_label, right_label):
    pos = 0 if high == low else min(max((value - low) / (high - low), 0), 1) * 100
    st.markdown(f"<div class='gauge'><i style='left:calc({pos:.0f}% - 2px)'></i></div>"
                f"<div class='gauge-l'><span>{left_label}</span><span>{right_label}</span></div>",
                unsafe_allow_html=True)


def simple(text):
    st.markdown(f"<div class='simple'>💡 <b>In simple words:</b> {text}</div>", unsafe_allow_html=True)


def section(title, sub=""):
    st.markdown(f"<div class='section-title'>{title}</div><div class='section-sub'>{sub}</div>",
                unsafe_allow_html=True)


def reasons(title, items, tone, empty):
    body = "".join(f"<li>{esc(x)}</li>" for x in items) or f"<li>{esc(empty)}</li>"
    st.markdown(f"<div class='panel {tone}'><h4>{esc(title)}</h4><ul>{body}</ul></div>", unsafe_allow_html=True)


def _tone(share):
    return "#4ade80" if share >= 0.6 else "#fbbf24" if share >= 0.45 else "#f87171"


def score_ring(score, label, name=""):
    colour = _tone(score / 100)
    st.markdown(f"<div class='ring-wrap'><div class='ring' style='--target:{int(score)};--colour:{colour}' "
                f"role='img' aria-label='Score {score} out of 100'><div><b></b><small>out of 100</small></div></div>"
                f"<strong style='color:{colour}'>{label}</strong><span>{esc(name)}</span></div>",
                unsafe_allow_html=True)


def score_bar(name, points, weight, share):
    text = "not available" if points is None else f"{points:g} / {weight}"
    width = 0 if share is None else share * 100
    st.markdown(f"<div class='bar'><div class='top'><span>{name}</span><b>{text}</b></div><div class='track'>"
                f"<i style='width:{width:.0f}%;background:{_tone(share or 0)}'></i></div></div>",
                unsafe_allow_html=True)


def news_card(s):
    cls = {"Positive": "s-buy", "Negative": "s-sell"}.get(s["mood"], "s-wait")
    title = esc(s["title"]).replace("$", "&#36;")
    link = f"<a href='{esc(s['url'])}' target='_blank' rel='noopener'>{title}</a>" if s["url"] else f"<b>{title}</b>"
    st.markdown(f"<div class='news'><span class='chip {cls}'>{s['mood'].upper()}</span><div>{link}"
                f"<small>{esc(s['source'])} · {s['when']:%d %b %Y}</small></div></div>", unsafe_allow_html=True)


def movers(df, rising):
    """Ranked list of today's biggest rises (green) or falls (red)."""
    tone, arrow, title, sub = (("gain", "▲", "🚀 Top gainers today", "These prices went UP the most today")
                               if rising else
                               ("loss", "▼", "📉 Top losers today", "These prices went DOWN the most today"))
    biggest = df["Day change"].abs().max() or 1
    rows = ""
    for rank, (_, x) in enumerate(df.iterrows(), 1):
        change = x["Day change"]
        # rupees gained or lost per share since the previous close
        rupees = x["Price"] - x["Price"] / (1 + change)
        signal = x["Signal"]
        cls = {"Buy": "s-buy", "Sell": "s-sell"}.get(signal, "s-wait")
        rows += (f"<div class='mover'><div class='rank'>{rank}</div><div class='name'>"
                 f"<b title='{esc(x['Stock'])}'>{esc(x['Stock'])}</b>"
                 f"<small>Now {inr(x['Price'])}<span class='tag {cls}'>Signal: {signal.upper()}</span></small>"
                 f"<div class='meter'><i style='width:{abs(change) / biggest:.0%}'></i></div></div>"
                 f"<div class='move'><strong>{arrow} {abs(change):.2%}</strong>"
                 f"<small>{'+' if rupees >= 0 else '−'}{inr(abs(rupees))} a share</small></div></div>")
    st.markdown(f"<div class='movers {tone}'><div class='head'><div class='arrow'>{arrow}</div>"
                f"<div><b>{title}</b><span>{sub}</span></div></div>{rows}</div>", unsafe_allow_html=True)


def terms(*words):
    """A fold-out box explaining the share-market words used on the current page."""
    with st.expander("❓ What do these words mean?"):
        st.markdown("\n".join(f"- {GLOSSARY[w]}" for w in words))


def footer():
    st.markdown("<div class='footer'><b>MarketLens</b> is a student machine-learning project. It is "
                "<b>not</b> investment advice and not registered with SEBI. Prices come from Yahoo Finance "
                "and can be delayed. While the market is open, the most traded stocks refresh every 10 minutes. Buy zones, targets and stop-losses are rule-of-thumb levels based on "
                "recent price movement; AI models here are right only about 50% of the time. You can lose money "
                "in shares &mdash; invest only what you can afford to lose and talk to a SEBI-registered advisor.</div>",
                unsafe_allow_html=True)


def holding_card(row, hv, qty, buy_price):
    chip_cls = {"up": "s-buy", "down": "s-sell"}.get(hv["tone"], "s-wait")
    value, pl_amt = row["Price"] * qty, (row["Price"] - buy_price) * qty
    tone = "up" if pl_amt >= 0 else "down"
    out_cls = {"May rise": "up", "May fall": "down"}.get(hv["outlook"], "")
    return (f"<div class='card'><span class='chip {chip_cls}'>{hv['verdict']}</span>"
            f"<h4>{row['Stock']}</h4><div class='tick'>{qty:g} shares · bought at {inr(buy_price)}</div>"
            f"<div class='price {tone}'>{pl_amt:+,.0f} ₹ <small style='font-size:.95rem'>({hv['pl_pct']:+.1%})</small></div>"
            f"<div class='sub'>Now {inr(row['Price'])} · worth ₹{value:,.0f}</div>"
            f"<div class='row'><span>Tomorrow's outlook</span><b class='{out_cls}'>{hv['outlook']}{'' if pd.isna(row['P(up) next day']) else f" ({row['P(up) next day']:.0%})"}</b></div>"
            f"<div class='row'><span>Sell for profit at</span><b class='up'>{inr(hv['target'])}</b></div>"
            f"<div class='row'><span>Sell to limit loss at</span><b class='down'>{inr(hv['stop'])}</b></div>"
            f"<div class='sub' style='margin-top:.5rem'>{hv['msg']}</div>{badge(row['Confidence'])}</div>")


def mood_banner(mo):
    cls = {"Bullish": "up", "Bearish": "down"}.get(mo["mood"], "")
    text = {"Bullish": "Most signs are positive: prices are trending up and most big stocks are rising.",
            "Bearish": "Most signs are negative: prices are trending down and most big stocks are falling.",
            "Mixed": "Signs are mixed: some things look good, others don't. Be selective."}[mo["mood"]]
    st.markdown(f"<div class='verdict'><h3>Market mood: <span class='{cls}'>{mo['mood']}</span></h3>"
                f"<p>{text}<br><small>{' · '.join(mo['reasons'])}</small></p></div>", unsafe_allow_html=True)


def style_fig(fig):
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=1.12, title=None),
                      colorway=["#f5f1ff", "#e9c77b", "#9f7aea", "#6f95ff", "#f472b6", "#94a3b8"])
    fig.update_xaxes(gridcolor="#241f3d")
    fig.update_yaxes(gridcolor="#241f3d")
    return fig
