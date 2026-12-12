"""Assessor tests — end-to-end assessment from Finding to Assessment."""

from __future__ import annotations

from cipherscope_assessment import (
    Assessment,
    AssessmentConfidence,
    Assessor,
    Classification,
    LimitationCode,
    Priority,
    RecommendedAlgorithm,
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


# ---- Classification & priority ----


def test_rsa_signature_is_vulnerable_high() -> None:
    a = Assessor().assess(_finding())
    assert a.classification == Classification.quantum_vulnerable
    assert a.priority == Priority.high
    assert a.confidence == AssessmentConfidence.high


def test_rsa_key_establishment_is_vulnerable() -> None:
    a = Assessor().assess(
        _finding(
            algorithm_family=AlgorithmFamily.kex,
            operation=Operation.key_establishment,
        )
    )
    assert a.classification == Classification.quantum_vulnerable
    assert a.recommendations[0].recommended_algorithm == RecommendedAlgorithm.ML_KEM


def test_ed25519_is_vulnerable() -> None:
    a = Assessor().assess(
        _finding(algorithm="Ed25519", rule_id="PY-ED25519-001")
    )
    assert a.classification == Classification.quantum_vulnerable
    assert a.recommendations[0].recommended_algorithm == RecommendedAlgorithm.ML_DSA


def test_aes_is_weakened_not_vulnerable() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="PY-AES-001",
            algorithm="AES",
            algorithm_family=AlgorithmFamily.symmetric,
            operation=Operation.encryption,
        )
    )
    assert a.classification == Classification.quantum_weakened
    assert a.classification != Classification.quantum_vulnerable
    assert a.priority == Priority.medium
    assert a.recommendations[0].recommended_algorithm == RecommendedAlgorithm.AES_256


def test_chacha20_is_weakened() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="PY-CHACHA-001",
            algorithm="ChaCha20",
            algorithm_family=AlgorithmFamily.symmetric,
            operation=Operation.encryption,
        )
    )
    assert a.classification == Classification.quantum_weakened
    assert a.recommendations[0].recommended_algorithm == RecommendedAlgorithm.CHACHA20


def test_md5_is_classically_broken() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="PY-HASH-001",
            algorithm="MD5",
            algorithm_family=AlgorithmFamily.hash,
            operation=Operation.hashing,
        )
    )
    assert a.classification == Classification.classically_broken
    assert a.priority == Priority.high
    assert a.recommendations[0].recommended_algorithm == RecommendedAlgorithm.SHA_384


def test_sha1_is_classically_broken() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="PY-HASH-002",
            algorithm="SHA-1",
            algorithm_family=AlgorithmFamily.hash,
            operation=Operation.hashing,
        )
    )
    assert a.classification == Classification.classically_broken


def test_sha2_is_weakened_not_broken() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="PY-HASH-003",
            algorithm="SHA-256/384/512",
            algorithm_family=AlgorithmFamily.hash,
            operation=Operation.hashing,
        )
    )
    assert a.classification == Classification.quantum_weakened
    assert a.priority == Priority.low


def test_hmac_is_weakened_never_vulnerable_never_signed() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="PY-HMAC-001",
            algorithm="HMAC",
            algorithm_family=AlgorithmFamily.mac,
            operation=Operation.keyed_hash,
        )
    )
    assert a.classification == Classification.quantum_weakened
    assert a.classification != Classification.quantum_vulnerable
    assert a.recommendations[0].recommended_algorithm == RecommendedAlgorithm.HMAC_SHA_384
    for r in a.recommendations:
        assert r.recommended_algorithm not in {
            RecommendedAlgorithm.ML_DSA,
            RecommendedAlgorithm.SLH_DSA,
            RecommendedAlgorithm.ML_KEM,
        }


def test_jwt_rs256_is_vulnerable() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="PY-JWT-001",
            algorithm="RSA",
            algorithm_family=AlgorithmFamily.token,
            operation=Operation.token_signing,
        )
    )
    assert a.classification == Classification.quantum_vulnerable
    assert a.recommendations[0].recommended_algorithm == RecommendedAlgorithm.ML_DSA


def test_jwt_hs256_is_weakened() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="PY-JWT-001",
            algorithm="HMAC",
            algorithm_family=AlgorithmFamily.token,
            operation=Operation.token_signing,
        )
    )
    assert a.classification == Classification.quantum_weakened


# ---- Transport ----


def test_weak_tls_config_is_critical() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="CFG-TLS-001",
            algorithm="TLS",
            algorithm_family=AlgorithmFamily.transport,
            operation=Operation.tls_config,
            confidence=Confidence.high,
        )
    )
    assert a.classification == Classification.classically_broken
    assert a.priority == Priority.critical
    assert a.recommendations[0].recommended_algorithm == RecommendedAlgorithm.TLS_1_3


