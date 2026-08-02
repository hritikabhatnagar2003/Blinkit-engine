"""
phase6_dashboard/layouts/segments.py
------------------------------------
User Segments tab for Phase 6 Dashboard.
Provides: Explorer vs Loyalist ratio, 6-archetype radar chart,
segment volume bar, sentiment comparison, and archetype profile cards.
"""

import json
from dash import html, dcc
import plotly.graph_objects as go

BLINKIT_GOLD = "#F7C325"
PAPER_BG = "#161920"
TEXT_COLOR = "#F0F4FF"

SEGMENT_COLORS = {
    "Category Loyalists": "#E74C3C",
    "Cautious Explorers": "#F39C12",
    "Adventurous Explorers": "#2ECC71",
    "Frustrated Disengagers": "#8E44AD",
    "Autopilot Shoppers": "#2980B9",
    "Feature Requesters": "#16A085",
}

SEGMENT_ICONS = {
    "Category Loyalists": "🔁",
    "Cautious Explorers": "🤔",
    "Adventurous Explorers": "🚀",
    "Frustrated Disengagers": "😤",
    "Autopilot Shoppers": "😴",
    "Feature Requesters": "💡",
}


def build_segments_layout(segments: list):
    if not segments:
        segments = _mock_segments()

    total = sum(s.get("review_count", 0) for s in segments)
    radar_fig = _make_radar(segments)
    bar_fig = _make_segment_bar(segments, total)
    sentiment_fig = _make_sentiment_comparison(segments)

    return html.Div(className="animate-in", children=[
        html.Div(className="page-header", children=[
            html.H2("Phase 6: User Behavioral Segments"),
            html.P("Six distinct behavioral archetypes driving category exploration dynamics."),
            html.Div(className="accent-line"),
        ]),

        html.Div(className="card", style={
            "background": "linear-gradient(135deg, rgba(247,195,37,0.08), rgba(46,204,113,0.05))",
            "border": "1px solid rgba(247,195,37,0.2)",
            "marginBottom": "20px",
        }, children=[
            html.Div(style={"display": "flex", "alignItems": "center", "gap": "32px"}, children=[
                html.Div(children=[
                    html.Div("🧭", style={"fontSize": "32px", "marginBottom": "8px"}),
                    html.Div("Explorer vs. Loyalist Ratio", style={"fontSize": "13px", "fontWeight": "700", "color": TEXT_COLOR}),
                    html.Div("Key driver of monthly active customer conversion", style={"fontSize": "11px", "color": "#8B92A8"}),
                ]),
                html.Div(style={"flex": "1"}, children=[
                    _explorer_ratio_bar(segments, total),
                ]),
                html.Div(style={"textAlign": "right"}, children=[
                    html.Div(_get_explorer_pct(segments, total), style={"fontSize": "36px", "fontWeight": "800", "color": "#2ECC71"}),
                    html.Div("Explorer %", style={"fontSize": "11px", "color": "#8B92A8"}),
                ]),
            ])
        ]),

        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr 1fr", "gap": "16px", "marginBottom": "20px"}, children=[
            html.Div(className="card", children=[
                html.Div(className="card-title", style={"marginBottom": "16px"}, children=["🕷️ Behavior Radar"]),
                dcc.Graph(figure=radar_fig, config={"displayModeBar": False}),
            ]),
            html.Div(className="card", children=[
                html.Div(className="card-title", style={"marginBottom": "16px"}, children=["📊 Segment Volume"]),
                dcc.Graph(figure=bar_fig, config={"displayModeBar": False}),
            ]),
            html.Div(className="card", children=[
                html.Div(className="card-title", style={"marginBottom": "16px"}, children=["😊 Sentiment by Archetype"]),
                dcc.Graph(figure=sentiment_fig, config={"displayModeBar": False}),
            ]),
        ]),

        html.Div(
            style={"display": "grid", "gridTemplateColumns": "repeat(3, 1fr)", "gap": "14px"},
            children=[_segment_profile_card(s) for s in segments]
        ),
    ])


