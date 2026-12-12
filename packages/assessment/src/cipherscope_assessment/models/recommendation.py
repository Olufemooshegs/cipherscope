"""Recommendation model — contract v1.0 (see M2 spec §4.2)."""

from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from cipherscope_scanner.models import Operation


class RecommendedAlgorithm(StrEnum):
    """NIST-aligned migration targets and symmetric fixes."""

    ML_KEM = "ML-KEM"
    ML_DSA = "ML-DSA"
    SLH_DSA = "SLH-DSA"
    AES_256 = "AES-256"
    CHACHA20 = "ChaCha20"
    SHA_384 = "SHA-384"
    SHA_512 = "SHA-512"
    HMAC_SHA_384 = "HMAC-SHA-384"
    HMAC_SHA_512 = "HMAC-SHA-512"
    TLS_1_3 = "TLS-1.3"


# Operations that must be served by a signature scheme.
_SIGNATURE_OPERATIONS: frozenset[Operation] = frozenset(
    {
        Operation.digital_signature,
        Operation.verification,
        Operation.token_signing,
    }
)

# Operations that must be served by a KEM or symmetric key establishment.
_KEY_ESTABLISHMENT_OPERATIONS: frozenset[Operation] = frozenset(
    {
        Operation.key_establishment,
    }
)


class Recommendation(BaseModel):
    """A single migration recommendation derived from an Assessment.

    Enforces the KEM/signature boundary from spec §9 at model construction
    time: ML-KEM is never accepted for a signature operation, and ML-DSA /
    SLH-DSA are never accepted for a key-establishment operation. This is a
    structural guard, not a substitute for the assessor's own checks.
    """

    model_config = ConfigDict(frozen=True)

    title: str
    description: str
    recommended_algorithm: RecommendedAlgorithm | None
    recommended_operation: Operation
    priority: str
    references: list[str] = Field(default_factory=list)
    engineering_considerations: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _enforce_kem_signature_boundary(self) -> Self:
        algo = self.recommended_algorithm
        if algo is None:
            return self

        if algo == RecommendedAlgorithm.ML_KEM and (
            self.recommended_operation in _SIGNATURE_OPERATIONS
        ):
            raise ValueError(
                f"ML-KEM is a key-encapsulation mechanism and cannot be "
                f"recommended for {self.recommended_operation}"
            )

        if (
            algo in {RecommendedAlgorithm.ML_DSA, RecommendedAlgorithm.SLH_DSA}
            and self.recommended_operation in _KEY_ESTABLISHMENT_OPERATIONS
        ):
            raise ValueError(
                f"{algo} is a digital-signature scheme and cannot be "
                f"recommended for {self.recommended_operation}"
            )

        return self
