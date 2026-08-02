"""
dashboard/layouts/validation.py
----------------------------------
System Validation tab matching Image 5:
- Header: System Validation title, System Live pill, Refreshed 2m ago
- 3 Top Score Cards (Coherence Score 0.68, Sentiment F1 91.4%, Silhouette Score 0.42)
- Data Integrity Table (Null Checks, Deduplication, SHA-256 Hashing, DB Latency)
- Model Performance Curves (Training vs Validation)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from dash import html, dcc
import plotly.graph_objects as go

PAPER_BG = "#161920"
PLOT_BG = "#161920"
GRID_COLOR = "rgba(255,255,255,0.05)"


def build_validation_layout(validation: list):
    """Build System Validation tab layout matching Image 5."""

    # Model Performance Curves Chart
    epochs = list(range(1, 11))
    training_loss = [0.08, 0.05, 0.035, 0.025, 0.02, 0.015, 0.012, 0.008, 0.005, 0.004]
    val_loss = [0.09, 0.06, 0.04, 0.03, 0.022, 0.018, 0.014, 0.01, 0.007, 0.005]

    fig_curves = go.Figure()
    fig_curves.add_trace(go.Scatter(
        x=epochs, y=training_loss,
        mode="lines", name="TRAINING",
        line=dict(color="#F7C325", width=2.5, shape="spline"),
    ))
    fig_curves.add_trace(go.Scatter(
        x=epochs, y=val_loss,
        mode="lines", name="VALIDATION",
        line=dict(color="#2ECC71", width=2.5, shape="spline"),
    ))
    fig_curves.update_layout(
        paper_bgcolor=PAPER_BG, plot_bgcolor=PLOT_BG,
        margin=dict(l=20, r=20, t=20, b=20),
        height=220,
        legend=dict(orientation="h", x=0.6, y=1.1, font=dict(color="#94A3B8", size=10)),
        xaxis=dict(showgrid=True, gridcolor=GRID_COLOR, showticklabels=False),
        yaxis=dict(showgrid=True, gridcolor=GRID_COLOR, showticklabels=False),
    )

    return html.Div(className="animate-in", children=[
        # Page Header
        html.Div(className="page-title-row", children=[
            html.Div(children=[
                html.H1("System Validation", className="page-title"),
                html.P("Real-time health telemetry and integrity diagnostics.", className="page-subtitle"),
            ]),

            html.Div(className="meta-pills-row", children=[
                html.Div(className="meta-pill meta-pill-green", children=["🟢 SYSTEM LIVE"]),
                html.Div(className="meta-pill", children=["Refreshed 2m ago"]),
            ]),
        ]),

        # 3 Top KPI Cards Row
        html.Div(className="metrics-kpi-grid", style={"gridTemplateColumns": "repeat(3, 1fr)", "marginTop": "20px"}, children=[
            # Card 1: Coherence Score
            html.Div(className="kpi-card", children=[
                html.Div(className="kpi-label", children=[
                    "COHERENCE SCORE",
                    html.Span("⚙️", style={"color": "#F7C325"})
                ]),
                html.Div(className="kpi-value-row", children=[
                    html.Div("0.68", className="kpi-value"),
                    html.Span("+2.4%", className="kpi-badge"),
                ]),
                html.Div(className="kpi-progress-bar", children=[
                    html.Div(className="kpi-progress-fill", style={"width": "68%"})
                ]),
            ]),

            # Card 2: Sentiment F1
            html.Div(className="kpi-card", children=[
                html.Div(className="kpi-label", children=[
                    "SENTIMENT F1",
                    html.Span("📊", style={"color": "#2ECC71"})
                ]),
                html.Div(className="kpi-value-row", children=[
                    html.Div("91.4%", className="kpi-value"),
                    html.Span("OPTIMAL", style={"fontSize": "11px", "color": "#2ECC71", "fontWeight": "800"}),
                ]),
                # 5 Segment green progress block
                html.Div(style={"display": "flex", "gap": "4px", "marginTop": "14px"}, children=[
                    html.Span(style={"flex": "1", "height": "8px", "background": "#2ECC71", "borderRadius": "2px"}),
                    html.Span(style={"flex": "1", "height": "8px", "background": "#2ECC71", "borderRadius": "2px"}),
                    html.Span(style={"flex": "1", "height": "8px", "background": "#2ECC71", "borderRadius": "2px"}),
                    html.Span(style={"flex": "1", "height": "8px", "background": "#2ECC71", "borderRadius": "2px"}),
                    html.Span(style={"flex": "1", "height": "8px", "background": "rgba(46,204,113,0.4)", "borderRadius": "2px"}),
                ]),
            ]),

            # Card 3: Silhouette Score
            html.Div(className="kpi-card", children=[
                html.Div(className="kpi-label", children=[
                    "SILHOUETTE SCORE",
                    html.Span("👥", style={"color": "#EF4444"})
                ]),
                html.Div(className="kpi-value-row", children=[
                    html.Div("0.42", className="kpi-value"),
                    html.Span("-0.05", style={"fontSize": "12px", "color": "#EF4444", "fontWeight": "600"}),
                ]),
                html.Div(className="kpi-progress-bar", children=[
                    html.Div(className="kpi-progress-fill", style={"width": "42%", "background": "#EF4444"})
                ]),
            ]),
        ]),

        # Section 2: Data Integrity Table
        html.Div(className="dash-card", style={"marginTop": "20px"}, children=[
            html.Div(className="card-header-title", children=[
                html.Span("📋 Data Integrity"),
                html.Div(style={"display": "flex", "gap": "10px"}, children=[
                    html.Button("EXPORT LOGS", className="btn-secondary", style={"padding": "4px 10px", "fontSize": "11px"}),
                    html.Button("RUN FULL SCAN", style={"background": "#F7C325", "color": "#0B0E14", "fontFamily": "'Outfit', sans-serif", "fontWeight": "800", "fontSize": "11px", "border": "none", "borderRadius": "4px", "padding": "4px 12px", "cursor": "pointer"}),
                ]),
            ]),

            html.Table(className="integrity-table", children=[
                html.Thead(html.Tr([
                    html.Th("VALIDATION CATEGORY"),
                    html.Th("LAST CHECK"),
                    html.Th("RESULT VALUE"),
                    html.Th("STATUS"),
                    html.Th("TREND"),
                ])),
                html.Tbody([
                    html.Tr([
                        html.Td("Null Checks", style={"fontWeight": "600"}),
                        html.Td("2023-10-24 14:22:10", style={"color": "#94A3B8", "fontFamily": "monospace"}),
                        html.Td("0.002% Errors"),
                        html.Td(html.Span("PASSED", className="status-pill-passed")),
                        html.Td("→", style={"color": "#2ECC71"}),
                    ]),
                    html.Tr([
                        html.Td("Deduplication", style={"fontWeight": "600"}),
                        html.Td("2023-10-24 14:20:05", style={"color": "#94A3B8", "fontFamily": "monospace"}),
                        html.Td("1.4M Unique / 0 Dupes"),
                        html.Td(html.Span("PASSED", className="status-pill-passed")),
                        html.Td("📈", style={"fontSize": "11px"}),
                    ]),
                    html.Tr([
                        html.Td("SHA-256 Hashing", style={"fontWeight": "600"}),
                        html.Td("2023-10-24 14:21:45", style={"color": "#94A3B8", "fontFamily": "monospace"}),
                        html.Td("Integrity Verified"),
                        html.Td(html.Span("PASSED", className="status-pill-passed")),
                        html.Td("🔒", style={"fontSize": "11px"}),
                    ]),
                    html.Tr([
                        html.Td("DB Latency", style={"fontWeight": "600"}),
                        html.Td("2023-10-24 14:22:15", style={"color": "#94A3B8", "fontFamily": "monospace"}),
                        html.Td("452ms (P99)"),
                        html.Td(html.Span("DEGRADED", className="status-pill-degraded")),
                        html.Td("📈", style={"color": "#EF4444"}),
                    ]),
                ]),
            ]),
        ]),

        # Section 3: Model Performance Curves Grid
        html.Div(style={"display": "grid", "gridTemplateColumns": "1.8fr 1fr", "gap": "20px", "marginTop": "20px"}, children=[
            # Left Card: Model Performance Curves Chart
            html.Div(className="dash-card", children=[
                html.Div(className="card-header-title", children=["📈 Model Performance Curves"]),
                dcc.Graph(figure=fig_curves, config={"displayModeBar": False}),
            ]),

            # Right Card: Validation Loss & System Overhead
            html.Div(className="dash-card", style={"justifyContent": "space-between"}, children=[
                html.Div(children=[
                    html.Div("VALIDATION LOSS", style={"fontSize": "10px", "fontWeight": "800", "color": "#64748B", "letterSpacing": "0.05em"}),
                    html.Div("0.0034", style={"fontFamily": "'Outfit', sans-serif", "fontSize": "32px", "fontWeight": "800", "color": "#F0F4FF", "marginTop": "4px"}),
                    html.Div("▼ 12% FROM PREV EPOCH", style={"fontSize": "11px", "fontWeight": "700", "color": "#2ECC71", "marginTop": "2px"}),
                ]),

                html.Div(style={"marginTop": "16px"}, children=[
                    html.Div(style={"display": "flex", "justifyContent": "space-between", "fontSize": "10px", "fontWeight": "800", "color": "#64748B"}, children=[
                        "SYSTEM OVERHEAD",
                        "24%"
                    ]),
                    html.Div(className="kpi-progress-bar", style={"marginTop": "4px"}, children=[
                        html.Div(className="kpi-progress-fill", style={"width": "24%", "background": "#2ECC71"})
                    ]),
                    html.Div("CPU utilization within nominal bounds for concurrent analysis.", style={"fontSize": "10.5px", "color": "#64748B", "marginTop": "6px"}),
                ]),

                html.Div(style={
                    "background": "rgba(247,195,37,0.05)",
                    "border": "1px solid rgba(247,195,37,0.2)",
                    "borderRadius": "8px",
                    "padding": "10px 12px",
                    "marginTop": "16px",
                    "display": "flex",
                    "alignItems": "center",
                    "gap": "10px"
                }, children=[
                    html.Span("🔄", style={"fontSize": "16px"}),
                    html.Div(children=[
                        html.Div("SYSTEM DIAGNOSTIC ACTIVE", style={"fontSize": "10.5px", "fontWeight": "800", "color": "#F7C325"}),
                        html.Div("batch processing to reduce I/O wait.", style={"fontSize": "10px", "color": "#94A3B8"}),
                    ]),
                ]),
            ]),
        ]),
    ])
