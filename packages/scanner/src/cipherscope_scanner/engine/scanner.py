"""Scanner orchestration: discovery -> dispatch -> findings -> result."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Protocol

from cipherscope_scanner.analyzers import (
    DockerfileAnalyzer,
    JsTsAnalyzer,
    NginxAnalyzer,
    OpenSSLConfigAnalyzer,
    PythonAstAnalyzer,
    SSHConfigAnalyzer,
    StructuredConfigAnalyzer,
)
from cipherscope_scanner.engine.discovery import DiscoveryLimits, iter_candidate_files
from cipherscope_scanner.engine.errors import AnalysisError
from cipherscope_scanner.engine.language import language_for
from cipherscope_scanner.models import Finding, ScannerResult, ScanSummary

logger = logging.getLogger(__name__)


class _Analyzer(Protocol):
    language: str

    def analyze(self, relative_path: str, source: str) -> list[Finding]: ...


class Scanner:
    """Discovers and analyzes files under a directory, returning normalized findings.

    Summary invariant: ``total_files == analyzed_files + skipped_files``.

    - ``total_files``: text-like files yielded by discovery (symlinks, binaries,
      oversized files, and dependency/VCS/build directories are filtered out
      before counting).
    - ``analyzed_files``: files for which an analyzer produced a result
      (possibly zero findings).
    - ``skipped_files``: files with no registered analyzer, or which could not
      be read/parsed.
    """

    def __init__(
        self,
        scan_id: str,
        *,
        scanner_version: str = "0.1.0",
        limits: DiscoveryLimits | None = None,
    ) -> None:
        self.scan_id = scan_id
        self.scanner_version = scanner_version
        self.limits = limits or DiscoveryLimits()
        analyzers: list[_Analyzer] = [
            PythonAstAnalyzer(),
            JsTsAnalyzer("javascript"),
            JsTsAnalyzer("typescript"),
            StructuredConfigAnalyzer("json"),
            StructuredConfigAnalyzer("yaml"),
            StructuredConfigAnalyzer("toml"),
            NginxAnalyzer(),
            OpenSSLConfigAnalyzer(),
            SSHConfigAnalyzer(),
            DockerfileAnalyzer(),
        ]
        self._analyzers: dict[str, _Analyzer] = {a.language: a for a in analyzers}

    def scan_path(self, root: str | Path) -> ScannerResult:
        root_path = Path(root)
        if not root_path.is_dir():
            raise FileNotFoundError(f"Scan root is not a directory: {root_path}")

        findings: list[Finding] = []
        analyzed = 0
        skipped = 0
        total = 0

        for file_path in iter_candidate_files(root_path, self.limits):
            total += 1
            rel = file_path.relative_to(root_path).as_posix()
            language = language_for(file_path)
            analyzer = self._analyzers.get(language) if language else None
            if analyzer is None:
                skipped += 1
                continue
            try:
                source = file_path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                skipped += 1
                continue
            try:
                file_findings = analyzer.analyze(rel, source)
            except AnalysisError as exc:
                logger.debug("Skipping %s: %s", rel, exc)
                skipped += 1
                continue
            findings.extend(file_findings)
            analyzed += 1

        ordered = ScannerResult.sort_findings(findings)
        summary = ScanSummary(
            total_files=total,
            analyzed_files=analyzed,
            skipped_files=skipped,
            total_findings=len(ordered),
        )
        return ScannerResult(
            scanner_version=self.scanner_version,
            scan_id=self.scan_id,
            summary=summary,
            findings=ordered,
        )
