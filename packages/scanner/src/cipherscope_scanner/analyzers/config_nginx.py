"""Nginx configuration analyzer (line-anchored text rules)."""

from __future__ import annotations

import re

from cipherscope_scanner.analyzers.config_helpers import (
    extract_asymmetric_algorithms,
    has_weak_tls_version,
)
from cipherscope_scanner.engine.sanitizer import sanitize_evidence
from cipherscope_scanner.models import (
    AlgorithmFamily,
    Confidence,
    DetectionMethod,
    Finding,
    Operation,
)

_SSL_PROTOCOLS = re.compile(r"^\s*ssl_protocols\s+([^;]+);", re.IGNORECASE)
_SSL_CIPHERS = re.compile(r"^\s*ssl_ciphers\s+([^;]+);", re.IGNORECASE)


class NginxAnalyzer:
    language = "nginx"

    def analyze(self, relative_path: str, source: str) -> list[Finding]:
        findings: list[Finding] = []
        for idx, line in enumerate(source.splitlines(), 1):
            findings.extend(self._check_protocols(relative_path, idx, line))
            findings.extend(self._check_ciphers(relative_path, idx, line))
        return findings

    def _check_protocols(self, rel: str, idx: int, line: str) -> list[Finding]:
        m = _SSL_PROTOCOLS.match(line)
        if m is None or has_weak_tls_version(m.group(1)) is None:
            return []
        return [
            Finding(
                rule_id="CFG-TLS-001",
                algorithm="TLS",
                algorithm_family=AlgorithmFamily.transport,
                operation=Operation.tls_config,
                file_path=rel,
                line_number=idx,
                column=m.start() + 1,
                language=self.language,
                confidence=Confidence.high,
                evidence=sanitize_evidence(line.strip()),
                detection_method=DetectionMethod.text_rule,
            )
        ]

    def _check_ciphers(self, rel: str, idx: int, line: str) -> list[Finding]:
        m = _SSL_CIPHERS.match(line)
        if m is None:
            return []
        algorithms = extract_asymmetric_algorithms(m.group(1))
        if not algorithms:
            return []
        evidence = sanitize_evidence(line.strip())
        return [
            Finding(
                rule_id="CFG-TLS-002",
                algorithm=alg,
                algorithm_family=AlgorithmFamily.kex,
                operation=Operation.tls_config,
                file_path=rel,
                line_number=idx,
                column=m.start() + 1,
                language=self.language,
                confidence=Confidence.medium,
                evidence=evidence,
                detection_method=DetectionMethod.text_rule,
            )
            for alg in sorted(algorithms)
        ]
