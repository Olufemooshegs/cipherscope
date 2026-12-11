"""ScannerResult and summary — contract v1.0."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from cipherscope_scanner.models.finding import Finding

SCHEMA_VERSION = "1.0"


class ScanSummary(BaseModel):
    total_files: int = 0
    analyzed_files: int = 0
    skipped_files: int = 0
    total_findings: int = 0


class ScannerResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    schema_version: str = SCHEMA_VERSION
    scanner_version: str
    scan_id: str
    summary: ScanSummary
    findings: list[Finding] = Field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=False)

    @staticmethod
    def sort_findings(findings: list[Finding]) -> list[Finding]:
        """Deterministic ordering per M1 spec §5."""
        return sorted(
            findings,
            key=lambda f: (f.file_path, f.line_number, f.column, f.rule_id),
        )
