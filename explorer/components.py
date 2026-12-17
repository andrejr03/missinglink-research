"""Shared visual treatments."""
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

ASSETS = Path(__file__).parent / "assets"
INK = "#142d3a"
TEAL = "#00635e"
RUST = "#9c4527"
BLUE = "#385d94"
PALETTE = (TEAL, BLUE, RUST, "#765687", "#546875")


def header(kicker, title, deck):
    st.html(f'<span class="ml-kicker">{escape(kicker)}</span>')
    st.title(title)
    st.html(f'<p class="ml-deck">{escape(deck)}</p>')


def status(state, detail):
    st.html(f'<div class="ml-status {escape(state.lower())}" role="status">'
            f'<strong>{escape(state.replace("_", " "))}</strong> {escape(detail)}</div>')


def table(rows, *, column_config=None):
    if rows:
        frame = pd.DataFrame(rows)
        for column in frame:
            values = frame[column].dropna()
            if len({type(v) for v in values}) > 1:
                frame[column] = frame[column].astype("string")
        st.dataframe(frame, hide_index=True, width="stretch", column_config=column_config)
    else:
        status("UNAVAILABLE", "No records for this selection.")


def illustration(name, alt):
    st.image(str(ASSETS / f"{name}.svg"), caption=alt, width="stretch")


def plot(fig, *, key, height=340, **kwargs):
    has_legend = len([trace for trace in fig.data if trace.showlegend is not False]) > 1
    fig.update_layout(height=height, margin=dict(l=16, r=20, t=55 if has_legend else 24, b=40),
                      font_color=INK, legend=dict(orientation="h", x=0, y=1.04, yanchor="bottom"),
                      paper_bgcolor="#f7faf9", plot_bgcolor="#f7faf9", **kwargs)
    fig.update_xaxes(automargin=True, title_standoff=14)
    fig.update_yaxes(automargin=True, title_standoff=14)
    st.plotly_chart(fig, key=key, width="stretch", config={"displayModeBar": False})
