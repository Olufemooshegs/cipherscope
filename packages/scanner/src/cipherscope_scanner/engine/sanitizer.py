"""Evidence sanitization. Must run on every evidence string before output.

Security requirement (M1 spec §8): evidence must never expose private keys,
passwords, tokens, or credentials.
"""

from __future__ import annotations

import re

_REDACTIONS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(
            r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
            re.DOTALL,
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
    (
        re.compile(
            r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----",
            re.DOTALL,
        ),
        "[REDACTED_CERTIFICATE]",
    ),
    (
        re.compile(
            r"(?i)\b(password|passwd|pwd|token|secret|api[_-]?key|"
            r"aws_secret_access_key|aws_access_key_id)\b\s*[:=]\s*"
            r"['\"]?([^\s'\"]{4,})['\"]?"
        ),
        r"\1=[REDACTED]",
    ),
    (re.compile(r"(?i)bearer\s+[A-Za-z0-9._\-]+"), "Bearer [REDACTED]"),
]

_MAX_EVIDENCE = 200


def sanitize_evidence(text: str, max_len: int = _MAX_EVIDENCE) -> str:
    """Collapse whitespace, redact secrets, and truncate evidence text."""
    cleaned = text.strip().replace("\n", " ")
    for pattern, repl in _REDACTIONS:
        cleaned = pattern.sub(repl, cleaned)
    if len(cleaned) > max_len:
        cleaned = cleaned[: max_len - 3] + "..."
    return cleaned
