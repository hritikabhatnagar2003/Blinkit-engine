"""
ingestion/targeted_scraper.py
==============================
Targeted, relevance-filtered scraper for three real Blinkit feedback sources:

  1. Google Play Store  — com.grofers.customerapp
     https://play.google.com/store/apps/details?id=com.grofers.customerapp&hl=en-US

  2. Apple App Store    — Blinkit (ID: 960335206)
     https://apps.apple.com/in/app/blinkit-groceries-more/id960335206

  3. Consumer Complaints India
     https://www.consumercomplaints.in/bycompany/blinkit-a616132.html

Each review is scored for relevance to the 8 research questions.
Only reviews scoring above RELEVANCE_THRESHOLD are kept.
"""

import hashlib
import logging
import re
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# ── Relevance Scoring: keywords per research question ─────────
RQ_KEYWORDS = {
    "Q1_same_category": [
        "always", "same", "every week", "routine", "repeat", "habit",
        "same products", "same items", "only grocery", "only order",
        "every time", "never tried", "only use", "just groceries",
        "limited to", "stick to", "never explore",
    ],
    "Q2_exploration_barrier": [
        "hesitat", "afraid", "scared", "trust", "risk", "unfamiliar",
        "don't know", "don't trust", "not sure", "doubtful", "risky",
        "new category", "new section", "explore", "try something new",
        "barrier", "avoid", "unknown", "first time", "nervous",
    ],
    "Q3_discovery": [
        "found", "discover", "didn't know", "had no idea", "stumbled",
        "recommend", "suggest", "banner", "notification", "friend told",
        "saw on", "search", "browsing", "came across", "featured",
        "explore section", "accidental", "surprise",
    ],
    "Q4_habit": [
        "autopilot", "muscle memory", "automatic", "mindless", "lazy",
        "without thinking", "default", "reorder", "same cart",
        "don't think", "habit", "addicted", "reflex", "routine",
    ],
    "Q5_information_need": [
        "review", "rating", "ingredient", "description", "detail",
        "more info", "need to know", "before buying", "no information",
        "product info", "unsure", "no review", "return policy",
        "quality check", "fresh", "expire", "shelf life",
    ],
    "Q6_frustration": [
        "frustrat", "disappoint", "bad", "worst", "terrible", "horrible",
        "issue", "problem", "complaint", "scam", "cheat", "mislead",
        "poor quality", "wrong item", "missing", "refund", "no response",
        "pathetic", "useless", "broken", "crash", "slow app", "bug",
        "fake", "expired", "rotten", "damaged", "overcharged",
    ],
    "Q7_explorer_segment": [
        "trying new", "exploring", "experiment", "adventur", "curious",
        "love trying", "new things", "branched out", "first time",
        "surprised", "didn't expect", "discovered", "variety",
        "new category", "beyond grocery", "beyond food",
    ],
    "Q8_unmet_need": [
        "wish", "would like", "want", "need", "should have", "missing feature",
        "feature request", "better if", "could improve", "suggestion",
        "bundle", "recipe", "personali", "recommend me", "curated",
        "trending", "reward", "loyalty", "discount for trying",
    ],
}

# All unique keywords flattened for quick relevance check
ALL_KEYWORDS = list({kw for kws in RQ_KEYWORDS.values() for kw in kws})

# ── Thresholds ────────────────────────────────────────────────
RELEVANCE_THRESHOLD = 1        # min keyword hits to include a review
MAX_REVIEWS_PER_SOURCE = 500   # cap per source


def _relevance_score(text: str) -> Tuple[int, List[str]]:
    """
    Score a review for relevance to the 8 research questions.
    Returns (total_hits, list_of_matched_rqs).
    """
    text_lower = text.lower()
    total_hits = 0
    matched_rqs = []
    for rq, keywords in RQ_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in text_lower)
        if hits > 0:
            total_hits += hits
            matched_rqs.append(rq)
    return total_hits, matched_rqs


def _make_id(source_prefix: str, unique_str: str) -> str:
    return f"{source_prefix}_{hashlib.md5(unique_str.encode()).hexdigest()[:12]}"


def _normalize(
    source: str,
    text: str,
    rating: Optional[float],
    author: str,
    date: str,
    url: str,
    extra: dict = None,
) -> Dict:
    return {
        "source": source,
        "external_id": _make_id(source, text[:80] + date),
        "text": text.strip()[:3000],
        "rating": rating,
        "author": author,
        "date": date,
        "url": url,
        "raw_json": extra or {},
        "language": "en",
    }


