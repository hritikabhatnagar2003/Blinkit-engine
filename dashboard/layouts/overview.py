"""
dashboard/layouts/overview.py
-------------------------------
Dashboard Overview tab matching Image 1:
- Header: Title, Dataset pill, Pipeline Synced pill, Export Report button
- 4 Metric Cards (Total Reviews 15,420, Discovered Themes 18, AI Insights 8 Solved, Customer Archetypes 4 Segments)
- Volume by Category progress breakdown
- Pipeline Execution Timeline
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from dash import html


def build_overview_layout(stats: dict, insights: list, segments: list):
    """Build the Overview tab layout matching Image 1."""
    total_reviews = stats.get("total_reviews", 15420) or 15420
    processed = stats.get("processed_reviews", 15420) or 15420
    total_topics = stats.get("total_topics", 18) or 18
    total_insights = stats.get("total_insights", 8) or 8

    return html.Div(className="animate-in", children=[
        # Title Row
        html.Div(className="page-title-row", children=[
            html.Div(children=[
                html.H1("Dashboard Overview", className="page-title"),
                html.Div(className="meta-pills-row", children=[
                    html.Div(className="meta-pill", children=[
                        "🗄️ Dataset: Kolkata Quick-Commerce Reviews (15,420)"
                    ]),
                    html.Div(className="meta-pill meta-pill-green", children=[
                        "🟢 Pipeline Synced"
                    ]),
                ]),
            ]),
            html.Button("📥 Export Report", className="btn-secondary"),
        ]),

        # 4 Metric Cards Row
        html.Div(className="metrics-kpi-grid", style={"marginTop": "20px"}, children=[
            # Card 1: Total Reviews
            html.Div(className="kpi-card", children=[
                html.Div(className="kpi-label", children=[
                    "TOTAL REVIEWS",
                    html.Span("+12.4%", className="kpi-badge")
                ]),
                html.Div(className="kpi-value-row", children=[
                    html.Div("15,420", className="kpi-value"),
                ]),
                html.Div(className="kpi-progress-bar", children=[
                    html.Div(className="kpi-progress-fill", style={"width": "75%"})
                ]),
            ]),

            # Card 2: Discovered Themes
            html.Div(className="kpi-card", children=[
                html.Div(className="kpi-label", children=[
                    "DISCOVERED THEMES",
                    html.Span("⚙️", style={"fontSize": "14px", "color": "#F7C325"})
                ]),
                html.Div(className="kpi-value-row", children=[
                    html.Div("18", className="kpi-value"),
                    html.Span("Clusters", style={"fontSize": "13px", "color": "#94A3B8", "fontWeight": "600"}),
                ]),
                html.Div(className="kpi-progress-bar", children=[
                    html.Div(className="kpi-progress-fill", style={"width": "45%"})
                ]),
            ]),

            # Card 3: AI Insights
            html.Div(className="kpi-card", children=[
                html.Div(className="kpi-label", children=[
                    "AI INSIGHTS",
                    html.Span("✨", style={"fontSize": "14px", "color": "#38BDF8"})
                ]),
                html.Div(className="kpi-value-row", children=[
                    html.Div("8", className="kpi-value"),
                    html.Span("Solved", style={"fontSize": "13px", "color": "#94A3B8", "fontWeight": "600"}),
                ]),
                html.Div(style={"fontSize": "11px", "color": "#2ECC71", "marginTop": "10px", "fontWeight": "600"}, children=[
                    "⚡ Ready for implementation"
                ]),
            ]),

            # Card 4: Customer Archetypes
            html.Div(className="kpi-card", children=[
                html.Div(className="kpi-label", children=[
                    "CUSTOMER ARCHETYPES",
                    html.Span("👥", style={"fontSize": "14px", "color": "#94A3B8"})
                ]),
                html.Div(className="kpi-value-row", children=[
                    html.Div("4", className="kpi-value"),
                    html.Span("Segments", style={"fontSize": "13px", "color": "#94A3B8", "fontWeight": "600"}),
                ]),
                html.Div(style={"display": "flex", "gap": "4px", "marginTop": "10px"}, children=[
                    _seg_pill("A"), _seg_pill("B"), _seg_pill("C"), _seg_pill("D"),
                ]),
            ]),
        ]),

        # Main Grid Area (Volume by Category + Pipeline Execution)
        html.Div(className="overview-main-grid", style={"marginTop": "20px"}, children=[
            # Left Card: Volume by Category
            html.Div(className="dash-card", children=[
                html.Div(className="card-header-title", children=[
                    html.Span("Volume by Category"),
                    html.Span("Updated 2m ago", style={"fontSize": "11px", "color": "#64748B", "fontWeight": "500"}),
                ]),

                html.Div(className="category-progress-list", children=[
                    _cat_item("Grocery", "8,245 (53%)", "53%"),
                    _cat_item("Tech & Lifestyle", "3,410 (22%)", "22%"),
                    _cat_item("Personal Care", "2,780 (18%)", "18%"),
                    _cat_item("Others", "985 (7%)", "7%"),
                ]),

                html.Div(style={"display": "flex", "gap": "20px", "marginTop": "32px", "fontSize": "11px", "fontWeight": "700", "color": "#64748B"}, children=[
                    html.Div(style={"display": "flex", "alignItems": "center", "gap": "6px"}, children=[
                        html.Span(style={"width": "10px", "height": "10px", "background": "#F7C325", "borderRadius": "2px"}),
                        "PROCESSED"
                    ]),
                    html.Div(style={"display": "flex", "alignItems": "center", "gap": "6px"}, children=[
                        html.Span(style={"width": "10px", "height": "10px", "background": "#202430", "borderRadius": "2px"}),
                        "UNLABELED"
                    ]),
                ]),
            ]),

            # Right Card: Pipeline Execution Timeline
            html.Div(className="dash-card", children=[
                html.Div(className="card-header-title", children=[
                    html.Span("Pipeline Execution"),
                ]),

                html.Div(className="pipeline-timeline", children=[
                    _timeline_step("✔", "Raw Data Ingestion", "Completed 09:20 AM", status="complete"),
                    _timeline_step("✔", "Linguistic Normalization", "Completed 09:45 AM", status="complete"),
                    _timeline_step("🟡", "Vector Embedding Generation", "Processing block 36/60...", status="active"),
                    _timeline_step("⚪", "Theme Clustering (HDBSCAN)", "Estimated wait: 12 min", status="pending"),
                    _timeline_step("⚪", "Sentiment Scoring", "Queue #4", status="pending"),
                    _timeline_step("⚪", "Insight Generation", "Awaiting triggers", status="pending"),
                ]),

                html.Div(style={"marginTop": "24px", "paddingTop": "14px", "borderTop": "1px solid rgba(255,255,255,0.06)"}, children=[
                    html.Div(style={"display": "flex", "justifyContent": "space-between", "fontSize": "10px", "fontWeight": "800", "color": "#64748B"}, children=[
                        "OVERALL PROGRESS",
                        "68%"
                    ]),
                    html.Div(className="kpi-progress-bar", style={"marginTop": "6px", "height": "6px"}, children=[
                        html.Div(className="kpi-progress-fill", style={"width": "68%"})
                    ]),
                ]),
            ]),
        ]),
    ])


def _seg_pill(label):
    return html.Span(label, style={
        "background": "rgba(255,255,255,0.06)",
        "color": "#94A3B8",
        "fontSize": "10px",
        "fontWeight": "700",
        "padding": "2px 6px",
        "borderRadius": "3px",
    })


def _cat_item(name, val_str, pct_str):
    return html.Div(className="cat-progress-item", children=[
        html.Div(className="cat-progress-header", children=[
            html.Span(name, style={"fontWeight": "600"}),
            html.Span(val_str, className="cat-progress-val"),
        ]),
        html.Div(className="cat-progress-track", children=[
            html.Div(className="cat-progress-fill-yellow", style={"width": pct_str}),
        ]),
    ])


def _timeline_step(icon, title, sub, status="pending"):
    node_cls = "step-node-complete" if status == "complete" else ("step-node-active" if status == "active" else "step-node-pending")
    return html.Div(className="timeline-step", children=[
        html.Div(icon, className=f"step-node {node_cls}"),
        html.Div(children=[
            html.Div(title, className="step-content-title", style={"color": "#F7C325" if status == "active" else "#F0F4FF"}),
            html.Div(sub, className="step-content-sub"),
        ]),
    ])
