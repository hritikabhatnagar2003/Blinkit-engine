"""
dashboard/app.py
-----------------
Main Plotly Dash application for the Blinkit Discovery Engine.
Serves the interactive admin dashboard at http://localhost:8050.
"""

import sys
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import dash
import dash_bootstrap_components as dbc
from dash import html, dcc, Input, Output, State
from dash.exceptions import PreventUpdate

from storage.database import get_db
from dashboard.layouts.overview import build_overview_layout
from dashboard.layouts.themes import build_themes_layout
from dashboard.layouts.insights import build_insights_layout
from dashboard.layouts.segments import build_segments_layout
from dashboard.layouts.validation import build_validation_layout
from config import DASHBOARD_HOST, DASHBOARD_PORT, DASHBOARD_DEBUG

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Initialize Dash ───────────────────────────────────────────
app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    assets_folder=str(Path(__file__).parent / "assets"),
    suppress_callback_exceptions=True,
    title="Blinkit D&I — Intelligence Engine",
    update_title=None,
)

server = app.server


# ── Sidebar ───────────────────────────────────────────────────
def _sidebar():
    nav_items = [
        ("overview",   "📊", "Overview"),
        ("themes",     "🧭", "Theme Explorer"),
        ("insights",   "🧠", "AI Insights"),
        ("segments",   "👥", "User Segments"),
        ("validation", "🎛️", "Validation"),
    ]

    return html.Div(className="sidebar", children=[
        # Logo Header
        html.Div(className="sidebar-brand", children=[
            html.Div("Blinkit D&I", className="sidebar-logo-title"),
            html.Div("Intelligence Engine", className="sidebar-logo-sub"),
        ]),

        # Nav Links
        html.Div(className="sidebar-nav", children=[
            *[
                html.Div(
                    id=f"nav-{tab_id}",
                    className=f"nav-item {'active' if tab_id == 'overview' else ''}",
                    children=[
                        html.Span(icon, className="nav-icon"),
                        html.Span(label),
                    ],
                )
                for tab_id, icon, label in nav_items
            ],
        ]),

        # Bottom CTA Button
        html.Button("+ New Analysis", className="btn-new-analysis"),
    ])


# ── Top Header Bar ─────────────────────────────────────────────
def _top_header_bar(active_tab="overview"):
    user_names = {
        "overview": "ADMIN_STRAT_01",
        "themes": "ADMIN_PORTAL",
        "insights": "ADMIN_STRAT_01",
        "segments": "ADMIN_STRAT_01",
        "validation": "ADMIN_PORTAL",
    }
    user_name = user_names.get(active_tab, "ADMIN_STRAT_01")
    placeholder_text = "Search system logs..." if active_tab == "validation" else "Search clusters..."

    return html.Div(className="top-header-bar", children=[
        html.Div(className="header-title-left", children=[
            "Discovery & Intelligence" if active_tab != "insights" else "System Root | AI Insights Hub"
        ]),

        html.Div(className="header-search-bar", children=[
            html.Span("🔍", style={"color": "#64748B", "fontSize": "13px"}),
            dcc.Input(
                placeholder=placeholder_text,
                type="text",
                className="header-search-input"
            ),
        ]),

        html.Div(className="header-user-actions", children=[
            html.Button("🔔", className="icon-btn"),
            html.Button("⚙️", className="icon-btn"),
            html.Div(className="user-profile-badge", children=[
                html.Div("👤", className="user-avatar"),
                html.Span(user_name),
            ]),
        ]),
    ])


# ── App Layout ────────────────────────────────────────────────
app.layout = html.Div(className="dashboard-wrapper", children=[
    dcc.Store(id="active-tab-store", data="overview"),

    _sidebar(),

    html.Div(className="main-content", children=[
        html.Div(id="top-bar-container"),
        html.Div(id="page-content", className="animate-in"),
    ]),
])


# ── Data loader ───────────────────────────────────────────────
def _load_db_data():
    """Load all data from DB. Returns dict with all tables."""
    try:
        db = get_db()
        return {
            "stats": db.get_summary_stats(),
            "topics": db.get_topics(),
            "insights": db.get_insights(),
            "segments": db.get_segments(),
            "validation": db.get_validation_results(),
        }
    except Exception as e:
        logger.warning(f"DB load failed: {e}. Using demo data.")
        return {"stats": {}, "topics": [], "insights": [], "segments": [], "validation": []}


# ── Callbacks ─────────────────────────────────────────────────
@app.callback(
    Output("page-content", "children"),
    Output("top-bar-container", "children"),
    Output("active-tab-store", "data"),
    Input("nav-overview", "n_clicks"),
    Input("nav-themes", "n_clicks"),
    Input("nav-insights", "n_clicks"),
    Input("nav-segments", "n_clicks"),
    Input("nav-validation", "n_clicks"),
    State("active-tab-store", "data"),
    prevent_initial_call=False,
)
def render_page(ov_n, th_n, ins_n, seg_n, val_n, current_tab):
    """Route clicks to correct tab layout."""
    from dash import ctx
    trigger = ctx.triggered_id if ctx.triggered else None

    tab_map = {
        "nav-overview": "overview",
        "nav-themes": "themes",
        "nav-insights": "insights",
        "nav-segments": "segments",
        "nav-validation": "validation",
    }
    active = tab_map.get(trigger, current_tab or "overview")
    data = _load_db_data()

    if active == "overview":
        content = build_overview_layout(data["stats"], data["insights"], data["segments"])
    elif active == "themes":
        content = build_themes_layout(data["topics"])
    elif active == "insights":
        content = build_insights_layout(data["insights"])
    elif active == "segments":
        content = build_segments_layout(data["segments"])
    elif active == "validation":
        content = build_validation_layout(data["validation"])
    else:
        content = build_overview_layout(data["stats"], data["insights"], data["segments"])

    top_bar = _top_header_bar(active)
    return content, top_bar, active


@app.callback(
    Output("nav-overview",   "className"),
    Output("nav-themes",     "className"),
    Output("nav-insights",   "className"),
    Output("nav-segments",   "className"),
    Output("nav-validation", "className"),
    Input("active-tab-store", "data"),
)
def update_nav_active(active_tab):
    """Highlight active nav item."""
    tabs = ["overview", "themes", "insights", "segments", "validation"]
    return [
        f"nav-item {'active' if tab == active_tab else ''}"
        for tab in tabs
    ]


# ── Entry point ───────────────────────────────────────────────
if __name__ == "__main__":
    logger.info(f"🚀 Blinkit Discovery Engine Dashboard starting at http://{DASHBOARD_HOST}:{DASHBOARD_PORT}")
    app.run(
        host=DASHBOARD_HOST,
        port=DASHBOARD_PORT,
        debug=DASHBOARD_DEBUG,
    )