# ═══════════════════════════════════════════════════════════════
# SOURCE 1 — Google Play Store
# ═══════════════════════════════════════════════════════════════

def scrape_play_store_targeted(
    app_id: str = "com.grofers.customerapp",
    count: int = 2000,
) -> List[Dict]:
    """
    Scrape Play Store reviews and filter for relevance to the
    8 research questions about category exploration.
    """
    logger.info(f"[Play Store] Fetching up to {count} reviews for {app_id}...")
    try:
        from google_play_scraper import reviews, Sort

        all_reviews = []
        # Fetch in batches across different sort orders to maximize diversity
        for sort_order in [Sort.NEWEST, Sort.MOST_RELEVANT]:
            batch, _ = reviews(
                app_id,
                lang="en",
                country="in",
                sort=sort_order,
                count=count // 2,
                filter_score_with=None,
            )
            all_reviews.extend(batch)
            time.sleep(1)

        logger.info(f"[Play Store] Raw fetched: {len(all_reviews)} reviews")

        results = []
        seen_ids = set()
        for r in all_reviews:
            review_id = r.get("reviewId", "")
            if review_id in seen_ids:
                continue
            seen_ids.add(review_id)

            text = r.get("content", "").strip()
            if not text or len(text) < 15:
                continue

            score, matched_rqs = _relevance_score(text)
            if score < RELEVANCE_THRESHOLD:
                continue

            date_obj = r.get("at", datetime.now())
            date_str = (
                date_obj.strftime("%Y-%m-%d")
                if hasattr(date_obj, "strftime")
                else str(date_obj)[:10]
            )

            # Use reviewId as primary key; fall back to hash of full text+date
            uid = review_id if review_id else f"{text[:120]}{date_str}"

            results.append(_normalize(
                source="play_store",
                text=text,
                rating=float(r.get("score", 0)),
                author=r.get("userName", "anonymous"),
                date=date_str,
                url=f"https://play.google.com/store/apps/details?id={app_id}",
                extra={
                    "review_id": review_id,
                    "thumbs_up": r.get("thumbsUpCount", 0),
                    "relevance_score": score,
                    "matched_rqs": matched_rqs,
                    "_uid": uid,
                },
            ))
            # Override external_id with stable review_id-based key
            results[-1]["external_id"] = _make_id("play_store", uid)

        logger.info(f"[Play Store] Relevant reviews kept: {len(results)}/{len(all_reviews)}")
        return results[:MAX_REVIEWS_PER_SOURCE]

    except ImportError:
        logger.warning("[Play Store] google-play-scraper not installed.")
        return []
    except Exception as e:
        logger.error(f"[Play Store] Scraping failed: {e}")
        return []


# ═══════════════════════════════════════════════════════════════
# SOURCE 2 — Apple App Store
# ═══════════════════════════════════════════════════════════════

def scrape_app_store_targeted(
    app_id: str = "960335206",
    country: str = "in",
    count: int = 500,
) -> List[Dict]:
    """
    Scrape App Store reviews using app-store-scraper and filter
    for relevance to the 8 research questions.
    """
    logger.info(f"[App Store] Fetching reviews for app_id={app_id}...")
    try:
        from app_store_scraper import AppStore

        app = AppStore(country=country, app_name="blinkit", app_id=int(app_id))
        app.review(how_many=count)
        raw_reviews = app.reviews

        logger.info(f"[App Store] Raw fetched: {len(raw_reviews)} reviews")

        if len(raw_reviews) == 0:
            logger.warning("[App Store] app-store-scraper returned 0 results. Using iTunes RSS fallback.")
            return _scrape_app_store_http(app_id, country, count)
        results = []
        for r in raw_reviews:
            text = str(r.get("review", "")).strip()
            if not text or len(text) < 15:
                continue

            score, matched_rqs = _relevance_score(text)
            if score < RELEVANCE_THRESHOLD:
                continue

            date_obj = r.get("date", datetime.now())
            date_str = (
                date_obj.strftime("%Y-%m-%d")
                if hasattr(date_obj, "strftime")
                else str(date_obj)[:10]
            )

            results.append(_normalize(
                source="app_store",
                text=text,
                rating=float(r.get("rating", 0)),
                author=r.get("userName", "anonymous"),
                date=date_str,
                url="https://apps.apple.com/in/app/blinkit-groceries-more/id960335206",
                extra={
                    "title": r.get("title", ""),
                    "relevance_score": score,
                    "matched_rqs": matched_rqs,
                },
            ))

        logger.info(f"[App Store] Relevant reviews kept: {len(results)}/{len(raw_reviews)}")
        return results[:MAX_REVIEWS_PER_SOURCE]

    except ImportError:
        logger.warning("[App Store] app-store-scraper not installed. Trying HTTP fallback.")
        return _scrape_app_store_http(app_id, country, count)
    except Exception as e:
        logger.warning(f"[App Store] app-store-scraper failed: {e}. Trying HTTP fallback.")
        return _scrape_app_store_http(app_id, country, count)


