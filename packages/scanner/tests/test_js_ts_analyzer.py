"""Tests for the JS/TS tree-sitter analyzer."""

from __future__ import annotations

from pathlib import Path

import pytest

from cipherscope_scanner.analyzers import JsTsAnalyzer
from cipherscope_scanner.engine.errors import AnalysisError
from cipherscope_scanner.models import AlgorithmFamily, Operation

FIXTURES = Path(__file__).parent / "fixtures"


def _analyze(language: str, relative: str) -> list:
    src = (FIXTURES / relative).read_text(encoding="utf-8")
    return JsTsAnalyzer(language).analyze(relative, src)


# ---- RSA ----

def test_js_rsa_positive() -> None:
    findings = _analyze("javascript", "javascript/positive/rsa.js")
    assert len(findings) == 6
    assert all(f.rule_id == "JS-RSA-001" for f in findings)
    assert all(f.algorithm == "RSA" for f in findings)
    assert all(f.algorithm_family == AlgorithmFamily.asymmetric for f in findings)
    assert all(f.language == "javascript" for f in findings)
    assert all(f.detection_method.value == "syntax_parse" for f in findings)
    operations = [f.operation for f in findings]
    assert operations.count(Operation.key_generation) == 4
    assert operations.count(Operation.digital_signature) == 1
    assert operations.count(Operation.verification) == 1


# ---- Hash ----

def test_js_hash_positive() -> None:
    findings = _analyze("javascript", "javascript/positive/hash.js")
    by_rule = {f.rule_id: 0 for f in findings}
    for f in findings:
        by_rule[f.rule_id] = by_rule.get(f.rule_id, 0) + 1
    assert by_rule["JS-HASH-001"] == 2  # crypto.createHash('md5') + CryptoJS.MD5
    assert by_rule["JS-HASH-002"] == 2  # sha1 + SHA1
    assert by_rule["JS-HASH-003"] == 3  # sha256 + sha512 + SHA256
    assert all(f.algorithm_family == AlgorithmFamily.hash for f in findings)
    assert all(f.operation == Operation.hashing for f in findings)


# ---- JWT ----

def test_js_jwt_positive() -> None:
    findings = _analyze("javascript", "javascript/positive/jwt.js")
    assert len(findings) == 4
    assert all(f.rule_id == "JS-JWT-001" for f in findings)
    algorithms = sorted(f.algorithm for f in findings)
    assert algorithms == ["ECDSA", "HMAC", "RSA", "RSA"]
    operations = [f.operation for f in findings]
    assert operations.count(Operation.token_signing) == 3
    assert operations.count(Operation.verification) == 1


# ---- Negatives ----

def test_js_negative() -> None:
    assert _analyze("javascript", "javascript/negative/unrelated.js") == []


def test_ts_negative() -> None:
    assert _analyze("typescript", "typescript/negative/unrelated.ts") == []


# ---- Malformed ----

def test_js_malformed_raises() -> None:
    with pytest.raises(AnalysisError):
        _analyze("javascript", "javascript/malformed/broken.js")


# ---- TypeScript ----

def test_ts_jwt_positive() -> None:
    findings = _analyze("typescript", "typescript/positive/jwt.ts")
    assert len(findings) == 1
    f = findings[0]
    assert f.rule_id == "JS-JWT-001"
    assert f.algorithm == "RSA"
    assert f.algorithm_family == AlgorithmFamily.asymmetric
    assert f.language == "typescript"
    assert f.operation == Operation.token_signing


def test_ts_hash_positive() -> None:
    findings = _analyze("typescript", "typescript/positive/hash.ts")
    assert len(findings) == 1
    f = findings[0]
    assert f.rule_id == "JS-HASH-001"
    assert f.algorithm == "MD5"
    assert f.language == "typescript"


# ---- Evidence ----

def test_evidence_no_newlines_and_bounded() -> None:
    for lang, path in [
        ("javascript", "javascript/positive/rsa.js"),
        ("javascript", "javascript/positive/hash.js"),
        ("javascript", "javascript/positive/jwt.js"),
    ]:
        for f in _analyze(lang, path):
            assert "\n" not in f.evidence
            assert 0 < len(f.evidence) <= 200
