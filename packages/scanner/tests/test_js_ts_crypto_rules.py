"""Tests for JS-ECC-001, JS-EDDSA-001, JS-AES-001, JS-HMAC-001."""

from __future__ import annotations

from pathlib import Path

from cipherscope_scanner.analyzers import JsTsAnalyzer
from cipherscope_scanner.models import AlgorithmFamily, Operation

FIXTURES = Path(__file__).parent / "fixtures" / "javascript"


def _analyze(relative: str) -> list:
    src = (FIXTURES / relative).read_text(encoding="utf-8")
    return JsTsAnalyzer("javascript").analyze(relative, src)


def test_ecc_positive() -> None:
    findings = _analyze("positive/ecc.js")
    assert len(findings) == 3
    assert all(f.rule_id == "JS-ECC-001" for f in findings)
    operations = [f.operation for f in findings]
    assert operations.count(Operation.key_generation) == 2
    assert operations.count(Operation.digital_signature) == 1


def test_eddsa_positive() -> None:
    findings = _analyze("positive/eddsa.js")
    assert len(findings) == 2
    assert all(f.rule_id == "JS-EDDSA-001" for f in findings)
    assert all(f.algorithm == "Ed25519" for f in findings)


def test_aes_positive() -> None:
    findings = _analyze("positive/aes.js")
    assert len(findings) == 3
    assert all(f.rule_id == "JS-AES-001" for f in findings)
    assert all(f.algorithm_family == AlgorithmFamily.symmetric for f in findings)
    operations = [f.operation for f in findings]
    assert operations.count(Operation.encryption) == 2
    assert operations.count(Operation.decryption) == 1


def test_hmac_positive() -> None:
    findings = _analyze("positive/hmac.js")
    assert len(findings) == 3
    assert all(f.rule_id == "JS-HMAC-001" for f in findings)
    assert all(f.algorithm_family == AlgorithmFamily.mac for f in findings)
    assert {f.algorithm for f in findings} == {
        "HMAC-SHA256", "HMAC-SHA384", "HMAC-SHA512",
    }