def _scrape_app_store_http(app_id: str, country: str, count: int) -> List[Dict]:
    """
    HTTP-based App Store review fetcher using the iTunes RSS feed.
    No library needed — Apple provides a public JSON feed.
    """
    logger.info(f"[App Store] Using iTunes RSS feed fallback...")
    results = []
    base_url = (
        f"https://itunes.apple.com/{country}/rss/customerreviews/"
        f"page={{page}}/id={app_id}/sortby=mostrecent/json"
    )

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    for page in range(1, 11):  # iTunes RSS gives up to 10 pages × 50 reviews = 500
        try:
            url = base_url.format(page=page)
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200:
                break

            data = resp.json()
            entries = data.get("feed", {}).get("entry", [])
            if not entries:
                break

            for entry in entries:
                # Skip non-review entries (e.g., app metadata at index 0)
                if "im:rating" not in entry:
                    continue

                text_raw = entry.get("content", {})
                text = (
                    text_raw.get("label", "") if isinstance(text_raw, dict) else str(text_raw)
                ).strip()

                if not text or len(text) < 15:
                    continue

                score, matched_rqs = _relevance_score(text)
                if score < RELEVANCE_THRESHOLD:
                    continue

                rating_raw = entry.get("im:rating", {})
                rating = float(
                    rating_raw.get("label", 0) if isinstance(rating_raw, dict) else rating_raw
                )

                author_raw = entry.get("author", {})
                author = (
                    author_raw.get("name", {}).get("label", "anonymous")
                    if isinstance(author_raw, dict)
                    else "anonymous"
                )

                date_raw = entry.get("updated", {})
                date_str = (
                    date_raw.get("label", "")[:10]
                    if isinstance(date_raw, dict)
                    else str(date_raw)[:10]
                ) or datetime.now().strftime("%Y-%m-%d")

                title_raw = entry.get("title", {})
                title = (
                    title_raw.get("label", "") if isinstance(title_raw, dict) else ""
                )

                results.append(_normalize(
                    source="app_store",
                    text=f"{title}. {text}" if title else text,
                    rating=rating,
                    author=author,
                    date=date_str,
                    url="https://apps.apple.com/in/app/blinkit-groceries-more/id960335206",
                    extra={
                        "title": title,
                        "relevance_score": score,
                        "matched_rqs": matched_rqs,
                        "page": page,
                    },
                ))

            time.sleep(0.5)

        except Exception as e:
            logger.warning(f"[App Store] Page {page} failed: {e}")
            break

    logger.info(f"[App Store] iTunes RSS: {len(results)} relevant reviews")
    return results[:MAX_REVIEWS_PER_SOURCE]


# ═══════════════════════════════════════════════════════════════
# SOURCE 3 — Consumer Complaints India
# ═══════════════════════════════════════════════════════════════

