"""
phase3_theme_discovery/embedder.py
-----------------------------------
Generates dense 384-dimensional semantic embeddings using sentence-transformers (all-MiniLM-L6-v2).
Provides batch encoding, L2 normalization, and TF-IDF fallback if transformers are missing.
"""

import logging
import numpy as np
from typing import List, Optional

logger = logging.getLogger(__name__)


class Embedder:
    """
    Sentence embedding generator using all-MiniLM-L6-v2.
    Produces 384-dim normalized vectors ideal for UMAP & BERTopic clustering.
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
            logger.info(f"[Embedder] Loaded model: {self.MODEL_NAME}")
        except Exception as e:
            logger.warning(f"[Embedder] Model load failed: {e}. Initializing TF-IDF fallback.")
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
            logger.info("[Embedder] TF-IDF fallback embedder ready")
        except Exception as e:
            logger.error(f"[Embedder] TF-IDF fallback also failed: {e}")

    def embed(self, text: str) -> Optional[np.ndarray]:
        """Embed a single text string."""
        if not text:
            return None

        if self._model:
            try:
                vec = self._model.encode(text, convert_to_numpy=True, show_progress_bar=False)
                return vec.astype(np.float32)
            except Exception as e:
                logger.debug(f"[Embedder] Single embed failed: {e}")

        return None

    def embed_batch(
        self,
        texts: List[str],
        batch_size: int = 64,
        show_progress: bool = True,
    ) -> np.ndarray:
        """
        Embed a list of texts in batches.
        Returns numpy array of shape (n_texts, 384).
        """
        if not texts:
            return np.array([])

        if self._model:
            try:
                logger.info(f"[Embedder] Generating embeddings for {len(texts)} texts...")
                embeddings = self._model.encode(
                    texts,
                    batch_size=batch_size,
                    show_progress_bar=show_progress,
                    convert_to_numpy=True,
                    normalize_embeddings=True,
                )
                logger.info(f"[Embedder] Vector shape: {embeddings.shape}")
                return embeddings.astype(np.float32)
            except Exception as e:
                logger.warning(f"[Embedder] Batch embedding failed: {e}. Falling back to TF-IDF.")

        # Fallback to TF-IDF
        if self._tfidf or hasattr(self, "_init_tfidf_fallback"):
            if not self._tfidf:
                self._init_tfidf_fallback()
            try:
                matrix = self._tfidf.fit_transform(texts).toarray()
                # Normalize L2
                norms = np.linalg.norm(matrix, axis=1, keepdims=True)
                norms[norms == 0] = 1.0
                matrix = matrix / norms
                logger.info(f"[Embedder] TF-IDF shape: {matrix.shape}")
                return matrix.astype(np.float32)
            except Exception as e:
                logger.error(f"[Embedder] TF-IDF batch failed: {e}")

        # Emergency synthetic vectors
        np.random.seed(42)
        logger.warning("[Embedder] Returning pseudo-random embeddings for testing")
        vecs = np.random.randn(len(texts), 384).astype(np.float32)
        return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)


_EMBEDDER_INSTANCE = None


def get_embedder() -> Embedder:
    global _EMBEDDER_INSTANCE
    if _EMBEDDER_INSTANCE is None:
        _EMBEDDER_INSTANCE = Embedder()
    return _EMBEDDER_INSTANCE
