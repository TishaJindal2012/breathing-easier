"""Small building blocks shared by all pages."""
from zlib import crc32

import pandas as pd
import streamlit as st

from core.config import AQI_CATS, AQI_COLOR, AQI_EDGES, AQI_INK, BLUE, CITIES, PM25_EDGES, band

CSS = """
<style>
.block-container {max-width: 1180px; padding-top: 3.2rem; padding-bottom: 4rem;}
h1 {letter-spacing: -0.02em; line-height: 1.1; text-wrap: balance;}
h2 {letter-spacing: -0.01em; margin-top: 1.2rem;}
.lead {font-size: 1.18rem; line-height: 1.6; max-width: 46rem; opacity: .82; margin: 0 0 1.2rem 0;}
[data-testid="stMetricValue"] {font-variant-numeric: tabular-nums; font-weight: 650;}
[data-testid="stMetricLabel"] p {font-size: .92rem;}
.stMarkdown p, .stMarkdown li {max-width: 46rem;}
[data-testid="stVerticalBlockBorderWrapper"] .stMarkdown p {max-width: none;}
.steps {list-style: none; display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 0 0 1rem 0 !important; padding: 0 !important;}
@media (max-width: 700px) {.steps {grid-template-columns: repeat(2, 1fr);}}
.steps li {background: color-mix(in srgb, #257de0 12%, transparent); border-radius: 8px; padding: 12px; margin: 0 !important; display: flex; flex-direction: column; gap: 4px; line-height: 1.35; font-size: .92rem;}
.steps li:last-child {background: #1757ac; color: #fff;}
.steps span {font-size: .84rem;}
.rainbow {height: 6px; border-radius: 3px; margin: -.4rem 0 1.1rem 0; background: linear-gradient(90deg, GRADIENT);}
.key {display: grid; grid-template-columns: repeat(6, 1fr); gap: 3px; margin: 0 0 .4rem 0;}
.key div {padding: 6px 8px; font-size: .82rem; line-height: 1.25; border-radius: 4px;}
.key b {display: block;}
.cities {display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 12px; margin: 0 0 .4rem 0;}
.city {border-radius: 10px; padding: 14px; border-top: 6px solid var(--c); background: color-mix(in srgb, var(--c) 15%, transparent); line-height: 1.35;}
.city .name {font-weight: 650;}
.city .big {font-size: 2rem; font-weight: 680; font-variant-numeric: tabular-nums; line-height: 1.25;}
.city .big small {font-size: .85rem; font-weight: 400;}
.city .pill {display: inline-block; border-radius: 20px; padding: 2px 10px; font-size: .82rem; font-weight: 600;}
.city .mix {display: flex; height: 10px; border-radius: 5px; overflow: hidden; margin: 12px 0 6px 0;}
.city .note {font-size: .84rem;}
@media (max-width: 700px) {.key {grid-template-columns: repeat(3, 1fr);} .cities {grid-template-columns: repeat(2, 1fr);}}
[class*="st-key-tone"] [data-testid="stMetric"] {border-left: 6px solid BLUE; background: color-mix(in srgb, BLUE 9%, transparent);}
[class*="st-key-note"] {border-left: 5px solid BLUE !important; background: color-mix(in srgb, BLUE 7%, transparent);}
TONES
</style>
"""
CSS = CSS.replace("GRADIENT", ", ".join(AQI_COLOR)).replace("BLUE", BLUE).replace("TONES", "\n".join(
    f'.b{i} {{--c: {c}; background: {c}; color: {ink};}}\n'
    f'[class*="st-key-tone{i}-"] [data-testid="stMetric"] {{border-left-color: {c}; background: color-mix(in srgb, {c} 15%, transparent);}}'
    for i, (c, ink) in enumerate(zip(AQI_COLOR, AQI_INK))))


def css():
    st.markdown(CSS, unsafe_allow_html=True)


def header(title: str, lead: str):
    st.title(title)
    st.html('<div class="rainbow"></div>')
    st.markdown(f'<p class="lead">{lead}</p>', unsafe_allow_html=True)


