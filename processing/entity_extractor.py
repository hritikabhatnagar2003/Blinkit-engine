"""
processing/entity_extractor.py
--------------------------------
Named Entity Recognition + keyword/bigram extraction.
Detects Blinkit categories, products, and behavioral signals
mentioned in reviews.
"""

import re
import logging
from collections import Counter
from typing import List, Dict, Tuple

logger = logging.getLogger(__name__)

# ── Category name → canonical label ──────────────────────────
CATEGORY_ALIASES = {
    "fruits": "Fruits & Vegetables",
    "vegetables": "Fruits & Vegetables",
    "veggies": "Fruits & Vegetables",
    "produce": "Fruits & Vegetables",
    "dairy": "Dairy & Breakfast",
    "milk": "Dairy & Breakfast",
    "eggs": "Dairy & Breakfast",
    "paneer": "Dairy & Breakfast",
    "snacks": "Munchies",
    "munchies": "Munchies",
    "chips": "Munchies",
    "biscuits": "Bakery & Biscuits",
    "bread": "Bakery & Biscuits",
    "bakery": "Bakery & Biscuits",
    "cold drinks": "Cold Drinks & Juices",
    "juice": "Cold Drinks & Juices",
    "beverages": "Cold Drinks & Juices",
    "tea": "Tea, Coffee & Health Drinks",
    "coffee": "Tea, Coffee & Health Drinks",
    "frozen": "Instant & Frozen Food",
    "instant food": "Instant & Frozen Food",
    "maggi": "Instant & Frozen Food",
    "rice": "Atta, Rice & Dal",
    "atta": "Atta, Rice & Dal",
    "dal": "Atta, Rice & Dal",
    "lentils": "Atta, Rice & Dal",
    "dry fruits": "Dry Fruits & Cereals",
    "almonds": "Dry Fruits & Cereals",
    "cereals": "Dry Fruits & Cereals",
    "granola": "Dry Fruits & Cereals",
    "pet": "Pet Care",
    "pet care": "Pet Care",
    "dog food": "Pet Care",
    "cat food": "Pet Care",
    "baby": "Baby Care",
    "diapers": "Baby Care",
    "pampers": "Baby Care",
    "pharma": "Pharma & Wellness",
    "medicine": "Pharma & Wellness",
    "medicines": "Pharma & Wellness",
    "vitamins": "Pharma & Wellness",
    "supplements": "Pharma & Wellness",
    "cleaning": "Cleaning Essentials",
    "detergent": "Cleaning Essentials",
    "personal care": "Personal Care",
    "face wash": "Personal Care",
    "shampoo": "Personal Care",
    "beauty": "Beauty & Grooming",
    "makeup": "Beauty & Grooming",
    "lipstick": "Beauty & Grooming",
    "electronics": "Electronics & Electrical",
    "charger": "Electronics & Electrical",
    "bulb": "Electronics & Electrical",
    "kitchenware": "Kitchenware",
    "kitchen": "Kitchenware",
    "pan": "Kitchenware",
    "toys": "Toys, Games & Sports",
    "sports": "Toys, Games & Sports",
    "yoga mat": "Toys, Games & Sports",
    "stationery": "Home & Office",
    "office": "Home & Office",
    "puja": "Puja Needs",
    "agarbatti": "Puja Needs",
    "meat": "Chicken, Meat & Fish",
    "chicken": "Chicken, Meat & Fish",
    "fish": "Chicken, Meat & Fish",
    "sweets": "Sweet Tooth",
    "chocolate": "Sweet Tooth",
    "sauces": "Sauces & Spreads",
    "peanut butter": "Sauces & Spreads",
    "honey": "Sauces & Spreads",
}

# ── Behavioral signal keywords ────────────────────────────────
BEHAVIORAL_SIGNALS = {
    "habit": ["always", "every week", "routine", "repeat", "same", "automatic", "autopilot"],
    "barrier": ["hesitate", "afraid", "scared", "trust", "risk", "unsure", "doubtful", "hesitant"],
    "discovery": ["found", "discovered", "surprised", "didn't know", "new", "explore", "accidentally"],
    "information_need": ["reviews", "rating", "ingredients", "details", "more info", "description", "feedback"],
    "frustration": ["frustrating", "disappointed", "problem", "issue", "complaint", "bad", "worst", "poor"],
    "positive": ["love", "amazing", "excellent", "great", "fantastic", "perfect", "happy", "satisfied"],
    "unmet_need": ["wish", "want", "need", "should have", "missing", "would like", "better if"],
    "explorer": ["trying", "exploring", "experimenting", "curious", "ventured", "branched"],
}


