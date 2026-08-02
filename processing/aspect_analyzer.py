"""
processing/aspect_analyzer.py
-------------------------------
Aspect-Based Sentiment Analysis (ABSA) for shopping dimensions.
Identifies sentiment specifically for: delivery, pricing, discovery,
trust, product quality, app experience, customer service.
"""

import re
import logging
from typing import List, Dict, Tuple

logger = logging.getLogger(__name__)

# ── Aspect lexicons ───────────────────────────────────────────
ASPECTS = {
    "delivery": {
        "keywords": [
            "delivery", "deliver", "fast", "quick", "speed", "minutes", "arrive",
            "late", "slow", "time", "on time", "delay", "10 min", "15 min"
        ],
        "positive_indicators": ["fast", "quick", "amazing", "super fast", "on time", "10 min"],
        "negative_indicators": ["late", "slow", "delayed", "hours", "never arrived"],
    },
    "pricing": {
        "keywords": [
            "price", "cost", "expensive", "cheap", "affordable", "value",
            "money", "worth", "overpriced", "deal", "discount", "fee", "charge"
        ],
        "positive_indicators": ["affordable", "cheap", "value", "worth", "deal", "reasonable"],
        "negative_indicators": ["expensive", "overpriced", "costly", "too much", "rip off"],
    },
    "discovery": {
        "keywords": [
            "discover", "explore", "find", "found", "new", "recommend", "suggest",
            "browse", "search", "category", "section", "banner", "notification"
        ],
        "positive_indicators": ["found", "discovered", "surprised", "recommend", "great suggestion"],
        "negative_indicators": ["can't find", "hard to find", "no suggestion", "same banners", "boring"],
    },
    "trust": {
        "keywords": [
            "trust", "reliable", "safe", "genuine", "authentic", "quality",
            "risk", "fake", "doubtful", "confident", "assured", "verified"
        ],
        "positive_indicators": ["trust", "reliable", "genuine", "authentic", "safe", "confident"],
        "negative_indicators": ["fake", "doubtful", "risky", "scared", "suspicious", "unreliable"],
    },
    "product_quality": {
        "keywords": [
            "quality", "fresh", "good", "bad", "excellent", "poor", "damaged",
            "stale", "rotten", "perfect", "broken", "defective", "expired"
        ],
        "positive_indicators": ["fresh", "quality", "excellent", "good", "perfect", "tasty"],
        "negative_indicators": ["bad", "poor", "stale", "rotten", "expired", "damaged", "broken"],
    },
    "app_experience": {
        "keywords": [
            "app", "interface", "ui", "search", "navigate", "crash", "slow", "easy",
            "user friendly", "buggy", "smooth", "fast", "notification", "homepage"
        ],
        "positive_indicators": ["easy", "smooth", "user friendly", "intuitive", "great app"],
        "negative_indicators": ["crash", "buggy", "slow app", "bad ui", "hard to navigate", "freezes"],
    },
    "customer_service": {
        "keywords": [
            "support", "service", "refund", "return", "help", "agent", "chat",
            "resolve", "complaint", "response", "customer care", "contact"
        ],
        "positive_indicators": ["helpful", "quick response", "resolved", "great service", "support"],
        "negative_indicators": ["no response", "bad service", "ignored", "no refund", "unhelpful"],
    },
    "category_exploration": {
        "keywords": [
            "new category", "tried", "exploring", "never tried", "first time",
            "branched", "expanded", "discovered", "outside", "beyond"
        ],
        "positive_indicators": ["tried new", "exploring", "love it", "surprised", "adventurous"],
        "negative_indicators": ["never try", "afraid", "hesitate", "stick to same", "scared to try"],
    },
}


