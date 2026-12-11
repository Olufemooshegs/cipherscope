"""Tests for DockerfileAnalyzer (DF-TLS-001)."""

from __future__ import annotations

from pathlib import Path

from cipherscope_scanner.analyzers import DockerfileAnalyzer
from cipherscope_scanner.models import AlgorithmFamily, Operation

FIXTURES = Path(__file__).parent / "fixtures" / "dockerfile"


def _analyze(relative: str) -> list:
    src = (FIXTURES / relative).read_text(encoding="utf-8")
    return DockerfileAnalyzer().analyze(relative, src)


def test_dockerfile_tls_disabled() -> None:
    findings = _analyze("positive/tls_disabled")
    assert len(findings) == 2
    for f in findings:
        assert f.rule_id == "DF-TLS-001"
        assert f.algorithm == "TLS"
        assert f.algorithm_family == AlgorithmFamily.transport
        assert f.operation == Operation.tls_config
        assert f.language == "dockerfile"
        assert f.confidence.value == "high"


def test_dockerfile_clean() -> None:
    assert _analyze("negative/clean") == []