class EntityExtractor:
    """
    Extracts:
    - Named entities (spaCy NER)
    - Blinkit category mentions
    - Keywords (TF-IDF-like frequency scoring)
    - Bigrams
    - Behavioral signals
    """

    def __init__(self):
        self._nlp = None
        self._stopwords = set()
        self._init_nlp()

    def _init_nlp(self):
        try:
            import spacy
            self._nlp = spacy.load("en_core_web_sm")
            logger.info("spaCy model loaded for NER")
        except Exception as e:
            logger.warning(f"spaCy unavailable: {e}. Using rule-based extraction.")

        try:
            import nltk
            try:
                nltk.data.find("corpora/stopwords")
            except LookupError:
                nltk.download("stopwords", quiet=True)
            from nltk.corpus import stopwords
            self._stopwords = set(stopwords.words("english"))
        except Exception:
            self._stopwords = {
                "the", "a", "an", "is", "it", "in", "on", "at", "to", "for",
                "of", "and", "or", "but", "with", "this", "that", "was", "are",
                "be", "been", "have", "has", "had", "not", "from", "by", "do",
                "did", "i", "my", "me", "we", "you", "they", "he", "she",
            }

    def extract_entities(self, text: str) -> List[Dict]:
        """Extract named entities using spaCy NER."""
        if not self._nlp:
            return []
        try:
            doc = self._nlp(text[:1000])
            return [
                {"text": ent.text, "label": ent.label_}
                for ent in doc.ents
                if ent.label_ in ("ORG", "PRODUCT", "GPE", "NORP", "PERSON")
            ]
        except Exception:
            return []

    def extract_categories(self, text: str) -> List[str]:
        """Find Blinkit category mentions in text."""
        text_lower = text.lower()
        found = set()
        for alias, canonical in CATEGORY_ALIASES.items():
            if alias in text_lower:
                found.add(canonical)
        return list(found)

    def extract_keywords(self, text: str, top_n: int = 15) -> List[Tuple[str, float]]:
        """
        Extract top keywords by frequency, excluding stopwords.
        Returns list of (word, normalized_score) tuples.
        """
        if not text:
            return []

        # Tokenize
        words = re.findall(r"\b[a-z][a-z\-']{2,}\b", text.lower())
        filtered = [w for w in words if w not in self._stopwords and len(w) > 2]

        if not filtered:
            return []

        counts = Counter(filtered)
        max_count = max(counts.values())
        scored = [
            (word, round(count / max_count, 4))
            for word, count in counts.most_common(top_n)
        ]
        return scored

    def extract_bigrams(self, text: str, top_n: int = 10) -> List[str]:
        """Extract meaningful bigrams from text."""
        words = re.findall(r"\b[a-z][a-z\-']{1,}\b", text.lower())
        filtered = [w for w in words if w not in self._stopwords]

        bigrams = [f"{filtered[i]} {filtered[i+1]}" for i in range(len(filtered) - 1)]
        counts = Counter(bigrams)
        return [bg for bg, _ in counts.most_common(top_n)]

    def detect_behavioral_signals(self, text: str) -> Dict[str, bool]:
        """Detect presence of behavioral signal categories."""
        text_lower = text.lower()
        signals = {}
        for signal, keywords in BEHAVIORAL_SIGNALS.items():
            signals[signal] = any(kw in text_lower for kw in keywords)
        return signals

    def extract_all(self, text: str) -> Dict:
        """Run full extraction on a single text."""
        return {
            "entities": self.extract_entities(text),
            "categories_mentioned": self.extract_categories(text),
            "keywords": self.extract_keywords(text),
            "bigrams": self.extract_bigrams(text),
            "behavioral_signals": self.detect_behavioral_signals(text),
            "word_count": len(text.split()),
        }

    def batch_extract(self, texts: List[str]) -> List[Dict]:
        """Extract features from a batch of texts."""
        return [self.extract_all(text) for text in texts]


# ── Singleton ────────────────────────────────────────────────
_extractor: EntityExtractor = None


def get_extractor() -> EntityExtractor:
    global _extractor
    if _extractor is None:
        _extractor = EntityExtractor()
    return _extractor
