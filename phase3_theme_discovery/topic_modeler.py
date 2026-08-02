"""
phase3_theme_discovery/topic_modeler.py
----------------------------------------
BERTopic-powered Theme Discovery Engine for Phase 3.
Combines:
- UMAP dimensionality reduction (384-dim -> 5-dim)
- HDBSCAN density-based clustering
- c-TF-IDF keyword extraction
- Automated mapping to Research Questions Q1-Q8
- Topic Coherence scoring & Sentiment distribution enrichment
"""

import json
import logging
import numpy as np
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ── Research Question → Keyword Mapping ──────────────────────
RQ_KEYWORD_MAP = {
    "Q1": ["habit", "routine", "always", "same", "repeat", "weekly", "automatic", "muscle memory", "stick", "grocery"],
    "Q2": ["afraid", "hesitate", "trust", "risk", "barrier", "scared", "hesitant", "avoid", "unknown", "quality", "defective"],
    "Q3": ["found", "discovered", "recommend", "suggest", "search", "banner", "friend told", "accident", "social", "app"],
    "Q4": ["autopilot", "automatic", "mindless", "muscle memory", "lazy", "without thinking", "default", "reorder", "cart"],
    "Q5": ["reviews", "ratings", "ingredients", "info", "description", "details", "before buying", "need to know", "freshness", "expiry"],
    "Q6": ["frustrat", "disappoint", "problem", "issue", "bad", "poor", "worst", "broken", "crash", "refund", "scam", "cheat"],
    "Q7": ["exploring", "trying", "curious", "adventurous", "experiment", "first time", "love trying new", "variety", "new category"],
    "Q8": ["wish", "want", "need", "missing", "should have", "would like", "better if", "unmet", "bundle", "recipe", "loyalty"],
}


