"""
engine/topic_modeler.py
------------------------
BERTopic-based theme discovery engine.
Identifies latent themes in user feedback and maps each topic
to one of the 8 strategic research questions.
"""

import json
import logging
import numpy as np
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ── Research question → keyword mapping ──────────────────────
RQ_KEYWORD_MAP = {
    "Q1": ["habit", "routine", "always", "same", "repeat", "weekly", "automatic", "muscle memory", "stick"],
    "Q2": ["afraid", "hesitate", "trust", "risk", "barrier", "scared", "hesitant", "avoid", "unknown"],
    "Q3": ["found", "discovered", "recommend", "suggest", "search", "banner", "friend told", "accident"],
    "Q4": ["autopilot", "automatic", "mindless", "muscle memory", "lazy", "without thinking", "default"],
    "Q5": ["reviews", "ratings", "ingredients", "info", "description", "details", "before buying", "need to know"],
    "Q6": ["frustrat", "disappoint", "problem", "issue", "bad", "poor", "worst", "broken", "crash"],
    "Q7": ["exploring", "trying", "curious", "adventurous", "experiment", "first time", "love trying new"],
    "Q8": ["wish", "want", "need", "missing", "should have", "would like", "better if", "unmet"],
}


class TopicModeler:
    """
    BERTopic-powered theme discovery with:
    - UMAP dimensionality reduction
    - HDBSCAN clustering
    - c-TF-IDF topic representation
    - Auto-mapping to research questions
    """

    def __init__(self, min_topic_size: int = 5, nr_topics: str = "auto"):
        self.min_topic_size = min_topic_size
        self.nr_topics = nr_topics
        self._model = None
        self._fitted = False

    def _build_model(self, n_docs: int):
        """Build BERTopic model scaled to corpus size."""
        try:
            from bertopic import BERTopic
            from umap import UMAP
            from hdbscan import HDBSCAN
            from sklearn.feature_extraction.text import CountVectorizer

            # Scale UMAP params to corpus size
            n_neighbors = min(15, max(2, n_docs // 30))
            min_samples = max(2, self.min_topic_size // 2)

            umap_model = UMAP(
                n_neighbors=n_neighbors,
                n_components=5,
                min_dist=0.0,
                metric="cosine",
                random_state=42,
            )

            hdbscan_model = HDBSCAN(
                min_cluster_size=self.min_topic_size,
                min_samples=min_samples,
                metric="euclidean",
                cluster_selection_method="eom",
                prediction_data=True,
            )

            vectorizer = CountVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                min_df=2,
            )

            self._model = BERTopic(
                umap_model=umap_model,
                hdbscan_model=hdbscan_model,
                vectorizer_model=vectorizer,
                top_n_words=10,
                verbose=True,
                calculate_probabilities=True,
            )
            logger.info("BERTopic model built successfully")
            return True

        except ImportError as e:
            logger.warning(f"BERTopic dependencies missing: {e}. Using K-Means fallback.")
            return False

    def fit_transform(
        self,
        texts: List[str],
        embeddings: np.ndarray,
    ) -> Tuple[List[int], np.ndarray]:
        """
        Fit topic model and assign topics to documents.

        Returns:
            topics: list of topic IDs per document
            probs: probability matrix (n_docs x n_topics)
        """
        if len(texts) == 0:
            return [], np.array([])

        logger.info(f"Running topic modeling on {len(texts)} documents...")

        # Try BERTopic
        if self._build_model(len(texts)):
            try:
                topics, probs = self._model.fit_transform(texts, embeddings)
                self._fitted = True
                logger.info(f"BERTopic found {len(set(topics))} topics")
                return topics, probs if probs is not None else np.array([])
            except Exception as e:
                logger.warning(f"BERTopic fit failed: {e}. Using K-Means fallback.")

        # Fallback: K-Means clustering on embeddings
        return self._kmeans_fallback(embeddings, n_clusters=min(15, len(texts) // 5))

    def _kmeans_fallback(
        self, embeddings: np.ndarray, n_clusters: int = 10
    ) -> Tuple[List[int], np.ndarray]:
        """K-Means clustering as BERTopic fallback."""
        from sklearn.cluster import KMeans
        from sklearn.preprocessing import normalize

        logger.info(f"K-Means fallback: {n_clusters} clusters on {len(embeddings)} docs")
        normed = normalize(embeddings)
        km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels = km.fit_predict(normed)
        # Convert to probabilities (1 for assigned cluster, 0 for others)
        probs = np.zeros((len(labels), n_clusters))
        for i, label in enumerate(labels):
            probs[i, label] = 1.0
        return list(labels), probs

    def get_topic_info(self, texts: List[str], topics: List[int]) -> List[Dict]:
        """
        Extract topic metadata: top words, doc count, avg sentiment.

        Returns list of topic dicts suitable for DB insertion.
        """
        from collections import Counter
        import re

        topic_docs = {}
        for i, topic_id in enumerate(topics):
            if topic_id == -1:  # BERTopic outlier topic
                continue
            if topic_id not in topic_docs:
                topic_docs[topic_id] = []
            topic_docs[topic_id].append(texts[i])

        topic_records = []
        for topic_id, docs in sorted(topic_docs.items()):
            # Extract top words
            if self._fitted and self._model:
                try:
                    top_words = [w for w, _ in self._model.get_topic(topic_id)[:10]]
                except Exception:
                    top_words = self._extract_top_words(docs)
            else:
                top_words = self._extract_top_words(docs)

            # Map to research question
            rq = self._map_to_research_question(top_words, docs)
            # Generate human-readable label
            label = self._generate_label(top_words, rq)

            topic_records.append({
                "topic_id": topic_id,
                "label": label,
                "top_words": top_words,
                "doc_count": len(docs),
                "avg_sentiment": 0.0,  # will be filled post-sentiment
                "research_question": rq,
                "coherence_score": 0.0,  # will be filled by validator
            })

        logger.info(f"Extracted metadata for {len(topic_records)} topics")
        return topic_records

    def _extract_top_words(self, docs: List[str], top_n: int = 10) -> List[str]:
        """Fallback top-word extraction via frequency counting."""
        from collections import Counter
        import re

        stopwords = {
            "the", "a", "an", "is", "it", "in", "on", "to", "for", "of",
            "and", "or", "but", "with", "this", "that", "was", "are", "be",
            "have", "has", "not", "from", "by", "do", "i", "my", "we",
            "you", "they", "he", "she", "blinkit", "order", "ordered",
        }
        all_words = []
        for doc in docs:
            words = re.findall(r"\b[a-z]{3,}\b", doc.lower())
            all_words.extend([w for w in words if w not in stopwords])

        return [w for w, _ in Counter(all_words).most_common(top_n)]

    def _map_to_research_question(self, top_words: List[str], docs: List[str]) -> str:
        """
        Map a topic to the most relevant research question (Q1-Q8)
        by keyword overlap scoring.
        """
        topic_text = " ".join(top_words).lower()
        all_docs_text = " ".join(docs[:20]).lower()  # sample 20 docs

        scores = {}
        for rq, keywords in RQ_KEYWORD_MAP.items():
            score = sum(
                (topic_text.count(kw) * 3) + all_docs_text.count(kw)
                for kw in keywords
            )
            scores[rq] = score

        best_rq = max(scores, key=scores.get)
        if scores[best_rq] == 0:
            best_rq = "Q1"  # default
        return best_rq

    def _generate_label(self, top_words: List[str], rq: str) -> str:
        """Generate a human-readable topic label."""
        RQ_LABELS = {
            "Q1": "Category Habit & Repetition",
            "Q2": "Exploration Barriers & Trust",
            "Q3": "Product Discovery Methods",
            "Q4": "Habitual Shopping Autopilot",
            "Q5": "Information Needs Before Purchase",
            "Q6": "App & Service Frustrations",
            "Q7": "Adventurous Explorer Segment",
            "Q8": "Unmet Needs & Feature Gaps",
        }
        base = RQ_LABELS.get(rq, "General Shopping Behavior")
        # Add top 2 words for specificity
        if top_words:
            specific = f": {top_words[0]}, {top_words[1]}" if len(top_words) > 1 else f": {top_words[0]}"
            return base + specific
        return base

    def enrich_with_sentiment(
        self,
        topic_records: List[Dict],
        review_topics: List[Dict],
        processed_reviews: List[Dict],
    ) -> List[Dict]:
        """Add average sentiment to each topic record."""
        # Build processed_id → sentiment score lookup
        sentiment_map = {
            r["id"]: r.get("sentiment_score", 0.0)
            for r in processed_reviews
        }

        # Group review topic assignments by topic_id
        from collections import defaultdict
        topic_sentiments = defaultdict(list)
        for rt in review_topics:
            score = sentiment_map.get(rt["processed_id"], 0.0)
            topic_sentiments[rt["topic_id"]].append(score)

        for topic in topic_records:
            scores = topic_sentiments.get(topic["topic_id"], [])
            topic["avg_sentiment"] = round(
                sum(scores) / len(scores) if scores else 0.0, 4
            )

        return topic_records


# ── Singleton ────────────────────────────────────────────────
_modeler: TopicModeler = None


def get_topic_modeler() -> TopicModeler:
    global _modeler
    if _modeler is None:
        from config import BERTOPIC_MIN_TOPIC_SIZE, BERTOPIC_NR_TOPICS
        _modeler = TopicModeler(
            min_topic_size=BERTOPIC_MIN_TOPIC_SIZE,
            nr_topics=BERTOPIC_NR_TOPICS,
        )
    return _modeler
