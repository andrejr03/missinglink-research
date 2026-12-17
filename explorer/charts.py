"""Shared figures, wording and provenance for the exploratory results. Every number comes from the verified release."""
from html import escape

import plotly.graph_objects as go
import streamlit as st

from components import INK, plot, status, table

# One fixed colour and marker for each training condition (checked for colour-vision separation on this background).
CONDITIONS = {
    "reversed": ("Reversed", "#7d4aa8", "triangle-up"),
    "balanced": ("Balanced", "#2f6db3", "circle"),
    "partial": ("Partial", "#b8860b", "diamond"),
    "aligned": ("Aligned", "#b03a2e", "square"),
}
MODEL, TEXT_ONLY, REFERENCE = "#2f6db3", "#d4551a", "#415d69"
# Edits have their own colours, so that a line is never mistaken for a training condition.
EDIT_MARKS = {"KE/K0": ("#00805a", "square"), "KE/KW": ("#7d4aa8", "circle"), "KE/KR": ("#c2185b", "diamond")}
EDITS = {
    "KE/K0": ("Whole edit", "Filler instruction replaced by a new price fact"),
    "KE/KW": ("Price vs weight", "Two tokens differ"),
    "KE/KR": ("New vs restated", "One token differs"),
}
GRID = "#e2ece9"


def num(value, places=3, *, signed=False):
    """Fixed decimals with a true minus sign and no negative zero."""
    text = f"{round(value, places) + 0.0:{'+' if signed else ''}.{places}f}"
    return text.replace("-", "−")


def pct(value, places=0):
    return f"{100 * value:.{places}f} %"


def interval(row, places=3):
    if row["low"] is None:
        return "no interval computed"
    return f"95 % interval {num(row['low'], places)} to {num(row['high'], places)}"


def mean_shift(pair):
    return (pair["determinate"]["value"] + pair["indeterminate"]["value"]) / 2


def condition_label(release, name):
    return f"{CONDITIONS[name][0]}, {release.study_a['families']['F1']['conditions'][name]['agreement']} %"


def has_results(release):
    """Withhold a page when the evidence did not verify."""
    if release.ok:
        return True
    status(release.verification, f"{release.reason.rstrip('.')}. No exploratory result is shown.")
    st.write("The release files and their digests must match before any value appears. "
             "Teaching examples do not depend on them and remain available.")
    return False


def exploratory(detail="", *, post_hoc=False):
    if post_hoc:
        status("POST_HOC", f"Specified after results were known. {detail}".strip())
    else:
        status("EXPLORATORY", f"Planned before the run, not confirmatory and not peer reviewed. {detail}".strip())


def define(release, *keys):
    with st.expander("What these measures mean"):
        for key in keys:
            entry = release.definition(key)
            symbol = f" · {entry['symbol']}" if "symbol" in entry else ""
            st.markdown(f"**{entry['name']}{symbol}** ({entry['unit']})")
            st.write(entry["plain"])
            st.caption(f"Exact definition · {entry['formal']}")


def evidence(release, rows, *, scope):
    """Scope line plus a table that traces each displayed estimate to its file and record."""
    st.caption(scope)
    with st.expander("Values and evidence trail"):
        table([{"Quantity": label, "Value": num(row["value"], 4),
                "95 % interval": f"{num(row['low'], 4)} to {num(row['high'], 4)}" if row.get("low") is not None else "Not computed",
                "Problem bases": str(row.get("bases", "—")), "Panels": str(row.get("panels") or "—"),
                "Status": row.get("status", "planned, exploratory"), "Record": row["path"]} for label, row in rows])
        for path in dict.fromkeys(row["source"] for _, row in rows):
            st.caption(f"Source · {path} · SHA-256 {release.manifest['sources'][path]}")


