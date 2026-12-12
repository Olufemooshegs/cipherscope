"""Deterministic explanation text per classification.

Explanations are pure functions of (classification, family, normalized
algorithm). No run-specific data leaks into the prose; identical findings
produce identical explanations.
"""

from __future__ import annotations

from cipherscope_assessment.models import Classification
from cipherscope_scanner.models import AlgorithmFamily, Finding


def explain(
    *,
    finding: Finding,
    classification: Classification,
    normalized_algorithm: str,
) -> str:
    algo = normalized_algorithm
    family = finding.algorithm_family

    if classification == Classification.quantum_vulnerable:
        if family == AlgorithmFamily.transport:
            return (
                f"This transport configuration references {algo}-based "
                "cryptography. RSA, ECC, DH, DSA, and X25519 rely on "
                "integer factorization or discrete logarithm. Both are "
                "broken in polynomial time by Shor's algorithm on a "
                "sufficiently large quantum computer."
            )
        return (
            f"{algo} relies on integer factorization or discrete logarithm. "
            "Both are broken in polynomial time by Shor's algorithm on a "
            "sufficiently large quantum computer. Signatures and "
            "key-establishment operations in this family are the primary "
            "reason post-quantum migration matters."
        )

    if classification == Classification.quantum_weakened:
        if family == AlgorithmFamily.symmetric:
            return (
                f"{algo} is not broken by Shor's algorithm. Grover's "
                "algorithm reduces the effective security of an n-bit key "
                "to roughly n/2 bits of classical-equivalent work. "
                "AES-256 and ChaCha20 retain a comfortable margin; AES-128 "
                "does not for long-lived high-value keys."
            )
        if family == AlgorithmFamily.hash:
            return (
                f"{algo} is not broken by Shor's algorithm. Grover's "
                "algorithm reduces preimage resistance by roughly half. "
                "For long-lived integrity or signature-hash usage, prefer "
                "SHA-384 or SHA-512."
            )
        if family in {AlgorithmFamily.mac, AlgorithmFamily.token}:
            return (
                f"{algo} inherits the quantum posture of its underlying "
                "hash. It is not broken by Shor's algorithm and is not "
                "equivalent to a public-key signature. Grover's algorithm "
                "reduces the security margin; moving to SHA-384 or SHA-512 "
                "restores it."
            )

    if classification == Classification.classically_broken:
        if family == AlgorithmFamily.transport:
            return (
                "The referenced TLS/SSL version is classically broken and "
                "deprecated. This is an immediately exploitable "
                "misconfiguration, not a future quantum concern."
            )
        return (
            f"{algo} has practical collision attacks today. This is a "
            "classical breakage independent of quantum computing."
        )

    if classification == Classification.quantum_resistant:
        return (
            f"{algo} is based on a NIST-standardized post-quantum "
            "primitive. No quantum-driven migration is required."
        )

    return (
        f"The scanner reported algorithm '{finding.algorithm}' in family "
        f"'{finding.algorithm_family.value}', but the assessment engine "
        "could not resolve it to a known cryptographic mechanism with "
        "confidence."
    )
