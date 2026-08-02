"""
dashboard/layouts/insights.py
-------------------------------
AI Insights Hub tab matching Image 4:
- Header: Neural Engine v4.2 subtitle, Strategic Intelligence - Llama 3 70B, Confidence 94.8%, Latency 14ms
- 2x2 Matrix of Strategic Question Cards
- Bottom Systems Nominal Status Bar
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from dash import html


def build_insights_layout(insights: list):
    """Build AI Insights Hub tab layout matching Image 4."""
    return html.Div(className="animate-in", children=[
        # Top Header Row
        html.Div(className="page-title-row", children=[
            html.Div(children=[
                html.Div("NEURAL ENGINE V4.2", style={"fontSize": "11px", "fontWeight": "800", "color": "#38BDF8", "letterSpacing": "0.08em"}),
                html.H1("Strategic Intelligence - Llama 3 70B", className="page-title", style={"marginTop": "2px"}),
                html.P("Synthesizing multi-modal behavioral datasets into high-fidelity executive directives.", className="page-subtitle"),
            ]),

            # Right Confidence & Latency stats
            html.Div(style={"display": "flex", "gap": "12px"}, children=[
                html.Div(style={"background": "var(--bg-card)", "border": "1px solid var(--border)", "borderRadius": "8px", "padding": "8px 16px"}, children=[
                    html.Div("CONFIDENCE", style={"fontSize": "9px", "fontWeight": "800", "color": "#64748B"}),
                    html.Div("94.8% 📈", style={"fontSize": "18px", "fontWeight": "800", "color": "#2ECC71"}),
                ]),
                html.Div(style={"background": "var(--bg-card)", "border": "1px solid var(--border)", "borderRadius": "8px", "padding": "8px 16px"}, children=[
                    html.Div("LATENCY", style={"fontSize": "9px", "fontWeight": "800", "color": "#64748B"}),
                    html.Div("14ms", style={"fontSize": "18px", "fontWeight": "800", "color": "#F7C325"}),
                    html.Div("Real-time", style={"fontSize": "9px", "color": "#94A3B8"}),
                ]),
            ]),
        ]),

        # 2x2 Insights Matrix
        html.Div(className="insights-matrix-grid", style={"marginTop": "24px"}, children=[
            _insight_card(
                "Strategic Question",
                "Q4: Conversion Triggers",
                "AI CONFIDENCE: 92%",
                "\"User drop-off at cart completion correlates with late-stage delivery fee transparency. Dynamic discounting at 'Final Review' reduces abandonment by 18%.\"",
                "⚡ Implement Tiered Threshold Incentives based on real-time inventory velocity.",
                "+14.2% AOV Impact",
                is_negative=False
            ),
            _insight_card(
                "Strategic Question",
                "Retention: Night Owls",
                "AI CONFIDENCE: 96%",
                "\"High-value users browsing after 11 PM show 3x higher sensitivity to 'Estimated Delivery Time' accuracy than pricing. Trust is the primary churn factor here.\"",
                "🎯 Deploy Priority Fleet Allocation for orders between 23:00 - 04:00.",
                "+9.4% LTV Lift",
                is_negative=False
            ),
            _insight_card(
                "Strategic Question",
                "Category Cross-Pollination",
                "AI CONFIDENCE: 89%",
                "\"Morning grocery buyers exhibit a 62% untapped propensity for 'Home Care' subscription models if presented during the 'Order Packed' status update.\"",
                "🔄 Automate Post-Purchase Add-ons with zero additional shipping friction.",
                "+22.1% Unit Growth",
                is_negative=False
            ),
            _insight_card(
                "Strategic Question",
                "Supply Chain Bottleneck",
                "AI CONFIDENCE: 98%",
                "\"South-Zone micro-warehousing shows high variance in delivery times due to inefficient rider routing between 6 PM - 8 PM. Structural re-routing required.\"",
                "⚠️ Re-deploy Rider Clusters via geospatial demand heatmaps.",
                "-12% Latency Reduction",
                is_negative=True
            ),
        ]),

        # Bottom System Nominal Bar
        html.Div(style={
            "display": "flex",
            "alignItems": "center",
            "justifyContent": "space-between",
            "marginTop": "40px",
            "padding": "12px 20px",
            "background": "rgba(22, 25, 32, 0.6)",
            "border": "1px solid var(--border)",
            "borderRadius": "8px",
            "fontSize": "11px",
            "fontWeight": "700",
            "color": "#64748B",
            "fontFamily": "monospace"
        }, children=[
            html.Div("🟢 SYSTEMS NOMINAL", style={"color": "#2ECC71"}),
            html.Div("🔄 SYNCING 4.2TB/S"),
            html.Div("SERVER: ASIA-SOUTH-1"),
            html.Div("UPTIME: 99.998%"),
        ]),
    ])


def _insight_card(q_label, q_title, conf_str, quote_str, action_str, impact_str, is_negative=False):
    impact_cls = "impact-badge-red" if is_negative else ""
    return html.Div(className="insight-card", children=[
        html.Div(children=[
            html.Div(className="insight-card-header", children=[
                html.Div(children=[
                    html.Div(q_label, className="insight-q-label"),
                    html.Div(q_title, className="insight-q-title"),
                ]),
                html.Span(conf_str, className="confidence-pill"),
            ]),

            html.Div(quote_str, className="insight-quote-box"),

            html.Div(className="insight-action-row", children=[
                html.Span(action_str),
            ]),
        ]),

        html.Div(className="insight-footer-row", children=[
            html.Span(impact_str, className=f"impact-badge {impact_cls}"),
            html.A("FULL CONTEXT ->", className="link-full-context"),
        ]),
    ])
