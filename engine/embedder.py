"""
engine/embedder.py
-------------------
Generates semantic embeddings using sentence-transformers (all-MiniLM-L6-v2).
Free, runs locally, no API key needed.
384-dimensional dense vectors ideal for BERTopic clustering.
"""

import logging
import numpy as np
from typing import List, Optional

logger = logging.getLogger(__name__)


class Embedder:
    """
    Sentence embedding generator using all-MiniLM-L6-v2.
    Produces 384-dim vectors for semantic similarity and clustering.
    Falls back to TF-IDF if sentence-transformers unavailable.
    """

    MODEL_NAME = "all-MiniLM-L6-v2"

    def __init__(self):
        self._model = None
        self._tfidf = None
        self._init_model()

    def _init_model(self):
        """Load sentence-transformers model."""
        try:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.MODEL_NAME)
            logger.info(f"Loaded embedding model: {self.MODEL_NAME}")
        except ImportError:
            logger.warning("sentence-transformers not installed. Using TF-IDF fallback.")
            self._init_tfidf_fallback()
        except Exception as e:
            logger.warning(f"Embedding model load failed: {e}. Using TF-IDF fallback.")
            self._init_tfidf_fallback()

    def _init_tfidf_fallback(self):
        """Initialize TF-IDF as embedding fallback."""
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            self._tfidf = TfidfVectorizer(
                max_features=384,
                stop_words="english",
                ngram_range=(1, 2),
                sublinear_tf=True,
            )
            logger.info("TF-IDF fallback embedder initialized")
        except Exception as e:
            logger.error(f"TF-IDF fallback also failed: {e}")

    def embed(self, text: str) -> Optional[np.ndarray]:
        """Embed a single text string."""
        if not text:
            return None

        if self._model:
            try:
                vec = self._model.encode(text, convert_to_numpy=True, show_progress_bar=False)
                return vec.astype(np.float32)
            except Exception as e:
                logger.debug(f"Model embed failed: {e}")

        return None

    def embed_batch(
        self,
        texts: List[str],
        batch_size: int = 64,
        show_progress: bool = True,
    ) -> np.ndarray:
        """
        Embed a list of texts in batches.

        Returns numpy array of shape (n_texts, embedding_dim).
        """
        if not texts:
            return np.array([])

        # ── sentence-transformers ─────────────────────────────
        if self._model:
            try:
                from tqdm import tqdm
                logger.info(f"Generating embeddings for {len(texts)} texts...")
                embeddings = self._model.encode(
                    texts,
                    batch_size=batch_size,
                    show_progress_bar=show_progress,
                    convert_to_numpy=True,
                    normalize_embeddings=True,
                )
                logger.info(f"Embeddings shape: {embeddings.shape}")
                return embeddings.astype(np.float32)
            except Exception as e:
                logger.warning(f"Batch embedding failed: {e}. Trying TF-IDF.")

        # ── TF-IDF fallback ───────────────────────────────────
        if self._tfidf:
            try:
                logger.info("Using TF-IDF embeddings (fallback)")
                # Fit + transform
                matrix = self._tfidf.fit_transform(texts)
                # Convert sparse to dense
                dense = matrix.toarray().astype(np.float32)
                # Normalize rows
                norms = np.linalg.norm(dense, axis=1, keepdims=True)
                norms[norms == 0] = 1
                return dense / norms
            except Exception as e:
                logger.error(f"TF-IDF embedding failed: {e}")

        # ── Last resort: random vectors ───────────────────────
        logger.error("All embedding methods failed. Using random vectors (results invalid).")
        return np.random.randn(len(texts), 384).astype(np.float32)

    def similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Cosine similarity between two embedding vectors."""
        if vec1 is None or vec2 is None:
            return 0.0
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(np.dot(vec1, vec2) / (norm1 * norm2))

    @property
    def model_name(self) -> str:
        return self.MODEL_NAME if self._model else "tfidf-384"


# ── Singleton ─────────────────────────────────────────────────
_embedder: Embedder = None


def get_embedder() -> Embedder:
    global _embedder
    if _embedder is None:
        _embedder = Embedder()
    return _embedder
