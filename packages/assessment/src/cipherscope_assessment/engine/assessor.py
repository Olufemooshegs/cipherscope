"""Assessor — orchestrates classification, priority, recommendations,
limitations, and explanation into a single Assessment per Finding.

Pure: no I/O, no mutable state. Same Finding in → byte-identical Assessment
out.
"""

from __future__ import annotations

from collections.abc import Sequence

from cipherscope_assessment.engine.explanations import explain
from cipherscope_assessment.models import (
    Assessment,
    AssessmentConfidence,
    Classification,
    LimitationCode,
)
from cipherscope_assessment.rules import (
    ClassificationResult,
    classify,
    normalize_algorithm,
    priority_for,
    recommendations_for,
)
from cipherscope_scanner.models import Confidence, Finding, Operation

ASSESSOR_VERSION = "0.1.0"

_CONCRETE_OPERATIONS: frozenset[Operation] = frozenset(
    {
        Operation.digital_signature,
        Operation.verification,
        Operation.key_establishment,
        Operation.key_generation,
        Operation.encryption,
        Operation.decryption,
        Operation.token_signing,
        Operation.tls_config,
        Operation.ssh_config,
        Operation.hashing,
        Operation.keyed_hash,
    }
)


class Assessor:
    """Produces one Assessment per Finding."""

    def __init__(self, assessor_version: str = ASSESSOR_VERSION) -> None:
        self.assessor_version = assessor_version

    def assess(self, finding: Finding) -> Assessment:
        result = classify(finding.algorithm_family, finding.algorithm)
        priority = priority_for(
            classification=result.classification,
            operation=finding.operation,
            finding_confidence=finding.confidence,
        )
        confidence = _assessment_confidence(finding, result.classification)
        limitations = _assemble_limitations(finding, result)
        recommendations = recommendations_for(
            classification=result.classification,
            family=finding.algorithm_family,
            algorithm=finding.algorithm,
            operation=finding.operation,
            priority=priority,
        )
        return Assessment(
            assessor_version=self.assessor_version,
            finding=finding,
            classification=result.classification,
            priority=priority,
            confidence=confidence,
            explanation=explain(
                finding=finding,
                classification=result.classification,
                normalized_algorithm=normalize_algorithm(finding.algorithm),
            ),
            references=list(result.references),
            limitations=limitations,
            recommendations=recommendations,
        )

    def assess_many(self, findings: Sequence[Finding]) -> list[Assessment]:
        return [self.assess(f) for f in findings]


def _assessment_confidence(
    finding: Finding, classification: Classification
) -> AssessmentConfidence:
    if classification == Classification.unknown:
        return AssessmentConfidence.low
    if finding.confidence == Confidence.low:
        return AssessmentConfidence.low
    if finding.confidence == Confidence.medium:
        return AssessmentConfidence.medium
    if finding.operation not in _CONCRETE_OPERATIONS:
        return AssessmentConfidence.medium
    return AssessmentConfidence.high


def _assemble_limitations(
    finding: Finding, result: ClassificationResult
) -> list[LimitationCode]:
    codes: list[LimitationCode] = list(result.limitations)

    if finding.confidence == Confidence.low:
        codes.append(LimitationCode.scanner_confidence_low)

    if finding.operation not in _CONCRETE_OPERATIONS:
        codes.append(LimitationCode.runtime_operation_not_established)

    if result.classification == Classification.quantum_vulnerable:
        codes.append(LimitationCode.data_lifetime_unknown)
        codes.append(LimitationCode.exposure_unknown)

    seen: set[LimitationCode] = set()
    deduped: list[LimitationCode] = []
    for code in codes:
        if code not in seen:
            seen.add(code)
            deduped.append(code)
    return deduped


__all__ = ["ASSESSOR_VERSION", "Assessor"]