def scrape_consumer_complaints_targeted(
    url: str = "https://www.consumercomplaints.in/bycompany/blinkit-a616132.html",
    max_pages: int = 15,
) -> List[Dict]:
    """
    Scrape Blinkit complaints from consumercomplaints.in.
    These are highly relevant to Q2 (exploration barriers), Q5 (info needs),
    Q6 (frustrations), and Q8 (unmet needs).
    """
    logger.info(f"[ConsumerComplaints] Scraping up to {max_pages} pages from {url}")
    results = []
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.consumercomplaints.in/",
    }

    base_url = url.replace(".html", "")

    for page in range(1, max_pages + 1):
        page_url = url if page == 1 else f"{base_url}-p{page}.html"
        try:
            resp = requests.get(page_url, headers=headers, timeout=15)
            if resp.status_code == 404:
                logger.info(f"[ConsumerComplaints] Reached last page at {page-1}")
                break
            if resp.status_code != 200:
                logger.warning(f"[ConsumerComplaints] Page {page} returned {resp.status_code}")
                time.sleep(2)
                continue

            soup = BeautifulSoup(resp.text, "html.parser")
            complaints = _parse_consumer_complaints_page(soup, page_url)

            if not complaints:
                logger.info(f"[ConsumerComplaints] No complaints found on page {page}, stopping.")
                break

            for complaint in complaints:
                score, matched_rqs = _relevance_score(complaint["text"])
                if score < RELEVANCE_THRESHOLD:
                    continue
                complaint["raw_json"]["relevance_score"] = score
                complaint["raw_json"]["matched_rqs"] = matched_rqs
                results.append(complaint)

            logger.info(f"[ConsumerComplaints] Page {page}: {len(complaints)} complaints, "
                        f"{len(results)} relevant so far")

            if len(results) >= MAX_REVIEWS_PER_SOURCE:
                break

            time.sleep(1.5)  # polite delay

        except requests.exceptions.RequestException as e:
            logger.warning(f"[ConsumerComplaints] Request failed on page {page}: {e}")
            time.sleep(3)
        except Exception as e:
            logger.error(f"[ConsumerComplaints] Parse error on page {page}: {e}")

    logger.info(f"[ConsumerComplaints] Total relevant complaints: {len(results)}")
    return results[:MAX_REVIEWS_PER_SOURCE]


def _parse_consumer_complaints_page(soup: BeautifulSoup, page_url: str) -> List[Dict]:
    """Parse complaint entries from a single consumercomplaints.in page."""
    results = []

    # Primary: each complaint is a div.complaint or article, with a link to detail page
    complaint_containers = (
        soup.select("div.complaint-box")
        or soup.select("div.complaints-listing div.col-md-12")
        or soup.select("article")
        or soup.select("div[class*='complaint']")
    )

    # Broader fallback — find anchored headings with linked complaint titles
    if not complaint_containers:
        complaint_containers = soup.select("h2 a, h3 a, h4 a")
        if complaint_containers:
            # Re-group: use parent divs
            complaint_containers = list({a.find_parent("div") or a for a in complaint_containers})

    if not complaint_containers:
        # Last resort: any div with 100+ chars mentioning blinkit
        complaint_containers = [
            div for div in soup.find_all("div", recursive=True)
            if 100 < len(div.get_text(strip=True)) < 5000
            and any(kw in div.get_text().lower() for kw in
                    ["blinkit", "grofers", "order", "refund", "delivery", "expired", "scam"])
        ][:30]

    for i, container in enumerate(complaint_containers[:30]):
        text_parts = []

        # Grab heading/title
        for tag in container.select("h1, h2, h3, h4, .title, .complaint-title, strong"):
            t = tag.get_text(separator=" ", strip=True)
            if t and len(t) > 5:
                text_parts.append(t)
                break  # one title is enough

        # Grab body paragraphs
        for tag in container.select("p, .description, .complaint-body, .content, .summary"):
            t = tag.get_text(separator=" ", strip=True)
            if t and len(t) > 20:
                text_parts.append(t)

        # If still empty, use full container text
        if not text_parts or sum(len(p) for p in text_parts) < 40:
            raw = container.get_text(separator=" ", strip=True)
            # Strip nav/UI noise
            raw = re.sub(r'\s+', ' ', raw)[:2000]
            if len(raw) > 40:
                text_parts = [raw]

        full_text = " | ".join(p for p in text_parts if p).strip()
        if not full_text or len(full_text) < 20:
            continue

        # Date
        date_str = datetime.now().strftime("%Y-%m-%d")
        for date_tag in container.select("time, .date, [datetime], .posted, .ago, .timestamp"):
            candidate = (
                date_tag.get("datetime", "")[:10]
                or date_tag.get("content", "")[:10]
                or date_tag.get_text(strip=True)[:20]
            )
            if candidate and re.search(r'\d{4}', candidate):
                date_str = candidate[:10]
                break

        # Author
        author = "consumer_complaint_user"
        for atag in container.select(".author, .user, .username, .poster, .name"):
            a = atag.get_text(strip=True)
            if a and len(a) < 60:
                author = a
                break

        # Unique complaint link (critical for deduplication)
        link_tag = container.select_one("a[href]")
        complaint_url = page_url
        if link_tag:
            href = link_tag.get("href", "")
            if href.startswith("/"):
                complaint_url = "https://www.consumercomplaints.in" + href
            elif href.startswith("http"):
                complaint_url = href

        # Build a highly unique external_id: page + position + text snippet
        uid = f"{page_url}::pos{i}::{date_str}::{full_text[:60]}"

        record = _normalize(
            source="consumer_complaint",
            text=full_text,
            rating=1.0,
            author=author,
            date=date_str,
            url=complaint_url,
            extra={"page_url": page_url, "position": i},
        )
        # Override external_id with unique position-based key
        record["external_id"] = _make_id("cc", uid)
        results.append(record)

    return results