def dot_interval(rows, *, key, title, limits, reference=None, places=3, ticks=None, percent=False, height=None):
    """One row per estimate: marker, 95 % interval where computed, and the value written beside it.

    rows hold label, value, low, high, color, symbol and an optional hover note."""
    fig = go.Figure()
    span = limits[1] - limits[0]
    show = (lambda v: pct(v, 0)) if percent else (lambda v: num(v, places))
    for row in rows:
        low, high = row.get("low"), row.get("high")
        bounds = None if low is None else dict(type="data", symmetric=False, array=[high - row["value"]],
                                                arrayminus=[row["value"] - low], thickness=2, width=0, color=row["color"])
        range_text = "no interval computed" if low is None else f"95 % interval {show(low)} to {show(high)}"
        fig.add_scatter(x=[row["value"]], y=[row["label"]], mode="markers", error_x=bounds, name=row["label"],
                        marker=dict(color=row["color"], symbol=row["symbol"], size=12,
                                    line=dict(color="#f7faf9", width=1.5)), cliponaxis=False, showlegend=False,
                        hovertemplate=f"{row['label']}<br>{show(row['value'])}<br>{range_text}"
                                      f"{'<br>' + row['note'] if row.get('note') else ''}<extra></extra>")
        edge = max(row["value"], high if high is not None else row["value"])
        left = edge > limits[0] + .8 * span
        if reference and not left:  # keep the written value clear of the reference line
            left = edge < reference[0] < edge + .13 * span and row["value"] > limits[0] + .2 * span
        start = min(row["value"], low if low is not None else row["value"]) if left else edge
        fig.add_annotation(x=start, y=row["label"], text=show(row["value"]), showarrow=False, font=dict(size=13, color=INK), bgcolor="#f7faf9", borderpad=0,
                           xanchor="right" if left else "left", xshift=-12 if left else 12)
    if reference:
        value, label = reference
        fig.add_vline(x=value, line=dict(color=REFERENCE, width=1.5, dash="6px,4px"), layer="below")
        fig.add_annotation(x=value, y=1, yref="paper", yanchor="bottom", text=label, showarrow=False,
                           font=dict(size=12, color=REFERENCE),
                           xanchor="left" if value < limits[0] + .15 * span else
                                   "right" if value > limits[1] - .15 * span else "center")
    fig.update_yaxes(autorange="reversed", gridcolor=GRID, fixedrange=True, categoryorder="array",
                     categoryarray=[row["label"] for row in rows])
    fig.update_xaxes(title=title, range=limits, gridcolor=GRID, zeroline=False, fixedrange=True, tickvals=ticks,
                     tickformat=".0%" if percent else None)
    plot(fig, key=key, height=height or 118 + 46 * len(rows), hovermode="closest")


def profile(series, *, key, title, limits, x, x_title, reference=None, highlight=None, height=360):
    """Measured points joined by thin lines. series holds (name, color, symbol, rows)."""
    fig = go.Figure()
    if highlight is not None:
        fig.add_vrect(x0=highlight - 1.1, x1=highlight + 1.1, fillcolor="#d9ebe5", line_width=0, layer="below")
    if reference:
        fig.add_hline(y=reference[0], line=dict(color=REFERENCE, width=1.5, dash="6px,4px"), layer="below")
        fig.add_annotation(x=0, xref="paper", y=reference[0], text=reference[1], showarrow=False, xanchor="left",
                           yanchor="bottom", font=dict(size=12, color=REFERENCE))
    for name, color, symbol, rows in series:
        fig.add_scatter(x=x, y=[r["value"] for r in rows], name=name, mode="lines+markers", cliponaxis=False,
                        line=dict(color=color, width=2), marker=dict(color=color, symbol=symbol, size=9),
                        error_y=dict(type="data", symmetric=False, array=[r["high"] - r["value"] for r in rows],
                                     arrayminus=[r["value"] - r["low"] for r in rows], thickness=1.5, width=0, color=color),
                        customdata=[[num(r["value"]), interval(r)] for r in rows],
                        hovertemplate="Layer %{x}<br>%{customdata[0]}<br>%{customdata[1]}<extra>%{fullData.name}</extra>")
    fig.update_xaxes(title=x_title, tickvals=x, gridcolor=GRID, fixedrange=True)
    fig.update_yaxes(title=title, range=limits, gridcolor=GRID, zeroline=False, fixedrange=True)
    plot(fig, key=key, height=height, hovermode="closest")


def prose(rows):
    """A table of sentences. Cells wrap, and on a narrow screen each row becomes a labelled block."""
    names = list(rows[0])
    head = "".join(f'<th scope="col">{escape(n)}</th>' for n in names)
    body = "".join("<tr>" + "".join(f'<td data-label="{escape(n)}">{escape(row[n])}</td>' for n in names) + "</tr>" for row in rows)
    st.html(f'<table class="ml-prose"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')


def facts(rows):
    """A plain strip of labelled figures."""
    st.html('<dl class="ml-facts">' + "".join(
        f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>" for label, value in rows) + "</dl>")


def checks(rows):
    """Separate verdicts, each with a word and a sign so that colour is never the only cue."""
    st.html('<ul class="ml-checks">' + "".join(
        f'<li class="{"pass" if ok else "fail"}"><span aria-hidden="true">{"✓" if ok else "✗"}</span>'
        f"<strong>{escape(label)}</strong> {escape(detail)}</li>" for label, ok, detail in rows) + "</ul>")
