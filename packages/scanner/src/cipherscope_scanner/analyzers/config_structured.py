"""Structured config analyzer for JSON, YAML, and TOML."""

from __future__ import annotations

import json
import tomllib
from typing import Any

import yaml

from cipherscope_scanner.analyzers.config_helpers import (
    extract_asymmetric_algorithms,
    is_tls_version_key,
    locate_key,
    weak_version_value,
)
from cipherscope_scanner.engine.errors import AnalysisError
from cipherscope_scanner.engine.sanitizer import sanitize_evidence
from cipherscope_scanner.models import (
    AlgorithmFamily,
    Confidence,
    DetectionMethod,
    Finding,
    Operation,
)

_CIPHER_KEYS: frozenset[str] = frozenset(
    {"cipher_suites", "ciphers", "ssl_ciphers", "tls_ciphers", "cipher_suite"}
)


class StructuredConfigAnalyzer:
    """Parses JSON/YAML/TOML and inspects crypto-relevant keys.

    Line numbers are best-effort: structured parsers do not expose them, so
    we locate the key by scanning the raw source with word-boundary matching.
    """

    def __init__(self, language: str) -> None:
        if language not in {"json", "yaml", "toml"}:
            raise ValueError(f"Unsupported structured language: {language}")
        self.language = language

    def analyze(self, relative_path: str, source: str) -> list[Finding]:
        data = self._parse(source)
        if data is None:
            return []
        findings: list[Finding] = []
        for path, value in _walk(data):
            if not path:
                continue
            key = path[-1].lower()
            if isinstance(value, str) and is_tls_version_key(key, path[:-1]):
                matched = weak_version_value(value)
                if matched is not None:
                    findings.append(
                        self._tls_version_finding(relative_path, source, path, value)
                    )
            elif key in _CIPHER_KEYS and isinstance(value, str):
                findings.extend(
                    self._cipher_findings(relative_path, source, path, value)
                )
        return findings

    def _parse(self, source: str) -> Any:
        try:
            if self.language == "json":
                return json.loads(source)
            if self.language == "yaml":
                return list(yaml.safe_load_all(source))
            return tomllib.loads(source)
        except (json.JSONDecodeError, yaml.YAMLError, tomllib.TOMLDecodeError) as exc:
            raise AnalysisError(f"{type(exc).__name__}: {exc}") from exc

    def _tls_version_finding(
        self, relative_path: str, source: str, path: tuple[str, ...], value: str
    ) -> Finding:
        line, column = locate_key(source, path[-1])
        return Finding(
            rule_id="CFG-TLS-001",
            algorithm="TLS",
            algorithm_family=AlgorithmFamily.transport,
            operation=Operation.tls_config,
            file_path=relative_path,
            line_number=line,
            column=column,
            language=self.language,
            confidence=Confidence.high,
            evidence=sanitize_evidence(f"{_path_str(path)} = {value!r}"),
            detection_method=DetectionMethod.config_parse,
        )

    def _cipher_findings(
        self, relative_path: str, source: str, path: tuple[str, ...], value: str
    ) -> list[Finding]:
        algorithms = extract_asymmetric_algorithms(value)
        if not algorithms:
            return []
        line, column = locate_key(source, path[-1])
        evidence = sanitize_evidence(f"{_path_str(path)} = {value!r}")
        return [
            Finding(
                rule_id="CFG-TLS-002",
                algorithm=alg,
                algorithm_family=AlgorithmFamily.kex,
                operation=Operation.tls_config,
                file_path=relative_path,
                line_number=line,
                column=column,
                language=self.language,
                confidence=Confidence.medium,
                evidence=evidence,
                detection_method=DetectionMethod.config_parse,
            )
            for alg in sorted(algorithms)
        ]


def _walk(obj: Any, prefix: tuple[str, ...] = ()) -> list[tuple[tuple[str, ...], Any]]:
    out: list[tuple[tuple[str, ...], Any]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str):
                out.extend(_walk(v, (*prefix, k)))
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            out.extend(_walk(v, (*prefix, str(idx))))
    else:
        out.append((prefix, obj))
    return out


def _path_str(path: tuple[str, ...]) -> str:
    meaningful = [p for p in path if not p.isdigit()]
    return ".".join(meaningful) if meaningful else "<root>"
