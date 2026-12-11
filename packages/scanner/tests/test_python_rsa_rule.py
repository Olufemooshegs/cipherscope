"""Tests for PY-RSA-001 detection via the Python AST analyzer."""

from __future__ import annotations

from pathlib import Path

import pytest

from cipherscope_scanner.analyzers.python_ast import PythonAstAnalyzer
from cipherscope_scanner.engine.errors import AnalysisError
from cipherscope_scanner.models import AlgorithmFamily, Operation

FIXTURES = Path(__file__).parent / "fixtures" / "python"


def _analyze(relative: str) -> list:
    src = (FIXTURES / relative).read_text(encoding="utf-8")
    return PythonAstAnalyzer().analyze(relative, src)


def test_positive_detects_all_call_styles() -> None:
    findings = _analyze("positive/rsa_multiple_styles.py")
    assert len(findings) == 4
    for f in findings:
        assert f.rule_id == "PY-RSA-001"
        assert f.algorithm == "RSA"
        assert f.algorithm_family == AlgorithmFamily.asymmetric
        assert f.language == "python"
        assert f.detection_method.value == "ast"
        assert f.confidence.value == "high"
    assert {f.operation for f in findings} == {Operation.key_generation}


def test_positive_line_numbers() -> None:
    findings = _analyze("positive/rsa_multiple_styles.py")
    assert sorted(f.line_number for f in findings) == [8, 11, 14, 17]


def test_positive_columns_are_one_based() -> None:
    findings = _analyze("positive/rsa_multiple_styles.py")
    line8 = next(f for f in findings if f.line_number == 8)
    assert line8.column >= 1


def test_negative_unrelated_identifiers() -> None:
    assert _analyze("negative/rsa_unrelated.py") == []


def test_negative_no_rsa_import() -> None:
    assert _analyze("negative/no_imports.py") == []


def test_malformed_syntax_raises_analysis_error() -> None:
    with pytest.raises(AnalysisError):
        _analyze("malformed/syntax_error.py")


def test_evidence_has_no_newlines() -> None:
    for f in _analyze("positive/rsa_multiple_styles.py"):
        assert "\n" not in f.evidence
        assert len(f.evidence) <= 200
        assert f.evidence


def test_no_findings_on_empty_file() -> None:
    assert PythonAstAnalyzer().analyze("empty.py", "") == []
