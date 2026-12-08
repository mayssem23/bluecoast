"""One place for the colours, spacing and reusable blocks of the dashboard (dark theme, blue accent)."""
import base64
import html

import streamlit as st

BG, CARD, LINE = "#070b16", "#0e1526", "#1d2944"
INK, MUTED = "#e8eefc", "#8b99b8"
BLUE, SKY = "#3b82f6", "#8ab8ff"
UP_BAD, DOWN_GOOD = "#f07a92", "#46c79a"
CLASS_COLORS = {"excellent": "#3987e5", "good": "#199e70", "sufficient": "#c98500",
                "poor": "#e0527a", "not classified": "#6b7690"}
BLUE_SCALE = [[0, "#111b33"], [0.35, "#1c4580"], [0.65, "#3b82f6"], [1, "#cfe2ff"]]

CSS = f"""
<style>
.stApp {{background: radial-gradient(900px 320px at 68% -60px, rgba(59,130,246,.22), transparent 70%), {BG};}}
[data-testid="stHeader"] {{background: transparent;}}
.block-container {{padding: 1.6rem 2rem 3rem; max-width: 1440px;}}
[data-testid="stSidebar"] {{background: #080d1a; border-right: 1px solid {LINE};}}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{gap: .3rem;}}
[class*="st-key-nav_"] button {{justify-content: flex-start; width: 100%; border: 1px solid transparent;
    border-radius: 10px; min-height: 2.5rem; padding: .3rem .8rem; color: {MUTED};}}
[class*="st-key-nav_"] button > div {{justify-content: flex-start; width: 100%;}}
[class*="st-key-nav_"] button:hover {{background: #101a30; color: {INK};}}
[class*="st-key-nav_"] button[kind="primary"], [class*="st-key-nav_"] button[data-testid="stBaseButton-primary"] {{
    background: linear-gradient(90deg, rgba(59,130,246,.30), rgba(59,130,246,.07));
    border-color: #2a4a86; color: #fff;}}
.brand {{display: flex; align-items: center; gap: 10px; font-size: 1.45rem; font-weight: 700; margin-bottom: 14px;}}
.brand span {{width: 36px; height: 36px; border-radius: 10px; display: grid; place-items: center;
    background: linear-gradient(135deg, {BLUE}, #1d4ed8); font-size: 1.1rem;}}
.section {{color: {MUTED}; font-size: .7rem; letter-spacing: .12em; padding: 10px 0 10px 4px;}}
.st-key-promo small {{display: block; margin-bottom: 8px; line-height: 1.4;}}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{margin-bottom: 0;}}
[data-testid="stPills"] button[data-selected="true"], [data-testid="stButtonGroup"] button[data-selected="true"],
button[data-testid="stBaseButton-pillsActive"] {{background: {BLUE}; border-color: {BLUE}; color: #fff;}}
.st-key-promo {{background: linear-gradient(165deg, #0f1a38, #1d3f86); border: 1px solid #2a4a86;
    border-radius: 16px; padding: 16px; margin-top: 18px; text-align: center;}}
.st-key-promo small {{color: #b9cdf5;}}
[class*="st-key-card"] {{background: linear-gradient(180deg, #101930, {CARD}); border: 1px solid {LINE};
    border-radius: 16px; padding: 18px 20px;}}
[data-testid="stMetric"] {{background: {CARD}; border-radius: 14px;}}
.user {{display: flex; align-items: center; gap: 11px;}}
.avatar {{width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; font-weight: 700;
    background: linear-gradient(135deg, {SKY}, #1d4ed8); color: #06102a;}}
.user small, .crumb, .muted {{color: {MUTED}; font-size: .8rem;}}
.crumb {{letter-spacing: .12em; margin-top: 12px;}}
.title {{font-size: 1.85rem; font-weight: 700; margin: 2px 0 0;}}
.badge {{display: inline-block; border: 1px solid {LINE}; border-radius: 20px; padding: 2px 10px;
    margin: 8px 8px 2px 0; font-size: .75rem; color: {MUTED};}}
.kpi {{position: relative; overflow: hidden; height: 138px; background: linear-gradient(180deg, #121c36, {CARD});
    border: 1px solid {LINE}; border-radius: 16px; padding: 16px 18px; margin-bottom: 4px;}}
.kpi .head {{display: flex; align-items: center; gap: 10px; font-size: .86rem; color: #c5d2ee;}}
.kpi .ico {{width: 30px; height: 30px; border-radius: 9px; display: grid; place-items: center;
    background: rgba(59,130,246,.22);}}
.kpi .val {{font-size: 1.85rem; font-weight: 650; margin-top: 8px; line-height: 1.1;}}
.kpi .note {{font-size: .75rem; margin-top: 4px; position: relative; z-index: 2;}}
.kpi img {{position: absolute; right: 0; bottom: 0; width: 46%; height: 58px;}}
.h {{font-size: 1.05rem; font-weight: 650; margin-bottom: 2px;}}
.row {{display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 9px 12px;
    background: #121b33; border-radius: 12px; margin-top: 8px;}}
.row b {{font-size: .88rem; font-weight: 600;}} .row small {{display: block; color: {MUTED}; font-size: .74rem;}}
.pill {{border-radius: 8px; padding: 3px 10px; font-size: .74rem; font-weight: 600; white-space: nowrap;
    border: 1px solid; }}
.mini {{display: flex; gap: 10px; margin-top: 14px;}}
.mini div {{flex: 1; background: #121b33; border: 1px solid {LINE}; border-radius: 12px; padding: 10px 12px;}}
.mini b {{display: block; font-size: 1.25rem;}} .mini span {{color: {MUTED}; font-size: .74rem;}}
.meter {{height: 8px; background: #1b2747; border-radius: 6px; overflow: hidden; margin: 5px 0 14px;}}
.meter i {{display: block; height: 100%; border-radius: 6px;}}
.stButton button, .stDownloadButton button {{font-weight: 600; min-height: 2.6rem;}}
</style>
"""