def test_ssh_rsa_is_vulnerable() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="CFG-SSH-001",
            algorithm="RSA",
            algorithm_family=AlgorithmFamily.asymmetric,
            operation=Operation.ssh_config,
            confidence=Confidence.medium,
        )
    )
    assert a.classification == Classification.quantum_vulnerable
    # Medium finding confidence → medium priority
    assert a.priority == Priority.medium


# ---- Limitations ----


def test_quantum_vulnerable_adds_lifetime_and_exposure() -> None:
    a = Assessor().assess(_finding())
    assert LimitationCode.data_lifetime_unknown in a.limitations
    assert LimitationCode.exposure_unknown in a.limitations


def test_quantum_weakened_does_not_add_lifetime_and_exposure() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="PY-AES-001",
            algorithm="AES",
            algorithm_family=AlgorithmFamily.symmetric,
            operation=Operation.encryption,
        )
    )
    assert LimitationCode.data_lifetime_unknown not in a.limitations
    assert LimitationCode.exposure_unknown not in a.limitations


def test_low_finding_confidence_adds_scanner_confidence_low() -> None:
    a = Assessor().assess(_finding(confidence=Confidence.low))
    assert LimitationCode.scanner_confidence_low in a.limitations
    assert a.confidence == AssessmentConfidence.low


def test_operation_other_adds_runtime_operation_not_established() -> None:
    a = Assessor().assess(_finding(operation=Operation.other))
    assert LimitationCode.runtime_operation_not_established in a.limitations
    # Assessment confidence downgraded from high to medium
    assert a.confidence == AssessmentConfidence.medium


def test_coarse_algorithm_adds_granularity_limitation() -> None:
    a = Assessor().assess(
        _finding(
            rule_id="PY-HASH-003",
            algorithm="SHA-256/384/512",
            algorithm_family=AlgorithmFamily.hash,
            operation=Operation.hashing,
        )
    )
    assert LimitationCode.algorithm_granularity_coarse in a.limitations


def test_limitations_are_deduplicated() -> None:
    a = Assessor().assess(
        _finding(confidence=Confidence.low, operation=Operation.other)
    )
    # Each code should appear at most once
    assert len(a.limitations) == len(set(a.limitations))


# ---- Fail closed ----


def test_unknown_family_and_algorithm_is_unknown_classification() -> None:
    a = Assessor().assess(
        _finding(
            algorithm="totally-made-up",
            algorithm_family=AlgorithmFamily.unknown,
        )
    )
    assert a.classification == Classification.unknown
    assert a.priority == Priority.informational
    assert a.confidence == AssessmentConfidence.low
    assert a.recommendations[0].recommended_algorithm is None


# ---- Boundary (spec §9) ----


def test_signature_never_recommends_mlkem() -> None:
    for operation in (Operation.digital_signature, Operation.verification, Operation.token_signing):
        a = Assessor().assess(_finding(operation=operation))
        for r in a.recommendations:
            assert r.recommended_algorithm != RecommendedAlgorithm.ML_KEM


def test_key_establishment_never_recommends_signatures() -> None:
    a = Assessor().assess(
        _finding(
            algorithm="ECDH",
            algorithm_family=AlgorithmFamily.kex,
            operation=Operation.key_establishment,
        )
    )
    for r in a.recommendations:
        assert r.recommended_algorithm not in {
            RecommendedAlgorithm.ML_DSA,
            RecommendedAlgorithm.SLH_DSA,
        }


# ---- Determinism ----


def test_assessment_is_deterministic() -> None:
    f = _finding()
    a1 = Assessor().assess(f).to_json()
    a2 = Assessor().assess(f).to_json()
    assert a1 == a2


# ---- Batch ----


def test_assess_many_preserves_order() -> None:
    findings = [
        _finding(),
        _finding(
            rule_id="PY-HASH-001",
            algorithm="MD5",
            algorithm_family=AlgorithmFamily.hash,
            operation=Operation.hashing,
        ),
        _finding(
            rule_id="PY-AES-001",
            algorithm="AES",
            algorithm_family=AlgorithmFamily.symmetric,
            operation=Operation.encryption,
        ),
    ]
    assessments = Assessor().assess_many(findings)
    assert len(assessments) == 3
    assert all(isinstance(a, Assessment) for a in assessments)
    assert assessments[0].finding == findings[0]
    assert assessments[1].finding == findings[1]
    assert assessments[2].finding == findings[2]


def test_assessment_version_is_set() -> None:
    a = Assessor().assess(_finding())
    assert a.assessor_version == "0.1.0"
    assert a.schema_version == "1.0"
