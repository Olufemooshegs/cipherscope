"""Recommendation tests — spec §9 boundary rules."""

from __future__ import annotations

import pytest

from cipherscope_assessment.models import (
    Classification,
    Priority,
    RecommendedAlgorithm,
)
from cipherscope_assessment.rules import recommendations_for
from cipherscope_scanner.models import AlgorithmFamily, Operation


def _recs(
    classification: Classification,
    family: AlgorithmFamily,
    algorithm: str,
    operation: Operation,
    priority: Priority = Priority.high,
) -> list:
    return recommendations_for(
        classification=classification,
        family=family,
        algorithm=algorithm,
        operation=operation,
        priority=priority,
    )


# ---- Signature operations -----


@pytest.mark.parametrize(
    ("family", "algorithm"),
    [
        (AlgorithmFamily.asymmetric, "RSA"),
        (AlgorithmFamily.asymmetric, "ECDSA"),
        (AlgorithmFamily.asymmetric, "Ed25519"),
        (AlgorithmFamily.token, "RSA"),
        (AlgorithmFamily.token, "EdDSA"),
    ],
)
def test_signature_recommends_mldsa(
    family: AlgorithmFamily, algorithm: str
) -> None:
    recs = _recs(
        Classification.quantum_vulnerable, family, algorithm, Operation.digital_signature
    )
    assert len(recs) == 1
    assert recs[0].recommended_algorithm == RecommendedAlgorithm.ML_DSA
    assert recs[0].recommended_operation == Operation.digital_signature


def test_token_signing_recommends_mldsa() -> None:
    recs = _recs(
        Classification.quantum_vulnerable,
        AlgorithmFamily.token,
        "RSA",
        Operation.token_signing,
    )
    assert recs[0].recommended_algorithm == RecommendedAlgorithm.ML_DSA


# ---- Key establishment ----


@pytest.mark.parametrize(
    ("family", "algorithm"),
    [
        (AlgorithmFamily.asymmetric, "ECDH"),
        (AlgorithmFamily.kex, "RSA"),
        (AlgorithmFamily.kex, "ECDH"),
        (AlgorithmFamily.kex, "X25519"),
    ],
)
def test_key_establishment_recommends_mlkem(
    family: AlgorithmFamily, algorithm: str
) -> None:
    recs = _recs(
        Classification.quantum_vulnerable,
        family,
        algorithm,
        Operation.key_establishment,
    )
    assert len(recs) == 1
    assert recs[0].recommended_algorithm == RecommendedAlgorithm.ML_KEM


# ---- Boundary (spec §9 hard rule) ----


def test_signature_never_recommends_mlkem() -> None:
    for operation in [
        Operation.digital_signature,
        Operation.verification,
        Operation.token_signing,
    ]:
        recs = _recs(
            Classification.quantum_vulnerable,
            AlgorithmFamily.asymmetric,
            "RSA",
            operation,
        )
        assert all(r.recommended_algorithm != RecommendedAlgorithm.ML_KEM for r in recs)


def test_key_establishment_never_recommends_mldsa_or_slhdsa() -> None:
    recs = _recs(
        Classification.quantum_vulnerable,
        AlgorithmFamily.asymmetric,
        "ECDH",
        Operation.key_establishment,
    )
    for r in recs:
        assert r.recommended_algorithm not in {
            RecommendedAlgorithm.ML_DSA,
            RecommendedAlgorithm.SLH_DSA,
        }


# ---- Symmetric ----


def test_aes_recommends_aes256() -> None:
    recs = _recs(
        Classification.quantum_weakened,
        AlgorithmFamily.symmetric,
        "AES",
        Operation.encryption,
    )
    assert recs[0].recommended_algorithm == RecommendedAlgorithm.AES_256


def test_chacha20_stays() -> None:
    recs = _recs(
        Classification.quantum_weakened,
        AlgorithmFamily.symmetric,
        "ChaCha20",
        Operation.encryption,
    )
    assert recs[0].recommended_algorithm == RecommendedAlgorithm.CHACHA20


def test_symmetric_never_recommends_pq_asymmetric() -> None:
    recs = _recs(
        Classification.quantum_weakened,
        AlgorithmFamily.symmetric,
        "AES",
        Operation.encryption,
    )
    for r in recs:
        assert r.recommended_algorithm not in {
            RecommendedAlgorithm.ML_KEM,
            RecommendedAlgorithm.ML_DSA,
            RecommendedAlgorithm.SLH_DSA,
        }


