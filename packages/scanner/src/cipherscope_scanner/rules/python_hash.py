"""Hash-function detection rules for Python source (AST-based)."""

from __future__ import annotations

from cipherscope_scanner.models import AlgorithmFamily, Confidence, Operation
from cipherscope_scanner.rules.base import Rule, canonical_name_matcher

_MD5_CALL_TABLE: dict[str, Operation] = {
    "hashlib.md5": Operation.hashing,
    "Crypto.Hash.MD5.new": Operation.hashing,
    "Crypto.Hash.MD5.MD5Hash": Operation.hashing,
}

_SHA1_CALL_TABLE: dict[str, Operation] = {
    "hashlib.sha1": Operation.hashing,
    "Crypto.Hash.SHA1.new": Operation.hashing,
    "Crypto.Hash.SHA1.SHA1Hash": Operation.hashing,
}

_SHA2_CALL_TABLE: dict[str, Operation] = {
    "hashlib.sha256": Operation.hashing,
    "hashlib.sha384": Operation.hashing,
    "hashlib.sha512": Operation.hashing,
    "Crypto.Hash.SHA256.new": Operation.hashing,
    "Crypto.Hash.SHA384.new": Operation.hashing,
    "Crypto.Hash.SHA512.new": Operation.hashing,
}

PY_HASH_001 = Rule(
    rule_id="PY-HASH-001",
    rule_version="1",
    algorithm="MD5",
    algorithm_family=AlgorithmFamily.hash,
    language="python",
    default_confidence=Confidence.high,
    matcher=canonical_name_matcher(_MD5_CALL_TABLE, Confidence.high),
)

PY_HASH_002 = Rule(
    rule_id="PY-HASH-002",
    rule_version="1",
    algorithm="SHA-1",
    algorithm_family=AlgorithmFamily.hash,
    language="python",
    default_confidence=Confidence.high,
    matcher=canonical_name_matcher(_SHA1_CALL_TABLE, Confidence.high),
)

PY_HASH_003 = Rule(
    rule_id="PY-HASH-003",
    rule_version="1",
    algorithm="SHA-256/384/512",
    algorithm_family=AlgorithmFamily.hash,
    language="python",
    default_confidence=Confidence.high,
    matcher=canonical_name_matcher(_SHA2_CALL_TABLE, Confidence.high),
)