def _get_explorer_pct(segments, total):
    explorer_count = sum(
        s.get("review_count", 0) for s in segments
        if "Explor" in s.get("segment_name", "") or "Adventurous" in s.get("segment_name", "")
    )
    return f"{explorer_count / max(total, 1) * 100:.0f}%"


def _explorer_ratio_bar(segments, total):
    explorer_pct = sum(
        s.get("review_count", 0) for s in segments
        if "Explor" in s.get("segment_name", "")
    ) / max(total, 1) * 100

    loyalist_pct = sum(
        s.get("review_count", 0) for s in segments
        if "Loyalist" in s.get("segment_name", "") or "Autopilot" in s.get("segment_name", "")
    ) / max(total, 1) * 100

    other_pct = max(0, 100 - explorer_pct - loyalist_pct)

    return html.Div(children=[
        html.Div(style={"display": "flex", "height": "28px", "borderRadius": "14px", "overflow": "hidden", "width": "100%"}, children=[
            html.Div(style={"width": f"{explorer_pct:.1f}%", "background": "#2ECC71", "display": "flex", "alignItems": "center", "justifyContent": "center", "fontSize": "11px", "fontWeight": "700", "color": "#0D0F14"}),
            html.Div(style={"width": f"{other_pct:.1f}%", "background": "#F39C12", "display": "flex", "alignItems": "center", "justifyContent": "center", "fontSize": "11px", "fontWeight": "700", "color": "#0D0F14"}),
            html.Div(style={"width": f"{loyalist_pct:.1f}%", "background": "#E74C3C", "display": "flex", "alignItems": "center", "justifyContent": "center", "fontSize": "11px", "fontWeight": "700", "color": "white"}),
        ]),
        html.Div(style={"display": "flex", "gap": "16px", "marginTop": "8px", "fontSize": "11px", "color": "#8B92A8"}, children=[
            html.Span(f"🟢 Explorers {explorer_pct:.0f}%"),
            html.Span(f"🟡 Others {other_pct:.0f}%"),
            html.Span(f"🔴 Loyalists {loyalist_pct:.0f}%"),
        ])
    ])


def hex_to_rgba(hex_str: str, alpha: float = 0.07) -> str:
    """Convert hex color string to rgba(r,g,b,a)."""
    hex_clean = hex_str.lstrip("#")
    if len(hex_clean) == 6:
        r = int(hex_clean[0:2], 16)
        g = int(hex_clean[2:4], 16)
        b = int(hex_clean[4:6], 16)
        return f"rgba({r},{g},{b},{alpha})"
    return "rgba(247,195,37,0.07)"


def _make_radar(segments):
    dimensions = ["Discovery\nOpenness", "Trust\nLevel", "Habit\nStrength", "Info\nSeeking", "Frustration\nLevel", "Exploration\nFrequency"]

    RADAR_VALUES = {
        "Category Loyalists": [2, 4, 9, 3, 3, 1],
        "Cautious Explorers": [5, 2, 5, 8, 4, 4],
        "Adventurous Explorers": [9, 7, 2, 6, 2, 9],
        "Frustrated Disengagers": [3, 2, 6, 4, 9, 2],
        "Autopilot Shoppers": [3, 5, 8, 2, 3, 2],
        "Feature Requesters": [6, 5, 4, 9, 5, 6],
    }

    fig = go.Figure()
    for seg in segments[:4]:
        name = seg.get("segment_name", "")
        values = RADAR_VALUES.get(name, [5, 5, 5, 5, 5, 5])
        color = SEGMENT_COLORS.get(name, BLINKIT_GOLD)
        fig.add_trace(go.Scatterpolar(
            r=values + [values[0]],
            theta=dimensions + [dimensions[0]],
            fill="toself",
            name=name[:16],
            line_color=color,
            fillcolor=hex_to_rgba(color, 0.08),
            opacity=0.9,
        ))

    fig.update_layout(
        polar=dict(
            bgcolor=PAPER_BG,
            radialaxis=dict(visible=True, range=[0, 10], tickfont=dict(color=TEXT_COLOR, size=8)),
            angularaxis=dict(tickfont=dict(color=TEXT_COLOR, size=10)),
        ),
        paper_bgcolor=PAPER_BG,
        height=300,
        margin=dict(l=30, r=30, t=10, b=10),
        legend=dict(font=dict(color=TEXT_COLOR, size=10)),
        showlegend=True,
    )
    return fig


