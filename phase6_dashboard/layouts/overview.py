"""
phase6_dashboard/layouts/overview.py
------------------------------------
Executive Overview tab matching the Google Stitch UI dashboard screenshot 1:1.
"""

from dash import html, dcc
import plotly.graph_objects as go

BLINKIT_GOLD = "#F7C325"
PAPER_BG = "#141722"
TEXT_COLOR = "#EEF2FC"
GRID_COLOR = "rgba(255,255,255,0.05)"


def make_sentiment_donut():
    fig = go.Figure(go.Pie(
        labels=["POS", "NEG", "NEU"],
        values=[25, 40, 35],
        hole=0.72,
        marker_colors=["#2ECC71", "#E74C3C", "#414756"],
        textinfo="none",
        showlegend=False,
    ))
    fig.update_layout(
        paper_bgcolor=PAPER_BG, plot_bgcolor=PAPER_BG,
        margin=dict(l=10, r=10, t=10, b=10),
        height=190,
        annotations=[dict(
            text="<b style='font-size:22px;color:#FFFFFF;'>1.6k</b><br><span style='font-size:9px;color:#8E97AB;font-weight:700;'>REVIEWS</span>",
            x=0.5, y=0.5,
            showarrow=False
        )],
    )
    return fig


def make_volume_velocity_bar():
    bars = [180, 240, 290, 680, 380, 420, 310]
    colors = ["#2E2A1C", "#2E2A1C", "#2E2A1C", BLINKIT_GOLD, "#2E2A1C", "#2E2A1C", "#2E2A1C"]

    fig = go.Figure(go.Bar(
        x=["", "", "", "", "", "", ""],
        y=bars,
        marker_color=colors,
        marker_line_width=0,
        showlegend=False,
    ))
    fig.update_layout(
        paper_bgcolor=PAPER_BG, plot_bgcolor=PAPER_BG,
        margin=dict(l=10, r=10, t=10, b=20),
        height=190,
        xaxis=dict(showgrid=False, showticklabels=False),
        yaxis=dict(showgrid=True, gridcolor=GRID_COLOR, tickfont=dict(color="#8E97AB", size=9)),
        bargap=0.35,
    )
    return fig


def build_overview_layout(stats: dict, insights: list, segments: list):
    # Top Header Bar
    top_header = html.Div(className="top-header-bar", children=[
        html.Div(className="header-status-left", children=[
            html.Span("System Health: ", style={"color": "#8E97AB"}),
            html.Span("Stable", className="status-indicator"),
            html.Span("|", style={"color": "#1F2330", "margin": "0 6px"}),
            html.Span("Last Update: 2m ago", style={"color": "#8E97AB"}),
        ]),
        html.Div(className="header-actions-right", children=[
            html.Span("🔔", style={"fontSize": "15px", "color": "#8E97AB", "cursor": "pointer"}),
            html.Button([html.Span("✨"), "Generate Insight"], className="btn-generate-insight"),
            html.Div("👤", className="user-avatar"),
        ]),
    ])

    # Hero Banner Card
    hero_card = html.Div(className="hero-card", children=[
        html.Div("Increase MACs Purchasing From >= 1 New Category Every Month", className="hero-title"),
        html.Div("Drive incremental growth by disrupting autopilot shopping behaviors through AI-driven cross-category discovery and habit loop intervention.", className="hero-subtitle"),
    ])

    # 5 Stat Cards Row
    stat_cards = html.Div(className="stat-grid-5", children=[
        _stat_card("FEEDBACK ANALYZED", "1,680", "↗ 12%", "green"),
        _stat_card("EXPLORER RATIO", "28%", "Target 35%", "muted"),
        _stat_card("AUTOPILOT SHOPPERS", "35%", "↗ 4%", "red"),
        _stat_card("STRATEGIC AREAS", "8/8", "Active", "green"),
        _stat_card("QUALITY GATES", "100%", "✔ Verified", "gold"),
    ])

    # Middle Charts Row
    sentiment_fig = make_sentiment_donut()
    velocity_fig = make_volume_velocity_bar()

    charts_row = html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1.35fr", "gap": "14px", "marginBottom": "20px"}, children=[
        html.Div(className="card-box", children=[
            html.Div(className="card-box-header", children=[
                html.Div("Sentiment Split", className="card-box-title"),
            ]),
            dcc.Graph(figure=sentiment_fig, config={"displayModeBar": False}),
            html.Div(style={"display": "flex", "justifyContent": "space-around", "marginTop": "6px", "fontSize": "10.5px", "fontWeight": "700"}, children=[
                html.Div([html.Span("POS ", style={"color": "#8E97AB"}), html.Span("25%", className="badge-green")]),
                html.Div([html.Span("NEG ", style={"color": "#8E97AB"}), html.Span("40%", className="badge-red")]),
                html.Div([html.Span("NEU ", style={"color": "#8E97AB"}), html.Span("35%", className="badge-muted")]),
            ]),
        ]),

        html.Div(className="card-box", children=[
            html.Div(className="card-box-header", children=[
                html.Div("Review Volume & Velocity", className="card-box-title"),
                html.Div(className="toggle-group", children=[
                    html.Div("WEEKLY", className="toggle-btn"),
                    html.Div("MONTHLY", className="toggle-btn active"),
                ]),
            ]),
            dcc.Graph(figure=velocity_fig, config={"displayModeBar": False}),
        ]),
    ])

    # Bottom 4 Growth Pillars Row
    pillars_row = html.Div(className="pillars-grid-4", children=[
        _pillar_card("DISRUPT AUTOPILOT", "Breaking rigid habit loops with unexpected..."),
        _pillar_card("ELIMINATE BARRIERS", "Fixing quality friction points that stall first-..."),
        _pillar_card("PROVIDE RICH INFO", "Building trust via detailed transparent..."),
        _pillar_card("PERSONALIZED DISCOVERY", "Matching niche..."),
    ])

    # Bottom Telemetry Bar
    bottom_telemetry = html.Div(className="bottom-telemetry-bar", children=[
        html.Span(className="telemetry-dot"),
        html.Span("Live Engine Telemetry: "),
        html.Span("Optimized", style={"color": BLINKIT_GOLD, "fontWeight": "700"}),
        html.Span("|", style={"color": "#1F2330", "margin": "0 4px"}),
        html.Span("Tokens/sec: 1,428", style={"fontFamily": "JetBrains Mono", "fontSize": "10.5px"}),
    ])

    return html.Div(className="animate-in", children=[
        top_header,
        hero_card,
        stat_cards,
        charts_row,
        pillars_row,
        bottom_telemetry,
    ])


def _stat_card(label, value, badge_text, badge_color_cls):
    return html.Div(className="stat-card", children=[
        html.Div(label, className="stat-card-label"),
        html.Div(className="stat-card-body", children=[
            html.Div(value, className="stat-card-val"),
            html.Div(badge_text, className=f"badge-{badge_color_cls}"),
        ]),
    ])


def _pillar_card(title, desc):
    return html.Div(className="pillar-card", children=[
        html.Div(title, className="pillar-title"),
        html.Div(desc, className="pillar-desc"),
    ])
