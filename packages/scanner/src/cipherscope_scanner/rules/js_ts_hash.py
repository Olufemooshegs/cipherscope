"""JS-HASH-001/002/003: MD5/SHA-1/SHA-2 detection for JavaScript/TypeScript."""

from cipherscope_scanner.models import AlgorithmFamily, Confidence, Operation
from cipherscope_scanner.rules.js_ts_base import (
    JsTsRule,
    first_arg_string_matcher,
    name_only_matcher,
    one_of,
)

_FAM = AlgorithmFamily.hash
_OP = Operation.hashing


def _hash_rule(
    rule_id: str, algorithm: str, arg_aliases: dict[str, str], crypto_js_names: list[str]
) -> JsTsRule:
    matchers = [
        first_arg_string_matcher(
            "crypto.createHash",
            {k: (algorithm, _FAM, _OP) for k in arg_aliases},
            Confidence.high,
        )
    ]
    matchers.extend(
        name_only_matcher(f"crypto-js.{name}", algorithm, _FAM, _OP, Confidence.high)
        for name in crypto_js_names
    )
    return JsTsRule(
        rule_id=rule_id,
        rule_version="1",
        algorithm=algorithm,
        algorithm_family=_FAM,
        language="javascript",
        default_confidence=Confidence.high,
        matcher=one_of(matchers),
    )


JS_HASH_001 = _hash_rule(
    "JS-HASH-001",
    "MD5",
    {"md5": "MD5"},
    ["MD5"],
)

JS_HASH_002 = _hash_rule(
    "JS-HASH-002",
    "SHA-1",
    {"sha1": "SHA-1"},
    ["SHA1"],
)

JS_HASH_003 = _hash_rule(
    "JS-HASH-003",
    "SHA-256/384/512",
    {"sha256": "x", "sha384": "x", "sha512": "x"},
    ["SHA256", "SHA384", "SHA512"],
)
