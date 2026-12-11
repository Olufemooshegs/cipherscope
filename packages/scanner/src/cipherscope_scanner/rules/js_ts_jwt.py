"""JS-JWT-001: JWT signing/verification detection for JavaScript/TypeScript."""

from __future__ import annotations

from tree_sitter import Node

from cipherscope_scanner.models import AlgorithmFamily, Confidence, Operation
from cipherscope_scanner.rules.base import RuleMatch
from cipherscope_scanner.rules.js_ts_base import JsTsContext, JsTsMatcher, JsTsRule

_JWT_ALGORITHMS: dict[str, tuple[str, AlgorithmFamily]] = {
    "RS256": ("RSA", AlgorithmFamily.asymmetric),
    "RS384": ("RSA", AlgorithmFamily.asymmetric),
    "RS512": ("RSA", AlgorithmFamily.asymmetric),
    "ES256": ("ECDSA", AlgorithmFamily.asymmetric),
    "ES384": ("ECDSA", AlgorithmFamily.asymmetric),
    "ES512": ("ECDSA", AlgorithmFamily.asymmetric),
    "EDDSA": ("EdDSA", AlgorithmFamily.asymmetric),
    "HS256": ("HMAC", AlgorithmFamily.mac),
    "HS384": ("HMAC", AlgorithmFamily.mac),
    "HS512": ("HMAC", AlgorithmFamily.mac),
}

_CANONICAL_NAMES: dict[str, Operation] = {
    "jsonwebtoken.sign": Operation.token_signing,
    "jsonwebtoken.verify": Operation.verification,
}


def _jwt_matcher() -> JsTsMatcher:
    def _match(node: Node, ctx: JsTsContext) -> RuleMatch | None:
        func = node.child_by_field_name("function")
        canonical = ctx.canonical_name(func)
        if canonical is None:
            return None
        operation = _CANONICAL_NAMES.get(canonical)
        if operation is None:
            return None
        args = node.child_by_field_name("arguments")
        if args is None:
            return None
        for i in range(args.named_child_count):
            arg = args.named_child(i)
            if arg is None or arg.type != "object":
                continue
            algo = _extract_jwt_algorithm(arg, ctx)
            if algo is None:
                continue
            mapped = _JWT_ALGORITHMS.get(algo.upper())
            if mapped is None:
                continue
            algorithm, family = mapped
            return RuleMatch(
                operation=operation,
                evidence=ctx.evidence_for(node),
                confidence=Confidence.high,
                algorithm=algorithm,
                algorithm_family=family,
            )
        return None

    return _match


def _extract_jwt_algorithm(obj_node: Node, ctx: JsTsContext) -> str | None:
    for i in range(obj_node.named_child_count):
        pair = obj_node.named_child(i)
        if pair is None or pair.type != "pair":
            continue
        key = pair.child_by_field_name("key")
        value = pair.child_by_field_name("value")
        if key is None or value is None:
            continue
        key_text = ctx.node_text(key).strip("'\"")
        if key_text not in {"algorithm", "algorithms"}:
            continue
        if value.type == "string":
            return ctx.string_value(value)
        if value.type == "array":
            for j in range(value.named_child_count):
                elem = value.named_child(j)
                if elem is not None and elem.type == "string":
                    return ctx.string_value(elem)
            return None
        return None
    return None


JS_JWT_001 = JsTsRule(
    rule_id="JS-JWT-001",
    rule_version="1",
    algorithm="JWT",  # placeholder; always overridden by the matcher
    algorithm_family=AlgorithmFamily.token,
    language="javascript",
    default_confidence=Confidence.high,
    matcher=_jwt_matcher(),
)
