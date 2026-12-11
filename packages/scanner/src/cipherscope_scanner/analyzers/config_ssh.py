"""SSH configuration analyzer (sshd_config / ssh_config)."""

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

_DIRECTIVE = re.compile(
    r"^\s*(HostKeyAlgorithms|KexAlgorithms|Ciphers|MACs|"
    r"PubkeyAcceptedAlgorithms|PubkeyAcceptedKeyTypes)\s+(.+)$",
    re.IGNORECASE,
)


class SSHConfigAnalyzer:
    language = "ssh"

    def analyze(self, relative_path: str, source: str) -> list[Finding]:
        findings: list[Finding] = []
        for idx, line in enumerate(source.splitlines(), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            m = _DIRECTIVE.match(line)
            if m is None:
                continue
            directive = m.group(1)
            for token in m.group(2).split(","):
                token = token.strip()
                if not token:
                    continue
                algorithm = _classify(token)
                if algorithm is None:
                    continue
                findings.append(
                    Finding(
                        rule_id="CFG-SSH-001",
                        algorithm=algorithm,
                        algorithm_family=AlgorithmFamily.asymmetric,
                        operation=Operation.ssh_config,
                        file_path=relative_path,
                        line_number=idx,
                        column=m.start() + 1,
                        language=self.language,
                        confidence=Confidence.medium,
                        evidence=sanitize_evidence(f"{directive} {token}"),
                        detection_method=DetectionMethod.text_rule,
                    )
                )
        return findings


def _classify(token: str) -> str | None:
    t = token.lower()
    if t.startswith("ssh-rsa") or t in {"rsa-sha2-256", "rsa-sha2-512"}:
        return "RSA"
    if t.startswith("ecdsa-sha2-"):
        return "ECDSA"
    if t.startswith("ssh-ed25519"):
        return "Ed25519"
    if t.startswith("diffie-hellman-group"):
        return "DH"
    if t.startswith("ecdh-sha2-"):
        return "ECDH"
    if t.startswith("curve25519-sha256"):
        return "X25519"
    return None