# ═══════════════════════════════════════════════════════════════
# MASTER RUNNER
# ═══════════════════════════════════════════════════════════════

def run_targeted_scrape(
    play_store: bool = True,
    app_store: bool = True,
    consumer_complaints: bool = True,
    play_count: int = 2000,
    app_count: int = 500,
    complaint_pages: int = 15,
) -> Dict[str, List[Dict]]:
    """
    Run all targeted scrapers and return a dict with results per source.

    Returns:
        {
          "play_store": [...],
          "app_store": [...],
          "consumer_complaint": [...],
          "summary": {...}
        }
    """
    results = {}
    total = 0

    if play_store:
        ps = scrape_play_store_targeted("com.grofers.customerapp", count=play_count)
        results["play_store"] = ps
        total += len(ps)
        logger.info(f"Play Store: {len(ps)} relevant reviews")

    if app_store:
        ios = scrape_app_store_targeted("960335206", country="in", count=app_count)
        results["app_store"] = ios
        total += len(ios)
        logger.info(f"App Store: {len(ios)} relevant reviews")

    if consumer_complaints:
        cc = scrape_consumer_complaints_targeted(
            "https://www.consumercomplaints.in/bycompany/blinkit-a616132.html",
            max_pages=complaint_pages,
        )
        results["consumer_complaint"] = cc
        total += len(cc)
        logger.info(f"Consumer Complaints: {len(cc)} relevant complaints")

    # RQ coverage summary
    rq_counts = {rq: 0 for rq in RQ_KEYWORDS}
    for source_data in [v for k, v in results.items() if k != "summary"]:
        for review in source_data:
            for rq in review.get("raw_json", {}).get("matched_rqs", []):
                if rq in rq_counts:
                    rq_counts[rq] += 1

    results["summary"] = {
        "total_relevant": total,
        "rq_coverage": rq_counts,
        "sources": {k: len(v) for k, v in results.items() if k != "summary"},
    }

    return results


def get_relevance_report(results: Dict) -> str:
    """Print a human-readable coverage report."""
    summary = results.get("summary", {})
    lines = [
        "\n" + "=" * 60,
        "  TARGETED SCRAPE RELEVANCE REPORT",
        "=" * 60,
        f"  Total relevant reviews: {summary.get('total_relevant', 0)}",
        "",
        "  By Source:",
    ]
    for src, cnt in summary.get("sources", {}).items():
        lines.append(f"    {src:30s}: {cnt} reviews")

    lines += ["", "  RQ Coverage (reviews addressing each question):"]
    RQ_LABELS = {
        "Q1_same_category": "Q1 - Same Category Habit",
        "Q2_exploration_barrier": "Q2 - Exploration Barriers",
        "Q3_discovery": "Q3 - Discovery Channels",
        "Q4_habit": "Q4 - Habit Role",
        "Q5_information_need": "Q5 - Information Needs",
        "Q6_frustration": "Q6 - Frustrations",
        "Q7_explorer_segment": "Q7 - Explorer Segment",
        "Q8_unmet_need": "Q8 - Unmet Needs",
    }
    for rq, label in RQ_LABELS.items():
        count = summary.get("rq_coverage", {}).get(rq, 0)
        bar = "#" * min(count // 2, 30)
        lines.append(f"    {label:35s}: {count:4d} {bar}")

    lines.append("=" * 60)
    return "\n".join(lines)
