"""
run_targeted_scrape.py
-----------------------
Runs the targeted scraper for the three specified Blinkit feedback URLs,
stores all relevant reviews in the DB, and prints a coverage report.

Sources:
  - https://play.google.com/store/apps/details?id=com.grofers.customerapp&hl=en-US
  - https://apps.apple.com/in/app/blinkit-groceries-more/id960335206
  - https://www.consumercomplaints.in/bycompany/blinkit-a616132.html

Usage:
    python run_targeted_scrape.py
    python run_targeted_scrape.py --no-play-store   # skip Play Store
    python run_targeted_scrape.py --no-app-store    # skip App Store
    python run_targeted_scrape.py --quick           # 200 reviews, 5 complaint pages
"""

import argparse
import io
import json
import logging
import sys
from pathlib import Path

# UTF-8 stdout for Windows
_stdout_utf8 = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[
        logging.StreamHandler(_stdout_utf8),
        logging.FileHandler("targeted_scrape.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("targeted_scrape")

sys.path.insert(0, str(Path(__file__).parent))

from ingestion.targeted_scraper import run_targeted_scrape, get_relevance_report
from storage.database import get_db


def main(
    play_store: bool = True,
    app_store: bool = True,
    consumer_complaints: bool = True,
    play_count: int = 2000,
    app_count: int = 500,
    complaint_pages: int = 15,
):
    logger.info("=" * 60)
    logger.info("  BLINKIT TARGETED REVIEW SCRAPER")
    logger.info("=" * 60)
    logger.info("Sources:")
    if play_store:
        logger.info("  [1] Google Play Store (com.grofers.customerapp)")
    if app_store:
        logger.info("  [2] Apple App Store (id=960335206)")
    if consumer_complaints:
        logger.info("  [3] Consumer Complaints India (blinkit-a616132)")
    logger.info("=" * 60)

    # ── Run scrapers ──────────────────────────────────────────
    results = run_targeted_scrape(
        play_store=play_store,
        app_store=app_store,
        consumer_complaints=consumer_complaints,
        play_count=play_count,
        app_count=app_count,
        complaint_pages=complaint_pages,
    )

    # ── Store in DB ───────────────────────────────────────────
    db = get_db()
    total_inserted = 0

    for source_key, reviews in results.items():
        if source_key == "summary":
            continue
        inserted = db.bulk_insert_raw_reviews(reviews)
        total_inserted += inserted
        logger.info(f"DB insert [{source_key}]: {inserted}/{len(reviews)} new records")

    # ── Relevance Report ──────────────────────────────────────
    report = get_relevance_report(results)
    logger.info(report)

    # ── Save detailed report as JSON ──────────────────────────
    report_path = Path("data/outputs/targeted_scrape_report.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)

    report_data = {
        "summary": results.get("summary", {}),
        "db_inserted": total_inserted,
        "source_counts": {
            k: len(v) for k, v in results.items() if k != "summary"
        },
        "sample_reviews": {},
    }

    # Add 3 sample reviews per source
    for source_key, reviews in results.items():
        if source_key == "summary":
            continue
        samples = []
        for r in reviews[:3]:
            samples.append({
                "text": r["text"][:300],
                "rating": r["rating"],
                "date": r["date"],
                "matched_rqs": r.get("raw_json", {}).get("matched_rqs", []),
                "relevance_score": r.get("raw_json", {}).get("relevance_score", 0),
            })
        report_data["sample_reviews"][source_key] = samples

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)

    logger.info(f"\nDetailed report saved: {report_path}")
    logger.info(f"Total new reviews inserted to DB: {total_inserted}")
    logger.info("\nNext step: python run_pipeline.py --skip-ingestion")
    logger.info("  (Re-runs NLP + topics + insights on the new data)")

    return total_inserted


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Blinkit Targeted Review Scraper")
    parser.add_argument("--no-play-store", action="store_true")
    parser.add_argument("--no-app-store", action="store_true")
    parser.add_argument("--no-complaints", action="store_true")
    parser.add_argument("--quick", action="store_true",
                        help="Quick mode: 200 Play Store reviews, 5 complaint pages")
    args = parser.parse_args()

    main(
        play_store=not args.no_play_store,
        app_store=not args.no_app_store,
        consumer_complaints=not args.no_complaints,
        play_count=200 if args.quick else 2000,
        app_count=100 if args.quick else 500,
        complaint_pages=5 if args.quick else 15,
    )