def card(label, value, key, help=None, tone=None, note=None):
    """One number. tone: 0 (green, good) to 5 (dark red, severe), or None for plain blue. note: a few words under the number."""
    with st.container(key=f"tone{'' if tone is None else tone}-{key}"):
        st.metric(label, value, delta=note, delta_color="off", delta_arrow="off", help=help, border=True)


def kpis(items):
    """items: (label, value, help text or None), and if wanted a tone and a note. See card()."""
    row = crc32("".join(i[0] for i in items).encode())
    for n, (col, (label, value, *more)) in enumerate(zip(st.columns(len(items)), items)):
        with col:
            card(label, value, f"{row}-{n}", *more)


def key(kind: str = "pm25"):
    """What the colours mean, with CPCB's official limits."""
    edges = PM25_EDGES if kind == "pm25" else AQI_EDGES
    span = [f"0–{edges[1]}"] + [f"{a + 1}–{b}" for a, b in zip(edges[1:-2], edges[2:-1])] + [f"above {edges[-2]}"]
    st.html('<div class="key">' + "".join(f'<div class="b{i}"><b>{c}</b>{s}</div>' for i, (c, s) in enumerate(zip(AQI_CATS, span))) + "</div>")
    st.caption("Colour guide: " + ("PM2.5 in µg/m³, using CPCB's official limits for a day's average." if kind == "pm25" else "Air Quality Index (AQI), using CPCB's official categories."))


def city_cards(d):
    """One card per city: average PM2.5, its category, and how its days split between the six categories."""
    out = ""
    for c in [c for c in CITIES if d[d.city == c].pm25.notna().any()]:
        g = d[d.city == c]; avg = g.pm25.mean(); b = band(avg); mix = g.category.value_counts(normalize=True)
        strip = "".join(f'<span class="b{i}" style="width:{mix.get(k, 0) * 100:.2f}%"></span>' for i, k in enumerate(AQI_CATS))
        out += (f'<div class="city" style="--c:{AQI_COLOR[b]}"><div class="name">{c}</div><div class="big">{avg:.0f} <small>µg/m³</small></div><span class="pill b{b}">{AQI_CATS[b]}</span>'
                f'<div class="mix">{strip}</div><div class="note">{pct(g.poor.mean())} of days Poor or worse</div></div>')
    st.html(f'<div class="cities">{out}</div>')


def meaning(text: str, title: str = "What this means"):
    with st.container(border=True, key=f"note-{crc32((title + text).encode())}"):
        st.markdown(f"**{title}.** {text}")


def source(text: str):
    st.caption(f"Source: {text}")


def chart(fig, key: str):
    st.plotly_chart(fig, width="stretch", key=key, config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]})


def table(df, fmt=None, tones=None, **kw):
    """A table of numbers. Missing values show as a dash. tones: {column: function that turns a value into a tone, see card()}"""
    if fmt:
        shade = pd.DataFrame("", index=df.index, columns=df.columns)
        for c, tone in (tones or {}).items():
            shade[c] = ["" if pd.isna(v) or tone(v) is None else f"background-color: {AQI_COLOR[tone(v)]}55" for v in df[c]]
        df = df.copy()
        fmt = fmt if isinstance(fmt, dict) else {c: fmt for c in df}
        gaps = [c for c in df if df[c].isna().any()]
        for c in gaps:
            df[c] = ["–" if pd.isna(v) else fmt.get(c, "{}").format(v) for v in df[c]]
        kw["column_config"] = {c: st.column_config.TextColumn(alignment="right") for c in gaps}
        df = df.style.format({c: f for c, f in fmt.items() if c not in gaps})
        if tones:
            df = df.apply(lambda _: shade, axis=None)
    st.dataframe(df, width="stretch", **kw)


def words(rows, columns):
    """A table of text. Long text wraps instead of being cut off."""
    st.table(pd.DataFrame(rows, columns=columns), hide_index=True)


def steps(items):
    """The workflow as numbered cards that wrap on small screens. items: (title, detail)"""
    st.html('<ol class="steps">' + "".join(f"<li><b>{n}. {t}</b><span>{d}</span></li>" for n, (t, d) in enumerate(items, 1)) + "</ol>")


def pct(x, digits=0):
    return "–" if x is None or x != x else f"{x:.{digits}%}"