def _make_segment_bar(segments, total):
    names = [s.get("segment_name", "?")[:16] for s in segments]
    counts = [s.get("review_count", 0) for s in segments]
    colors = [SEGMENT_COLORS.get(s.get("segment_name"), BLINKIT_GOLD) for s in segments]
    pcts = [f"{c / max(total, 1) * 100:.0f}%" for c in counts]

    fig = go.Figure(go.Bar(
        x=names, y=counts,
        marker_color=colors,
        text=pcts, textposition="outside",
        textfont=dict(color=TEXT_COLOR, size=11),
    ))
    fig.update_layout(
        paper_bgcolor=PAPER_BG, plot_bgcolor=PAPER_BG,
        height=260,
        margin=dict(l=5, r=5, t=5, b=70),
        xaxis=dict(tickfont=dict(color=TEXT_COLOR, size=9), tickangle=-25),
        yaxis=dict(tickfont=dict(color=TEXT_COLOR), gridcolor="rgba(255,255,255,0.05)"),
        bargap=0.3,
    )
    return fig


def _make_sentiment_comparison(segments):
    names = [s.get("segment_name", "?")[:16] for s in segments]
    sentiments = [s.get("avg_sentiment", 0) for s in segments]
    colors = ["#2ECC71" if s > 0 else "#E74C3C" for s in sentiments]

    fig = go.Figure(go.Bar(
        x=names, y=sentiments,
        marker_color=colors,
        text=[f"{s:+.2f}" for s in sentiments],
        textposition="outside",
        textfont=dict(color=TEXT_COLOR, size=11),
    ))
    fig.add_hline(y=0, line_width=1, line_color="rgba(255,255,255,0.2)")
    fig.update_layout(
        paper_bgcolor=PAPER_BG, plot_bgcolor=PAPER_BG,
        height=260,
        margin=dict(l=5, r=5, t=5, b=70),
        xaxis=dict(tickfont=dict(color=TEXT_COLOR, size=9), tickangle=-25),
        yaxis=dict(tickfont=dict(color=TEXT_COLOR), gridcolor="rgba(255,255,255,0.05)", range=[-1.1, 1.1]),
        bargap=0.3,
    )
    return fig


import ast

def _clean_list_items(val):
    if not val:
        return []
    curr = val
    for _ in range(3):
        if isinstance(curr, str):
            curr = curr.strip()
            try:
                curr = json.loads(curr)
            except Exception:
                try:
                    curr = ast.literal_eval(curr)
                except Exception:
                    break
        else:
            break

    if isinstance(curr, list):
        items = curr
    elif isinstance(curr, str):
        items = [x.strip(" '\"[]()") for x in curr.split(",") if x.strip()]
    else:
        items = []

    clean = []
    for x in items:
        if isinstance(x, str):
            s = x.strip(" '\"[]()\\")
            if len(s) >= 2 and any(c.isalpha() for c in s) and s not in ["[", "]", "\"", "'"]:
                clean.append(s)
    return clean


