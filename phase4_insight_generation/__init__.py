"""
phase4_insight_generation/__init__.py
--------------------------------------
Package initialization for Phase 4 Insight Generation & User Segmentation Engine.
"""

from .insight_generator import InsightGenerator, get_insight_generator
from .segment_analyzer import SegmentAnalyzer, get_segment_analyzer

__all__ = [
    "InsightGenerator",
    "get_insight_generator",
    "SegmentAnalyzer",
    "get_segment_analyzer",
]
