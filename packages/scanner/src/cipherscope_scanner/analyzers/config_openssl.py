"""OpenSSL configuration analyzer (openssl.cnf / *.cnf)."""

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

_DIRECTIVE = re.compile(
    r"^\s*(CipherString|Ciphersuites|Cipher|SSLProtocol|MinProtocol|MaxProtocol)\s*=\s*(.+)$",
    re.IGNORECASE,
)


class OpenSSLConfigAnalyzer:
    language = "openssl"

    def analyze(self, relative_path: str, source: str) -> list[Finding]:
        findings: list[Finding] = []
        for idx, line in enumerate(source.splitlines(), 1):
            m = _DIRECTIVE.match(line)
            if m is None:
                continue
            key = m.group(1).lower()
            value = m.group(2).strip()
            evidence = sanitize_evidence(line.strip())
            if "cipher" in key:
                for alg in sorted(extract_asymmetric_algorithms(value)):
                    findings.append(
                        Finding(
                            rule_id="CFG-OPENSSL-001",
                            algorithm=alg,
                            algorithm_family=AlgorithmFamily.kex,
                            operation=Operation.tls_config,
                            file_path=relative_path,
                            line_number=idx,
                            column=m.start() + 1,
                            language=self.language,
                            confidence=Confidence.medium,
                            evidence=evidence,
                            detection_method=DetectionMethod.text_rule,
                        )
                    )
            elif "protocol" in key and has_weak_tls_version(value) is not None:
                findings.append(
                    Finding(
                        rule_id="CFG-TLS-001",
                        algorithm="TLS",
                        algorithm_family=AlgorithmFamily.transport,
                        operation=Operation.tls_config,
                        file_path=relative_path,
                        line_number=idx,
                        column=m.start() + 1,
                        language=self.language,
                        confidence=Confidence.high,
                        evidence=evidence,
                        detection_method=DetectionMethod.text_rule,
                    )
                )
        return findings
