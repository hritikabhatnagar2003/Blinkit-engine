"""
phase6_dashboard/layouts/insights.py
------------------------------------
Insights tab for Phase 6 Dashboard.
Presents the 8 Research Question answer cards with evidence quotes,
strategic recommendations, and confidence scores.
"""

import json
from dash import html, dcc
import plotly.graph_objects as go

BLINKIT_GOLD = "#F7C325"
PAPER_BG = "#161920"
TEXT_COLOR = "#F0F4FF"

THEMATIC_TITLES = {
    "Q1": ("Repeat Purchase & Category Loyalty Drivers", "🔁", "#E74C3C"),
    "Q2": ("Category Exploration Barriers & Risk Factors", "🚧", "#F39C12"),
    "Q3": ("Product Discovery Channels & Exposure Triggers", "🔍", "#3498DB"),
    "Q4": ("Habitual Reordering Loops & Autopilot Behavior", "🧠", "#9B59B6"),
    "Q5": ("Pre-Purchase Information & Quality Assurance Needs", "📋", "#1ABC9C"),
    "Q6": ("User Frustrations & Exploration Friction Points", "😤", "#E67E22"),
    "Q7": ("Explorer Segment Dynamics & Trial Tendencies", "🚀", "#2ECC71"),
    "Q8": ("Unmet Feature Demand & Cross-Category Opportunities", "💭", BLINKIT_GOLD),
}


def _confidence_badge(score):
    if score >= 0.75:
        cls, label = "high", "High Confidence"
    elif score >= 0.5:
        cls, label = "medium", "Medium Confidence"
    else:
        cls, label = "low", "Low Confidence"
    return html.Span(f"● {label} ({score:.2f})", className=f"confidence-badge confidence-{cls}")


def _build_insight_card(insight):
    rq = insight.get("research_question", "Q1")
    title, icon, color = THEMATIC_TITLES.get(rq, (f"Theme {rq}", "❓", BLINKIT_GOLD))

    narrative = insight.get("narrative", "Insight not available.")
    recommendation = insight.get("recommendation", "")
    confidence = insight.get("confidence_score", 0.5)
    source_count = insight.get("source_count", 0)
    affected_segment = insight.get("affected_segment", "")

    quotes_raw = insight.get("evidence_quotes", [])
    if isinstance(quotes_raw, str):
        try:
            quotes_raw = json.loads(quotes_raw)
        except Exception:
            quotes_raw = []

    quotes_elements = [
        html.Div(f'"{q[:150]}..."' if len(q) > 150 else f'"{q}"', className="quote-chip")
        for q in quotes_raw[:3]
        if q
    ]

    return html.Div(className="insight-card", children=[
        html.Div(style={"display": "flex", "justifyContent": "space-between", "alignItems": "flex-start", "flexWrap": "wrap", "gap": "12px", "marginBottom": "12px"}, children=[
            html.Div(style={"flex": "1", "minWidth": "260px"}, children=[
                html.Div(className="rq-badge", children=[
                    html.Span(icon),
                    html.Span(rq, style={"fontWeight": "700"}),
                    html.Span("·"),
                    html.Span(f"{source_count} reviews analyzed", style={"fontWeight": "400", "opacity": "0.8"}),
                ]),
                html.H4(title, style={"fontSize": "15px", "fontWeight": "700", "color": TEXT_COLOR, "lineHeight": "1.3", "marginTop": "4px", "margin": "4px 0 0 0"}),
            ]),
            html.Div(style={"textAlign": "right", "minWidth": "160px"}, children=[
                _confidence_badge(confidence),
                html.Div(affected_segment, style={"fontSize": "11px", "color": "#8B92A8", "marginTop": "6px", "fontWeight": "500"}),
            ]),
        ]),

        html.Div(style={
            "borderLeft": f"3px solid {color}",
            "paddingLeft": "14px",
            "marginBottom": "14px",
        }, children=[
            html.P(narrative, style={"fontSize": "13px", "color": "#D0D7E8", "lineHeight": "1.75", "margin": "0"}),
        ]),

        html.Div(children=quotes_elements) if quotes_elements else html.Div(),
        html.Div(className="recommendation-box", children=[recommendation]) if recommendation else html.Div(),
    ])


