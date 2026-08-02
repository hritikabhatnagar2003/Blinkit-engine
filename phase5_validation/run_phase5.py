"""
phase5_validation/run_phase5.py
--------------------------------
Standalone execution entry point for Phase 5: Pipeline Validation & Quality Suite.

Workflow:
1. Loads texts, topics, processed reviews, raw reviews, assignments, and insights from SQLite storage.
2. Runs all 6 Quality Assurance Gates:
   - Gate 1: Topic Coherence (c_v >= 0.42)
   - Gate 2: Review Coverage Rate (>= 80.0%)
   - Gate 3: Sentiment Spot-Check Accuracy (>= 70.0%)
   - Gate 4: Insight Confidence Score (>= 0.55)
   - Gate 5: Cross-Source Consistency (>= 50.0%)
   - Gate 6: Research Question Coverage (100.0%)
3. Persists validation metrics into SQLite DB.
4. Export JSON & CSV validation reports to phase5_validation/outputs/.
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
        logging.FileHandler("phase5.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("phase5")

# Include root directory in sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from storage.database import get_db
from phase5_validation.validator import get_validator


def main():
    start_time = time.time()
    logger.info("=" * 60)
    logger.info("  BLINKIT DISCOVERY ENGINE - PHASE 5: PIPELINE VALIDATION")
    logger.info("=" * 60)

    db = get_db()
    output_dir = Path(__file__).parent / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Fetch data from SQLite storage
    logger.info("Step 1: Loading pipeline artifacts from SQLite storage...")
    topics = db.get_topics()
    processed_reviews = db.get_all_processed_reviews()
    raw_reviews = db.get_all_raw_reviews()
    insights = db.get_insights()

    if not processed_reviews or not topics or not insights:
        logger.error("Database missing required artifacts. Please run Phase 2, 3, and 4 first.")
        return

    texts = [p["clean_text"] for p in processed_reviews if p.get("clean_text")]

    # Fetch document-topic assignments
    with db._connect() as conn:
        rows = conn.execute("SELECT processed_id, topic_id FROM review_topics").fetchall()
        assignments = [{"processed_id": r["processed_id"], "topic_id": r["topic_id"]} for r in rows]

    logger.info(f"Loaded {len(texts)} texts, {len(topics)} topics, {len(insights)} insights.")

    # 2. Run Full Quality Suite
    logger.info("Step 2: Evaluating all 6 Quality Assurance Gates...")
    validator = get_validator()
    run_id = db.create_run()

    results = validator.run_full_validation(
        texts=texts,
        topics=topics,
        processed_reviews=processed_reviews,
        raw_reviews=raw_reviews,
        review_topic_assignments=assignments,
        insights=insights,
        run_id=run_id,
    )

    # Store validation results into DB
    logger.info("Saving validation metrics to SQLite database...")
    for res in results:
        db.insert_validation_result(res, run_id=run_id)

    passed_count = sum(1 for r in results if r["passed"])
    overall_passed = passed_count == len(results)

    # 3. Save Output Artifacts
    logger.info("Step 3: Saving Phase 5 validation reports...")

    json_path = output_dir / "phase5_validation_report.json"
    report_data = {
        "timestamp": datetime.now().isoformat(),
        "total_checks": len(results),
        "checks_passed": passed_count,
        "overall_status": "PASSED" if overall_passed else "WARNING",
        "validation_metrics": results,
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)

    csv_path = output_dir / "phase5_metrics_summary.csv"
    with open(csv_path, "w", encoding="utf-8") as f:
        f.write("metric_name,metric_value,threshold,passed,notes\n")
        for r in results:
            notes_clean = r["notes"].replace(",", " ")
            f.write(f"{r['metric_name']},{r['metric_value']},{r['threshold']},{r['passed']},\"{notes_clean}\"\n")

    elapsed = time.time() - start_time
    logger.info("=" * 60)
    logger.info("  PHASE 5 COMPLETE - QUALITY ASSURANCE SUMMARY")
    logger.info("=" * 60)
    logger.info(f"  Overall Status            : {'[PASSED]' if overall_passed else '[WARNING]'}")
    logger.info(f"  Quality Gates Passed      : {passed_count} / {len(results)}")
    logger.info(f"  Time Elapsed               : {elapsed:.2f}s")
    logger.info("  Artifacts Saved To         :")
    logger.info(f"   - {json_path}")
    logger.info(f"   - {csv_path}")
    logger.info("=" * 60)

    # Print Quality Gate Table
    logger.info("\n  Quality Gate Results:")
    for r in results:
        status_str = "[PASS]" if r["passed"] else "[FAIL]"
        logger.info(f"    {status_str:6s} | {r['metric_name']:32s} : {r['metric_value']:6.2f} (Threshold: {r['threshold']:5.2f}) | {r['notes']}")

    return report_data


if __name__ == "__main__":
    main()
