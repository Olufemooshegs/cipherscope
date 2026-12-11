"""Registry of built-in detection rules."""

import dataclasses

from cipherscope_scanner.rules.base import (
    Rule,
    RuleContext,
    RuleMatch,
    canonical_name_kwarg_matcher,
    canonical_name_matcher,
)
from cipherscope_scanner.rules.js_ts_base import JsTsRule
from cipherscope_scanner.rules.js_ts_crypto import (
    JS_AES_001,
    JS_ECC_001,
    JS_EDDSA_001,
    JS_HMAC_001,
)
from cipherscope_scanner.rules.js_ts_hash import JS_HASH_001, JS_HASH_002, JS_HASH_003
from cipherscope_scanner.rules.js_ts_jwt import JS_JWT_001
from cipherscope_scanner.rules.js_ts_rsa import JS_RSA_001
from cipherscope_scanner.rules.python_crypto import (
    PY_AES_001,
    PY_CHACHA_001,
    PY_ECC_001,
    PY_ED25519_001,
    PY_HMAC_001,
    PY_JWT_001,
)
from cipherscope_scanner.rules.python_hash import PY_HASH_001, PY_HASH_002, PY_HASH_003
from cipherscope_scanner.rules.python_rsa import PY_RSA_001

PYTHON_RULES: list[Rule] = [
    PY_RSA_001,
    PY_HASH_001,
    PY_HASH_002,
    PY_HASH_003,
    PY_ECC_001,
    PY_ED25519_001,
    PY_AES_001,
    PY_CHACHA_001,
    PY_HMAC_001,
    PY_JWT_001,
]


def _for_js_and_ts(rule: JsTsRule) -> list[JsTsRule]:
    return [rule, dataclasses.replace(rule, language="typescript")]


_JS_TS_TEMPLATES: list[JsTsRule] = [
    JS_RSA_001,
    JS_HASH_001,
    JS_HASH_002,
    JS_HASH_003,
    JS_JWT_001,
    JS_ECC_001,
    JS_EDDSA_001,
    JS_AES_001,
    JS_HMAC_001,
]

JS_TS_RULES: list[JsTsRule] = []
for _template in _JS_TS_TEMPLATES:
    JS_TS_RULES.extend(_for_js_and_ts(_template))
del _template

ALL_RULES: list[Rule] = [*PYTHON_RULES]

__all__ = [
    "ALL_RULES",
    "JS_TS_RULES",
    "JS_AES_001",
    "JS_ECC_001",
    "JS_EDDSA_001",
    "JS_HASH_001",
    "JS_HASH_002",
    "JS_HASH_003",
    "JS_HMAC_001",
    "JS_JWT_001",
    "JS_RSA_001",
    "JsTsRule",
    "PYTHON_RULES",
    "PY_AES_001",
    "PY_CHACHA_001",
    "PY_ECC_001",
    "PY_ED25519_001",
    "PY_HASH_001",
    "PY_HASH_002",
    "PY_HASH_003",
    "PY_HMAC_001",
    "PY_JWT_001",
    "PY_RSA_001",
    "Rule",
    "RuleContext",
    "RuleMatch",
    "canonical_name_kwarg_matcher",
    "canonical_name_matcher",
]
