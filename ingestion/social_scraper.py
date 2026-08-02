"""
ingestion/social_scraper.py
----------------------------
Placeholder for live social media scraping (Twitter/X, Instagram threads).
Uses snscrape or Apify free tier where available,
with fallback to the review_simulator for social posts.
"""

import logging
from typing import List, Dict
from ingestion.review_simulator import generate_social_media_posts

logger = logging.getLogger(__name__)


def scrape_social(count: int = 200) -> List[Dict]:
    """
    Attempt to scrape live social posts about Blinkit.
    Falls back to simulated social media posts.

    Live options (uncomment when credentials available):
    - snscrape for Twitter/X (no API key needed, public tweets)
    - Apify free tier for Instagram
    """
    # ── Attempt snscrape (no API key needed) ────────────────
    try:
        import snscrape.modules.twitter as sntwitter

        queries = [
            "blinkit new category lang:en",
            "blinkit explore shopping lang:en",
            "blinkit discovery lang:en",
        ]
        results = []
        seen = set()

        for query in queries:
            for tweet in sntwitter.TwitterSearchScraper(query).get_items():
                if len(results) >= count:
                    break
                if tweet.id in seen:
                    continue
                seen.add(tweet.id)
                results.append({
                    "source": "social_media",
                    "external_id": f"tw_{tweet.id}",
                    "text": tweet.content,
                    "rating": None,
                    "author": tweet.user.username,
                    "date": tweet.date.strftime("%Y-%m-%d"),
                    "url": tweet.url,
                    "raw_json": {"platform": "twitter", "likes": tweet.likeCount},
                    "language": "en",
                })

        if results:
            logger.info(f"Scraped {len(results)} live social media posts")
            return results

    except ImportError:
        logger.info("snscrape not available. Using simulated social media posts.")
    except Exception as e:
        logger.warning(f"Social scraping failed: {e}. Using simulated posts.")

    # ── Fallback: simulated posts ─────────────────────────────
    return generate_social_media_posts(count)
