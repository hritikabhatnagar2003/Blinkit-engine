"""
phase4_insight_generation/run_phase4.py
----------------------------------------
Standalone execution entry point for Phase 4: Insight Generation & User Segmentation.

Workflow:
1. Loads discovered topics, processed reviews, and review-topic assignments from SQLite.
2. Synthesizes narrative insights for all 8 Research Questions (Q1 - Q8) using Groq LLaMA 3 or evidence-backed template engine.
3. Classifies and profiles feedback across 6 behavioral user segment archetypes.
4. Persists generated insights and segment profiles to SQLite DB.
5. Saves JSON & CSV reports to phase4_insight_generation/outputs/.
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
        logging.FileHandler("phase4.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("phase4")

# Include root directory in sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from storage.database import get_db
from phase4_insight_generation.insight_generator import get_insight_generator, RESEARCH_QUESTIONS
from phase4_insight_generation.segment_analyzer import get_segment_analyzer


def main():
    start_time = time.time()
    logger.info("=" * 60)
    logger.info("  BLINKIT DISCOVERY ENGINE - PHASE 4: INSIGHT & SEGMENTATION")
    logger.info("=" * 60)

    db = get_db()
    output_dir = Path(__file__).parent / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Fetch data from SQLite storage
    logger.info("Step 1: Fetching topics, processed reviews, and assignments from SQLite DB...")
    topics = db.get_topics()
    processed_reviews = db.get_all_processed_reviews()
    raw_reviews = db.get_all_raw_reviews()

    if not processed_reviews:
        logger.error("No processed reviews found in database! Please run Phase 2 and Phase 3 first.")
        return

    logger.info(f"Loaded {len(topics)} topics and {len(processed_reviews)} processed reviews.")

    # Load assignments from DB
    with db._connect() as conn:
        rows = conn.execute("SELECT processed_id, topic_id FROM review_topics").fetchall()
        assignments = [{"processed_id": r["processed_id"], "topic_id": r["topic_id"]} for r in rows]

    # 2. Synthesize Insights for Q1 - Q8
    logger.info("Step 2: Synthesizing narrative insights for Research Questions Q1 - Q8...")
    insight_gen = get_insight_generator()
    run_id = db.create_run()

    insights = insight_gen.generate_all(
        topics=topics,
        processed_reviews=processed_reviews,
        review_topic_assignments=assignments,
        run_id=run_id,
    )

    logger.info("Saving insights to database...")
    for ins in insights:
        db.insert_insight(ins, run_id=run_id)

    # 3. Analyze & Profile User Segments
    logger.info("Step 3: Profiling 6 behavioral user segments...")
    segment_analyzer = get_segment_analyzer()
    segments = segment_analyzer.analyze_segments(processed_reviews, raw_reviews)

    logger.info("Saving segment profiles to database...")
    db.insert_segments(segments, run_id=run_id)

    # 4. Save Output Reports
    logger.info("Step 4: Saving Phase 4 output reports...")

    json_path = output_dir / "phase4_insights_and_segments.json"
    report_data = {
        "timestamp": datetime.now().isoformat(),
        "total_insights": len(insights),
        "total_segments": len(segments),
        "avg_confidence_score": round(
            sum(i["confidence_score"] for i in insights) / max(len(insights), 1), 4
        ),
        "insights": insights,
        "user_segments": segments,
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)

    csv_path = output_dir / "phase4_insights_summary.csv"
    with open(csv_path, "w", encoding="utf-8") as f:
        f.write("research_question,title,confidence_score,source_count,affected_segment,recommendation\n")
        for i in insights:
            rec_clean = i["recommendation"].replace(",", " ").replace("\n", " ")
            title_clean = i["title"].replace(",", " ")
            f.write(f"{i['research_question']},{title_clean},{i['confidence_score']},{i['source_count']},{i['affected_segment']},\"{rec_clean}\"\n")

    elapsed = time.time() - start_time
    logger.info("=" * 60)
    logger.info("  PHASE 4 COMPLETE - INSIGHT & SEGMENTATION SUMMARY")
    logger.info("=" * 60)
    logger.info(f"  Insights Generated        : {len(insights)} / 8 Research Questions")
    logger.info(f"  Avg Confidence Score       : {report_data['avg_confidence_score']}")
    logger.info(f"  User Segments Profiled    : {len(segments)}")
    logger.info(f"  Time Elapsed               : {elapsed:.2f}s")
    logger.info("  Artifacts Saved To         :")
    logger.info(f"   - {json_path}")
    logger.info(f"   - {csv_path}")
    logger.info("=" * 60)

    # Print summary table
    logger.info("\n  Research Question Insights Summary:")
    for i in insights:
        logger.info(f"    {i['research_question']:4s} | Conf: {i['confidence_score']:.2f} | Segment: {i['affected_segment']}")

    return report_data


if __name__ == "__main__":
    main()