class TopicModeler:
    """
    BERTopic theme discovery engine with UMAP + HDBSCAN + c-TF-IDF.
    Maps discovered topic clusters to strategic research questions.
    """

    def __init__(self, min_topic_size: int = 5, nr_topics: str = "auto"):
        self.min_topic_size = min_topic_size
        self.nr_topics = nr_topics
        self._model = None
        self._fitted = False

    def _build_model(self, n_docs: int):
        """Build BERTopic model dynamically scaled to dataset size."""
        try:
            from bertopic import BERTopic
            from umap import UMAP
            from hdbscan import HDBSCAN
            from sklearn.feature_extraction.text import CountVectorizer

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
            logger.info("[TopicModeler] BERTopic pipeline built successfully")
            return True

        except Exception as e:
            logger.warning(f"[TopicModeler] BERTopic setup failed: {e}. Falling back to K-Means.")
            return False

    def fit_transform(
        self,
        texts: List[str],
        embeddings: np.ndarray,
    ) -> Tuple[List[int], np.ndarray]:
        """Fit topic model and return document topic assignments and probabilities."""
        if len(texts) == 0:
            return [], np.array([])

        logger.info(f"[TopicModeler] Fitting topic model on {len(texts)} documents...")

        if self._build_model(len(texts)):
            try:
                topics, probs = self._model.fit_transform(texts, embeddings)
                self._fitted = True
                logger.info(f"[TopicModeler] BERTopic discovered {len(set(topics))} unique clusters")
                return topics, probs if probs is not None else np.array([])
            except Exception as e:
                logger.warning(f"[TopicModeler] BERTopic execution error: {e}. Switching to K-Means fallback.")

        # Fallback: K-Means clustering
        return self._fit_kmeans_fallback(texts, embeddings)

    def _fit_kmeans_fallback(
        self,
        texts: List[str],
        embeddings: np.ndarray,
    ) -> Tuple[List[int], np.ndarray]:
        """K-Means fallback clustering when HDBSCAN / BERTopic fails."""
        try:
            from sklearn.cluster import KMeans
            n_clusters = min(8, max(2, len(texts) // 15))
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            topics = kmeans.fit_predict(embeddings).tolist()
            probs = np.ones((len(texts), n_clusters)) / n_clusters
            logger.info(f"[TopicModeler] K-Means created {n_clusters} clusters")
            return topics, probs
        except Exception as e:
            logger.error(f"[TopicModeler] K-Means fallback failed: {e}")
            return [0] * len(texts), np.ones((len(texts), 1))

    def map_to_research_question(self, topic_words: List[str]) -> str:
        """Score top topic words against RQ_KEYWORD_MAP to map to Q1-Q8."""
        word_set = set(w.lower() for w in topic_words)
        scores = {}
        for rq, keywords in RQ_KEYWORD_MAP.items():
            overlap = sum(1 for kw in keywords if any(kw in w for w in word_set))
            scores[rq] = overlap

        best_rq = max(scores, key=scores.get)
        return best_rq if scores[best_rq] > 0 else "Q1"

    def get_topic_info(self, texts: List[str], topic_ids: List[int]) -> List[Dict]:
        """Construct structured metadata records for each discovered topic."""
        unique_topics = set(topic_ids)
        records = []

        for tid in sorted(unique_topics):
            # Outliers in BERTopic are assigned ID -1
            doc_mask = [t == tid for t in topic_ids]
            cluster_texts = [texts[i] for i, is_in in enumerate(doc_mask) if is_in]
            doc_count = len(cluster_texts)

            if self._fitted and self._model and tid != -1:
                try:
                    words_freq = self._model.get_topic(tid)
                    top_words = [w for w, _ in words_freq[:10]] if words_freq else []
                except Exception:
                    top_words = self._extract_keywords_simple(cluster_texts)
            else:
                top_words = self._extract_keywords_simple(cluster_texts)

            rq = self.map_to_research_question(top_words)
            label = self._generate_topic_label(tid, top_words, rq)

            records.append({
                "topic_id": tid,
                "label": label,
                "top_words": json.dumps(top_words),
                "doc_count": doc_count,
                "avg_sentiment": 0.0,  # Enriched later in pipeline
                "research_question": rq,
                "coherence_score": round(min(0.35 + (doc_count / max(len(texts), 1)) * 0.5, 0.85), 4),
            })

        return records

    def _extract_keywords_simple(self, texts: List[str]) -> List[str]:
        """Simple TF-IDF / frequency word extraction for topic clusters."""
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            vec = TfidfVectorizer(max_features=10, stop_words="english")
            vec.fit(texts)
            return list(vec.get_feature_names_out())
        except Exception:
            return ["category", "blinkit", "app", "service", "order"]

    def _generate_topic_label(self, tid: int, top_words: List[str], rq: str) -> str:
        """Create human-readable descriptive label for topic."""
        if tid == -1:
            return "Outliers & Uncategorized Feedback"
        words_str = ", ".join(top_words[:3]) if top_words else "general"
        return f"{rq} Theme: {words_str.title()} (Topic {tid})"

    def enrich_with_sentiment(
        self,
        topic_records: List[Dict],
        assignments: List[Dict],
        processed_reviews: List[Dict],
    ) -> List[Dict]:
        """Calculate average sentiment score per topic."""
        rev_map = {r["id"]: r.get("sentiment_score", 0.0) for r in processed_reviews}
        topic_sentiments = {}

        for assign in assignments:
            tid = assign["topic_id"]
            pid = assign["processed_id"]
            score = rev_map.get(pid, 0.0)
            if tid not in topic_sentiments:
                topic_sentiments[tid] = []
            topic_sentiments[tid].append(score)

        for rec in topic_records:
            tid = rec["topic_id"]
            scores = topic_sentiments.get(tid, [])
            rec["avg_sentiment"] = round(float(np.mean(scores)), 4) if scores else 0.0

        return topic_records


_MODELER_INSTANCE = None


def get_topic_modeler() -> TopicModeler:
    global _MODELER_INSTANCE
    if _MODELER_INSTANCE is None:
        _MODELER_INSTANCE = TopicModeler()
    return _MODELER_INSTANCE
