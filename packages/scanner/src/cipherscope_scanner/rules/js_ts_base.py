"""Rule primitives and tree-sitter helpers for JS/TS detection."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from tree_sitter import Node

from cipherscope_scanner.models import AlgorithmFamily, Confidence, Operation
from cipherscope_scanner.rules.base import RuleMatch


@dataclass
class JsTsContext:
    """Per-file context for JS/TS rule matchers."""

    source: str
    source_bytes: bytes
    root: Node
    imports: dict[str, str] = field(init=False, default_factory=dict)

    def __post_init__(self) -> None:
        self.imports = _build_imports(self.root, self.source_bytes)

    def node_text(self, node: Node | None) -> str:
        if node is None:
            return ""
        return self.source_bytes[node.start_byte : node.end_byte].decode(
            "utf-8", errors="replace"
        )

    def string_value(self, node: Node | None) -> str | None:
        if node is None or node.type != "string":
            return None
        return _strip_quotes(self.node_text(node))

    def canonical_name(self, node: Node | None) -> str | None:
        if node is None:
            return None
        if node.type == "identifier":
            text = self.node_text(node)
            return self.imports.get(text, text)
        if node.type == "member_expression":
            obj = node.child_by_field_name("object")
            prop = node.child_by_field_name("property")
            if obj is None or prop is None:
                return None
            base = self.canonical_name(obj)
            if base is None:
                return None
            return f"{base}.{self.node_text(prop)}"
        return None

    def evidence_for(self, node: Node) -> str:
        return self.node_text(node).split("\n", 1)[0]


def _build_imports(root: Node, source_bytes: bytes) -> dict[str, str]:
    imports: dict[str, str] = {}
    stack = [root]
    while stack:
        node = stack.pop()
        if node.type == "import_statement":
            _handle_import(node, source_bytes, imports)
        elif node.type == "variable_declarator":
            _handle_require(node, source_bytes, imports)
        for i in range(node.child_count - 1, -1, -1):
            child = node.child(i)
            if child is not None:
                stack.append(child)
    return imports


def _handle_import(node: Node, source_bytes: bytes, imports: dict[str, str]) -> None:
    source_str: str | None = None
    for i in range(node.child_count - 1, -1, -1):
        child = node.child(i)
        if child is not None and child.type == "string":
            source_str = _normalize_module(_strip_quotes(_text(child, source_bytes)))
            break
    if source_str is None:
        return
    for i in range(node.child_count):
        child = node.child(i)
        if child is not None and child.type == "import_clause":
            _process_import_clause(child, source_str, source_bytes, imports)


def _process_import_clause(
    clause: Node, source_str: str, source_bytes: bytes, imports: dict[str, str]
) -> None:
    for i in range(clause.child_count):
        child = clause.child(i)
        if child is None:
            continue
        if child.type == "identifier":
            imports[_text(child, source_bytes)] = source_str
        elif child.type == "namespace_import":
            for j in range(child.child_count):
                c = child.child(j)
                if c is not None and c.type == "identifier":
                    imports[_text(c, source_bytes)] = source_str
        elif child.type == "named_imports":
            for j in range(child.named_child_count):
                spec = child.named_child(j)
                if spec is not None and spec.type == "import_specifier":
                    _process_import_specifier(spec, source_str, source_bytes, imports)


def _process_import_specifier(
    spec: Node, source_str: str, source_bytes: bytes, imports: dict[str, str]
) -> None:
    names = [spec.named_child(i) for i in range(spec.named_child_count)]
    if len(names) == 1 and names[0] is not None:
        imported = _text(names[0], source_bytes)
        imports[imported] = f"{source_str}.{imported}"
    elif len(names) == 2 and names[0] is not None and names[1] is not None:
        imported = _text(names[0], source_bytes)
        local = _text(names[1], source_bytes)
        imports[local] = f"{source_str}.{imported}"


def _handle_require(node: Node, source_bytes: bytes, imports: dict[str, str]) -> None:
    value = node.child_by_field_name("value")
    if value is None or value.type != "call_expression":
        return
    func = value.child_by_field_name("function")
    if func is None or _text(func, source_bytes) != "require":
        return
    args = value.child_by_field_name("arguments")
    if args is None or args.named_child_count < 1:
        return
    first = args.named_child(0)
    if first is None or first.type != "string":
        return
    source_str = _normalize_module(_strip_quotes(_text(first, source_bytes)))
    name = node.child_by_field_name("name")
    if name is None:
        return
    if name.type == "identifier":
        imports[_text(name, source_bytes)] = source_str
    elif name.type == "object_pattern":
        _process_object_pattern(name, source_str, source_bytes, imports)


def _process_object_pattern(
    node: Node, source_str: str, source_bytes: bytes, imports: dict[str, str]
) -> None:
    for i in range(node.named_child_count):
        child = node.named_child(i)
        if child is None:
            continue
        if child.type == "shorthand_property_identifier_pattern":
            key = _text(child, source_bytes)
            imports[key] = f"{source_str}.{key}"
        elif child.type == "pair_pattern":
            key_node = child.child_by_field_name("key")
            value_node = child.child_by_field_name("value")
            if key_node is not None and value_node is not None:
                imports[_text(value_node, source_bytes)] = (
                    f"{source_str}.{_text(key_node, source_bytes)}"
                )


def _normalize_module(name: str) -> str:
    return name[5:] if name.startswith("node:") else name


def _strip_quotes(text: str) -> str:
    if len(text) >= 2 and text[0] in "\"'`" and text[-1] == text[0]:
        return text[1:-1]
    return text


def _text(node: Node, source_bytes: bytes) -> str:
    return source_bytes[node.start_byte : node.end_byte].decode(
        "utf-8", errors="replace"
    )


JsTsMatcher = Callable[[Node, JsTsContext], RuleMatch | None]


@dataclass(frozen=True)
class JsTsRule:
    rule_id: str
    rule_version: str
    algorithm: str
    algorithm_family: AlgorithmFamily
    language: str
    default_confidence: Confidence
    matcher: JsTsMatcher


def first_arg_string_matcher(
    canonical_name: str,
    string_to_algorithm: Mapping[str, tuple[str, AlgorithmFamily, Operation]],
    confidence: Confidence,
) -> JsTsMatcher:
    """Fires when the call's canonical name matches AND first string arg is in the table."""

    def _match(node: Node, ctx: JsTsContext) -> RuleMatch | None:
        func = node.child_by_field_name("function")
        if ctx.canonical_name(func) != canonical_name:
            return None
        args = node.child_by_field_name("arguments")
        if args is None or args.named_child_count < 1:
            return None
        first = args.named_child(0)
        value = ctx.string_value(first)
        if value is None:
            return None
        mapped = string_to_algorithm.get(value.lower())
        if mapped is None:
            return None
        algorithm, family, operation = mapped
        return RuleMatch(
            operation=operation,
            evidence=ctx.evidence_for(node),
            confidence=confidence,
            algorithm=algorithm,
            algorithm_family=family,
        )

    return _match


def name_only_matcher(
    canonical_name: str,
    algorithm: str,
    family: AlgorithmFamily,
    operation: Operation,
    confidence: Confidence,
) -> JsTsMatcher:
    """Fires when the call's canonical name matches (algorithm fixed by name)."""

    def _match(node: Node, ctx: JsTsContext) -> RuleMatch | None:
        func = node.child_by_field_name("function")
        if ctx.canonical_name(func) != canonical_name:
            return None
        return RuleMatch(
            operation=operation,
            evidence=ctx.evidence_for(node),
            confidence=confidence,
            algorithm=algorithm,
            algorithm_family=family,
        )

    return _match


def one_of(matchers: list[JsTsMatcher]) -> JsTsMatcher:
    """Try each matcher; return the first non-None match."""

    def _match(node: Node, ctx: JsTsContext) -> RuleMatch | None:
        for m in matchers:
            result = m(node, ctx)
            if result is not None:
                return result
        return None

    return _match
