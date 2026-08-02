"""
engine/segment_analyzer.py
----------------------------
Identifies and profiles user behavioral segments from review data.
Segments: Category Loyalists, Cautious Explorers, Frustrated Users,
          Adventurous Explorers, Habit-Aware Users, Feature Requesters.
"""

import json
import logging
import re
from collections import defaultdict, Counter
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)

# ── Segment definitions ───────────────────────────────────────
SEGMENT_DEFINITIONS = {
    "Category Loyalists": {
        "description": (
            "Users who exclusively buy from 1-2 familiar categories every week. "
            "Strong habit loops, low curiosity signals. Represent ~35% of MACs."
        ),
        "keywords": ["always", "same", "every week", "routine", "repeat", "regular", "usual", "habit"],
        "anti_keywords": ["trying", "exploring", "new", "discovered", "first time"],
        "rating_range": (3, 5),
        "icon": "🔁",
        "color": "#E74C3C",
    },
    "Cautious Explorers": {
        "description": (
            "Users who want to explore new categories but are held back by trust deficit "
            "and information gaps. High potential for conversion with the right nudge."
        ),
        "keywords": ["hesitate", "afraid", "trust", "risk", "unsure", "need to know", "reviews", "before trying"],
        "anti_keywords": ["always", "routine", "same"],
        "rating_range": (2, 4),
        "icon": "🤔",
        "color": "#F39C12",
    },
    "Adventurous Explorers": {
        "description": (
            "Power users who actively seek new categories and products. "
            "High lifetime value and brand advocates. ~15% of MACs."
        ),
        "keywords": ["exploring", "trying", "first time", "discovered", "love new", "curious", "experimenting"],
        "anti_keywords": ["afraid", "hesitate", "frustrated", "bad"],
        "rating_range": (4, 5),
        "icon": "🚀",
        "color": "#27AE60",
    },
    "Frustrated Disengagers": {
        "description": (
            "Users experiencing friction in discovery or quality. High churn risk. "
            "Frustrations prevent cross-category exploration entirely."
        ),
        "keywords": ["frustrated", "disappoint", "bad", "poor", "issue", "problem", "crash", "worst"],
        "anti_keywords": ["love", "amazing", "great", "exploring"],
        "rating_range": (1, 2),
        "icon": "😤",
        "color": "#8E44AD",
    },
    "Autopilot Shoppers": {
        "description": (
            "Users who shop on autopilot — reordering the same cart without thinking. "
            "Not dissatisfied, just disengaged from discovery. ~30% of MACs."
        ),
        "keywords": ["autopilot", "muscle memory", "automatic", "without thinking", "reorder", "same cart"],
        "anti_keywords": ["exploring", "trying", "frustrated"],
        "rating_range": (3, 5),
        "icon": "😴",
        "color": "#2980B9",
    },
    "Feature Requesters": {
        "description": (
            "Users actively articulating what Blinkit should build. "
            "High product feedback signal. Wish-list driven behavior."
        ),
        "keywords": ["wish", "want", "need", "should have", "would love", "feature", "better if", "suggest"],
        "anti_keywords": [],
        "rating_range": (2, 5),
        "icon": "💡",
        "color": "#16A085",
    },
}


