"""Tests for the output contract and evidence sanitizer."""

from cipherscope_scanner.engine.sanitizer import sanitize_evidence
from cipherscope_scanner.models import (
    AlgorithmFamily,
    Confidence,
    DetectionMethod,
    Finding,
    Operation,
    ScannerResult,
    ScanSummary,
)


def test_finding_roundtrip() -> None:
    finding = Finding(
        rule_id="PY-RSA-001",
        algorithm="RSA",
        algorithm_family=AlgorithmFamily.asymmetric,
        operation=Operation.digital_signature,
        file_path="app/auth.py",
        line_number=42,
        column=12,
        language="python",
        confidence=Confidence.high,
        evidence="rsa.generate_private_key(...)",
        detection_method=DetectionMethod.ast,
    )
    result = ScannerResult(
        scanner_version="0.1.0",
        scan_id="scan_demo",
        summary=ScanSummary(total_findings=1),
        findings=[finding],
    )
    payload = result.to_dict()
    assert payload["schema_version"] == "1.0"
    assert payload["findings"][0]["rule_id"] == "PY-RSA-001"
    # Enums must serialize to their string values
    assert payload["findings"][0]["algorithm_family"] == "asymmetric"
    assert payload["findings"][0]["confidence"] == "high"
    assert payload["findings"][0]["operation"] == "digital_signature"


def test_sort_findings_deterministic() -> None:
    def mk(path: str, line: int, rule: str) -> Finding:
        return Finding(
            rule_id=rule,
            algorithm="RSA",
            algorithm_family=AlgorithmFamily.asymmetric,
            operation=Operation.digital_signature,
            file_path=path,
            line_number=line,
            language="python",
            confidence=Confidence.high,
            evidence="x",
            detection_method=DetectionMethod.ast,
        )

    unsorted = [mk("b.py", 1, "R-2"), mk("a.py", 5, "R-1"), mk("a.py", 2, "R-3")]
    ordered = ScannerResult.sort_findings(unsorted)
    assert [(f.file_path, f.line_number) for f in ordered] == [
        ("a.py", 2),
        ("a.py", 5),
        ("b.py", 1),
    ]


def test_sanitizer_redacts_private_key() -> None:
    text = "-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----"
    assert "[REDACTED_PRIVATE_KEY]" in sanitize_evidence(text)


def test_sanitizer_redacts_password() -> None:
    out = sanitize_evidence('password = "secret123"')
    assert "secret123" not in out
    assert "[REDACTED]" in out


def test_sanitizer_truncates() -> None:
    long_text = "x" * 500
    assert len(sanitize_evidence(long_text)) <= 200
