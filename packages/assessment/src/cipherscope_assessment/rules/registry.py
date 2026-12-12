"""Classification registry — spec §5 and §7.

Keyed on (algorithm_family, normalized_algorithm). Operation is not part of
the key: classification is a property of the mechanism, not of what it's
being used for. Operation affects priority and recommendation only.
"""

from __future__ import annotations

from dataclasses import dataclass

from cipherscope_assessment.models import (
    Classification,
    LimitationCode,
    ReferenceId,
)
from cipherscope_scanner.models import AlgorithmFamily


def normalize_algorithm(algorithm: str) -> str:
    """Collapse the scanner's algorithm strings into registry keys.

    The scanner emits several variants that refer to the same mechanism
    (e.g. ``ED25519``, ``EdDSA``). HMAC findings may or may not include the
    underlying hash. SHA-2 is emitted as a coarse family name. All of that
    is normalized here so the registry stays small.
    """
    a = algorithm.upper().strip()

    if a.startswith("HMAC"):
        return "HMAC"

    if a in {
        "SHA-256/384/512",
        "SHA256/384/512",
        "SHA-256",
        "SHA-384",
        "SHA-512",
        "SHA-2",
        "SHA2",
    }:
        return "SHA-2"

    if a in {"SHA1", "SHA-1"}:
        return "SHA-1"

    if a in {"ED25519", "ED448", "EDDSA"}:
        return "EDDSA"

    if a in {"ECDSA", "ECDH", "ECIES", "ECC"}:
        return "ECC"

    if a == "DHE":
        return "DH"

    return a


@dataclass(frozen=True)
class ClassificationResult:
    classification: Classification
    references: tuple[ReferenceId, ...] = ()
    limitations: tuple[LimitationCode, ...] = ()


_QV_SIG = ClassificationResult(
    classification=Classification.quantum_vulnerable,
    references=(ReferenceId.FIPS_204, ReferenceId.NIST_IR_8547),
)

_QV_SIG_HASH = ClassificationResult(
    classification=Classification.quantum_vulnerable,
    references=(
        ReferenceId.FIPS_204,
        ReferenceId.FIPS_205,
        ReferenceId.NIST_IR_8547,
    ),
)

_QV_KEX = ClassificationResult(
    classification=Classification.quantum_vulnerable,
    references=(ReferenceId.FIPS_203, ReferenceId.NIST_IR_8547),
)

_QW = ClassificationResult(
    classification=Classification.quantum_weakened,
    references=(ReferenceId.GROVERS_1996,),
)

_QW_COARSE = ClassificationResult(
    classification=Classification.quantum_weakened,
    references=(ReferenceId.GROVERS_1996,),
    limitations=(LimitationCode.algorithm_granularity_coarse,),
)

_CB = ClassificationResult(classification=Classification.classically_broken)

_UNKNOWN = ClassificationResult(classification=Classification.unknown)


_TABLE: dict[tuple[AlgorithmFamily, str], ClassificationResult] = {
    # Asymmetric (also covers SSH findings, which use family=asymmetric)
    (AlgorithmFamily.asymmetric, "RSA"): _QV_SIG,
    (AlgorithmFamily.asymmetric, "ECC"): _QV_SIG,
    (AlgorithmFamily.asymmetric, "EDDSA"): _QV_SIG_HASH,
    (AlgorithmFamily.asymmetric, "DH"): _QV_KEX,
    (AlgorithmFamily.asymmetric, "DSA"): _QV_SIG,
    (AlgorithmFamily.asymmetric, "X25519"): _QV_KEX,
    # Key establishment (cipher-suite references)
    (AlgorithmFamily.kex, "RSA"): _QV_KEX,
    (AlgorithmFamily.kex, "ECC"): _QV_KEX,
    (AlgorithmFamily.kex, "DH"): _QV_KEX,
    (AlgorithmFamily.kex, "X25519"): _QV_KEX,
    # Symmetric
    (AlgorithmFamily.symmetric, "AES"): _QW_COARSE,
    (AlgorithmFamily.symmetric, "CHACHA20"): _QW,
    # Hash
    (AlgorithmFamily.hash, "MD5"): _CB,
    (AlgorithmFamily.hash, "SHA-1"): _CB,
    (AlgorithmFamily.hash, "SHA-2"): _QW_COARSE,
    # MAC
    (AlgorithmFamily.mac, "HMAC"): _QW_COARSE,
    # Token (JWT)
    (AlgorithmFamily.token, "RSA"): _QV_SIG,
    (AlgorithmFamily.token, "ECC"): _QV_SIG,
    (AlgorithmFamily.token, "EDDSA"): _QV_SIG_HASH,
    (AlgorithmFamily.token, "HMAC"): _QW_COARSE,
    # Transport: scanner only reports TLS findings for weak versions
    (AlgorithmFamily.transport, "TLS"): _CB,
}


def classify(
    algorithm_family: AlgorithmFamily, algorithm: str
) -> ClassificationResult:
    """Return the classification for a mechanism.

    Unrecognized (family, algorithm) combinations fall back to ``unknown``
    rather than guessing. This is the "fail closed" rule from spec §2 and §5.
    """
    return _TABLE.get(
        (algorithm_family, normalize_algorithm(algorithm)),
        _UNKNOWN,
    )
