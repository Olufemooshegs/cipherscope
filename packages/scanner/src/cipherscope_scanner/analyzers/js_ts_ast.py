"""JavaScript/TypeScript analyzer using tree-sitter."""

from __future__ import annotations

from collections.abc import Iterator, Sequence

import tree_sitter_javascript as tsjs
import tree_sitter_typescript as tsts
from tree_sitter import Language, Node, Parser

from cipherscope_scanner.engine.errors import AnalysisError
from cipherscope_scanner.engine.sanitizer import sanitize_evidence
from cipherscope_scanner.models import DetectionMethod, Finding
from cipherscope_scanner.rules import JS_TS_RULES
from cipherscope_scanner.rules.js_ts_base import JsTsContext, JsTsRule

_JS_LANG = Language(tsjs.language())
_TS_LANG = Language(tsts.language_typescript())
_TSX_LANG = Language(tsts.language_tsx())


class JsTsAnalyzer:
    """Analyzes JavaScript or TypeScript source strings and returns findings."""

    def __init__(self, language: str) -> None:
        if language not in {"javascript", "typescript"}:
            raise ValueError(f"Unsupported language: {language}")
        self.language = language
        if language == "javascript":
            self._parser: Parser = Parser(_JS_LANG)
            self._tsx_parser: Parser | None = None
        else:
            self._parser = Parser(_TS_LANG)
            self._tsx_parser = Parser(_TSX_LANG)
        self._rules: Sequence[JsTsRule] = [
            r for r in JS_TS_RULES if r.language == language
        ]

    def analyze(self, relative_path: str, source: str) -> list[Finding]:
        parser = self._parser
        if (
            self.language == "typescript"
            and self._tsx_parser is not None
            and relative_path.lower().endswith(".tsx")
        ):
            parser = self._tsx_parser
        try:
            source_bytes = source.encode("utf-8")
            tree = parser.parse(source_bytes)
        except Exception as exc:
            raise AnalysisError(f"Parse failure: {type(exc).__name__}: {exc}") from exc
        if tree.root_node.has_error:
            raise AnalysisError("Syntax error in source")

        ctx = JsTsContext(
            source=source, source_bytes=source_bytes, root=tree.root_node
        )
        findings: list[Finding] = []
        for call_node in _iter_calls(tree.root_node):
            for rule in self._rules:
                match = rule.matcher(call_node, ctx)
                if match is None:
                    continue
                findings.append(
                    Finding(
                        rule_id=rule.rule_id,
                        rule_version=rule.rule_version,
                        algorithm=match.algorithm or rule.algorithm,
                        algorithm_family=match.algorithm_family
                        or rule.algorithm_family,
                        operation=match.operation,
                        file_path=relative_path,
                        line_number=call_node.start_point[0] + 1,
                        column=call_node.start_point[1] + 1,
                        language=self.language,
                        confidence=match.confidence,
                        evidence=sanitize_evidence(match.evidence),
                        detection_method=DetectionMethod.syntax_parse,
                    )
                )
        return findings


def _iter_calls(node: Node) -> Iterator[Node]:
    """Yield every ``call_expression`` node in pre-order."""
    stack = [node]
    while stack:
        current = stack.pop()
        if current.type == "call_expression":
            yield current
        for i in range(current.child_count - 1, -1, -1):
            child = current.child(i)
            if child is not None:
                stack.append(child)
