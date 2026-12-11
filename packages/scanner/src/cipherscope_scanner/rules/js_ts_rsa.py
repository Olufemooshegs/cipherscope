"""JS-RSA-001: RSA detection for JavaScript/TypeScript source."""

from cipherscope_scanner.models import AlgorithmFamily, Confidence, Operation
from cipherscope_scanner.rules.js_ts_base import (
    JsTsRule,
    first_arg_string_matcher,
    name_only_matcher,
    one_of,
)

_FAM = AlgorithmFamily.asymmetric

JS_RSA_001 = JsTsRule(
    rule_id="JS-RSA-001",
    rule_version="1",
    algorithm="RSA",
    algorithm_family=_FAM,
    language="javascript",
    default_confidence=Confidence.high,
    matcher=one_of(
        [
            first_arg_string_matcher(
                "crypto.generateKeyPair",
                {"rsa": ("RSA", _FAM, Operation.key_generation)},
                Confidence.high,
            ),
            first_arg_string_matcher(
                "crypto.generateKeyPairSync",
                {"rsa": ("RSA", _FAM, Operation.key_generation)},
                Confidence.high,
            ),
            name_only_matcher(
                "node-forge.pki.rsa.generateKeyPair",
                "RSA",
                _FAM,
                Operation.key_generation,
                Confidence.high,
            ),
            first_arg_string_matcher(
                "jsrsasign.KEYUTIL.generateKeypair",
                {"rsa": ("RSA", _FAM, Operation.key_generation)},
                Confidence.high,
            ),
            first_arg_string_matcher(
                "crypto.createSign",
                {
                    "rsa-sha256": ("RSA", _FAM, Operation.digital_signature),
                    "rsa-sha384": ("RSA", _FAM, Operation.digital_signature),
                    "rsa-sha512": ("RSA", _FAM, Operation.digital_signature),
                },
                Confidence.high,
            ),
            first_arg_string_matcher(
                "crypto.createVerify",
                {
                    "rsa-sha256": ("RSA", _FAM, Operation.verification),
                    "rsa-sha384": ("RSA", _FAM, Operation.verification),
                    "rsa-sha512": ("RSA", _FAM, Operation.verification),
                },
                Confidence.high,
            ),
        ]
    ),
)
