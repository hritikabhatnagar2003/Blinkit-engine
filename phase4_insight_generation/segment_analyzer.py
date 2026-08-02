"""
phase4_insight_generation/segment_analyzer.py
------------------------------------------------
Phase 4 User Segment Analysis Engine.
Classifies customer feedback into 6 behavioral archetypes:
1. Category Loyalists
2. Cautious Explorers
3. Adventurous Explorers
4. Frustrated Disengagers
5. Autopilot Shoppers
6. Feature Requesters

Calculates explorer vs. loyalist conversion ratios and segment profiles.
"""

import json
import logging
import re
from collections import defaultdict, Counter
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)

SEGMENT_DEFINITIONS = {
    "Category Loyalists": {
        "description": (
            "Users who exclusively buy from 1-2 familiar categories every week. "
            "Strong habit loops, low curiosity signals. Represent ~35% of MACs."
        ),
        "keywords": ["always", "same", "every week", "routine", "repeat", "regular", "usual", "habit", "grocery only"],
        "anti_keywords": ["trying", "exploring", "new", "discovered", "first time"],
        "rating_range": (3, 5),
        "icon": "🔁",
        "color": "#E74C3C",
    },
    "Cautious Explorers": {
        "description": (
            "Users who want to explore new categories but are held back by trust deficit "
            "and information gaps. High potential for conversion with targeted nudges."
        ),
        "keywords": ["hesitate", "afraid", "trust", "risk", "unsure", "need to know", "reviews", "before trying", "scared"],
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
        "keywords": ["exploring", "trying", "first time", "discovered", "love new", "curious", "experimenting", "variety"],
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
        "keywords": ["frustrated", "disappoint", "bad", "poor", "issue", "problem", "crash", "worst", "refund", "scam"],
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
        "keywords": ["autopilot", "muscle memory", "automatic", "without thinking", "reorder", "same cart", "lazy"],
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
        "keywords": ["wish", "want", "need", "should have", "would love", "feature", "better if", "suggest", "bundle", "recipe"],
        "anti_keywords": [],
        "rating_range": (2, 5),
        "icon": "💡",
        "color": "#16A085",
    },
}


class SegmentAnalyzer:
    """Classifies feedback and builds user segment profiles."""

    def classify_review(self, text: str, rating: float = None) -> str:
        """Assign a single review to its primary segment archetype."""
        text_lower = text.lower()
        scores = {}

        for seg_name, seg_def in SEGMENT_DEFINITIONS.items():
            hit_score = sum(2 for kw in seg_def["keywords"] if kw in text_lower)
            anti_penalty = sum(1 for akw in seg_def["anti_keywords"] if akw in text_lower)

            rating_match = 0
            if rating is not None:
                min_r, max_r = seg_def["rating_range"]
                if min_r <= rating <= max_r:
                    rating_match = 1

            total = hit_score - anti_penalty + rating_match
            scores[seg_name] = max(0, total)

        best_segment = max(scores, key=scores.get)
        return best_segment if scores[best_segment] > 0 else "Category Loyalists"

    def analyze_segments(
        self,
        processed_reviews: List[Dict],
        raw_reviews: List[Dict] = None,
    ) -> List[Dict]:
        """Group processed reviews into segment profiles."""
        raw_rating_map = {r["id"]: r.get("rating") for r in (raw_reviews or [])}

        segment_counts = Counter()
        segment_sentiments = defaultdict(list)
        segment_keywords = defaultdict(list)
        segment_quotes = defaultdict(list)

        for review in processed_reviews:
            clean_text = review.get("clean_text", "")
            if not clean_text:
                continue

            raw_id = review.get("raw_id")
            rating = raw_rating_map.get(raw_id)
            seg_name = self.classify_review(clean_text, rating)

            segment_counts[seg_name] += 1
            segment_sentiments[seg_name].append(review.get("sentiment_score", 0.0))

            tokens = review.get("tokens", [])
            if isinstance(tokens, str):
                try:
                    tokens = json.loads(tokens)
                except Exception:
                    tokens = []

            if isinstance(tokens, list):
                for tok in tokens:
                    if isinstance(tok, str):
                        segment_keywords[seg_name].append(tok)
                    elif isinstance(tok, (list, tuple)) and tok and isinstance(tok[0], str):
                        segment_keywords[seg_name].append(tok[0])

            if len(segment_quotes[seg_name]) < 4 and len(clean_text) > 30:
                segment_quotes[seg_name].append(clean_text)

        result = []
        for name, defn in SEGMENT_DEFINITIONS.items():
            count = segment_counts[name]
            sents = segment_sentiments[name]
            avg_sent = round(sum(sents) / max(len(sents), 1), 4)

            top_kw = [
                word for word, _ in Counter(segment_keywords[name]).most_common(8)
                if len(word) > 2
            ]

            result.append({
                "segment_name": name,
                "description": defn["description"],
                "review_count": count,
                "avg_sentiment": avg_sent,
                "defining_keywords": json.dumps(top_kw),
                "example_quotes": json.dumps(segment_quotes[name][:3]),
            })

        logger.info(f"[SegmentAnalyzer] Profiled {len(result)} user segments")
        return result


_ANALYZER_INSTANCE = None


def get_segment_analyzer() -> SegmentAnalyzer:
    global _ANALYZER_INSTANCE
    if _ANALYZER_INSTANCE is None:
        _ANALYZER_INSTANCE = SegmentAnalyzer()
    return _ANALYZER_INSTANCE