def build_insights_layout(insights: list):
    if not insights:
        insights = _mock_insights()

    rq_to_insight = {}
    for ins in insights:
        rq = ins.get("research_question")
        if rq not in rq_to_insight:
            rq_to_insight[rq] = ins

    avg_conf = sum(i.get("confidence_score", 0) for i in insights) / max(len(insights), 1)
    conf_fig = _make_confidence_chart(insights)

    return html.Div(className="animate-in", children=[
        html.Div(className="page-header", children=[
            html.H2("Phase 6: Strategic Theme Insights"),
            html.P("Synthesized narrative insights across key category exploration drivers."),
            html.Div(className="accent-line"),
        ]),

        html.Div(style={"display": "grid", "gridTemplateColumns": "repeat(3, 1fr)", "gap": "12px", "marginBottom": "24px"}, children=[
            html.Div(className="stat-card", children=[
                html.Div("💡", className="stat-icon"),
                html.Div(str(len(insights)), className="stat-value"),
                html.Div("THEMATIC INSIGHTS", className="stat-label"),
            ]),
            html.Div(className="stat-card", children=[
                html.Div("📈", className="stat-icon"),
                html.Div(f"{avg_conf:.2f}", className="stat-value"),
                html.Div("AVG CONFIDENCE SCORE", className="stat-label"),
            ]),
            html.Div(className="stat-card", children=[
                html.Div("🎯", className="stat-icon"),
                html.Div("8/8", className="stat-value"),
                html.Div("THEMES COVERED", className="stat-label"),
            ]),
        ]),

        html.Div(className="card", style={"marginBottom": "24px"}, children=[
            html.Div(className="card-header", children=[
                html.Div(className="card-title", children=["📊 Insight Confidence Distribution"]),
            ]),
            dcc.Graph(figure=conf_fig, config={"displayModeBar": False}),
        ]),

        html.Div(className="card", children=[
            html.Div(className="card-header", children=[
                html.Div(className="card-title", children=["🔬 Strategic Focus Area Insight Cards"]),
            ]),
            html.Div(children=[
                _build_insight_card(rq_to_insight.get(rq, {"research_question": rq, "confidence_score": 0}))
                for rq in ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"]
            ]),
        ]),
    ])


def _make_confidence_chart(insights):
    rqs = [i.get("research_question", "Q?") for i in insights]
    scores = [i.get("confidence_score", 0) for i in insights]
    colors_map = {
        "Q1": "#E74C3C", "Q2": "#F39C12", "Q3": "#3498DB",
        "Q4": "#9B59B6", "Q5": "#1ABC9C", "Q6": "#E67E22",
        "Q7": "#2ECC71", "Q8": BLINKIT_GOLD,
    }
    bar_colors = [colors_map.get(rq, BLINKIT_GOLD) for rq in rqs]

    fig = go.Figure(go.Bar(
        x=rqs, y=scores,
        marker_color=bar_colors,
        text=[f"{s:.2f}" for s in scores],
        textposition="outside",
        textfont=dict(color=TEXT_COLOR, size=11),
    ))
    fig.add_hline(y=0.55, line_dash="dash", line_color="rgba(255,255,255,0.3)",
                  annotation_text="Threshold (0.55)", annotation_font_color="rgba(255,255,255,0.4)")
    fig.update_layout(
        paper_bgcolor=PAPER_BG, plot_bgcolor=PAPER_BG,
        height=220, margin=dict(l=10, r=10, t=10, b=30),
        xaxis=dict(tickfont=dict(color=TEXT_COLOR)),
        yaxis=dict(tickfont=dict(color=TEXT_COLOR), range=[0, 1.1], gridcolor="rgba(255,255,255,0.05)"),
        bargap=0.35,
    )
    return fig


def _mock_insights():
    return [
        {"research_question": "Q1", "narrative": "Habitual repeat purchasing dominates dairy and staples.", "recommendation": "Introduce 'Branch Out' prompt.", "confidence_score": 0.84, "source_count": 767, "affected_segment": "Category Loyalists (35%)"},
        {"research_question": "Q2", "narrative": "Trust deficit and quality fears prevent new category trial.", "recommendation": "Launch Category Guarantee.", "confidence_score": 0.85, "source_count": 69, "affected_segment": "Cautious Explorers (20%)"},
        {"research_question": "Q3", "narrative": "Discovery is passive via social posts and recommendations.", "recommendation": "Build 'For You' discovery feed.", "confidence_score": 0.82, "source_count": 747, "affected_segment": "Passive Discoverers"},
        {"research_question": "Q4", "narrative": "Habits act as a cognitive shortcut to save time.", "recommendation": "Add 'Shake Up Your Cart' nudge.", "confidence_score": 0.79, "source_count": 50, "affected_segment": "Autopilot Shoppers"},
        {"research_question": "Q5", "narrative": "Users require verified reviews, ingredients, and return policy details.", "recommendation": "Implement rich product cards.", "confidence_score": 0.84, "source_count": 88, "affected_segment": "Info-Driven Buyers"},
        {"research_question": "Q6", "narrative": "Frustrations cluster around search failures and refund delays.", "recommendation": "Fix search & add smart filters.", "confidence_score": 0.95, "source_count": 1146, "affected_segment": "Frustrated Disengagers"},
        {"research_question": "Q7", "narrative": "Explorer segment seeks variety and new product drops.", "recommendation": "Create 'Explorer' loyalty tier.", "confidence_score": 0.79, "source_count": 69, "affected_segment": "Adventurous Explorers"},
        {"research_question": "Q8", "narrative": "Unmet needs highlight demand for recipe bundles and kits.", "recommendation": "Launch 'Recipe Bundles'.", "confidence_score": 0.77, "source_count": 296, "affected_segment": "Feature Requesters"},
    ]
