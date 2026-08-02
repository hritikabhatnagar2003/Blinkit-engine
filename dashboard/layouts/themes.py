"""
dashboard/layouts/themes.py
------------------------------
Theme Explorer tab matching Image 3:
- Header: Title, Engine Live badge, Last sync badge, Sort & Category dropdowns
- Top Visuals: Topic Volume Distribution bar chart + Overall Sentiment Split donut chart
- Active Clusters & Detail Cards Grid (Instant Gratification, Premium Pantry, Wallet Efficiency, UI Fluidity)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from dash import html, dcc
import plotly.graph_objects as go

BLINKIT_GOLD = "#F7C325"
CARD_BG = "#161920"
PLOT_BG = "#161920"
PAPER_BG = "#161920"
TEXT_COLOR = "#F0F4FF"
GRID_COLOR = "rgba(255,255,255,0.05)"


def build_themes_layout(topics: list):
    """Build Theme Explorer tab matching Image 3."""

    # Bar chart for Topic Volume Distribution
    categories = ["SPEED", "SAFETY", "PRICING", "UX/UI", "FEATURES", "SUPPORT", "RETENTION"]
    volumes = [85, 45, 60, 80, 28, 50, 75]

    fig_bar = go.Figure(go.Bar(
        x=categories,
        y=volumes,
        marker_color=BLINKIT_GOLD,
        marker_line_width=0,
    ))
    fig_bar.update_layout(
        paper_bgcolor=PAPER_BG, plot_bgcolor=PLOT_BG,
        margin=dict(l=20, r=20, t=30, b=30),
        height=200,
        xaxis=dict(tickfont=dict(color="#94A3B8", size=10), gridcolor=GRID_COLOR, showgrid=False),
        yaxis=dict(showticklabels=False, gridcolor=GRID_COLOR, showgrid=False),
        bargap=0.4,
    )

    # Donut chart for Sentiment Split
    fig_donut = go.Figure(go.Pie(
        labels=["Positive", "Neutral", "Negative"],
        values=[49, 11, 5],
        hole=0.72,
        marker_colors=["#0C831F", "#F7C325", "#EF4444"],
        textinfo="none",
        showlegend=False,
    ))
    fig_donut.update_layout(
        paper_bgcolor=PAPER_BG, plot_bgcolor=PLOT_BG,
        margin=dict(l=0, r=0, t=10, b=10),
        height=180,
        annotations=[
            dict(text="<b>49%</b><br><span style='font-size:10px;color:#94A3B8;'>POSITIVE</span>", x=0.5, y=0.5, font_size=18, font_color="#FFFFFF", showarrow=False)
        ]
    )

    return html.Div(className="animate-in", children=[
        # Page Title Row
        html.Div(className="page-title-row", children=[
            html.Div(children=[
                html.H1("Theme Explorer", className="page-title"),
                html.Div(className="meta-pills-row", children=[
                    html.Div(className="meta-pill meta-pill-green", children=["🟢 ENGINE LIVE"]),
                    html.Div(className="meta-pill", children=["LAST SYNC: 2m AGO"]),
                ]),
            ]),
            # Right Dropdowns
            html.Div(style={"display": "flex", "gap": "10px"}, children=[
                dcc.Dropdown(
                    options=[{"label": "Sort: Prevalence", "value": "prevalence"}],
                    value="prevalence",
                    clearable=False,
                    className="dash-dropdown-custom",
                    style={"width": "160px", "fontSize": "12px"}
                ),
                dcc.Dropdown(
                    options=[{"label": "Category: All", "value": "all"}],
                    value="all",
                    clearable=False,
                    style={"width": "140px", "fontSize": "12px"}
                ),
            ]),
        ]),

        # Top Charts Row
        html.Div(style={"display": "grid", "gridTemplateColumns": "1.8fr 1fr", "gap": "20px", "marginTop": "20px"}, children=[
            # Left: Topic Volume Distribution
            html.Div(className="dash-card", children=[
                html.Div(className="card-header-title", children=["Topic Volume Distribution"]),
                dcc.Graph(figure=fig_bar, config={"displayModeBar": False}),
            ]),

            # Right: Overall Sentiment Split
            html.Div(className="dash-card", children=[
                html.Div(className="card-header-title", children=["Overall Sentiment Split"]),
                html.Div(style={"display": "flex", "alignItems": "center", "justifyContent": "space-around"}, children=[
                    dcc.Graph(figure=fig_donut, config={"displayModeBar": False}),
                    html.Div(style={"display": "flex", "flexDirection": "column", "gap": "8px", "fontSize": "11px"}, children=[
                        html.Div(children=[html.Span("49%", style={"color": "#2ECC71", "fontWeight": "800", "fontSize": "14px"}), html.Span(" POS", style={"color": "#94A3B8"})]),
                        html.Div(children=[html.Span("11%", style={"color": "#F7C325", "fontWeight": "800", "fontSize": "14px"}), html.Span(" NEU", style={"color": "#94A3B8"})]),
                        html.Div(children=[html.Span("5%", style={"color": "#EF4444", "fontWeight": "800", "fontSize": "14px"}), html.Span(" NEG", style={"color": "#94A3B8"})]),
                    ]),
                ]),
            ]),
        ]),

        # Section Subheader
        html.Div(style={"marginTop": "24px", "marginBottom": "12px", "fontSize": "12px", "fontWeight": "800", "letterSpacing": "0.08em", "color": "#94A3B8"}, children=[
            "ACTIVE CLUSTERS & DETAIL CARDS"
        ]),

        # 4 Clusters Grid Cards
        html.Div(style={"display": "grid", "gridTemplateColumns": "repeat(4, 1fr)", "gap": "16px"}, children=[
            _cluster_card("ID: CL-9021", "Instant Gratification", "High frequency users motivated by delivery speed and real-time tracking accuracy.", ["#10min_delivery", "#hyperlocal", "#tracking_lag"], "0.61", [
                "\"The app says 10 mins but usually takes 12. Still faster than anyone else in the sector.\"",
                "\"Live tracking is sometimes buggy near the complex entrance, but consistency is top notch.\""
            ]),
            _cluster_card("ID: CL-4402", "Premium Pantry", "Gourmet and Imported product affinity clusters focusing on organic labels.", ["#organic", "#imported", "#availability"], "0.51", [
                "\"Hard to find specific gluten-free brands elsewhere. Blinkit has them 80% of the time.\"",
                "\"Freshness of the avocados was surprising. Better than my local high-end grocery.\""
            ]),
            _cluster_card("ID: CL-1129", "Wallet Efficiency", "Price-sensitive segments prioritizing discounts, coupon codes, and bundle offers.", ["#discounts", "#promo_codes", "#membership"], "0.53", [
                "\"The 'Super Saver' bundles are the only reason I switched from the competitor.\"",
                "\"Wish the coupon application was more transparent at the final checkout stage.\""
            ]),
            _cluster_card("ID: CL-7754", "UI Fluidity", "Engagement patterns focusing on app navigation, cart management, and search UX.", ["#dark_mode", "#cart_ux", "#search_ai"], "0.42", [
                "\"The new category slider makes it so much faster to find essentials.\"",
                "\"Dark mode is finally consistent across all product detail screens.\""
            ]),
        ]),
    ])


def _cluster_card(cid, title, desc, tags, score, quotes):
    return html.Div(className="dash-card", style={"justifyContent": "space-between"}, children=[
        html.Div(children=[
            # Card Header
            html.Div(style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "marginBottom": "8px"}, children=[
                html.Span(cid, style={"fontSize": "11px", "color": "#64748B", "fontFamily": "monospace"}),
                html.Span("GOLD SEGMENT", style={"background": "#F7C325", "color": "#0B0E14", "fontSize": "9px", "fontWeight": "800", "padding": "2px 6px", "borderRadius": "3px"}),
            ]),
            html.Div(title, style={"fontFamily": "'Outfit', sans-serif", "fontSize": "17px", "fontWeight": "800", "color": "#F0F4FF", "marginBottom": "4px"}),
            html.Div(desc, style={"fontSize": "11.5px", "color": "#94A3B8", "lineHeight": "1.4", "marginBottom": "12px"}),

            # Tags Row
            html.Div(style={"display": "flex", "flexWrap": "wrap", "gap": "4px", "marginBottom": "16px"}, children=[
                html.Span(t, style={"background": "rgba(255,255,255,0.04)", "border": "1px solid rgba(255,255,255,0.07)", "borderRadius": "12px", "padding": "2px 8px", "fontSize": "10px", "color": "#94A3B8"})
                for t in tags
            ]),
        ]),

        # Score & Quotes
        html.Div(children=[
            html.Div(style={"display": "flex", "justifyContent": "space-between", "fontSize": "11px", "marginBottom": "4px"}, children=[
                html.Span("Prevalence Score", style={"color": "#64748B"}),
                html.Span(score, style={"fontWeight": "800", "color": "#F0F4FF"}),
            ]),
            html.Div(className="kpi-progress-bar", style={"marginBottom": "14px"}, children=[
                html.Div(className="kpi-progress-fill", style={"width": f"{float(score)*100}%"})
            ]),

            html.Div(style={"display": "flex", "flexDirection": "column", "gap": "8px"}, children=[
                html.Div(q, style={"background": "rgba(0,0,0,0.2)", "border": "1px solid rgba(255,255,255,0.04)", "borderRadius": "6px", "padding": "8px 10px", "fontSize": "11px", "fontStyle": "italic", "color": "#CBD5E1", "lineHeight": "1.3"})
                for q in quotes
            ]),
        ]),
    ])
