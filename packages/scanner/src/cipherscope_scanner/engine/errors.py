"""Scanner-specific exceptions."""

from __future__ import annotations


class AnalysisError(Exception):
    """Raised when a file cannot be analyzed (parse error, encoding, etc.).

    The scanner translates this into a "skipped" count and continues.
    """
