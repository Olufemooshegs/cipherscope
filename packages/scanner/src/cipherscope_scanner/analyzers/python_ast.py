"""Python AST analyzer: discovers cryptographic calls in Python source."""

from __future__ import annotations

import ast
from collections.abc import Sequence

from cipherscope_scanner.engine.errors import AnalysisError
from cipherscope_scanner.engine.sanitizer import sanitize_evidence
from cipherscope_scanner.models import DetectionMethod, Finding
from cipherscope_scanner.rules import PYTHON_RULES
from cipherscope_scanner.rules.base import Rule, RuleContext


class PythonAstAnalyzer:
    """Analyzes a single Python source string and returns normalized findings.

    Raises ``AnalysisError`` if the file cannot be parsed. The scanner is
    responsible for turning that into a skip and continuing.
    """

    language = "python"

    def __init__(self, rules: Sequence[Rule] | None = None) -> None:
        source_rules: Sequence[Rule] = rules if rules is not None else PYTHON_RULES
        self._rules = [r for r in source_rules if r.language == self.language]

    def analyze(self, relative_path: str, source: str) -> list[Finding]:
        try:
            tree = ast.parse(source, filename=relative_path)
        except (SyntaxError, ValueError, RecursionError) as exc:
            raise AnalysisError(f"{type(exc).__name__}: {exc}") from exc

        ctx = RuleContext(source=source, tree=tree)
        findings: list[Finding] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            for rule in self._rules:
                match = rule.matcher(node, ctx)
                if match is None:
                    continue
                findings.append(
                    Finding(
                        rule_id=rule.rule_id,
                        rule_version=rule.rule_version,
                        algorithm=match.algorithm or rule.algorithm,
                        algorithm_family=match.algorithm_family or rule.algorithm_family,
                        operation=match.operation,
                        file_path=relative_path,
                        line_number=node.lineno,
                        column=node.col_offset + 1,
                        language=self.language,
                        confidence=match.confidence,
                        evidence=sanitize_evidence(match.evidence),
                        detection_method=DetectionMethod.ast,
                    )
                )
        return findings
