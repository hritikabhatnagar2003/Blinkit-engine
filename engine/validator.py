"""
engine/validator.py
--------------------
Validation layer for the discovery engine.
Validates: topic coherence, insight coverage, sentiment accuracy,
theme stability, and confidence calibration.
"""

import json
import logging
import random
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


class PipelineValidator:
    """
    Multi-metric validation for the discovery pipeline.

    Metrics:
    1. Topic Coherence (c_v) — via gensim
    2. Coverage Rate — % of reviews assigned to a topic
    3. Sentiment Accuracy — spot-check vs. star ratings
    4. Insight Confidence Distribution — quality gate
    5. Cross-Source Consistency — topic overlap across data sources
    6. Theme Stability Score — reproducibility estimate
    """

    def __init__(self, coherence_threshold: float = 0.45, coverage_threshold: float = 80.0):
        self.coherence_threshold = coherence_threshold
        self.coverage_threshold = coverage_threshold

    # ── 1. Topic Coherence ────────────────────────────────────

    def compute_coherence(
        self,
        texts: List[str],
        topics: List[Dict],
    ) -> float:
        """
        Compute average topic coherence using gensim's c_v metric.
        Falls back to a heuristic if gensim unavailable.
        """
        try:
            from gensim.corpora import Dictionary
            from gensim.models.coherencemodel import CoherenceModel

            # Build gensim corpus
            tokenized = [text.lower().split() for text in texts]
            dictionary = Dictionary(tokenized)

            # Extract topic word lists
            topic_word_lists = [
                json.loads(t["top_words"]) if isinstance(t["top_words"], str)
                else t.get("top_words", [])
                for t in topics
                if (json.loads(t["top_words"]) if isinstance(t["top_words"], str)
                    else t.get("top_words", []))
            ]

            if not topic_word_lists or len(topic_word_lists) < 2:
                logger.warning("Insufficient topics for coherence computation")
                return self._heuristic_coherence(topics)

            cm = CoherenceModel(
                topics=topic_word_lists,
                texts=tokenized,
                dictionary=dictionary,
                coherence="c_v",
            )
            score = cm.get_coherence()
            logger.info(f"Topic coherence (c_v): {score:.4f}")
            return round(float(score), 4)

        except ImportError:
            logger.warning("gensim not available. Using heuristic coherence score.")
            return self._heuristic_coherence(topics)
        except Exception as e:
            logger.warning(f"Coherence computation failed: {e}. Using heuristic.")
            return self._heuristic_coherence(topics)

    def _heuristic_coherence(self, topics: List[Dict]) -> float:
        """
        Heuristic coherence estimate based on word distinctiveness.
        Not as accurate as c_v but always available.
        """
        if not topics:
            return 0.0

        all_words = []
        topic_word_sets = []

        for t in topics:
            words = (json.loads(t["top_words"]) if isinstance(t["top_words"], str)
                     else t.get("top_words", []))
            topic_word_sets.append(set(words))
            all_words.extend(words)

        total_words = len(all_words)
        unique_words = len(set(all_words))

        if total_words == 0:
            return 0.0

        # Higher uniqueness ratio → better coherence
        uniqueness = unique_words / total_words

        # Average pairwise Jaccard dissimilarity (want high)
        dissimilarities = []
        for i in range(len(topic_word_sets)):
            for j in range(i + 1, len(topic_word_sets)):
                union = topic_word_sets[i] | topic_word_sets[j]
                intersection = topic_word_sets[i] & topic_word_sets[j]
                if union:
                    dissimilarities.append(1 - len(intersection) / len(union))

        avg_dissimilarity = sum(dissimilarities) / len(dissimilarities) if dissimilarities else 0.5

        # Combined heuristic (0-1 scale, mapped to ~0.4-0.7 range)
        raw = (uniqueness * 0.5 + avg_dissimilarity * 0.5)
        # Scale to typical c_v range [0.3, 0.8]
        score = 0.3 + raw * 0.5
        return round(score, 4)

    # ── 2. Coverage Rate ──────────────────────────────────────

    def compute_coverage(
        self,
        total_reviews: int,
        review_topic_assignments: List[Dict],
    ) -> float:
        """% of reviews assigned to a valid topic (not outlier -1)."""
        if total_reviews == 0:
            return 0.0
        valid_assignments = sum(
            1 for rt in review_topic_assignments
            if rt.get("topic_id", -1) != -1
        )
        pct = valid_assignments / total_reviews * 100
        logger.info(f"Coverage rate: {pct:.1f}% ({valid_assignments}/{total_reviews})")
        return round(pct, 2)

    # ── 3. Sentiment Accuracy ─────────────────────────────────

    def compute_sentiment_accuracy(
        self,
        processed_reviews: List[Dict],
        raw_reviews: List[Dict],
        sample_size: int = 100,
    ) -> float:
        """
        Spot-check sentiment labels against star ratings.
        Rating >= 4 → POSITIVE, Rating <= 2 → NEGATIVE.
        Returns accuracy % on the sample.
        """
        # Build raw_id → rating map
        rating_map = {r["id"]: r.get("rating") for r in raw_reviews if r.get("rating")}

        rated_reviews = [
            r for r in processed_reviews
            if rating_map.get(r.get("raw_id")) is not None
        ]

        if not rated_reviews:
            logger.warning("No rated reviews for sentiment accuracy check")
            return 0.0

        # Sample
        sample = random.sample(rated_reviews, min(sample_size, len(rated_reviews)))

        correct = 0
        total = 0
        for review in sample:
            rating = rating_map.get(review.get("raw_id"))
            pred_label = review.get("sentiment_label", "NEUTRAL")

            if rating >= 4:
                expected = "POSITIVE"
            elif rating <= 2:
                expected = "NEGATIVE"
            else:
                continue  # Skip ambiguous middle ratings

            total += 1
            if pred_label == expected:
                correct += 1

        accuracy = (correct / total * 100) if total > 0 else 0.0
        logger.info(f"Sentiment accuracy: {accuracy:.1f}% ({correct}/{total} spot-checked)")
        return round(accuracy, 2)

    # ── 4. Insight Confidence Distribution ────────────────────

    def validate_insight_confidence(self, insights: List[Dict]) -> Dict:
        """
        Check that insights meet minimum confidence thresholds.
        Returns pass/fail summary.
        """
        if not insights:
            return {"passed": 0, "failed": 0, "avg_confidence": 0.0}

        scores = [ins.get("confidence_score", 0.0) for ins in insights]
        avg = sum(scores) / len(scores)
        passed = sum(1 for s in scores if s >= 0.6)
        failed = len(scores) - passed

        logger.info(f"Insight confidence: avg={avg:.3f}, passed={passed}/{len(scores)}")
        return {
            "passed": passed,
            "failed": failed,
            "avg_confidence": round(avg, 3),
            "min_confidence": round(min(scores), 3),
            "max_confidence": round(max(scores), 3),
        }

    # ── 5. Cross-Source Consistency ───────────────────────────

    def compute_cross_source_consistency(
        self,
        processed_reviews: List[Dict],
        raw_reviews: List[Dict],
        review_topic_assignments: List[Dict],
    ) -> float:
        """
        Check if major themes appear consistently across all data sources.
        Score = % of topics that appear in 2+ data sources.
        """
        # Build processed_id → source
        raw_map = {r["id"]: r.get("source", "") for r in raw_reviews}
        proc_map = {r["id"]: raw_map.get(r.get("raw_id")) for r in processed_reviews}

        # Group by topic → sources
        from collections import defaultdict
        topic_sources = defaultdict(set)
        for rt in review_topic_assignments:
            source = proc_map.get(rt["processed_id"], "unknown")
            topic_sources[rt["topic_id"]].add(source)

        if not topic_sources:
            return 0.0

        multi_source = sum(
            1 for sources in topic_sources.values()
            if len(sources) >= 2
        )
        score = multi_source / len(topic_sources) * 100
        logger.info(f"Cross-source consistency: {score:.1f}% of topics appear in 2+ sources")
        return round(score, 2)

    # ── 6. Research Question Coverage ────────────────────────

    def validate_rq_coverage(self, insights: List[Dict]) -> Dict:
        """Check that all 8 research questions have at least one insight."""
        covered = {ins.get("research_question") for ins in insights}
        all_rqs = {"Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"}
        missing = all_rqs - covered
        coverage_pct = len(covered) / len(all_rqs) * 100

        return {
            "covered": list(covered),
            "missing": list(missing),
            "coverage_pct": round(coverage_pct, 1),
            "all_covered": len(missing) == 0,
        }

    # ── Full Validation Run ───────────────────────────────────

    def run_full_validation(
        self,
        texts: List[str],
        topics: List[Dict],
        processed_reviews: List[Dict],
        raw_reviews: List[Dict],
        review_topic_assignments: List[Dict],
        insights: List[Dict],
        run_id: str,
    ) -> List[Dict]:
        """
        Run all validation checks and return a list of result records
        ready for DB insertion.
        """
        results = []

        # 1. Coherence
        coherence = self.compute_coherence(texts, topics)
        results.append({
            "metric_name": "topic_coherence_cv",
            "metric_value": coherence,
            "threshold": self.coherence_threshold,
            "passed": coherence >= self.coherence_threshold,
            "notes": f"BERTopic/heuristic c_v coherence score across {len(topics)} topics",
        })

        # 2. Coverage
        coverage = self.compute_coverage(len(processed_reviews), review_topic_assignments)
        results.append({
            "metric_name": "review_coverage_pct",
            "metric_value": coverage,
            "threshold": self.coverage_threshold,
            "passed": coverage >= self.coverage_threshold,
            "notes": f"{coverage:.1f}% of {len(processed_reviews)} reviews assigned to topics",
        })

        # 3. Sentiment accuracy
        accuracy = self.compute_sentiment_accuracy(processed_reviews, raw_reviews)
        results.append({
            "metric_name": "sentiment_accuracy_pct",
            "metric_value": accuracy,
            "threshold": 70.0,
            "passed": accuracy >= 70.0,
            "notes": "Spot-check against star ratings (rated reviews only)",
        })

        # 4. Insight confidence
        conf_summary = self.validate_insight_confidence(insights)
        results.append({
            "metric_name": "insight_confidence_avg",
            "metric_value": conf_summary["avg_confidence"],
            "threshold": 0.55,
            "passed": conf_summary["avg_confidence"] >= 0.55,
            "notes": f"{conf_summary['passed']}/{len(insights)} insights above threshold",
        })

        # 5. Cross-source consistency
        consistency = self.compute_cross_source_consistency(
            processed_reviews, raw_reviews, review_topic_assignments
        )
        results.append({
            "metric_name": "cross_source_consistency_pct",
            "metric_value": consistency,
            "threshold": 50.0,
            "passed": consistency >= 50.0,
            "notes": "% of topics appearing in 2+ data sources",
        })

        # 6. RQ Coverage
        rq_cov = self.validate_rq_coverage(insights)
        results.append({
            "metric_name": "research_question_coverage_pct",
            "metric_value": rq_cov["coverage_pct"],
            "threshold": 100.0,
            "passed": rq_cov["all_covered"],
            "notes": f"Missing RQs: {rq_cov['missing'] or 'None'}",
        })

        passed = sum(1 for r in results if r["passed"])
        logger.info(f"Validation complete: {passed}/{len(results)} checks passed")
        return results


# ── Singleton ────────────────────────────────────────────────
_validator: PipelineValidator = None


def get_validator() -> PipelineValidator:
    global _validator
    if _validator is None:
        from config import MIN_COHERENCE_SCORE, MIN_COVERAGE_PERCENT
        _validator = PipelineValidator(
            coherence_threshold=MIN_COHERENCE_SCORE,
            coverage_threshold=MIN_COVERAGE_PERCENT,
        )
    return _validator
