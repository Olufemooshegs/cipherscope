"""Integration test: M1 scanner -> M2 assessor pipeline."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from cipherscope_assessment import (
    Assessment,
    Assessor,
    Classification,
    LimitationCode,
    Priority,
    RecommendedAlgorithm,
)
from cipherscope_scanner import Scanner

FIXTURES = Path(__file__).parent / "fixtures" / "pipeline_demo"


@pytest.fixture(scope="module")
def pipeline_result() -> Iterator[tuple[object, list[Assessment]]]:
    scanner = Scanner(scan_id="integration_test")
    scan = scanner.scan_path(FIXTURES)
    assessor = Assessor()
    assessments = assessor.assess_many(scan.findings)
    yield scan, assessments


def test_scan_finds_expected_findings(pipeline_result: tuple) -> None:
    scan, _ = pipeline_result
    assert scan.summary.total_findings == 8
    assert scan.summary.skipped_files == 0


def test_every_finding_becomes_an_assessment(pipeline_result: tuple) -> None:
    scan, assessments = pipeline_result
    assert len(assessments) == len(scan.findings)
    for a in assessments:
        assert isinstance(a, Assessment)


def test_classification_counts(pipeline_result: tuple) -> None:
    _, assessments = pipeline_result
    counts: dict[Classification, int] = {c: 0 for c in Classification}
    for a in assessments:
        counts[a.classification] += 1
    assert counts[Classification.quantum_vulnerable] == 2
    assert counts[Classification.quantum_weakened] == 3
    assert counts[Classification.classically_broken] == 3
    assert counts[Classification.unknown] == 0


def test_rsa_is_quantum_vulnerable(pipeline_result: tuple) -> None:
    _, assessments = pipeline_result
    rsa = [a for a in assessments if a.finding.algorithm == "RSA"]
    assert rsa
    for a in rsa:
        assert a.classification == Classification.quantum_vulnerable


def test_md5_is_classically_broken(pipeline_result: tuple) -> None:
    _, assessments = pipeline_result
    md5 = [a for a in assessments if a.finding.algorithm == "MD5"]
    assert len(md5) == 1
    assert md5[0].classification == Classification.classically_broken


def test_aes_and_hmac_weakened_not_vulnerable(pipeline_result: tuple) -> None:
    _, assessments = pipeline_result
    for algo in ("AES", "HMAC"):
        matches = [a for a in assessments if a.finding.algorithm == algo]
        assert matches, f"expected findings for {algo}"
        for a in matches:
            assert a.classification == Classification.quantum_weakened


def test_tls_config_critical(pipeline_result: tuple) -> None:
    _, assessments = pipeline_result
    tls = [a for a in assessments if a.finding.algorithm == "TLS"]
    assert tls
    for a in tls:
        assert a.classification == Classification.classically_broken
        assert a.priority == Priority.critical


def test_kem_signature_boundary_holds_everywhere(pipeline_result: tuple) -> None:
    _, assessments = pipeline_result
    sig_ops = {"digital_signature", "verification", "token_signing"}
    for a in assessments:
        op = a.finding.operation.value
        for r in a.recommendations:
            if op in sig_ops:
                assert r.recommended_algorithm != RecommendedAlgorithm.ML_KEM
            if op == "key_establishment":
                assert r.recommended_algorithm not in {
                    RecommendedAlgorithm.ML_DSA,
                    RecommendedAlgorithm.SLH_DSA,
                }


def test_quantum_vulnerable_has_lifetime_and_exposure(pipeline_result: tuple) -> None:
    _, assessments = pipeline_result
    for a in assessments:
        if a.classification == Classification.quantum_vulnerable:
            assert LimitationCode.data_lifetime_unknown in a.limitations
            assert LimitationCode.exposure_unknown in a.limitations


def test_pipeline_is_deterministic() -> None:
    scanner = Scanner(scan_id="determinism_check")
    assessor = Assessor()
    scan1 = scanner.scan_path(FIXTURES)
    scan2 = scanner.scan_path(FIXTURES)
    a1 = [a.to_json() for a in assessor.assess_many(scan1.findings)]
    a2 = [a.to_json() for a in assessor.assess_many(scan2.findings)]
    assert a1 == a2


def test_every_assessment_serializes(pipeline_result: tuple) -> None:
    _, assessments = pipeline_result
    for a in assessments:
        payload = a.to_dict()
        assert payload["schema_version"] == "1.0"
        assert "classification" in payload
        assert "recommendations" in payload
