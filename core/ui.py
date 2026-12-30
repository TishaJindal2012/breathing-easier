"""Small building blocks shared by all pages."""
import pandas as pd
import streamlit as st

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
</style>
"""


def css():
    st.markdown(CSS, unsafe_allow_html=True)


def header(title: str, lead: str):
    st.title(title)
    st.markdown(f'<p class="lead">{lead}</p>', unsafe_allow_html=True)


def kpis(items):
    """items: (label, value, help text or None)"""
    for col, (label, value, note) in zip(st.columns(len(items)), items):
        col.metric(label, value, help=note, border=True)


def meaning(text: str, title: str = "What this means"):
    with st.container(border=True):
        st.markdown(f"**{title}.** {text}")


def source(text: str):
    st.caption(f"Source: {text}")


def chart(fig, key: str):
    st.plotly_chart(fig, width="stretch", key=key, config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]})


def table(df, fmt=None, **kw):
    """A table of numbers. Missing values show as a dash."""
    if fmt:
        df = df.copy()
        fmt = fmt if isinstance(fmt, dict) else {c: fmt for c in df}
        gaps = [c for c in df if df[c].isna().any()]
        for c in gaps:
            df[c] = ["–" if pd.isna(v) else fmt.get(c, "{}").format(v) for v in df[c]]
        kw["column_config"] = {c: st.column_config.TextColumn(alignment="right") for c in gaps}
        df = df.style.format({c: f for c, f in fmt.items() if c not in gaps})
    st.dataframe(df, width="stretch", **kw)


def words(rows, columns):
    """A table of text. Long text wraps instead of being cut off."""
    st.table(pd.DataFrame(rows, columns=columns), hide_index=True)


def steps(items):
    """The workflow as numbered cards that wrap on small screens. items: (title, detail)"""
    st.html('<ol class="steps">' + "".join(f"<li><b>{n}. {t}</b><span>{d}</span></li>" for n, (t, d) in enumerate(items, 1)) + "</ol>")


def pct(x, digits=0):
    return "–" if x is None or x != x else f"{x:.{digits}%}"
