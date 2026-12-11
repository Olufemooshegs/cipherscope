"""Shared detection primitives for config-file analyzers."""

from __future__ import annotations

import re

# Versions below TLS 1.2 are considered weak/legacy by modern baselines.
WEAK_TLS_VERSIONS: tuple[str, ...] = (
    "tlsv1.1", "tlsv1.0", "tlsv1",
    "tls1.1", "tls1.0", "tls1",
    "sslv3", "sslv2", "ssl3", "ssl2",
)

_TLS_VERSION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (v, re.compile(re.escape(v) + r"(?!\d|\.\d)"))
    for v in sorted(WEAK_TLS_VERSIONS, key=len, reverse=True)
)


def has_weak_tls_version(text: str) -> str | None:
    """Return the first weak TLS/SSL version token found in ``text``, if any."""
    lowered = text.lower()
    for version, pattern in _TLS_VERSION_PATTERNS:
        if version in lowered and pattern.search(lowered):
            return version
    return None


def extract_asymmetric_algorithms(cipher_string: str) -> set[str]:
    """Return asymmetric algorithm tokens (RSA/ECDH/DHE) present in a cipher string."""
    upper = cipher_string.upper()
    result: set[str] = set()
    if "RSA" in upper:
        result.add("RSA")
    if "ECDHE" in upper or "ECDH" in upper:
        result.add("ECDH")
    elif "DHE" in upper:
        result.add("DHE")
    return result


_NONWORD_BOUNDARY_TEMPLATE = r"(?<![\w]){key}(?![\w])"


def locate_key(source: str, key: str) -> tuple[int, int]:
    """Best-effort (1-based line, 1-based column) of ``key`` in ``source``."""
    pattern = re.compile(_NONWORD_BOUNDARY_TEMPLATE.format(key=re.escape(key)))
    for idx, line in enumerate(source.splitlines(), 1):
        m = pattern.search(line)
        if m:
            return idx, m.start() + 1
    return 0, 0


# --- Context-aware TLS version helpers (used by structured config analyzer) ---

# Keys that are unambiguously TLS/SSL version keys regardless of section.
TLS_VERSION_KEYS: frozenset[str] = frozenset(
    {
        "tls_version", "min_tls_version", "max_tls_version",
        "minimum_tls_version", "maximum_tls_version",
        "ssl_version", "ssl_protocol", "ssl_protocols",
        "protocol", "protocols", "tls_min_version", "tls_max_version",
    }
)

# Keys that only mean "TLS version" if the parent section is TLS-shaped.
_TLS_VERSION_KEYS_CONTEXTUAL: frozenset[str] = frozenset(
    {"min_version", "max_version", "version", "minimum_version", "maximum_version"}
)

_TLS_PARENT_HINTS: frozenset[str] = frozenset(
    {"tls", "ssl", "https", "crypto", "security", "server"}
)

# Bare numeric versions that only make sense as weak TLS/SSL when the key
# AND its parent section already indicate TLS context.
_WEAK_BARE_VERSIONS: frozenset[str] = frozenset({"1.0", "1.1", "2", "2.0", "3", "3.0"})


def is_tls_version_key(key: str, parents: tuple[str, ...]) -> bool:
    """Return True if ``key`` (with its parent path) denotes a TLS/SSL version."""
    k = key.lower()
    if k in TLS_VERSION_KEYS:
        return True
    if k in _TLS_VERSION_KEYS_CONTEXTUAL:
        return any(p.lower() in _TLS_PARENT_HINTS for p in parents)
    return False


def weak_version_value(value: str) -> str | None:
    """Return the weak TLS/SSL version marker found in ``value``, if any.

    Accepts both prefixed forms ("TLSv1.1", "SSLv3") and bare numeric forms
    ("1.0", "1.1") — bare forms should only be reached when the caller has
    already established TLS context via ``is_tls_version_key``.
    """
    matched = has_weak_tls_version(value)
    if matched is not None:
        return matched
    stripped = value.strip().strip("'\"").lower()
    if stripped in _WEAK_BARE_VERSIONS:
        return stripped
    return None
