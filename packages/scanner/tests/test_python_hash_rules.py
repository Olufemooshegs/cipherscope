"""Tests for PY-HASH-001/002/003 detection via the Python AST analyzer."""

from __future__ import annotations

from pathlib import Path

from cipherscope_scanner.analyzers.python_ast import PythonAstAnalyzer
from cipherscope_scanner.models import AlgorithmFamily, Operation

FIXTURES = Path(__file__).parent / "fixtures" / "python"


def _analyze(relative: str) -> list:
    src = (FIXTURES / relative).read_text(encoding="utf-8")
    return PythonAstAnalyzer().analyze(relative, src)


def test_md5_positive() -> None:
    findings = _analyze("positive/hash_md5.py")
    assert [f.rule_id for f in findings] == ["PY-HASH-001", "PY-HASH-001"]
    for f in findings:
        assert f.algorithm == "MD5"
        assert f.algorithm_family == AlgorithmFamily.hash
        assert f.operation == Operation.hashing
        assert f.confidence.value == "high"


def test_sha1_positive() -> None:
    findings = _analyze("positive/hash_sha1.py")
    assert [f.rule_id for f in findings] == ["PY-HASH-002", "PY-HASH-002"]
    for f in findings:
        assert f.algorithm == "SHA-1"
        assert f.algorithm_family == AlgorithmFamily.hash
        assert f.operation == Operation.hashing


def test_sha2_positive() -> None:
    findings = _analyze("positive/hash_sha2.py")
    assert [f.rule_id for f in findings] == ["PY-HASH-003"] * 3
    for f in findings:
        assert f.algorithm == "SHA-256/384/512"
        assert f.algorithm_family == AlgorithmFamily.hash


def test_hash_negative() -> None:
    assert _analyze("negative/hash_unrelated.py") == []
