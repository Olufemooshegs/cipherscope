"""Smoke test: package imports and the M1 Finding contract is available."""

from __future__ import annotations


def test_package_imports() -> None:
    import cipherscope_assessment

    assert cipherscope_assessment.__version__ == "0.1.0"


def test_scanner_contract_importable() -> None:
    """The Finding contract from M1 must be importable and constructible."""
    from cipherscope_scanner.models import (
        AlgorithmFamily,
        Confidence,
        DetectionMethod,
        Finding,
        Operation,
    )

    f = Finding(
        rule_id="TEST-001",
        algorithm="RSA",
        algorithm_family=AlgorithmFamily.asymmetric,
        operation=Operation.digital_signature,
        file_path="x.py",
        line_number=1,
        language="python",
        confidence=Confidence.high,
        evidence="x",
        detection_method=DetectionMethod.ast,
    )
    assert f.algorithm == "RSA"
    assert f.algorithm_family is AlgorithmFamily.asymmetric
