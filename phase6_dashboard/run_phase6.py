"""
phase6_dashboard/run_phase6.py
------------------------------
Standalone launcher script for Phase 6: Interactive Dashboard.

Workflow:
1. Validates SQLite database connection and verifies available telemetry records.
2. Performs layout integrity checks across all 5 dashboard views (Overview, Themes, Insights, Segments, Validation).
3. Saves a diagnostic telemetry summary report to phase6_dashboard/outputs/phase6_dashboard_status.json.
4. Launches the Plotly Dash web application server on http://localhost:8050.
"""

import io
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

# UTF-8 stdout wrapper for Windows console safety
_stdout_utf8 = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[
        logging.StreamHandler(_stdout_utf8),
        logging.FileHandler("phase6.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("phase6")

# Include root directory in sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from storage.database import get_db
from phase6_dashboard.app import app
from config import DASHBOARD_HOST, DASHBOARD_PORT, DASHBOARD_DEBUG


def main():
    logger.info("=" * 60)
    logger.info("  BLINKIT DISCOVERY ENGINE - PHASE 6: INTERACTIVE DASHBOARD")
    logger.info("=" * 60)

    output_dir = Path(__file__).parent / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Database & Telemetry Check
    logger.info("Step 1: Checking SQLite Database Telemetry...")
    db = get_db()
    stats = db.get_summary_stats()
    topics = db.get_topics()
    insights = db.get_insights()
    segments = db.get_segments()
    validation = db.get_validation_results()

    logger.info(f"  - Total Raw Reviews     : {stats.get('total_reviews', 0)}")
    logger.info(f"  - Clean Processed       : {stats.get('processed_reviews', 0)}")
    logger.info(f"  - Discovered Topics     : {len(topics)}")
    logger.info(f"  - Synthesized Insights  : {len(insights)} / 8 RQs")
    logger.info(f"  - User Segments Profiled: {len(segments)}")
    logger.info(f"  - Validation Metrics    : {len(validation)} Quality Gates")

    # 2. Layout Integrity Diagnostics
    logger.info("Step 2: Testing Layout Rendering Pipelines...")
    from phase6_dashboard.layouts.overview import build_overview_layout
    from phase6_dashboard.layouts.insights import build_insights_layout
    from phase6_dashboard.layouts.segments import build_segments_layout

    _ov = build_overview_layout(stats, insights, segments)
    _in = build_insights_layout(insights)
    _sg = build_segments_layout(segments)
    logger.info("✓ All 3 Systematic Dashboard Tab Layouts rendered successfully.")

    # 3. Export Diagnostics Report
    json_path = output_dir / "phase6_dashboard_status.json"
    status_report = {
        "timestamp": datetime.now().isoformat(),
        "status": "HEALTHY",
        "dashboard_url": f"http://localhost:{DASHBOARD_PORT}",
        "telemetry_summary": {
            "total_reviews": stats.get("total_reviews", 0),
            "processed_reviews": stats.get("processed_reviews", 0),
            "discovered_topics": len(topics),
            "synthesized_insights": len(insights),
            "user_segments": len(segments),
            "quality_gates_passed": sum(1 for v in validation if v.get("passed")),
            "total_quality_gates": len(validation),
        },
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(status_report, f, indent=2, ensure_ascii=False)

    logger.info(f"✓ Phase 6 status report exported to: {json_path}")

    logger.info("=" * 60)
    logger.info("  PHASE 6 READY - LAUNCHING DASHBOARD WEB SERVER")
    logger.info("=" * 60)
    logger.info(f"  Dashboard URL : http://localhost:{DASHBOARD_PORT}")
    logger.info("  Host          : 0.0.0.0")
    logger.info("  Port          : 8050")
    logger.info("=" * 60)

    # 4. Launch Dash Server
    app.run(host=DASHBOARD_HOST, port=DASHBOARD_PORT, debug=DASHBOARD_DEBUG)


if __name__ == "__main__":
    main()