class AspectAnalyzer:
    """
    Rule-based ABSA that identifies:
    - Which aspects are mentioned in each review
    - Sentiment polarity per aspect (POSITIVE/NEGATIVE/NEUTRAL)
    - The evidence sentence that triggered each aspect
    """

    def __init__(self):
        self._sentiment_analyzer = None
        self._init_sentiment()

    def _init_sentiment(self):
        """Load lightweight sentiment model for aspect-level scoring."""
        try:
            from processing.sentiment_analyzer import get_sentiment_analyzer
            self._sentiment_analyzer = get_sentiment_analyzer()
        except Exception as e:
            logger.warning(f"Could not load sentiment analyzer: {e}")

    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        # Simple sentence splitter
        sentences = re.split(r"(?<=[.!?])\s+", text)
        return [s.strip() for s in sentences if len(s.strip()) > 10]

    def _detect_aspect_in_sentence(self, sentence: str, aspect_name: str) -> bool:
        """Return True if aspect keywords appear in sentence."""
        aspect_info = ASPECTS[aspect_name]
        sentence_lower = sentence.lower()
        return any(kw in sentence_lower for kw in aspect_info["keywords"])

    def _score_sentiment_for_aspect(self, sentence: str, aspect_name: str) -> Tuple[str, float]:
        """
        Determine sentiment for a sentence relevant to an aspect.
        Uses rule-based indicators first, then falls back to model.
        """
        aspect_info = ASPECTS[aspect_name]
        sentence_lower = sentence.lower()

        positive_hits = sum(
            1 for ind in aspect_info["positive_indicators"]
            if ind in sentence_lower
        )
        negative_hits = sum(
            1 for ind in aspect_info["negative_indicators"]
            if ind in sentence_lower
        )

        if positive_hits > negative_hits:
            score = min(0.3 + 0.1 * positive_hits, 0.9)
            return "POSITIVE", round(score, 3)
        elif negative_hits > positive_hits:
            score = max(-0.3 - 0.1 * negative_hits, -0.9)
            return "NEGATIVE", round(score, 3)

        # Fallback to model
        if self._sentiment_analyzer:
            result = self._sentiment_analyzer.analyze(sentence)
            return result["label"], result["score"]

        return "NEUTRAL", 0.0

    def analyze(self, text: str, processed_id: int) -> List[Dict]:
        """
        Extract all aspect sentiments from a review text.

        Returns list of dicts with:
          - processed_id
          - aspect
          - sentiment_label
          - sentiment_score
          - evidence_snippet
        """
        sentences = self._split_sentences(text)
        if not sentences:
            sentences = [text]

        results = []
        mentioned_aspects = set()

        for sentence in sentences:
            for aspect_name in ASPECTS:
                if self._detect_aspect_in_sentence(sentence, aspect_name):
                    if aspect_name not in mentioned_aspects:
                        mentioned_aspects.add(aspect_name)
                        label, score = self._score_sentiment_for_aspect(sentence, aspect_name)
                        results.append({
                            "processed_id": processed_id,
                            "aspect": aspect_name,
                            "sentiment_label": label,
                            "sentiment_score": score,
                            "evidence_snippet": sentence[:300],
                        })

        return results

    def batch_analyze(self, reviews: List[Dict]) -> List[Dict]:
        """
        Analyze aspect sentiments for a batch of processed reviews.
        `reviews` should be list of dicts with 'id' and 'clean_text' keys.
        """
        all_aspects = []
        for review in reviews:
            aspects = self.analyze(
                review.get("clean_text", ""),
                review.get("id", 0)
            )
            all_aspects.extend(aspects)
        logger.info(f"Extracted {len(all_aspects)} aspect-sentiment pairs from {len(reviews)} reviews")
        return all_aspects

    def get_aspect_summary(self, aspect_records: List[Dict]) -> Dict:
        """
        Aggregate aspect sentiment distribution.
        Returns dict of {aspect: {positive_pct, negative_pct, neutral_pct, count}}.
        """
        from collections import defaultdict
        summary = defaultdict(lambda: {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0, "total": 0})

        for record in aspect_records:
            aspect = record["aspect"]
            label = record["sentiment_label"]
            summary[aspect][label] += 1
            summary[aspect]["total"] += 1

        result = {}
        for aspect, counts in summary.items():
            total = counts["total"]
            if total == 0:
                continue
            result[aspect] = {
                "positive_pct": round(counts["POSITIVE"] / total * 100, 1),
                "negative_pct": round(counts["NEGATIVE"] / total * 100, 1),
                "neutral_pct": round(counts["NEUTRAL"] / total * 100, 1),
                "count": total,
            }
        return result


# ── Singleton ────────────────────────────────────────────────
_analyzer: AspectAnalyzer = None


def get_aspect_analyzer() -> AspectAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = AspectAnalyzer()
    return _analyzer
