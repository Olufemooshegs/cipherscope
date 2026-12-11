"""Tests for JSON/YAML/TOML config analyzers."""

from __future__ import annotations

from pathlib import Path

import pytest

from cipherscope_scanner.analyzers import StructuredConfigAnalyzer
from cipherscope_scanner.engine.errors import AnalysisError
from cipherscope_scanner.models import AlgorithmFamily, Operation

FIXTURES = Path(__file__).parent / "fixtures" / "config"


def _analyze(language: str, relative: str) -> list:
    src = (FIXTURES / relative).read_text(encoding="utf-8")
    return StructuredConfigAnalyzer(language).analyze(relative, src)


def test_json_weak_tls() -> None:
    findings = _analyze("json", "json/weak_tls.json")
    rules = sorted(f.rule_id for f in findings)
    assert "CFG-TLS-001" in rules
    assert rules.count("CFG-TLS-002") >= 1

    tls = next(f for f in findings if f.rule_id == "CFG-TLS-001")
    assert tls.algorithm == "TLS"
    assert tls.algorithm_family == AlgorithmFamily.transport
    assert tls.operation == Operation.tls_config
    assert tls.confidence.value == "high"
    assert tls.language == "json"
    assert tls.line_number >= 1


def test_json_strong_tls_has_no_findings() -> None:
    assert _analyze("json", "json/strong_tls.json") == []


def test_json_malformed_raises() -> None:
    with pytest.raises(AnalysisError):
        _analyze("json", "json/malformed.json")


def test_yaml_multi_doc() -> None:
    findings = _analyze("yaml", "yaml/k8s_ingress_weak.yaml")
    rules = sorted(f.rule_id for f in findings)
    assert "CFG-TLS-001" in rules
    assert "CFG-TLS-002" in rules
    assert all(f.language == "yaml" for f in findings)


def test_toml_weak_tls() -> None:
    findings = _analyze("toml", "toml/weak_tls.toml")
    rules = sorted(f.rule_id for f in findings)
    assert "CFG-TLS-001" in rules
    assert "CFG-TLS-002" in rules
    assert all(f.language == "toml" for f in findings)
    assert all(f.detection_method.value == "config_parse" for f in findings)