# ---- Hash ----


def test_md5_sha1_recommend_sha384() -> None:
    for algo in ("MD5", "SHA-1"):
        recs = _recs(
            Classification.classically_broken,
            AlgorithmFamily.hash,
            algo,
            Operation.hashing,
        )
        assert recs[0].recommended_algorithm == RecommendedAlgorithm.SHA_384


def test_sha2_coarse_recommends_sha384() -> None:
    recs = _recs(
        Classification.quantum_weakened,
        AlgorithmFamily.hash,
        "SHA-256/384/512",
        Operation.hashing,
    )
    assert recs[0].recommended_algorithm == RecommendedAlgorithm.SHA_384


# ---- HMAC boundary ----


def test_hmac_recommends_hmac_sha384() -> None:
    recs = _recs(
        Classification.quantum_weakened,
        AlgorithmFamily.mac,
        "HMAC",
        Operation.keyed_hash,
    )
    assert recs[0].recommended_algorithm == RecommendedAlgorithm.HMAC_SHA_384


def test_hmac_never_recommends_mldsa() -> None:
    """HMAC is not a signature — must not receive PQ signature recommendations."""
    recs = _recs(
        Classification.quantum_weakened,
        AlgorithmFamily.mac,
        "HMAC",
        Operation.keyed_hash,
    )
    for r in recs:
        assert r.recommended_algorithm not in {
            RecommendedAlgorithm.ML_DSA,
            RecommendedAlgorithm.SLH_DSA,
        }


# ---- Transport ----


def test_weak_tls_recommends_tls13() -> None:
    recs = _recs(
        Classification.classically_broken,
        AlgorithmFamily.transport,
        "TLS",
        Operation.tls_config,
        priority=Priority.critical,
    )
    assert recs[0].recommended_algorithm == RecommendedAlgorithm.TLS_1_3


def test_ssh_pq_rec_has_no_specific_algorithm() -> None:
    """SSH hybrid KEX is not standardized enough to name a specific algorithm."""
    recs = _recs(
        Classification.quantum_vulnerable,
        AlgorithmFamily.transport,
        "RSA",
        Operation.ssh_config,
    )
    assert recs[0].recommended_algorithm is None


# ---- Unknown / fail closed ----


def test_unknown_classification_recommends_investigation() -> None:
    recs = _recs(
        Classification.unknown,
        AlgorithmFamily.unknown,
        "mystery",
        Operation.other,
    )
    assert len(recs) == 1
    assert recs[0].recommended_algorithm is None


def test_quantum_vulnerable_without_resolved_operation_recommends_investigation() -> None:
    recs = _recs(
        Classification.quantum_vulnerable,
        AlgorithmFamily.asymmetric,
        "RSA",
        Operation.other,
    )
    assert len(recs) == 1
    assert recs[0].recommended_algorithm is None


# ---- All model construction passes (validates boundary via model validator) ----


def test_all_recommendations_construct_without_error() -> None:
    """Every recommendation produced by the rule engine must satisfy the
    model-level boundary check."""
    cases = [
        (
            Classification.quantum_vulnerable,
            AlgorithmFamily.asymmetric,
            "RSA",
            Operation.digital_signature,
        ),
        (
            Classification.quantum_vulnerable,
            AlgorithmFamily.asymmetric,
            "ECDH",
            Operation.key_establishment,
        ),
        (
            Classification.quantum_weakened,
            AlgorithmFamily.symmetric,
            "AES",
            Operation.encryption,
        ),
        (
            Classification.quantum_weakened,
            AlgorithmFamily.mac,
            "HMAC",
            Operation.keyed_hash,
        ),
        (
            Classification.classically_broken,
            AlgorithmFamily.hash,
            "MD5",
            Operation.hashing,
        ),
        (
            Classification.classically_broken,
            AlgorithmFamily.transport,
            "TLS",
            Operation.tls_config,
        ),
        (Classification.unknown, AlgorithmFamily.unknown, "x", Operation.other),
    ]
    for classification, family, algorithm, operation in cases:
        recs = _recs(classification, family, algorithm, operation)
        assert recs  # at least one recommendation in every non-resistant case
