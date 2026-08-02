"""
run_pipeline.py
----------------
Master pipeline orchestrator for the Blinkit Discovery Engine.
Runs all 6 phases sequentially with full logging and progress tracking.

Usage:
    python run_pipeline.py
    python run_pipeline.py --skip-ingestion   # reuse existing data
    python run_pipeline.py --demo             # fast demo with mock data only
"""

import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

# ── Setup logging (UTF-8 safe for Windows cp1252 consoles) ──────
import io
_stdout_utf8 = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[
        logging.StreamHandler(_stdout_utf8),
        logging.FileHandler("pipeline.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("pipeline")

# ── Imports ───────────────────────────────────────────────────
from config import (
    PLAY_STORE_APP_ID, PLAY_STORE_REVIEW_COUNT,
    REDDIT_SUBREDDITS, REDDIT_SEARCH_QUERIES, REDDIT_POST_LIMIT,
    SIMULATED_REVIEW_COUNT, EMBEDDING_MODEL,
)
from storage.database import get_db


def phase_banner(phase_num: int, title: str):
    line = "-" * 60
    logger.info(f"\n{line}")
    logger.info(f"  PHASE {phase_num}: {title}")
    logger.info(f"{line}")


def run_pipeline(skip_ingestion: bool = False, demo: bool = False):
    start_time = time.time()
    db = get_db()
    run_id = db.create_run()
    logger.info(f"🚀 Pipeline run started | run_id={run_id}")

    # ──────────────────────────────────────────────────────────
    # PHASE 1: DATA INGESTION
    # ──────────────────────────────────────────────────────────
    phase_banner(1, "DATA INGESTION")

    if not skip_ingestion:
        # Play Store
        from ingestion.play_store_scraper import scrape_play_store
        ps_reviews = scrape_play_store(
            PLAY_STORE_APP_ID,
            count=50 if demo else PLAY_STORE_REVIEW_COUNT,
        )
        ps_inserted = db.bulk_insert_raw_reviews(ps_reviews)
        logger.info(f"✓ Play Store: {ps_inserted} reviews inserted")

        # Reddit
        from ingestion.reddit_scraper import scrape_reddit
        reddit_posts = scrape_reddit(
            subreddits=REDDIT_SUBREDDITS[:2] if demo else REDDIT_SUBREDDITS,
            queries=REDDIT_SEARCH_QUERIES[:2] if demo else REDDIT_SEARCH_QUERIES,
            post_limit=25 if demo else REDDIT_POST_LIMIT,
        )
        rd_inserted = db.bulk_insert_raw_reviews(reddit_posts)
        logger.info(f"✓ Reddit: {rd_inserted} posts inserted")

        # Social media
        from ingestion.social_scraper import scrape_social
        social_posts = scrape_social(count=50 if demo else 200)
        sm_inserted = db.bulk_insert_raw_reviews(social_posts)
        logger.info(f"✓ Social Media: {sm_inserted} posts inserted")

        # Product reviews (simulated)
        from ingestion.review_simulator import generate_synthetic_reviews
        prod_reviews = generate_synthetic_reviews(
            count=100 if demo else SIMULATED_REVIEW_COUNT
        )
        pr_inserted = db.bulk_insert_raw_reviews(prod_reviews)
        logger.info(f"✓ Product Reviews: {pr_inserted} reviews inserted")

    # ──────────────────────────────────────────────────────────
    # PHASE 2: NLP PROCESSING PIPELINE
    # ──────────────────────────────────────────────────────────
    phase_banner(2, "NLP PROCESSING PIPELINE")

    from processing.cleaner import get_cleaner
    from processing.sentiment_analyzer import get_sentiment_analyzer
    from processing.entity_extractor import get_extractor
    from processing.aspect_analyzer import get_aspect_analyzer

    cleaner = get_cleaner()
    sentiment_analyzer = get_sentiment_analyzer()
    entity_extractor = get_extractor()
    aspect_analyzer = get_aspect_analyzer()

    raw_reviews = db.get_unprocessed_reviews(limit=5000)
    logger.info(f"Processing {len(raw_reviews)} unprocessed reviews...")

    processed_ids = []
    batch_size = 32

    for i in range(0, len(raw_reviews), batch_size):
        batch = raw_reviews[i:i + batch_size]
        texts = [r.get("text", "") for r in batch]
        ratings = [r.get("rating") for r in batch]

        # Clean
        cleaned = cleaner.batch_clean(texts)

        # Sentiment (batch)
        clean_texts = [c[0] for c in cleaned]
        sentiments = sentiment_analyzer.batch_analyze(clean_texts, ratings)

        for j, (review, (clean_text, is_valid, lang), sentiment) in enumerate(
            zip(batch, cleaned, sentiments)
        ):
            if not is_valid or lang not in ("en", "unknown"):
                continue

            # Extract entities & keywords
            extracted = entity_extractor.extract_all(clean_text)

            processed_data = {
                "raw_id": review["id"],
                "clean_text": clean_text,
                "tokens": extracted.get("keywords", []),
                "keywords": extracted.get("keywords", []),
                "bigrams": extracted.get("bigrams", []),
                "sentiment_label": sentiment["label"],
                "sentiment_score": sentiment["score"],
                "entities": extracted.get("entities", []),
                "categories_mentioned": extracted.get("categories_mentioned", []),
                "word_count": extracted.get("word_count", 0),
            }

            proc_id = db.insert_processed_review(processed_data)
            if proc_id:
                processed_ids.append(proc_id)

        if (i // batch_size) % 5 == 0:
            logger.info(f"  Processed {min(i + batch_size, len(raw_reviews))}/{len(raw_reviews)}")

    logger.info(f"✓ Processed {len(processed_ids)} reviews")

    # Aspect analysis
    all_processed = db.get_all_processed_reviews()
    aspect_records = aspect_analyzer.batch_analyze(all_processed[:1000])
    aspect_count = db.insert_aspect_sentiments(aspect_records)
    logger.info(f"✓ Aspect sentiments: {aspect_count} records")

    # ──────────────────────────────────────────────────────────
    # PHASE 3: THEME DISCOVERY
    # ──────────────────────────────────────────────────────────
    phase_banner(3, "THEME DISCOVERY ENGINE")

    from engine.embedder import get_embedder
    from engine.topic_modeler import get_topic_modeler

    embedder = get_embedder()
    topic_modeler = get_topic_modeler()

    all_processed = db.get_all_processed_reviews()
    texts = [r.get("clean_text", "") for r in all_processed if r.get("clean_text")]

    if len(texts) < 10:
        logger.warning("Too few texts for topic modeling. Add more data.")
        texts = texts + ["placeholder text"] * (10 - len(texts))

    # Generate embeddings
    logger.info(f"Generating embeddings for {len(texts)} documents...")
    embeddings = embedder.embed_batch(texts, show_progress=not demo)

    # Store embeddings
    for i, review in enumerate(all_processed[:len(embeddings)]):
        if i < len(embeddings):
            db.insert_embedding(review["id"], embeddings[i], EMBEDDING_MODEL)

    # Topic modeling
    logger.info("Running BERTopic clustering...")
    topic_ids, topic_probs = topic_modeler.fit_transform(texts, embeddings)

    # Get topic metadata
    topic_records = topic_modeler.get_topic_info(texts, topic_ids)

    # Store review-topic assignments
    assignments = [
        {"processed_id": all_processed[i]["id"], "topic_id": topic_ids[i], "probability": 1.0}
        for i in range(min(len(all_processed), len(topic_ids)))
    ]
    db.insert_review_topic_assignments(assignments)

    # Enrich topics with sentiment
    topic_records = topic_modeler.enrich_with_sentiment(
        topic_records, assignments, all_processed
    )
    db.insert_topics(topic_records, run_id)

    logger.info(f"✓ Topics discovered: {len(topic_records)}")

    # ──────────────────────────────────────────────────────────
    # PHASE 4: INSIGHT GENERATION
    # ──────────────────────────────────────────────────────────
    phase_banner(4, "INSIGHT GENERATION")

    from engine.insight_generator import get_insight_generator
    from engine.segment_analyzer import get_segment_analyzer

    # Insights
    insight_gen = get_insight_generator()
    topics_from_db = db.get_topics(run_id)
    all_proc = db.get_all_processed_reviews()
    all_assignments = [
        {"processed_id": a["processed_id"], "topic_id": a["topic_id"]}
        for a in assignments
    ]

    insights = insight_gen.generate_all(
        topics=topics_from_db,
        processed_reviews=all_proc,
        review_topic_assignments=all_assignments,
        run_id=run_id,
    )

    for insight in insights:
        db.insert_insight(insight, run_id)

    logger.info(f"✓ Insights generated: {len(insights)}")

    # User segments
    segment_analyzer = get_segment_analyzer()
    raw_all = db.get_all_raw_reviews()
    segments = segment_analyzer.analyze_segments(all_proc, raw_all)
    db.insert_segments(segments, run_id)
    logger.info(f"✓ User segments identified: {len(segments)}")

    # ──────────────────────────────────────────────────────────
    # PHASE 5: VALIDATION
    # ──────────────────────────────────────────────────────────
    phase_banner(5, "PIPELINE VALIDATION")

    from engine.validator import get_validator

    validator = get_validator()
    insights_from_db = db.get_insights(run_id)

    validation_results = validator.run_full_validation(
        texts=texts,
        topics=topics_from_db,
        processed_reviews=all_proc,
        raw_reviews=raw_all,
        review_topic_assignments=all_assignments,
        insights=insights_from_db,
        run_id=run_id,
    )

    for result in validation_results:
        db.insert_validation_result(result, run_id)

    passed = sum(1 for r in validation_results if r.get("passed"))
    logger.info(f"[OK] Validation: {passed}/{len(validation_results)} checks passed")

    # ===========================================================
    # COMPLETE
    # ===========================================================
    elapsed = time.time() - start_time
    stats = {
        "total_reviews": len(raw_all) + len(raw_reviews),
        "topics_found": len(topic_records),
        "insights_generated": len(insights),
    }
    db.complete_run(run_id, stats)

    # Print summary
    sep = "=" * 60
    logger.info(f"\n{sep}")
    logger.info("  PIPELINE COMPLETE")
    logger.info(sep)
    logger.info(f"  Run ID:          {run_id}")
    logger.info(f"  Total Reviews:   {stats['total_reviews']}")
    logger.info(f"  Topics Found:    {stats['topics_found']}")
    logger.info(f"  Insights:        {stats['insights_generated']}")
    logger.info(f"  Validation:      {passed}/{len(validation_results)} passed")
    logger.info(f"  Time Elapsed:    {elapsed:.1f}s")
    logger.info(sep)
    logger.info("  Launch dashboard: python dashboard/app.py")
    logger.info("  Dashboard URL:   http://localhost:8050")
    logger.info(sep)

    return run_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Blinkit Discovery Engine Pipeline")
    parser.add_argument("--skip-ingestion", action="store_true",
                        help="Skip data ingestion (reuse existing DB data)")
    parser.add_argument("--demo", action="store_true",
                        help="Fast demo mode with smaller dataset")
    args = parser.parse_args()

    run_pipeline(
        skip_ingestion=args.skip_ingestion,
        demo=args.demo,
    )