class SegmentAnalyzer:
    """
    Classifies processed reviews into behavioral segments.
    Generates segment profiles with example quotes and stats.
    """

    def classify_review(self, text: str, rating: float = None) -> str:
        """Assign a single review to its primary segment."""
        text_lower = text.lower()
        scores = {}

        for seg_name, seg_def in SEGMENT_DEFINITIONS.items():
            # Keyword match score
            keyword_hits = sum(
                1 for kw in seg_def["keywords"] if kw in text_lower
            )
            anti_hits = sum(
                1 for kw in seg_def["anti_keywords"] if kw in text_lower
            )
            score = keyword_hits - (anti_hits * 0.5)

            # Rating alignment bonus
            if rating is not None:
                low, high = seg_def["rating_range"]
                if low <= rating <= high:
                    score += 0.3

            scores[seg_name] = score

        best_segment = max(scores, key=scores.get)
        if scores[best_segment] <= 0:
            # No signal — assign by rating
            if rating and rating >= 4:
                return "Adventurous Explorers"
            elif rating and rating <= 2:
                return "Frustrated Disengagers"
            else:
                return "Autopilot Shoppers"

        return best_segment

    def analyze_segments(
        self,
        processed_reviews: List[Dict],
        raw_reviews: List[Dict],
    ) -> List[Dict]:
        """
        Classify all reviews and build segment profiles.

        Returns list of segment records ready for DB insertion.
        """
        # Build raw_id → rating lookup
        rating_map = {r["id"]: r.get("rating") for r in raw_reviews}

        # Classify each review
        segment_reviews = defaultdict(list)
        segment_sentiments = defaultdict(list)

        for review in processed_reviews:
            rating = rating_map.get(review.get("raw_id"))
            text = review.get("clean_text", "")
            segment = self.classify_review(text, rating)
            segment_reviews[segment].append(review)
            segment_sentiments[segment].append(review.get("sentiment_score", 0.0))

        # Build segment profiles
        segment_records = []
        for seg_name, seg_def in SEGMENT_DEFINITIONS.items():
            reviews = segment_reviews.get(seg_name, [])
            sentiments = segment_sentiments.get(seg_name, [])

            # Pick example quotes (high signal, varied)
            example_quotes = [
                r.get("clean_text", "")[:200]
                for r in reviews[:5]
                if len(r.get("clean_text", "")) > 30
            ]

            # Top defining keywords found in actual reviews
            all_text = " ".join(r.get("clean_text", "") for r in reviews)
            found_kws = [
                kw for kw in seg_def["keywords"]
                if kw in all_text.lower()
            ][:6]

            avg_sentiment = (
                round(sum(sentiments) / len(sentiments), 4)
                if sentiments else 0.0
            )

            segment_records.append({
                "segment_name": seg_name,
                "description": seg_def["description"],
                "defining_keywords": found_kws,
                "review_count": len(reviews),
                "avg_sentiment": avg_sentiment,
                "dominant_topic": None,  # filled post topic modeling
                "example_quotes": example_quotes,
                "icon": seg_def["icon"],
                "color": seg_def["color"],
            })

        logger.info(f"Segmented {len(processed_reviews)} reviews into {len(segment_records)} segments")
        return segment_records

    def get_segment_distribution(self, segment_records: List[Dict]) -> Dict:
        """Return % distribution across segments."""
        total = sum(s["review_count"] for s in segment_records)
        if total == 0:
            return {}
        return {
            s["segment_name"]: round(s["review_count"] / total * 100, 1)
            for s in segment_records
        }

    def get_explorer_vs_loyalist_ratio(self, segment_records: List[Dict]) -> Dict:
        """Key metric: Explorer vs Loyalist ratio."""
        explorer_count = 0
        loyalist_count = 0
        for seg in segment_records:
            name = seg["segment_name"]
            if "Explor" in name or "Adventurous" in name:
                explorer_count += seg["review_count"]
            elif "Loyalist" in name or "Autopilot" in name:
                loyalist_count += seg["review_count"]

        total = explorer_count + loyalist_count
        return {
            "explorer_pct": round(explorer_count / total * 100, 1) if total else 0,
            "loyalist_pct": round(loyalist_count / total * 100, 1) if total else 0,
            "explorer_count": explorer_count,
            "loyalist_count": loyalist_count,
        }

    def get_high_potential_segments(self, segment_records: List[Dict]) -> List[str]:
        """Identify segments with highest conversion potential."""
        # Cautious Explorers and Feature Requesters have highest upside
        high_potential = ["Cautious Explorers", "Feature Requesters", "Autopilot Shoppers"]
        return [
            s["segment_name"] for s in segment_records
            if s["segment_name"] in high_potential and s["review_count"] > 0
        ]


# ── Singleton ────────────────────────────────────────────────
_analyzer: SegmentAnalyzer = None


def get_segment_analyzer() -> SegmentAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = SegmentAnalyzer()
    return _analyzer
