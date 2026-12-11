"""Dockerfile analyzer: detects explicit TLS-verification disabling via ENV."""

from __future__ import annotations

import re

from cipherscope_scanner.engine.sanitizer import sanitize_evidence
from cipherscope_scanner.models import (
    AlgorithmFamily,
    Confidence,
    DetectionMethod,
    Finding,
    Operation,
)

# Environment variable names that, when set to a disabling value, mean the
# container will skip TLS verification at runtime.
_DISABLING_VALUES: frozenset[str] = frozenset({"0", "false", "no", "off", "n"})
_TLS_BYPASS_ENV_VARS: frozenset[str] = frozenset(
    {
        "node_tls_reject_unauthorized",
        "pythonhttpsverify",
        "ssl_verify",
        "curl_cainfo",  # not a bypass, but frequently paired with CERT_NONE
        "requests_ca_bundle",  # informational, downgraded below
    }
)

# ENV forms we recognize: "ENV KEY=VALUE" and legacy "ENV KEY VALUE"
_ENV_EQ = re.compile(r"^\s*ENV\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$", re.IGNORECASE)
_ENV_SPACE = re.compile(r"^\s*ENV\s+([A-Za-z_][A-Za-z0-9_]*)\s+(.+)$", re.IGNORECASE)


class DockerfileAnalyzer:
    language = "dockerfile"

    def analyze(self, relative_path: str, source: str) -> list[Finding]:
        findings: list[Finding] = []
        for idx, line in enumerate(source.splitlines(), 1):
            finding = self._check_env(relative_path, idx, line)
            if finding is not None:
                findings.append(finding)
        return findings

    def _check_env(self, rel: str, idx: int, line: str) -> Finding | None:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            return None
        m = _ENV_EQ.match(line) or _ENV_SPACE.match(line)
        if m is None:
            return None
        name = m.group(1).lower()
        value = m.group(2).strip().strip("\"'").lower()
        if name not in _TLS_BYPASS_ENV_VARS:
            return None
        if name == "requests_ca_bundle":
            # This is not a bypass by itself; keep as informational.
            return None
        if value not in _DISABLING_VALUES:
            return None
        return Finding(
            rule_id="DF-TLS-001",
            algorithm="TLS",
            algorithm_family=AlgorithmFamily.transport,
            operation=Operation.tls_config,
            file_path=rel,
            line_number=idx,
            column=m.start(1) + 1,
            language=self.language,
            confidence=Confidence.high,
            evidence=sanitize_evidence(line.strip()),
            detection_method=DetectionMethod.text_rule,
        )