def _segment_profile_card(segment):
    name = segment.get("segment_name", "Unknown")
    color = SEGMENT_COLORS.get(name, BLINKIT_GOLD)
    icon = SEGMENT_ICONS.get(name, "👤")
    count = segment.get("review_count", 0)
    desc = segment.get("description", "")
    sentiment = segment.get("avg_sentiment", 0)

    keywords = _clean_list_items(segment.get("defining_keywords", []))
    quotes = _clean_list_items(segment.get("example_quotes", []))

    is_high_potential = name in ["Cautious Explorers", "Feature Requesters", "Autopilot Shoppers"]

    return html.Div(style={
        "background": "#161920",
        "border": f"1px solid {'rgba(247,195,37,0.3)' if is_high_potential else 'rgba(255,255,255,0.07)'}",
        "borderTop": f"3px solid {color}",
        "borderRadius": "12px",
        "padding": "18px",
    }, children=[
        html.Div(style={"display": "flex", "alignItems": "center", "gap": "10px", "marginBottom": "10px"}, children=[
            html.Span(icon, style={"fontSize": "22px"}),
            html.Div(children=[
                html.Div(name, style={"fontSize": "13px", "fontWeight": "700", "color": TEXT_COLOR}),
                html.Div(f"{count} reviews", style={"fontSize": "11px", "color": "#8B92A8"}),
            ]),
            html.Div(style={"marginLeft": "auto"}, children=[
                html.Span(f"{'▲' if sentiment >= 0 else '▼'} {abs(sentiment):.2f}", style={
                    "fontSize": "12px",
                    "fontWeight": "700",
                    "color": "#2ECC71" if sentiment >= 0 else "#E74C3C",
                }),
            ]),
        ]),

        html.Div(
            style={"background": "rgba(247,195,37,0.1)", "borderRadius": "4px", "padding": "3px 8px",
                   "fontSize": "10px", "fontWeight": "700", "color": BLINKIT_GOLD, "display": "inline-block", "marginBottom": "8px"},
            children=["⭐ HIGH CONVERSION TARGET"]
        ) if is_high_potential else html.Div(),

        html.P(desc[:120] + "..." if len(desc) > 120 else desc,
               style={"fontSize": "11.5px", "color": "#8B92A8", "lineHeight": "1.6", "marginBottom": "10px"}),

        html.Div(children=[
            html.Span(kw, className="topic-chip") for kw in keywords[:5]
        ], style={"marginBottom": "10px"}) if keywords else html.Div(),

        html.Div(
            f'"{quotes[0][:140]}..."' if quotes and len(quotes[0]) > 140 else f'"{quotes[0]}"' if quotes else "",
            className="quote-chip",
        ) if quotes else html.Div(),
    ])


def _mock_segments():
    return [
        {"segment_name": "Category Loyalists", "description": "Users who exclusively buy from 1-2 familiar categories every week.", "review_count": 350, "avg_sentiment": 0.12, "defining_keywords": ["always", "same", "routine"], "example_quotes": ["I always order the same groceries."]},
        {"segment_name": "Cautious Explorers", "description": "Users who want to explore new categories but are held back by trust deficit.", "review_count": 200, "avg_sentiment": -0.15, "defining_keywords": ["hesitate", "trust", "reviews"], "example_quotes": ["Scared to order non-food items."]},
        {"segment_name": "Adventurous Explorers", "description": "Power users who actively seek new categories and products.", "review_count": 150, "avg_sentiment": 0.71, "defining_keywords": ["exploring", "trying", "curious"], "example_quotes": ["Love discovering new things!"]},
        {"segment_name": "Frustrated Disengagers", "description": "Users experiencing friction in discovery or quality.", "review_count": 200, "avg_sentiment": -0.62, "defining_keywords": ["frustrated", "bad", "issue"], "example_quotes": ["Search is broken."]},
        {"segment_name": "Autopilot Shoppers", "description": "Users who shop on autopilot — reordering the same cart without thinking.", "review_count": 300, "avg_sentiment": 0.05, "defining_keywords": ["autopilot", "reorder"], "example_quotes": ["Same cart every week."]},
        {"segment_name": "Feature Requesters", "description": "Users actively articulating what Blinkit should build.", "review_count": 100, "avg_sentiment": -0.08, "defining_keywords": ["wish", "want", "need"], "example_quotes": ["Wish blinkit had recipe bundles."]},
    ]
