"""
phase5_validation/__init__.py
------------------------------
Package initialization for Phase 5 Pipeline Validation & Quality Assurance Suite.
"""

from .validator import PipelineValidator, get_validator

__all__ = ["PipelineValidator", "get_validator"]
