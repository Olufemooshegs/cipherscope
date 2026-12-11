"""Tests for PY-ECC-001, PY-ED25519-001, PY-AES-001, PY-CHACHA-001,
PY-HMAC-001, PY-JWT-001."""

from __future__ import annotations

from pathlib import Path

from cipherscope_scanner.analyzers import PythonAstAnalyzer
from cipherscope_scanner.models import AlgorithmFamily, Operation

FIXTURES = Path(__file__).parent / "fixtures" / "python"


def _analyze(relative: str) -> list:
    src = (FIXTURES / relative).read_text(encoding="utf-8")
    return PythonAstAnalyzer().analyze(relative, src)


def test_ecc_positive() -> None:
    findings = _analyze("positive/ecc.py")
    assert len(findings) == 3
    assert all(f.rule_id == "PY-ECC-001" for f in findings)
    assert all(f.algorithm_family == AlgorithmFamily.asymmetric for f in findings)
    assert all(f.operation == Operation.key_generation for f in findings)


def test_ed25519_positive() -> None:
    findings = _analyze("positive/ed25519.py")
    assert len(findings) == 2
    assert all(f.rule_id == "PY-ED25519-001" for f in findings)
    assert all(f.algorithm == "Ed25519" for f in findings)


def test_aes_positive() -> None:
    findings = _analyze("positive/aes.py")
    assert len(findings) == 2
    assert all(f.rule_id == "PY-AES-001" for f in findings)
    assert all(f.algorithm_family == AlgorithmFamily.symmetric for f in findings)
    assert all(f.operation == Operation.encryption for f in findings)


def test_chacha_positive() -> None:
    findings = _analyze("positive/chacha.py")
    assert len(findings) == 2
    assert all(f.rule_id == "PY-CHACHA-001" for f in findings)
    assert all(f.algorithm == "ChaCha20" for f in findings)


def test_hmac_positive() -> None:
    findings = _analyze("positive/hmac.py")
    assert len(findings) == 2
    assert all(f.rule_id == "PY-HMAC-001" for f in findings)
    assert all(f.algorithm_family == AlgorithmFamily.mac for f in findings)
    assert all(f.operation == Operation.keyed_hash for f in findings)


def test_jwt_positive() -> None:
    findings = _analyze("positive/jwt.py")
    assert len(findings) == 3
    assert all(f.rule_id == "PY-JWT-001" for f in findings)
    assert all(f.operation == Operation.token_signing for f in findings)
    assert sorted(f.algorithm for f in findings) == ["ECDSA", "HMAC", "RSA"]
