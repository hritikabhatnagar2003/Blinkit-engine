"""
phase6_dashboard/app.py
-----------------------
Main Plotly Dash application for Phase 6: Blinkit Discovery Engine Dashboard.
Serves interactive dark-mode analytics at http://localhost:8050.
"""

import sys
import logging
from pathlib import Path

# Add root directory to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

import dash
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State

from storage.database import get_db
from phase6_dashboard.layouts.overview import build_overview_layout
from phase6_dashboard.layouts.insights import build_insights_layout
from phase6_dashboard.layouts.segments import build_segments_layout
from config import DASHBOARD_HOST, DASHBOARD_PORT, DASHBOARD_DEBUG

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("phase6_dashboard")

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    assets_folder=str(Path(__file__).parent / "assets"),
    suppress_callback_exceptions=True,
    title="Blinkit Discovery Engine (Phase 6)",
    update_title=None,
)

server = app.server


def _sidebar():
    nav_items = [
        ("overview",   "🔲", "Executive Overview"),
        ("insights",   "📈", "Strategic Insights"),
        ("segments",   "👥", "User Segments"),
    ]

    return html.Div(className="sidebar", children=[
        html.Div(className="sidebar-header", children=[
            html.Div(className="sidebar-logo-group", children=[
                html.Div("D", className="sidebar-logo-badge"),
                html.Div("Discovery Engine", className="sidebar-logo-title"),
            ]),
            html.Div("Blinkit Category Intelligence", className="sidebar-logo-sub"),
        ]),

        html.Div(className="sidebar-nav", children=[
            *[
                html.Div(
                    id=f"nav-{tab_id}",
                    className=f"nav-item{' active' if tab_id == 'overview' else ''}",
                    children=[
                        html.Span(icon, className="nav-icon"),
                        html.Span(label),
                    ],
                    **{"data-tab": tab_id},
                )
                for tab_id, icon, label in nav_items
            ],
        ]),

        html.Div(className="sidebar-footer", children=[
            html.Div("MODEL STACK STATUS", className="model-stack-label"),
            html.Div(className="model-chips-row", children=[
                _model_chip("MiniLM-L6"),
                _model_chip("BERTopic"),
                _model_chip("Groq LLaMA 3"),
            ]),
        ]),
    ])


def _model_chip(name):
    return html.Div(className="model-chip", children=[
        html.Span(className="chip-dot"),
        html.Span(name, style={"fontWeight": "600"}),
    ])


app.layout = html.Div(className="stitch-container", children=[
    dcc.Store(id="active-tab-store", data="overview"),
    _sidebar(),
    html.Div(className="main-content", children=[
        html.Div(id="page-content"),
    ]),
])


def _load_db_data():
    try:
        db = get_db()
        return {
            "stats": db.get_summary_stats(),
            "insights": db.get_insights(),
            "segments": db.get_segments(),
        }
    except Exception as e:
        logger.warning(f"DB load warning: {e}")
        return {"stats": {}, "insights": [], "segments": []}


@app.callback(
    Output("page-content", "children"),
    Output("active-tab-store", "data"),
    Input("nav-overview", "n_clicks"),
    Input("nav-insights", "n_clicks"),
    Input("nav-segments", "n_clicks"),
    State("active-tab-store", "data"),
    prevent_initial_call=False,
)
def render_page(ov_n, ins_n, seg_n, current_tab):
    from dash import ctx
    trigger = ctx.triggered_id if ctx.triggered else None

    tab_map = {
        "nav-overview": "overview",
        "nav-insights": "insights",
        "nav-segments": "segments",
    }
    active = tab_map.get(trigger, current_tab or "overview")

    data = _load_db_data()

    if active == "overview":
        content = build_overview_layout(data["stats"], data["insights"], data["segments"])
    elif active == "insights":
        content = build_insights_layout(data["insights"])
    elif active == "segments":
        content = build_segments_layout(data["segments"])
    else:
        content = build_overview_layout(data["stats"], data["insights"], data["segments"])

    return content, active


@app.callback(
    Output("nav-overview", "className"),
    Output("nav-insights", "className"),
    Output("nav-segments", "className"),
    Input("active-tab-store", "data"),
)
def update_nav_active(active_tab):
    tabs = ["overview", "insights", "segments"]
    return [f"nav-item{' active' if tab == active_tab else ''}" for tab in tabs]


if __name__ == "__main__":
    logger.info(f"🚀 Blinkit Phase 6 Dashboard starting on http://{DASHBOARD_HOST}:{DASHBOARD_PORT}")
    app.run(host=DASHBOARD_HOST, port=DASHBOARD_PORT, debug=DASHBOARD_DEBUG)
