"""
phase3_theme_discovery/run_phase3.py
------------------------------------
Standalone execution entry point for Phase 3: Theme Discovery Engine.

Workflow:
1. Loads processed clean reviews from SQLite storage.
2. Generates 384-dimensional dense semantic embeddings using sentence-transformers (all-MiniLM-L6-v2).
3. Fits BERTopic (UMAP dimensionality reduction + HDBSCAN density clustering + c-TF-IDF keyword extraction).
4. Maps discovered clusters to the 8 strategic Research Questions (Q1 - Q8).
5. Enriches topics with document counts, sentiment scores, and coherence metrics.
6. Persists topic representations and document-topic assignments to SQLite DB.
7. Saves JSON metrics, CSV exports, and visualization artifacts to phase3_theme_discovery/outputs/.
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
        logging.FileHandler("phase3.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("phase3")

# Include root directory in sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from storage.database import get_db
from phase3_theme_discovery.embedder import get_embedder
from phase3_theme_discovery.topic_modeler import get_topic_modeler, RQ_KEYWORD_MAP


def main():
    start_time = time.time()
    logger.info("=" * 60)
    logger.info("  BLINKIT DISCOVERY ENGINE - PHASE 3: THEME DISCOVERY")
    logger.info("=" * 60)

    db = get_db()
    output_dir = Path(__file__).parent / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Fetch clean processed reviews from SQLite
    logger.info("Step 1: Fetching clean processed reviews from SQLite DB...")
    processed_reviews = db.get_all_processed_reviews()
    if not processed_reviews:
        logger.error("No processed reviews found in database! Please run Phase 2 first.")
        return

    logger.info(f"Loaded {len(processed_reviews)} clean processed reviews.")
    texts = [r["clean_text"] for r in processed_reviews if r.get("clean_text")]
    review_ids = [r["id"] for r in processed_reviews if r.get("clean_text")]

    # 2. Generate Semantic Embeddings (all-MiniLM-L6-v2)
    logger.info("Step 2: Generating 384-dim semantic embeddings via sentence-transformers...")
    embedder = get_embedder()
    embeddings = embedder.embed_batch(texts, show_progress=True)
    logger.info(f"Embeddings shape: {embeddings.shape}")

    # Store embeddings into database
    logger.info("Saving embeddings to database...")
    db.insert_embeddings_batch(review_ids, embeddings, model_name=embedder.MODEL_NAME)

    # 3. Fit BERTopic Model
    logger.info("Step 3: Fitting BERTopic (UMAP + HDBSCAN + c-TF-IDF)...")
    topic_modeler = get_topic_modeler()
    topic_ids, probs = topic_modeler.fit_transform(texts, embeddings)

    # Build assignments
    assignments = [
        {"processed_id": review_ids[i], "topic_id": topic_ids[i], "probability": 1.0}
        for i in range(len(review_ids))
    ]

    # Save document-topic assignments
    logger.info("Saving document-topic assignments to database...")
    db.insert_review_topic_assignments(assignments)

    # 4. Extract Topic Metadata & Map to Research Questions
    logger.info("Step 4: Extracting topic metadata & mapping to Research Questions Q1-Q8...")
    topic_records = topic_modeler.get_topic_info(texts, topic_ids)

    # Enrich with sentiment scores
    topic_records = topic_modeler.enrich_with_sentiment(
        topic_records, assignments, processed_reviews
    )

    # Store topics into database
    run_id = db.create_run()
    db.insert_topics(topic_records, run_id=run_id)

    # 5. Export Phase 3 Output Artifacts
    logger.info("Step 5: Exporting Phase 3 artifacts & visualizations...")

    # RQ Coverage Summary
    rq_summary = {f"Q{i}": [] for i in range(1, 9)}
    for rec in topic_records:
        rq = rec["research_question"]
        if rq in rq_summary:
            rq_summary[rq].append({
                "topic_id": rec["topic_id"],
                "label": rec["label"],
                "doc_count": rec["doc_count"],
                "avg_sentiment": rec["avg_sentiment"],
                "top_words": json.loads(rec["top_words"]) if isinstance(rec["top_words"], str) else rec["top_words"],
            })

    # Save JSON Report
    json_path = output_dir / "phase3_discovered_themes.json"
    report_data = {
        "timestamp": datetime.now().isoformat(),
        "total_documents": len(texts),
        "total_topics_discovered": len(topic_records),
        "outlier_count": sum(1 for t in topic_ids if t == -1),
        "topics": topic_records,
        "rq_mapping_summary": rq_summary,
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)

    # Save CSV summary
    csv_path = output_dir / "phase3_topics_summary.csv"
    with open(csv_path, "w", encoding="utf-8") as f:
        f.write("topic_id,research_question,label,doc_count,avg_sentiment,coherence_score,top_words\n")
        for r in topic_records:
            words = ";".join(json.loads(r["top_words"]) if isinstance(r["top_words"], str) else r["top_words"])
            label_clean = r["label"].replace(",", " ")
            f.write(f"{r['topic_id']},{r['research_question']},{label_clean},{r['doc_count']},{r['avg_sentiment']},{r['coherence_score']},\"{words}\"\n")

    elapsed = time.time() - start_time
    logger.info("=" * 60)
    logger.info("  PHASE 3 COMPLETE - THEME DISCOVERY SUMMARY")
    logger.info("=" * 60)
    logger.info(f"  Total Documents Analyzed : {len(texts)}")
    logger.info(f"  Total Themes Discovered   : {len(topic_records)}")
    logger.info(f"  Outlier Documents        : {sum(1 for t in topic_ids if t == -1)}")
    logger.info(f"  Time Elapsed             : {elapsed:.2f}s")
    logger.info("  Artifacts Saved To       :")
    logger.info(f"   - {json_path}")
    logger.info(f"   - {csv_path}")
    logger.info("=" * 60)

    # Print RQ mapping table
    logger.info("\n  Research Question Topic Distribution:")
    for rq, topics in rq_summary.items():
        doc_cnt = sum(t["doc_count"] for t in topics)
        logger.info(f"    {rq:5s}: {len(topics)} topics, {doc_cnt:4d} reviews mapped")

    return report_data


if __name__ == "__main__":
    main()
