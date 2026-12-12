"""Assessment model — contract v1.0 (see M2 spec §4.1)."""

from __future__ import annotations

import json
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from cipherscope_assessment.models.recommendation import Recommendation
from cipherscope_scanner.models import Finding

SCHEMA_VERSION = "1.0"


class Classification(StrEnum):
    quantum_vulnerable = "quantum_vulnerable"
    quantum_weakened = "quantum_weakened"
    classically_broken = "classically_broken"
    quantum_resistant = "quantum_resistant"
    unknown = "unknown"


class Priority(StrEnum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"
    informational = "informational"


class AssessmentConfidence(StrEnum):
    high = "high"
    medium = "medium"
    low = "low"


class LimitationCode(StrEnum):
    runtime_operation_not_established = "runtime_operation_not_established"
    data_lifetime_unknown = "data_lifetime_unknown"
    exposure_unknown = "exposure_unknown"
    scanner_confidence_low = "scanner_confidence_low"
    algorithm_granularity_coarse = "algorithm_granularity_coarse"


class ReferenceId(StrEnum):
    NIST_IR_8547 = "NIST-IR-8547"
    FIPS_203 = "FIPS-203"
    FIPS_204 = "FIPS-204"
    FIPS_205 = "FIPS-205"
    SHORS_1994 = "SHORS-1994"
    GROVERS_1996 = "GROVERS-1996"
    RFC_8446 = "RFC-8446"


class Assessment(BaseModel):
    """A single post-quantum assessment of one scanner Finding.

    Wraps the original Finding unchanged so a report can show both what was
    detected and what was concluded about it.
    """

    model_config = ConfigDict(frozen=True)

    schema_version: str = SCHEMA_VERSION
    assessor_version: str
    finding: Finding
    classification: Classification
    priority: Priority
    confidence: AssessmentConfidence
    explanation: str
    references: list[ReferenceId] = Field(default_factory=list)
    limitations: list[LimitationCode] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=False)
