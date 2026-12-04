"""Shared Streamlit/Plotly helpers for the pages (formatting and chart style only; no KPI logic here)."""
import math

import streamlit as st

from wildcat import metrics as k

BLUE = "#118DFF"   # the one accent color
GREY = "#C8C8C8"
GRID = "#EEEEEE"


def ctx():
    """The data and filters that streamlit_app.py prepared for this run."""
    return st.session_state["ctx"]


def header(title, subtitle=None):
    """Page title plus the caption that states the active filters."""
    st.title(title)
    if subtitle:
        st.markdown(subtitle)
    st.caption(ctx()["caption"])


def stop_if_empty(df, what="this page"):
    """Empty state: a friendly warning and stop, never a traceback or an empty chart."""
    if df is None or df.empty:
        c = ctx()
        if not c["tiers"]:
            st.warning("No client tier is selected. Pick at least one tier in the sidebar.")
        elif not c["regions"]:
            st.warning("No region is selected. Pick at least one region in the sidebar.")
        else:
            st.warning(f"There is no data for {what} with these filters. Try another year, tier, region or filter.")
        st.stop()


def safe_md(text):
    """Streamlit treats $...$ as math, so escape dollar signs in markdown text."""
    return text.replace("$", "\\$")


def signed(x):
    """+$25.2M or -$12.0M (n/a when missing)."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return ("+" if x >= 0 else "") + k.money(x)


def delta(cur, prev, year):
    """'+19.6% vs 2023' for st.metric, or None when there is no prior year."""
    if prev is None or (isinstance(prev, float) and math.isnan(prev)) or prev == 0:
        return None
    return f"{(cur - prev) / abs(prev):+.1%} vs {year - 1}"


def money_ticks(values, room=1.0):
    """Axis ticks labelled like the KPI cards ($0, $200M, $1.50B ...), always including zero."""
    values = [v for v in values if v is not None and not (isinstance(v, float) and math.isnan(v))] or [0]
    lo, hi = min(min(values), 0), max(max(values), 0) * room
    raw = (hi - lo) / 4 or 1
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    ticks = [i * step for i in range(math.floor(lo / step), math.ceil(hi / step) + 1)]
    labels = ["$0" if t == 0 else k.money(t) for t in ticks]
    return dict(tickvals=ticks, ticktext=labels, range=[min(ticks[0], lo), max(ticks[-1], hi)])


def style(fig, title, height=380):
    """Insight title, white background, legend under the chart."""
    fig.update_layout(title=dict(text=title, font=dict(size=16)), height=height, plot_bgcolor="white",
                      margin=dict(l=10, r=10, t=80, b=10),
                      legend=dict(orientation="h", y=-0.15, x=0.5, xanchor="center"))
    return fig
