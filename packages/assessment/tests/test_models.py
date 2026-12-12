"""Contract tests for Assessment and Recommendation models."""

from __future__ import annotations

import json

import pytest

from cipherscope_assessment.models import (
    SCHEMA_VERSION,
    Assessment,
    AssessmentConfidence,
    Classification,
    LimitationCode,
    Priority,
    Recommendation,
    RecommendedAlgorithm,
    ReferenceId,
)
from cipherscope_scanner.models import (
    AlgorithmFamily,
    Confidence,
    DetectionMethod,
    Finding,
    Operation,
)


def _finding(**overrides: object) -> Finding:
    defaults: dict[str, object] = {
        "rule_id": "PY-RSA-001",
        "algorithm": "RSA",
        "algorithm_family": AlgorithmFamily.asymmetric,
        "operation": Operation.digital_signature,
        "file_path": "app/auth.py",
        "line_number": 42,
        "language": "python",
        "confidence": Confidence.high,
        "evidence": "rsa.generate_private_key(...)",
        "detection_method": DetectionMethod.ast,
    }
    defaults.update(overrides)
    return Finding(**defaults)  # type: ignore[arg-type]


def _assessment(**overrides: object) -> Assessment:
    defaults: dict[str, object] = {
        "assessor_version": "0.1.0",
        "finding": _finding(),
        "classification": Classification.quantum_vulnerable,
        "priority": Priority.high,
        "confidence": AssessmentConfidence.high,
        "explanation": "RSA is vulnerable to Shor's algorithm.",
        "references": [ReferenceId.FIPS_204, ReferenceId.NIST_IR_8547],
        "limitations": [
            LimitationCode.data_lifetime_unknown,
            LimitationCode.exposure_unknown,
        ],
        "recommendations": [],
    }
    defaults.update(overrides)
    return Assessment(**defaults)  # type: ignore[arg-type]


# ---- Enum value assertions ----


def test_classification_values() -> None:
    assert Classification.quantum_vulnerable.value == "quantum_vulnerable"
    assert Classification.quantum_weakened.value == "quantum_weakened"
    assert Classification.classically_broken.value == "classically_broken"
    assert Classification.quantum_resistant.value == "quantum_resistant"
    assert Classification.unknown.value == "unknown"


def test_priority_values() -> None:
    assert Priority.critical.value == "critical"
    assert Priority.high.value == "high"
    assert Priority.medium.value == "medium"
    assert Priority.low.value == "low"
    assert Priority.informational.value == "informational"


def test_limitation_codes_match_spec() -> None:
    assert LimitationCode.runtime_operation_not_established.value == (
        "runtime_operation_not_established"
    )
    assert LimitationCode.data_lifetime_unknown.value == "data_lifetime_unknown"
    assert LimitationCode.exposure_unknown.value == "exposure_unknown"
    assert LimitationCode.scanner_confidence_low.value == "scanner_confidence_low"
    assert LimitationCode.algorithm_granularity_coarse.value == (
        "algorithm_granularity_coarse"
    )


def test_reference_ids() -> None:
    assert ReferenceId.FIPS_203.value == "FIPS-203"
    assert ReferenceId.FIPS_204.value == "FIPS-204"
    assert ReferenceId.FIPS_205.value == "FIPS-205"
    assert ReferenceId.NIST_IR_8547.value == "NIST-IR-8547"


# ---- Serialization ----


def test_assessment_roundtrip() -> None:
    a = _assessment()
    payload = a.to_dict()
    assert payload["schema_version"] == SCHEMA_VERSION
    assert payload["classification"] == "quantum_vulnerable"
    assert payload["priority"] == "high"
    assert payload["finding"]["rule_id"] == "PY-RSA-001"
    assert "FIPS-204" in payload["references"]
    assert "exposure_unknown" in payload["limitations"]


def test_assessment_serialization_deterministic() -> None:
    a1 = _assessment()
    a2 = _assessment()
    assert a1.to_json() == a2.to_json()
    assert json.loads(a1.to_json()) == a1.to_dict()


# ---- KEM / signature boundary (spec §9 hard rule) ----


def _rec(
    operation: Operation, algorithm: RecommendedAlgorithm | None
) -> Recommendation:
    return Recommendation(
        title="t",
        description="d",
        recommended_algorithm=algorithm,
        recommended_operation=operation,
        priority="high",
    )


def test_mlkem_for_signature_is_rejected() -> None:
    with pytest.raises(ValueError, match="ML-KEM"):
        _rec(Operation.digital_signature, RecommendedAlgorithm.ML_KEM)
    with pytest.raises(ValueError, match="ML-KEM"):
        _rec(Operation.verification, RecommendedAlgorithm.ML_KEM)


def test_mldsa_for_key_establishment_is_rejected() -> None:
    with pytest.raises(ValueError, match="signature"):
        _rec(Operation.key_establishment, RecommendedAlgorithm.ML_DSA)
    with pytest.raises(ValueError, match="signature"):
        _rec(Operation.key_establishment, RecommendedAlgorithm.SLH_DSA)


def test_valid_pairs_are_accepted() -> None:
    _rec(Operation.digital_signature, RecommendedAlgorithm.ML_DSA)
    _rec(Operation.verification, RecommendedAlgorithm.SLH_DSA)
    _rec(Operation.token_signing, RecommendedAlgorithm.ML_DSA)
    _rec(Operation.key_establishment, RecommendedAlgorithm.ML_KEM)
    _rec(Operation.encryption, RecommendedAlgorithm.AES_256)


def test_null_recommendation_is_allowed() -> None:
    """Investigate-further case (spec §4.2) — None bypasses boundary check."""
    _rec(Operation.digital_signature, None)
    _rec(Operation.key_establishment, None)
