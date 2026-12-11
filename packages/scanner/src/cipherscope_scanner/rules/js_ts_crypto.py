"""JS/TS crypto detection rules: ECC, EdDSA, AES, HMAC."""

from cipherscope_scanner.models import AlgorithmFamily, Confidence, Operation
from cipherscope_scanner.rules.js_ts_base import (
    JsTsRule,
    first_arg_string_matcher,
    one_of,
)

_ASYM = AlgorithmFamily.asymmetric
_SYM = AlgorithmFamily.symmetric
_MAC = AlgorithmFamily.mac

_GEN_ECC = {
    "ec": ("ECC", _ASYM, Operation.key_generation),
    "ecdh": ("ECDH", _ASYM, Operation.key_establishment),
    "ecdsa": ("ECDSA", _ASYM, Operation.key_generation),
}

_SIGN_ECDSA = {
    "ecdsa-sha256": ("ECDSA", _ASYM, Operation.digital_signature),
    "ecdsa-sha384": ("ECDSA", _ASYM, Operation.digital_signature),
    "ecdsa-sha512": ("ECDSA", _ASYM, Operation.digital_signature),
}

_VERIFY_ECDSA = {
    "ecdsa-sha256": ("ECDSA", _ASYM, Operation.verification),
    "ecdsa-sha384": ("ECDSA", _ASYM, Operation.verification),
    "ecdsa-sha512": ("ECDSA", _ASYM, Operation.verification),
}

JS_ECC_001 = JsTsRule(
    rule_id="JS-ECC-001",
    rule_version="1",
    algorithm="ECC",
    algorithm_family=_ASYM,
    language="javascript",
    default_confidence=Confidence.high,
    matcher=one_of(
        [
            first_arg_string_matcher(
                "crypto.generateKeyPair", _GEN_ECC, Confidence.high
            ),
            first_arg_string_matcher(
                "crypto.generateKeyPairSync", _GEN_ECC, Confidence.high
            ),
            first_arg_string_matcher(
                "crypto.createSign", _SIGN_ECDSA, Confidence.high
            ),
            first_arg_string_matcher(
                "crypto.createVerify", _VERIFY_ECDSA, Confidence.high
            ),
        ]
    ),
)

_EDDSA_GEN = {
    "ed25519": ("Ed25519", _ASYM, Operation.key_generation),
    "ed448": ("Ed448", _ASYM, Operation.key_generation),
}

_EDDSA_SIGN = {
    "ed25519": ("Ed25519", _ASYM, Operation.digital_signature),
    "ed448": ("Ed448", _ASYM, Operation.digital_signature),
}

JS_EDDSA_001 = JsTsRule(
    rule_id="JS-EDDSA-001",
    rule_version="1",
    algorithm="EdDSA",
    algorithm_family=_ASYM,
    language="javascript",
    default_confidence=Confidence.high,
    matcher=one_of(
        [
            first_arg_string_matcher(
                "crypto.generateKeyPair", _EDDSA_GEN, Confidence.high
            ),
            first_arg_string_matcher(
                "crypto.generateKeyPairSync", _EDDSA_GEN, Confidence.high
            ),
            first_arg_string_matcher(
                "crypto.createSign", _EDDSA_SIGN, Confidence.high
            ),
        ]
    ),
)

_AES_ALGOS = {
    "aes-128-cbc": "AES",
    "aes-128-ctr": "AES",
    "aes-128-gcm": "AES",
    "aes-192-cbc": "AES",
    "aes-192-ctr": "AES",
    "aes-192-gcm": "AES",
    "aes-256-cbc": "AES",
    "aes-256-ctr": "AES",
    "aes-256-gcm": "AES",
}

_CIPHER_ENC = {k: (v, _SYM, Operation.encryption) for k, v in _AES_ALGOS.items()}
_CIPHER_DEC = {k: (v, _SYM, Operation.decryption) for k, v in _AES_ALGOS.items()}

JS_AES_001 = JsTsRule(
    rule_id="JS-AES-001",
    rule_version="1",
    algorithm="AES",
    algorithm_family=_SYM,
    language="javascript",
    default_confidence=Confidence.high,
    matcher=one_of(
        [
            first_arg_string_matcher(
                "crypto.createCipheriv", _CIPHER_ENC, Confidence.high
            ),
            first_arg_string_matcher(
                "crypto.createDecipheriv", _CIPHER_DEC, Confidence.high
            ),
        ]
    ),
)

_HMAC_ALGOS = {
    "sha1": ("HMAC-SHA1", _MAC, Operation.keyed_hash),
    "sha256": ("HMAC-SHA256", _MAC, Operation.keyed_hash),
    "sha384": ("HMAC-SHA384", _MAC, Operation.keyed_hash),
    "sha512": ("HMAC-SHA512", _MAC, Operation.keyed_hash),
    "md5": ("HMAC-MD5", _MAC, Operation.keyed_hash),
}

JS_HMAC_001 = JsTsRule(
    rule_id="JS-HMAC-001",
    rule_version="1",
    algorithm="HMAC",
    algorithm_family=_MAC,
    language="javascript",
    default_confidence=Confidence.high,
    matcher=first_arg_string_matcher(
        "crypto.createHmac", _HMAC_ALGOS, Confidence.high
    ),
)
