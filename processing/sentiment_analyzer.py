"""
processing/sentiment_analyzer.py
----------------------------------
Three-tier sentiment analysis:
1. distilbert-base fine-tuned on SST-2 (transformer, most accurate)
2. TextBlob (lightweight fallback)
3. VADER lexicon (pure lexicon, no downloads needed)

Each review gets: label (POSITIVE/NEGATIVE/NEUTRAL), score (-1 to 1).
"""

import logging
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)


class SentimentAnalyzer:
    """
    Hierarchical sentiment analyzer:
    - Tries Transformers first (best accuracy)
    - Falls back to TextBlob
    - Falls back to VADER
    """

    def __init__(self):
        self._transformer = None
        self._textblob_available = False
        self._vader = None
        self._init_models()

    def _init_models(self):
        """Initialize models in priority order."""
        # Tier 1: Transformers
        try:
            from transformers import pipeline
            self._transformer = pipeline(
                "sentiment-analysis",
                model="distilbert-base-uncased-finetuned-sst-2-english",
                truncation=True,
                max_length=512,
            )
            logger.info("Transformer sentiment model loaded (DistilBERT)")
        except Exception as e:
            logger.warning(f"Transformer model unavailable: {e}")

        # Tier 2: TextBlob
        try:
            from textblob import TextBlob
            self._textblob_available = True
            logger.info("TextBlob sentiment fallback ready")
        except ImportError:
            logger.warning("TextBlob not available")

        # Tier 3: VADER
        try:
            import nltk
            try:
                nltk.data.find("sentiment/vader_lexicon.zip")
            except LookupError:
                nltk.download("vader_lexicon", quiet=True)
            from nltk.sentiment.vader import SentimentIntensityAnalyzer
            self._vader = SentimentIntensityAnalyzer()
            logger.info("VADER sentiment fallback ready")
        except Exception as e:
            logger.warning(f"VADER not available: {e}")

    def analyze(self, text: str) -> Dict:
        """
        Analyze sentiment of a single text.

        Returns:
            {"label": "POSITIVE"|"NEGATIVE"|"NEUTRAL", "score": float (-1 to 1)}
        """
        if not text:
            return {"label": "NEUTRAL", "score": 0.0}

        # Tier 1: Transformers
        if self._transformer:
            try:
                result = self._transformer(text[:512])[0]
                label = result["label"]
                raw_score = result["score"]
                # Convert to -1..1 scale
                score = raw_score if label == "POSITIVE" else -raw_score
                return {"label": label, "score": round(score, 4)}
            except Exception as e:
                logger.debug(f"Transformer failed: {e}, falling back")

        # Tier 2: TextBlob
        if self._textblob_available:
            try:
                from textblob import TextBlob
                polarity = TextBlob(text).sentiment.polarity
                label = (
                    "POSITIVE" if polarity > 0.05
                    else "NEGATIVE" if polarity < -0.05
                    else "NEUTRAL"
                )
                return {"label": label, "score": round(polarity, 4)}
            except Exception as e:
                logger.debug(f"TextBlob failed: {e}, falling back")

        # Tier 3: VADER
        if self._vader:
            try:
                scores = self._vader.polarity_scores(text)
                compound = scores["compound"]
                label = (
                    "POSITIVE" if compound >= 0.05
                    else "NEGATIVE" if compound <= -0.05
                    else "NEUTRAL"
                )
                return {"label": label, "score": round(compound, 4)}
            except Exception as e:
                logger.debug(f"VADER failed: {e}")

        # Final fallback: rating-based heuristic (handled by caller)
        return {"label": "NEUTRAL", "score": 0.0}

    def analyze_with_rating(self, text: str, rating: float = None) -> Dict:
        """
        Sentiment with optional rating override for borderline cases.
        Rating (1-5) boosts confidence when text is ambiguous.
        """
        result = self.analyze(text)

        if rating is not None and result["label"] == "NEUTRAL":
            if rating >= 4:
                result["label"] = "POSITIVE"
                result["score"] = 0.3
            elif rating <= 2:
                result["label"] = "NEGATIVE"
                result["score"] = -0.3

        return result

    def batch_analyze(self, texts: List[str], ratings: List[float] = None) -> List[Dict]:
        """
        Analyze a batch of texts.
        Uses transformer batch inference for speed when available.
        """
        if self._transformer and len(texts) > 0:
            try:
                # Batch transformer inference
                truncated = [t[:512] for t in texts]
                raw_results = self._transformer(truncated, batch_size=32)
                results = []
                for i, r in enumerate(raw_results):
                    label = r["label"]
                    score = r["score"] if label == "POSITIVE" else -r["score"]
                    if ratings and ratings[i] is not None and label == "NEUTRAL":
                        if ratings[i] >= 4:
                            label, score = "POSITIVE", 0.3
                        elif ratings[i] <= 2:
                            label, score = "NEGATIVE", -0.3
                    results.append({"label": label, "score": round(score, 4)})
                return results
            except Exception as e:
                logger.warning(f"Batch transformer inference failed: {e}")

        # Fallback: one at a time
        r_list = ratings or [None] * len(texts)
        return [self.analyze_with_rating(t, r) for t, r in zip(texts, r_list)]


# ── Singleton ────────────────────────────────────────────────
_analyzer: SentimentAnalyzer = None


def get_sentiment_analyzer() -> SentimentAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = SentimentAnalyzer()
    return _analyzer
