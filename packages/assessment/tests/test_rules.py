"""Registry and priority tests — spec §5, §7, §8."""

from __future__ import annotations

import pytest

from cipherscope_assessment.models import Classification, Priority
from cipherscope_assessment.rules import classify, normalize_algorithm, priority_for
from cipherscope_scanner.models import AlgorithmFamily, Confidence, Operation

# ---- Normalizer ----


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("RSA", "RSA"),
        ("rsa", "RSA"),
        ("ECC", "ECC"),
        ("ECDSA", "ECC"),
        ("ECDH", "ECC"),
        ("ecdh", "ECC"),
        ("Ed25519", "EDDSA"),
        ("EdDSA", "EDDSA"),
        ("ED448", "EDDSA"),
        ("HMAC", "HMAC"),
        ("HMAC-SHA256", "HMAC"),
        ("HMAC-MD5", "HMAC"),
        ("SHA-256/384/512", "SHA-2"),
        ("SHA-256", "SHA-2"),
        ("SHA-384", "SHA-2"),
        ("SHA1", "SHA-1"),
        ("SHA-1", "SHA-1"),
        ("DHE", "DH"),
        ("DH", "DH"),
        ("AES", "AES"),
        ("ChaCha20", "CHACHA20"),
        ("  rsa  ", "RSA"),
    ],
)
def test_normalize_algorithm(raw: str, expected: str) -> None:
    assert normalize_algorithm(raw) == expected


# ---- Classification (spec §7) ----


@pytest.mark.parametrize(
    ("family", "algorithm", "expected"),
    [
        # Asymmetric — Shor's
        (AlgorithmFamily.asymmetric, "RSA", Classification.quantum_vulnerable),
        (AlgorithmFamily.asymmetric, "ECC", Classification.quantum_vulnerable),
        (AlgorithmFamily.asymmetric, "ECDSA", Classification.quantum_vulnerable),
        (AlgorithmFamily.asymmetric, "ECDH", Classification.quantum_vulnerable),
        (AlgorithmFamily.asymmetric, "Ed25519", Classification.quantum_vulnerable),
        (AlgorithmFamily.asymmetric, "EdDSA", Classification.quantum_vulnerable),
        (AlgorithmFamily.asymmetric, "DH", Classification.quantum_vulnerable),
        (AlgorithmFamily.asymmetric, "DSA", Classification.quantum_vulnerable),
        (AlgorithmFamily.asymmetric, "X25519", Classification.quantum_vulnerable),
        # KEX
        (AlgorithmFamily.kex, "RSA", Classification.quantum_vulnerable),
        (AlgorithmFamily.kex, "ECDH", Classification.quantum_vulnerable),
        (AlgorithmFamily.kex, "DHE", Classification.quantum_vulnerable),
        (AlgorithmFamily.kex, "X25519", Classification.quantum_vulnerable),
        # Symmetric — Grover's
        (AlgorithmFamily.symmetric, "AES", Classification.quantum_weakened),
        (AlgorithmFamily.symmetric, "ChaCha20", Classification.quantum_weakened),
        # Hash
        (AlgorithmFamily.hash, "MD5", Classification.classically_broken),
        (AlgorithmFamily.hash, "SHA-1", Classification.classically_broken),
        (AlgorithmFamily.hash, "SHA-256/384/512", Classification.quantum_weakened),
        # MAC
        (AlgorithmFamily.mac, "HMAC", Classification.quantum_weakened),
        (AlgorithmFamily.mac, "HMAC-SHA256", Classification.quantum_weakened),
        (AlgorithmFamily.mac, "HMAC-MD5", Classification.quantum_weakened),
        # Token
        (AlgorithmFamily.token, "RSA", Classification.quantum_vulnerable),
        (AlgorithmFamily.token, "ECDSA", Classification.quantum_vulnerable),
        (AlgorithmFamily.token, "EdDSA", Classification.quantum_vulnerable),
        (AlgorithmFamily.token, "HMAC", Classification.quantum_weakened),
        # Transport — weak TLS only
        (AlgorithmFamily.transport, "TLS", Classification.classically_broken),
        # Fail closed
        (AlgorithmFamily.unknown, "anything", Classification.unknown),
        (AlgorithmFamily.asymmetric, "totally-made-up", Classification.unknown),
        (AlgorithmFamily.token, "JWT", Classification.unknown),
    ],
)
def test_classify(
    family: AlgorithmFamily, algorithm: str, expected: Classification
) -> None:
    assert classify(family, algorithm).classification == expected


