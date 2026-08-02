"""
phase3_theme_discovery/__init__.py
-----------------------------------
Package initialization for Phase 3 Theme Discovery Engine.
"""

from .embedder import Embedder, get_embedder
from .topic_modeler import TopicModeler, get_topic_modeler

__all__ = ["Embedder", "get_embedder", "TopicModeler", "get_topic_modeler"]
