"""
dashboard/layouts/segments.py
-------------------------------
User Segments tab matching Image 2:
- Header: Title, Subtitle, Export Data, Re-Cluster green button
- Active Cluster Map scatter chart
- 4 Segment Cards Grid (Desk-Bound, Late-Night, Caregiver, Seasonal)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from dash import html, dcc
import plotly.graph_objects as go

PAPER_BG = "#161920"
PLOT_BG = "#161920"
TEXT_COLOR = "#F0F4FF"
GRID_COLOR = "rgba(255,255,255,0.05)"


def build_segments_layout(segments: list):
    """Build User Segments tab layout matching Image 2."""

    # Scatter plot for Active Cluster Map
    fig_map = go.Figure()

    # Care-Centric (Yellow)
    fig_map.add_trace(go.Scatter(
        x=["AFTERNOON"], y=[2000],
        mode="markers+text",
        name="CARE-CENTRIC",
        marker=dict(size=45, color="rgba(247,195,37,0.3)", line=dict(color="#F7C325", width=2)),
    ))
    fig_map.add_trace(go.Scatter(
        x=["AFTERNOON"], y=[2000],
        mode="markers",
        showlegend=False,
        marker=dict(size=12, color="#F7C325"),
    ))

    # High Velocity (Green)
    fig_map.add_trace(go.Scatter(
        x=["EVENING", "NIGHT"], y=[7500, 8500],
        mode="markers",
        name="HIGH VELOCITY",
        marker=dict(size=50, color="rgba(12,131,31,0.3)", line=dict(color="#2ECC71", width=2)),
    ))
    fig_map.add_trace(go.Scatter(
        x=["EVENING", "NIGHT"], y=[7500, 8500],
        mode="markers",
        showlegend=False,
        marker=dict(size=14, color="#2ECC71"),
    ))

    # Staple Hunters (Blue/Grey)
    fig_map.add_trace(go.Scatter(
        x=["MORNING", "MORNING"], y=[4000, 5500],
        mode="markers",
        name="STAPLE HUNTERS",
        marker=dict(size=40, color="rgba(56,189,248,0.3)", line=dict(color="#38BDF8", width=2)),
    ))

    fig_map.update_layout(
        paper_bgcolor=PAPER_BG, plot_bgcolor=PLOT_BG,
        margin=dict(l=40, r=40, t=30, b=40),
        height=260,
        legend=dict(orientation="h", x=0.65, y=1.1, font=dict(color="#94A3B8", size=10)),
        xaxis=dict(
            categoryorder="array",
            categoryarray=["MORNING", "AFTERNOON", "EVENING", "NIGHT"],
            tickfont=dict(color="#94A3B8", size=11),
            gridcolor=GRID_COLOR,
        ),
        yaxis=dict(
            tickmode="array",
            tickvals=[0, 1000, 5000, 10000],
            ticktext=["0", "1k", "5k", "10k+"],
            tickfont=dict(color="#94A3B8", size=11),
            gridcolor=GRID_COLOR,
        ),
    )

    return html.Div(className="animate-in", children=[
        # Page Header
        html.Div(className="page-title-row", children=[
            html.Div(children=[
                html.H1("User Segments", className="page-title"),
                html.P("Behavioral clustering based on real-time checkout patterns and cart velocity.", className="page-subtitle"),
            ]),

            # Top Right Action Buttons
            html.Div(style={"display": "flex", "gap": "10px"}, children=[
                html.Button("EXPORT DATA", className="btn-secondary"),
                html.Button("🔄 RE-CLUSTER", className="btn-primary-green"),
            ]),
        ]),

        # Active Cluster Map Section
        html.Div(className="dash-card", style={"marginTop": "20px"}, children=[
            html.Div(className="card-header-title", children=[
                html.Span("Active Cluster Map"),
            ]),
            dcc.Graph(figure=fig_map, config={"displayModeBar": False}),
        ]),

        # 4 Segment Cards Matrix
        html.Div(className="segments-cards-grid", style={"marginTop": "20px"}, children=[
            _segment_card(
                icon="💻",
                title="Desk-Bound",
                sub="9-to-5 Efficiency",
                size_pct="22%",
                basket="₹840.00",
                intent="11:30 AM",
                tags=["Quick Snacking", "RTD Beverages", "Workstation Fix"],
                quest="Deploy 'Workday Refuel' quest for energy drinks and healthy protein bars between 11 AM - 1 PM."
            ),
            _segment_card(
                icon="🌙",
                title="Late-Night",
                sub="Night Owls & Gamers",
                size_pct="18%",
                basket="₹1,120.00",
                intent="12:15 AM",
                tags=["Indulgence", "Cold Cuts", "Party Supplies"],
                quest="Incentivize 'Midnight Munchies' combo packs featuring soda, chips, and quick-frozen snacks."
            ),
            _segment_card(
                icon="🧑‍🍼",
                title="Caregiver",
                sub="Household Managers",
                size_pct="42%",
                basket="₹2,450.00",
                intent="08:00 AM",
                tags=["Dairy & Bread", "Hygiene", "Bulk Pantry"],
                quest="Launch 'Stock the Pantry' recurring quest for monthly recurring staples and personal care."
            ),
            _segment_card(
                icon="📅",
                title="Seasonal",
                sub="Occasion Driven",
                size_pct="12%",
                basket="₹3,800.00",
                intent="FESTIVAL",
                tags=["Gift Packs", "Gourmet", "Decor"],
                quest="Activate 'Festive Prep' quest line 7 days prior to local holidays for luxury gifting items."
            ),
        ]),
    ])


def _segment_card(icon, title, sub, size_pct, basket, intent, tags, quest):
    return html.Div(className="segment-card", children=[
        html.Div(className="segment-header", children=[
            html.Div(style={"display": "flex", "alignItems": "center", "gap": "10px"}, children=[
                html.Span(icon, style={"fontSize": "22px"}),
                html.Div(children=[
                    html.Div(title, className="segment-title"),
                    html.Div(sub, className="segment-sub"),
                ]),
            ]),
            html.Div(children=[
                html.Div(size_pct, className="segment-size-tag"),
                html.Div("SEGMENT SIZE", className="segment-size-lbl"),
            ]),
        ]),

        html.Div(className="segment-stats-box", children=[
            html.Div(className="seg-stat-cell", children=[
                html.Div("AVG BASKET SIZE", className="seg-stat-lbl"),
                html.Div(basket, className="seg-stat-val"),
            ]),
            html.Div(className="seg-stat-cell", children=[
                html.Div("PEAK INTENT", className="seg-stat-lbl"),
                html.Div(intent, className="seg-stat-val", style={"color": "#F0F4FF"}),
            ]),
        ]),

        html.Div(className="tags-row", children=[
            html.Span(t, className="tag-chip") for t in tags
        ]),

        html.Div(className="quest-box", children=[
            html.Div(className="quest-title", children=["⚡ QUEST RECOMMENDATION"]),
            html.Div(quest, className="quest-desc"),
        ]),
    ])
