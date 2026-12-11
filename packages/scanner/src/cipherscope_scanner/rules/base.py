"""Rule primitives: Rule, RuleMatch, RuleContext, and helper builders."""

from __future__ import annotations

import ast
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from cipherscope_scanner.models import AlgorithmFamily, Confidence, Operation


@dataclass(frozen=True)
class RuleMatch:
    """A rule's conclusion about a single call site.

    ``algorithm`` and ``algorithm_family`` are optional overrides. Rules whose
    algorithm is fixed set them on the ``Rule``; rules whose algorithm is
    determined per-call (e.g. JWT algorithm field, hash function name in the
    first arg) set them on the match.
    """

    operation: Operation
    evidence: str
    confidence: Confidence
    algorithm: str | None = None
    algorithm_family: AlgorithmFamily | None = None


@dataclass
class RuleContext:
    """Per-file context handed to rule matchers (imports, source, etc.)."""

    source: str
    tree: ast.Module
    imports: dict[str, str] = field(init=False, default_factory=dict)
    _lines: list[str] = field(init=False, default_factory=list, repr=False)

    def __post_init__(self) -> None:
        self.imports = _build_imports(self.tree)
        self._lines = self.source.splitlines()

    def canonical_name(self, node: ast.AST) -> str | None:
        return _resolve(node, self.imports)

    def evidence_for(self, node: ast.AST) -> str:
        seg = ast.get_source_segment(self.source, node)
        if seg is not None:
            return seg
        lineno = getattr(node, "lineno", 0)
        if isinstance(lineno, int) and 0 < lineno <= len(self._lines):
            return self._lines[lineno - 1].strip()
        return ""


def _build_imports(tree: ast.Module) -> dict[str, str]:
    imports: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    imports[alias.asname] = alias.name
                else:
                    top = alias.name.split(".")[0]
                    imports[top] = top
        elif isinstance(node, ast.ImportFrom):
            if node.module is None:
                continue
            for alias in node.names:
                local = alias.asname or alias.name
                imports[local] = f"{node.module}.{alias.name}"
    return imports


def _resolve(node: ast.AST, imports: Mapping[str, str]) -> str | None:
    if isinstance(node, ast.Name):
        return imports.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        base = _resolve(node.value, imports)
        if base is None:
            return None
        return f"{base}.{node.attr}"
    return None


Matcher = Callable[[ast.Call, RuleContext], RuleMatch | None]


@dataclass(frozen=True)
class Rule:
    rule_id: str
    rule_version: str
    algorithm: str
    algorithm_family: AlgorithmFamily
    language: str
    default_confidence: Confidence
    matcher: Matcher


def canonical_name_matcher(
    match_table: Mapping[str, Operation],
    confidence: Confidence,
) -> Matcher:
    """Build a matcher that fires when the call's canonical name is in the table."""

    def _match(call: ast.Call, ctx: RuleContext) -> RuleMatch | None:
        canonical = ctx.canonical_name(call.func)
        if canonical is None:
            return None
        operation = match_table.get(canonical)
        if operation is None:
            return None
        return RuleMatch(
            operation=operation,
            evidence=ctx.evidence_for(call),
            confidence=confidence,
        )

    return _match


def _const_str(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def canonical_name_kwarg_matcher(
    canonical_name: str,
    kwarg_name: str,
    value_map: Mapping[str, tuple[str, AlgorithmFamily, Operation]],
    confidence: Confidence,
) -> Matcher:
    """Fire when the call matches ``canonical_name`` and a keyword arg's string
    value is in ``value_map``. Used for APIs like ``jwt.encode(..., algorithm=)``
    where the algorithm is passed by keyword."""

    def _match(call: ast.Call, ctx: RuleContext) -> RuleMatch | None:
        if ctx.canonical_name(call.func) != canonical_name:
            return None
        for kw in call.keywords:
            if kw.arg != kwarg_name:
                continue
            value = _const_str(kw.value)
            if value is None:
                continue
            mapped = value_map.get(value.upper())
            if mapped is None:
                continue
            algorithm, family, operation = mapped
            return RuleMatch(
                operation=operation,
                evidence=ctx.evidence_for(call),
                confidence=confidence,
                algorithm=algorithm,
                algorithm_family=family,
            )
        return None

    return _match