def apply():
    st.markdown(CSS, unsafe_allow_html=True)


def md(text):
    st.markdown(text, unsafe_allow_html=True)


def esc(x):
    return html.escape(str(x))


def pill(cls):
    c = CLASS_COLORS[cls]
    return f"<span class='pill' style='color:#fff;border-color:{c};background:{c}33'>● {cls}</span>"


def spark(values, color=SKY):
    """Small area line of real yearly values, as an inline image."""
    v = [float(x) for x in values]
    if len(v) < 2:
        return ""
    mean = sum(v) / len(v)                      # keep at least a +/-10 % window: small changes stay small
    lo, hi = min(min(v), mean * 0.9), max(max(v), mean * 1.1)
    span = (hi - lo) or 1
    pts = [(i * 160 / (len(v) - 1), 50 - (x - lo) / span * 38) for i, x in enumerate(v)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 160 58' preserveAspectRatio='none'>"
           f"<polygon points='0,58 {line} 160,58' fill='{color}' fill-opacity='.16'/>"
           f"<polyline points='{line}' fill='none' stroke='{color}' stroke-width='2'/></svg>")
    return f"<img alt='trend by year' src='data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}'/>"


def kpi(col, icon, label, value, note, note_color=MUTED, art="", tip=""):
    col.markdown(f"<div class='kpi' title='{esc(tip)}'><div class='head'><span class='ico'>{icon}</span>{label}</div>"
                 f"<div class='val'>{value}</div><div class='note' style='color:{note_color}'>{note}</div>{art}</div>",
                 unsafe_allow_html=True)


def header(crumb, title, badges=()):
    extra = "".join(f"<span class='badge'>{b}</span>" for b in badges)
    md(f"<div class='crumb'>{crumb.upper()}</div><div class='title'>{title}</div>{extra}")


def card(key, title=None, sub=None, stretch=False):
    box = st.container(key=f"card_{key}", height="stretch" if stretch else "content")
    if title:
        box.markdown(f"<div class='h'>{title}</div>" + (f"<div class='muted'>{sub}</div>" if sub else ""),
                     unsafe_allow_html=True)
    return box