def test_coarse_algorithms_have_limitation() -> None:
    for family, algorithm in [
        (AlgorithmFamily.symmetric, "AES"),
        (AlgorithmFamily.hash, "SHA-256/384/512"),
        (AlgorithmFamily.mac, "HMAC"),
    ]:
        result = classify(family, algorithm)
        assert "algorithm_granularity_coarse" in [
            limitation.value for limitation in result.limitations
        ]


def test_rsa_vulnerable_references_nist() -> None:
    result = classify(AlgorithmFamily.asymmetric, "RSA")
    refs = {r.value for r in result.references}
    assert "FIPS-204" in refs
    assert "NIST-IR-8547" in refs


def test_mlkem_reference_not_on_signature_mechanism() -> None:
    """Classification references must not conflate KEM with signature."""
    result = classify(AlgorithmFamily.asymmetric, "RSA")
    assert "FIPS-203" not in {r.value for r in result.references}


# ---- Priority (spec §8) ----


@pytest.mark.parametrize(
    ("classification", "operation", "confidence", "expected"),
    [
        # Classically broken
        (
            Classification.classically_broken,
            Operation.tls_config,
            Confidence.high,
            Priority.critical,
        ),
        (
            Classification.classically_broken,
            Operation.ssh_config,
            Confidence.medium,
            Priority.critical,
        ),
        (
            Classification.classically_broken,
            Operation.hashing,
            Confidence.high,
            Priority.high,
        ),
        (
            Classification.classically_broken,
            Operation.hashing,
            Confidence.medium,
            Priority.high,
        ),
        # Quantum vulnerable
        (
            Classification.quantum_vulnerable,
            Operation.digital_signature,
            Confidence.high,
            Priority.high,
        ),
        (
            Classification.quantum_vulnerable,
            Operation.key_establishment,
            Confidence.high,
            Priority.high,
        ),
        (
            Classification.quantum_vulnerable,
            Operation.other,
            Confidence.high,
            Priority.medium,
        ),
        (
            Classification.quantum_vulnerable,
            Operation.digital_signature,
            Confidence.medium,
            Priority.medium,
        ),
        (
            Classification.quantum_vulnerable,
            Operation.digital_signature,
            Confidence.low,
            Priority.low,
        ),
        # Quantum weakened
        (
            Classification.quantum_weakened,
            Operation.encryption,
            Confidence.high,
            Priority.medium,
        ),
        (
            Classification.quantum_weakened,
            Operation.hashing,
            Confidence.high,
            Priority.low,
        ),
        (
            Classification.quantum_weakened,
            Operation.keyed_hash,
            Confidence.high,
            Priority.low,
        ),
        (
            Classification.quantum_weakened,
            Operation.encryption,
            Confidence.medium,
            Priority.informational,
        ),
        (
            Classification.quantum_weakened,
            Operation.hashing,
            Confidence.low,
            Priority.informational,
        ),
        # Quantum resistant / unknown
        (
            Classification.quantum_resistant,
            Operation.digital_signature,
            Confidence.high,
            Priority.informational,
        ),
        (
            Classification.unknown,
            Operation.digital_signature,
            Confidence.high,
            Priority.informational,
        ),
    ],
)
def test_priority(
    classification: Classification,
    operation: Operation,
    confidence: Confidence,
    expected: Priority,
) -> None:
    assert (
        priority_for(
            classification=classification,
            operation=operation,
            finding_confidence=confidence,
        )
        == expected
    )
