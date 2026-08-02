"""
storage/database.py
-------------------
SQLite database manager for the Blinkit Discovery Engine.
Provides a clean ORM-lite interface for all CRUD operations.
"""

import sqlite3
import json
import uuid
import logging
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

# ── Local imports ────────────────────────────────────────────
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DB_PATH, BASE_DIR

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Thread-safe SQLite manager with full schema setup."""

    SCHEMA_FILE = Path(__file__).parent / "schema.sql"

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._init_db()

    # ── Initialization ────────────────────────────────────────

    def _init_db(self):
        """Create tables from schema.sql if they don't exist."""
        try:
            schema = self.SCHEMA_FILE.read_text(encoding="utf-8")
            with self._connect() as conn:
                conn.executescript(schema)
            logger.info(f"Database initialized at {self.db_path}")
        except Exception as e:
            logger.warning(f"Database init skipped (read-only environment): {e}")

    @contextmanager
    def _connect(self):
        """Yield a connection with row_factory set."""
        try:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
        except Exception:
            conn = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            try:
                conn.commit()
            except Exception:
                pass
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            raise
        finally:
            conn.close()


    # ── Pipeline Runs ─────────────────────────────────────────

    def create_run(self) -> str:
        """Create a new pipeline run and return its run_id."""
        run_id = str(uuid.uuid4())[:8]
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO pipeline_runs (run_id) VALUES (?)", (run_id,)
            )
        logger.info(f"Pipeline run created: {run_id}")
        return run_id

    def complete_run(self, run_id: str, stats: Dict[str, Any]):
        """Mark a run as complete with summary stats."""
        with self._connect() as conn:
            conn.execute(
                """UPDATE pipeline_runs
                   SET status='complete', completed_at=datetime('now'),
                       total_reviews=?, topics_found=?, insights_generated=?
                   WHERE run_id=?""",
                (stats.get("total_reviews", 0),
                 stats.get("topics_found", 0),
                 stats.get("insights_generated", 0),
                 run_id)
            )

    # ── Raw Reviews ───────────────────────────────────────────

    def insert_raw_review(self, review: Dict[str, Any]) -> Optional[int]:
        """Insert a raw review, skip duplicates. Returns row id or None."""
        try:
            with self._connect() as conn:
                cursor = conn.execute(
                    """INSERT OR IGNORE INTO raw_reviews
                       (source, external_id, text, rating, author, date, url, raw_json, language)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        review.get("source"),
                        review.get("external_id"),
                        review.get("text", ""),
                        review.get("rating"),
                        review.get("author"),
                        review.get("date"),
                        review.get("url"),
                        json.dumps(review.get("raw_json", {})),
                        review.get("language", "en"),
                    )
                )
                return cursor.lastrowid if cursor.rowcount > 0 else None
        except sqlite3.Error as e:
            logger.error(f"Insert raw review failed: {e}")
            return None

    def bulk_insert_raw_reviews(self, reviews: List[Dict]) -> int:
        """Bulk insert reviews, return count of new inserts."""
        count = 0
        for review in reviews:
            if self.insert_raw_review(review):
                count += 1
        logger.info(f"Inserted {count}/{len(reviews)} new reviews")
        return count

    def get_unprocessed_reviews(self, limit: int = 5000) -> List[Dict]:
        """Return raw reviews that haven't been processed yet."""
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT r.* FROM raw_reviews r
                   LEFT JOIN processed_reviews p ON p.raw_id = r.id
                   WHERE p.id IS NULL
                   LIMIT ?""",
                (limit,)
            ).fetchall()
        return [dict(row) for row in rows]

    def get_all_raw_reviews(self, source: Optional[str] = None) -> List[Dict]:
        """Return all raw reviews, optionally filtered by source."""
        query = "SELECT * FROM raw_reviews"
        params = ()
        if source:
            query += " WHERE source = ?"
            params = (source,)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    # ── Processed Reviews ─────────────────────────────────────

    def insert_processed_review(self, processed: Dict[str, Any]) -> Optional[int]:
        """Insert a processed review record."""
        try:
            with self._connect() as conn:
                cursor = conn.execute(
                    """INSERT OR REPLACE INTO processed_reviews
                       (raw_id, clean_text, tokens, keywords, bigrams,
                        sentiment_label, sentiment_score, entities,
                        categories_mentioned, word_count)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        processed["raw_id"],
                        processed.get("clean_text", ""),
                        json.dumps(processed.get("tokens", [])),
                        json.dumps(processed.get("keywords", [])),
                        json.dumps(processed.get("bigrams", [])),
                        processed.get("sentiment_label", "NEUTRAL"),
                        processed.get("sentiment_score", 0.0),
                        json.dumps(processed.get("entities", [])),
                        json.dumps(processed.get("categories_mentioned", [])),
                        processed.get("word_count", 0),
                    )
                )
                return cursor.lastrowid
        except sqlite3.Error as e:
            logger.error(f"Insert processed review failed: {e}")
            return None

    def get_all_processed_reviews(self) -> List[Dict]:
        """Return all processed reviews joined with raw metadata."""
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT p.*, r.source, r.rating, r.date, r.author
                   FROM processed_reviews p
                   JOIN raw_reviews r ON r.id = p.raw_id"""
            ).fetchall()
        return [dict(row) for row in rows]

    # ── Aspect Sentiments ─────────────────────────────────────

    def insert_aspect_sentiments(self, aspects: List[Dict]) -> int:
        """Bulk insert aspect sentiment records."""
        count = 0
        with self._connect() as conn:
            for a in aspects:
                conn.execute(
                    """INSERT INTO aspect_sentiments
                       (processed_id, aspect, sentiment_label, sentiment_score, evidence_snippet)
                       VALUES (?, ?, ?, ?, ?)""",
                    (a["processed_id"], a["aspect"], a["sentiment_label"],
                     a["sentiment_score"], a.get("evidence_snippet", ""))
                )
                count += 1
        return count

    # ── Embeddings ────────────────────────────────────────────

    def insert_embedding(self, processed_id: int, vector: np.ndarray, model: str = None, model_name: str = None):
        """Store a numpy embedding as bytes."""
        m_name = model_name or model or "all-MiniLM-L6-v2"
        vector_bytes = vector.astype(np.float32).tobytes()
        with self._connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO embeddings (processed_id, vector, model_name)
                   VALUES (?, ?, ?)""",
                (processed_id, vector_bytes, m_name)
            )

    def insert_embeddings_batch(self, processed_ids: List[int], vectors: np.ndarray, model_name: str = "all-MiniLM-L6-v2"):
        """Bulk insert numpy embeddings."""
        records = [
            (pid, vec.astype(np.float32).tobytes(), model_name)
            for pid, vec in zip(processed_ids, vectors)
        ]
        with self._connect() as conn:
            conn.executemany(
                """INSERT OR REPLACE INTO embeddings (processed_id, vector, model_name)
                   VALUES (?, ?, ?)""",
                records
            )

    def get_all_embeddings(self) -> Tuple[List[int], np.ndarray]:
        """Return (processed_ids, embedding_matrix)."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT processed_id, vector FROM embeddings ORDER BY processed_id"
            ).fetchall()
        if not rows:
            return [], np.array([])
        ids = [r["processed_id"] for r in rows]
        vectors = np.array([
            np.frombuffer(r["vector"], dtype=np.float32) for r in rows
        ])
        return ids, vectors

    # ── Topics ────────────────────────────────────────────────

    def insert_topics(self, topics: List[Dict], run_id: str):
        """Bulk insert discovered topics."""
        with self._connect() as conn:
            for t in topics:
                conn.execute(
                    """INSERT INTO topics
                       (topic_id, label, top_words, doc_count, avg_sentiment,
                        research_question, coherence_score, run_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (t["topic_id"], t.get("label", ""),
                     json.dumps(t.get("top_words", [])),
                     t.get("doc_count", 0), t.get("avg_sentiment", 0),
                     t.get("research_question", ""),
                     t.get("coherence_score", 0), run_id)
                )

    def insert_review_topic_assignments(self, assignments: List[Dict]):
        """Link processed reviews to their assigned topics."""
        with self._connect() as conn:
            conn.executemany(
                """INSERT OR IGNORE INTO review_topics (processed_id, topic_id, probability)
                   VALUES (?, ?, ?)""",
                [(a["processed_id"], a["topic_id"], a.get("probability", 1.0))
                 for a in assignments]
            )

    def get_topics(self, run_id: Optional[str] = None) -> List[Dict]:
        """Return topics, optionally filtered by run_id."""
        query = "SELECT * FROM topics WHERE topic_id >= 0"
        params = ()
        if run_id:
            query += " AND run_id = ?"
            params = (run_id,)
        query += " ORDER BY doc_count DESC"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    # ── Insights ──────────────────────────────────────────────

    def insert_insight(self, insight: Dict[str, Any], run_id: str) -> int:
        """Insert a generated insight."""
        with self._connect() as conn:
            cursor = conn.execute(
                """INSERT INTO insights
                   (research_question, topic_id, title, narrative, evidence_quotes,
                    recommendation, confidence_score, affected_segment, source_count, run_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (insight["research_question"], insight.get("topic_id"),
                 insight["title"], insight["narrative"],
                 json.dumps(insight.get("evidence_quotes", [])),
                 insight.get("recommendation", ""),
                 insight.get("confidence_score", 0.5),
                 insight.get("affected_segment", ""),
                 insight.get("source_count", 0), run_id)
            )
            return cursor.lastrowid

    def get_insights(self, run_id: Optional[str] = None) -> List[Dict]:
        """Return all insights, newest first."""
        query = "SELECT * FROM insights"
        params = ()
        if run_id:
            query += " WHERE run_id = ?"
            params = (run_id,)
        query += " ORDER BY confidence_score DESC"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    # ── Segments ──────────────────────────────────────────────

    def insert_segments(self, segments: List[Dict], run_id: str):
        """Bulk insert user segments."""
        with self._connect() as conn:
            for s in segments:
                conn.execute(
                    """INSERT INTO user_segments
                       (segment_name, description, defining_keywords, review_count,
                        avg_sentiment, dominant_topic, example_quotes, run_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (s["segment_name"], s.get("description", ""),
                     json.dumps(s.get("defining_keywords", [])),
                     s.get("review_count", 0), s.get("avg_sentiment", 0),
                     s.get("dominant_topic"), json.dumps(s.get("example_quotes", [])),
                     run_id)
                )

    def get_segments(self, run_id: Optional[str] = None) -> List[Dict]:
        """Return user segments."""
        query = "SELECT * FROM user_segments"
        params = ()
        if run_id:
            query += " WHERE run_id = ?"
            params = (run_id,)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    # ── Validation ────────────────────────────────────────────

    def insert_validation_result(self, result: Dict, run_id: str):
        """Insert a single validation metric result."""
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO validation_results
                   (run_id, metric_name, metric_value, threshold, passed, notes)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (run_id, result["metric_name"], result["metric_value"],
                 result.get("threshold", 0), 1 if result.get("passed") else 0,
                 result.get("notes", ""))
            )

    def get_validation_results(self, run_id: Optional[str] = None) -> List[Dict]:
        with self._connect() as conn:
            if run_id:
                rows = conn.execute(
                    "SELECT * FROM validation_results WHERE run_id=?", (run_id,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM validation_results").fetchall()
        return [dict(row) for row in rows]

    # ── Summary Stats ─────────────────────────────────────────

    def get_summary_stats(self) -> Dict[str, Any]:
        """Return high-level counts for the dashboard overview."""
        with self._connect() as conn:
            stats = {
                "total_reviews": conn.execute(
                    "SELECT COUNT(*) FROM raw_reviews"
                ).fetchone()[0],
                "processed_reviews": conn.execute(
                    "SELECT COUNT(*) FROM processed_reviews"
                ).fetchone()[0],
                "total_topics": conn.execute(
                    "SELECT COUNT(*) FROM topics WHERE topic_id >= 0"
                ).fetchone()[0],
                "total_insights": conn.execute(
                    "SELECT COUNT(*) FROM insights"
                ).fetchone()[0],
                "sources": conn.execute(
                    "SELECT source, COUNT(*) as cnt FROM raw_reviews GROUP BY source"
                ).fetchall(),
                "sentiment_dist": conn.execute(
                    """SELECT sentiment_label, COUNT(*) as cnt
                       FROM processed_reviews GROUP BY sentiment_label"""
                ).fetchall(),
                "latest_run": conn.execute(
                    "SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT 1"
                ).fetchone(),
            }
        stats["sources"] = {r["source"]: r["cnt"] for r in stats["sources"]}
        stats["sentiment_dist"] = {
            r["sentiment_label"]: r["cnt"] for r in stats["sentiment_dist"]
        }
        if stats["latest_run"]:
            stats["latest_run"] = dict(stats["latest_run"])
        return stats


# ── Singleton accessor ────────────────────────────────────────
_db_instance: Optional[DatabaseManager] = None


def get_db() -> DatabaseManager:
    """Return (or create) the singleton DatabaseManager."""
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseManager()
    return _db_instance
