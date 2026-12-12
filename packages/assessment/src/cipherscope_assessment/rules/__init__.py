"""Classification, priority, and recommendation rule tables."""

from cipherscope_assessment.rules.priority import priority_for
from cipherscope_assessment.rules.recommendations import recommendations_for
from cipherscope_assessment.rules.registry import (
    ClassificationResult,
    classify,
    normalize_algorithm,
)

__all__ = [
    "ClassificationResult",
    "classify",
    "normalize_algorithm",
    "priority_for",
    "recommendations_for",
]
