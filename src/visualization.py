"""Plotly charts comparing unique skills, with counts in hover labels."""
from collections import Counter

import plotly.graph_objects as go

from .skill_extractor import CATEGORIES


def skill_chart(result, by_category=False):
    if by_category:
        found = Counter(CATEGORIES[s] for s in result.matched)
        missing = Counter(CATEGORIES[s] for s in result.missing)
        labels = sorted(found.keys() | missing.keys())
        counts = [[group[label] for label in labels] for group in (found, missing)]
    else:
        labels = ["Preferred", "Required"]
        counts = [[len(g[key]) for g in (result.preferred, result.required)] for key in ("matched", "missing")]
    chart = go.Figure()
    for values, name, color in zip(counts, ("Matched", "Not found"), ("#37c6a0", "#f6ae65")):
        chart.add_bar(
            y=labels, x=values, name=name, orientation="h", marker_color=color, width=0.46,
            text=[str(n) if n else "" for n in values], textposition="inside", insidetextanchor="middle",
            textfont=dict(color="#101827", size=14), hovertemplate=f"%{{y}} · {name} %{{x}}<extra></extra>",
        )
    chart.update_layout(
        barmode="stack", height=85 + 52 * len(labels), paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", margin=dict(t=8, b=15, l=0, r=8),
        font=dict(family="Segoe UI, sans-serif", size=13, color="#c5d3ed"),
        legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.12),
        xaxis=dict(visible=False, fixedrange=True), yaxis=dict(automargin=True, fixedrange=True),
    )
    return chart
